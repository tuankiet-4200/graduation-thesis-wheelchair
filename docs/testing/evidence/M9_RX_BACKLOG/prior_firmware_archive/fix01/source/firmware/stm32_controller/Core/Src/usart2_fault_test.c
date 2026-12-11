#include "usart2_fault_test.h"
#include "cobs.h"
#include <string.h>

static void actions(usart2_fault_test_t *f, uint32_t value)
{
    f->actions=value;
    ++f->action_revision;
}

static ut_stats_t delta(ut_stats_t s, ut_stats_t b)
{
#define D(name) s.name-=b.name
    D(rx_bytes); D(rx_packets); D(rx_rejected); D(rx_overflow); D(rx_arm_errors);
    D(hal_errors); D(tx_queued); D(tx_start); D(tx_tc); D(tx_fail); D(tx_busy);
    D(stale_callbacks); D(recoveries); D(recovery_failures); D(tx_event_overflow);
#undef D
    /* last_hal_error, faults_latched, high_water remain absolute diagnostics. */
    return s;
}

void ufi_init(usart2_fault_test_t *f) { if(f!=NULL) memset(f,0,sizeof *f); }

void ufi_stop(usart2_fault_test_t *f, uart_transport_t *u, ufi_error_t reason)
{
    if(f==NULL || u==NULL || f->status.state!=UFI_RUNNING) return;
    f->status.state=UFI_FAIL; f->status.error=reason;
    actions(f,0);
    /* A failed diagnostic must never silently retry an offline transport. */
    if(!u->offline) ut_request_recovery(u,UT_FAULT_CANCEL);
}

static bool fixture(usart2_fault_test_t *f)
{
    size_t n; const uint8_t *reference=lb_reference_raw(0,&n);
    uint8_t raw[PROTO_RAW_MAX];
    if(reference==NULL || n>sizeof raw) return false;
    memcpy(raw,reference,n);
    if(proto_raw_decode(raw,n,&f->expected)!=PROTO_OK) return false;
    if(f->status.test==UFI_COBS) {
        /* literal code overruns its two-byte candidate */
        const uint8_t malformed[]={0,5,1,0};
        memcpy(f->wire,malformed,sizeof malformed); f->wire_length=sizeof malformed;
        return true;
    }
    if(f->status.test==UFI_CRC) raw[n-1]^=1;
    if(f->status.test==UFI_LENGTH) raw[3]=7; /* Actual raw still 26 bytes. */
    if(f->status.test==UFI_SCHEMA) {
        uint16_t crc;
        memset(raw+16,0,8); /* boot ID zero, CRC deliberately valid */
        if(proto_crc16(raw,n-2,&crc)!=PROTO_OK) return false;
        raw[n-2]=(uint8_t)crc; raw[n-1]=(uint8_t)(crc>>8);
    }
    size_t encoded;
    f->wire[0]=0;
    if(proto_cobs_encode(raw,n,f->wire+1,sizeof f->wire-2,&encoded)!=PROTO_OK) return false;
    f->wire[encoded+1]=0; f->wire_length=encoded+2;
    if(f->status.test==UFI_TRUNCATED) f->wire_length=10;
    if(f->status.test==UFI_MISSING_DELIMITER) --f->wire_length;
    return true;
}

static bool queue_fault(usart2_fault_test_t *f, uart_transport_t *u, uint32_t now)
{
    f->status.phase=UFI_FAULT_WAIT; f->phase_at_ms=now;
    f->tc=f->rx=false;
    ut_snapshot(u,&f->cycle_baseline);
    uint32_t a=f->status.test==UFI_TX_TIMEOUT?UFI_DROP_TC:
        f->status.test==UFI_ORE?UFI_PAUSE_RX:
        f->status.test==UFI_ABORT_ACTIVE?UFI_HOLD_TX_IRQ:0;
    actions(f,a);
    /* Only HELLO, epoch=seq=0. Never any grant or motion report. */
    if(ut_send(u,&f->expected,0,&f->fault_ticket)!=UT_OK) return false;
    f->status.fault_transfer_id=f->fault_ticket.transfer_id;
    return true;
}

ut_result_t ufi_start(usart2_fault_test_t *f, uart_transport_t *u, ufi_case_t test, uint32_t now)
{
    if(f==NULL || u==NULL || test<UFI_CRC || test>UFI_ORE) return UT_ARGUMENT;
    if(f->status.state==UFI_RUNNING || !ut_idle(u)) return UT_BUSY;
    if(f->status.run==UINT32_MAX || f->action_revision>UINT64_MAX-100u) return UT_NOT_READY;
    uint32_t run=f->status.run+1;
    uint64_t revision=f->action_revision;
    ufi_init(f); f->status.run=run; f->action_revision=revision;
    f->status.state=UFI_RUNNING; f->status.test=test;
    f->status.generation_before=ut_rx_cut(u).generation;
    ut_snapshot(u,&f->baseline);
    if(ut_set_ingress(u,PROTO_STM32_FROM_BRIDGE_UART)!=UT_OK || !fixture(f) || !queue_fault(f,u,now)) {
        ufi_stop(f,u,UFI_ERROR_QUEUE); return UT_NOT_READY;
    }
    return UT_OK;
}

size_t ufi_rx_budget(const usart2_fault_test_t *f)
{
    if(f->status.state==UFI_RUNNING && f->status.phase!=UFI_PROBE_WAIT &&
       (f->status.test==UFI_RING_OVERFLOW || f->status.test==UFI_SYNTHETIC_ERROR ||
        f->status.test==UFI_REPEAT || f->status.test==UFI_TX_TIMEOUT)) return 0;
    return UT_RX_BUDGET;
}

ut_port_result_t ufi_tx_view(usart2_fault_test_t *f, uint64_t id, const uint8_t **p, size_t *n)
{
    if(f->status.state!=UFI_RUNNING || f->status.phase!=UFI_FAULT_WAIT ||
       id!=f->fault_ticket.transfer_id) return UT_PORT_OK;
    if(f->status.test==UFI_TX_START_FAIL) {
        ++f->status.synthetic_start_failures; return UT_PORT_ERROR;
    }
    if(f->status.test<=UFI_MISSING_DELIMITER) { *p=f->wire; *n=f->wire_length; }
    return UT_PORT_OK;
}

void ufi_packet(usart2_fault_test_t *f, const proto_packet_t *p)
{
    if(f==NULL || p==NULL || f->status.state!=UFI_RUNNING) return;
    if(f->status.phase!=UFI_PROBE_WAIT || f->rx || p->type!=PROTO_BRIDGE_HELLO ||
       p->source!=PROTO_BRIDGE || p->epoch!=0 || p->seq!=0 ||
       p->body.hello.bridge_boot_id!=f->expected.body.hello.bridge_boot_id) {
        ++f->status.unexpected_packets;
    } else f->rx=true;
}

void ufi_tx_event(usart2_fault_test_t *f, uart_transport_t *u, const ut_tx_event_t *e, uint32_t now)
{
    if(f==NULL || e==NULL || f->status.state!=UFI_RUNNING) return;
    uint64_t id=f->status.phase==UFI_PROBE_WAIT?f->probe_ticket.transfer_id:f->fault_ticket.transfer_id;
    if(e->ticket.transfer_id!=id || e->ticket.application_generation!=0) {
        ufi_stop(f,u,UFI_ERROR_EXPECTED); return;
    }
    if(e->type==UT_EVENT_TC) f->tc=true;
    if(e->type==UT_EVENT_START && f->status.test==UFI_ABORT_ACTIVE && f->status.phase==UFI_FAULT_WAIT) {
        f->status.phase=UFI_RECOVERY_WAIT; f->phase_at_ms=now;
        actions(f,0); ut_request_recovery(u,UT_FAULT_CANCEL);
    }
}

static bool late_test(ufi_case_t c) { return c==UFI_TX_TIMEOUT || c==UFI_ABORT_ACTIVE || c==UFI_REPEAT; }

static void probe(usart2_fault_test_t *f, uart_transport_t *u, uint32_t now)
{
    f->status.phase=UFI_PROBE_WAIT; f->phase_at_ms=now; f->tc=f->rx=false;
    /* Diagnostic ID changes each cycle/run, not a runtime bridge binding/epoch. */
    f->expected.body.hello.bridge_boot_id=UINT64_C(0x1112131415161718) ^
        ((uint64_t)f->status.run<<32) ^ ((uint64_t)f->status.cycles_verified+1u);
    actions(f,late_test(f->status.test)?UFI_LATE_TC:0);
    if(ut_send(u,&f->expected,0,&f->probe_ticket)!=UT_OK) ufi_stop(f,u,UFI_ERROR_QUEUE);
    f->status.probe_transfer_id=f->probe_ticket.transfer_id;
}

void ufi_step(usart2_fault_test_t *f, uart_transport_t *u, uint32_t now)
{
    if(f==NULL || u==NULL || f->status.state!=UFI_RUNNING) return;
    ut_stats_t s; ut_snapshot(u,&s);
    f->status.delta=delta(s,f->baseline);
    f->status.generation_after=ut_rx_cut(u).generation;
    if(s.rx_rejected!=f->baseline.rx_rejected && u->parser.last_error!=PROTO_OK)
        f->status.last_rejection=u->parser.last_error;
    ut_stats_t d=delta(s,f->cycle_baseline);
    if(u->offline || d.recovery_failures!=0) { ufi_stop(f,u,UFI_ERROR_OFFLINE); return; }
    if(f->status.unexpected_packets!=0) { ufi_stop(f,u,UFI_ERROR_PACKET); return; }
    if((uint32_t)(now-f->phase_at_ms)>=UFI_PHASE_TIMEOUT_MS) { ufi_stop(f,u,UFI_ERROR_TIMEOUT); return; }
    if(f->status.phase==UFI_FAULT_WAIT) {
        if(f->status.test<=UFI_MISSING_DELIMITER) {
            if(!f->tc || !ut_idle(u)) return;
            const proto_status_t expected[]={PROTO_OK,PROTO_ERR_CRC,PROTO_ERR_COBS,PROTO_ERR_LENGTH,
                PROTO_ERR_SCHEMA,PROTO_ERR_GAP,PROTO_ERR_GAP};
            if(d.rx_packets!=0 || d.rx_rejected!=1 || d.hal_errors!=0 || d.recoveries!=0 ||
               f->status.last_rejection!=expected[f->status.test]) { ufi_stop(f,u,UFI_ERROR_EXPECTED); return; }
            probe(f,u,now); return;
        }
        if((f->status.test==UFI_SYNTHETIC_ERROR || f->status.test==UFI_REPEAT) && f->tc) {
            ++f->status.synthetic_stream_faults;
            actions(f,0); f->status.phase=UFI_RECOVERY_WAIT; f->phase_at_ms=now;
            ut_request_recovery(u,UT_FAULT_RX_HW); return;
        }
        if(f->status.test==UFI_RING_OVERFLOW && f->tc && d.rx_overflow==0) {
            f->tc=false;
            if(ut_send(u,&f->expected,0,&f->fault_ticket)!=UT_OK) ufi_stop(f,u,UFI_ERROR_QUEUE);
            f->status.fault_transfer_id=f->fault_ticket.transfer_id;
            return;
        }
    }
    if(f->status.phase==UFI_FAULT_WAIT || f->status.phase==UFI_RECOVERY_WAIT) {
        if(d.recoveries==0 || !ut_idle(u)) return;
        bool ok=d.recoveries==1 && d.rx_packets==0 && d.rx_rejected==0 && d.rx_arm_errors==0;
        if(f->status.test==UFI_RING_OVERFLOW) ok=ok && d.rx_overflow==1 && d.tx_start==9 && d.tx_tc==8 && d.tx_fail==1;
        else if(f->status.test==UFI_TX_START_FAIL) ok=ok && d.tx_start==0 && d.tx_tc==0 && d.tx_fail==1;
        else if(f->status.test==UFI_TX_TIMEOUT || f->status.test==UFI_ABORT_ACTIVE)
            ok=ok && d.tx_start==1 && d.tx_tc==0 && d.tx_fail==1;
        else if(f->status.test==UFI_SYNTHETIC_ERROR || f->status.test==UFI_REPEAT || f->status.test==UFI_ORE)
            ok=ok && d.tx_start==1 && d.tx_tc==1 && d.tx_fail==0;
        if(f->status.test==UFI_ORE) ok=ok && d.hal_errors!=0 && (s.last_hal_error&8u)!=0;
        else ok=ok && d.hal_errors==0;
        if(!ok) { ufi_stop(f,u,UFI_ERROR_EXPECTED); return; }
        probe(f,u,now); return;
    }
    if(f->status.phase==UFI_PROBE_WAIT && f->rx && f->tc && ut_idle(u)) {
        if(d.rx_packets!=1 || (late_test(f->status.test) && d.stale_callbacks!=1)) {
            ufi_stop(f,u,UFI_ERROR_EXPECTED); return;
        }
        ++f->status.cycles_verified;
        if(f->status.test==UFI_REPEAT && f->status.cycles_verified<UFI_REPEAT_CYCLES) {
            if(!queue_fault(f,u,now)) ufi_stop(f,u,UFI_ERROR_QUEUE);
        } else { f->status.state=UFI_PASS; f->status.phase=UFI_DONE; actions(f,0); }
    }
}
