#include "rf_bench.h"
#include <string.h>

static int hex(char c)
{
    if (c>='0' && c<='9') return c-'0';
    if (c>='a' && c<='f') return c-'a'+10;
    if (c>='A' && c<='F') return c-'A'+10;
    return -1;
}
bool rb_mac_parse(const char *s, uint8_t out[6])
{
    uint8_t m[6], any=0;
    if (s==NULL || out==NULL || strlen(s)!=17) return false;
    for (unsigned i=0;i<6;++i) {
        int h=hex(s[3*i]), l=hex(s[3*i+1]);
        if (h<0 || l<0 || (i<5 && s[3*i+2]!=':')) return false;
        m[i]=(uint8_t)(h*16+l); any|=m[i];
    }
    if (any==0 || (m[0]&1u)!=0) return false;
    memcpy(out,m,6); return true;
}
bool rb_init(rb_core_t *b, bool hand, uint64_t id, const uint8_t peer[6], uint32_t now)
{
    if (b==NULL || b->initialized || peer==NULL || id==0) return false;
    uint8_t any=0;
    for (unsigned i=0;i<6;++i) any|=peer[i];
    if (any==0 || (peer[0]&1u)!=0) return false;
    *b=(rb_core_t){.hand=hand,.initialized=true,.boot_id=id,
                   .last_attempt_ms=now-RB_PERIOD_MS};
    memcpy(b->peer,peer,6); return true;
}
void rb_fault(rb_core_t *b, rb_fault_t reason)
{
    if (b->status.fault==RB_OK) b->status.fault=reason;
    b->pending=false; b->awaiting=false;
    /* Do not release/reuse active_raw or an uncertain TX on a fault. */
}
void rb_poll(rb_core_t *b, uint32_t now)
{
    if (!b->initialized || b->status.fault!=RB_OK) return;
    if (b->active && (uint32_t)(now-b->started_ms)>=RB_TX_TIMEOUT_MS) {
        ++b->status.tx_timeouts; rb_fault(b,RB_TX_TIMEOUT); return;
    }
    if (b->awaiting && (uint32_t)(now-b->reply_ms)>=RB_REPLY_TIMEOUT_MS) {
        ++b->status.reply_timeouts; b->awaiting=false;
    }
    if (!b->hand || b->active || b->pending || b->awaiting ||
        (uint32_t)(now-b->last_attempt_ms)<RB_PERIOD_MS) return;
    /* Synthetic epoch=1 is confined to RF bench. It is NEVER sent to STM32. */
    proto_packet_t p={.version=PROTO_VERSION,.type=PROTO_REPORT,
        .source=PROTO_GESTURE,.epoch=1,.seq=++b->sequence};
    p.body.report.tx_boot_id=b->boot_id;
    p.body.report.command_id=PROTO_STOP;
    if (proto_raw_encode(&p,b->pending_raw,sizeof b->pending_raw,&b->pending_len)!=PROTO_OK) {
        rb_fault(b,RB_SEND_ERROR); return;
    }
    b->pending=true; b->last_attempt_ms=now;
}
void rb_receive(rb_core_t *b, const uint8_t peer[6], const uint8_t *raw,
                size_t n, uint32_t at, uint32_t now)
{
    proto_packet_t p;
    if (!b->initialized || b->status.fault!=RB_OK) return;
    if (peer==NULL || memcmp(peer,b->peer,6)!=0) { ++b->status.bad_peer; return; }
    if (raw==NULL || n<PROTO_RAW_MIN || n>PROTO_RAW_MAX) { ++b->status.bad_length; return; }
    if ((uint32_t)(now-at)>=RB_QUEUE_AGE_MS) { ++b->status.stale_rx; return; }
    if (proto_raw_decode(raw,n,&p)!=PROTO_OK || p.type!=PROTO_REPORT ||
        p.source!=PROTO_GESTURE || p.epoch!=1 || p.body.report.command_id!=PROTO_STOP ||
        p.body.report.flags!=0) { ++b->status.bad_packet; return; }
    if (b->hand) {
        /* Echo is NOT normal HAND_FROM_BRIDGE_RF ingress. Never route it into
         * a Hand grant/ARM state machine; compare the complete request bytes. */
        if (!b->awaiting || n!=b->active_len || memcmp(raw,b->active_raw,n)!=0) {
            ++b->status.wrong_reply; return;
        }
        b->awaiting=false; ++b->status.replies; ++b->status.rx_valid;
        b->status.last_reply_seq=p.seq; return;
    }
    if (b->have_seq) {
        if (p.body.report.tx_boot_id!=b->status.session_id) { ++b->status.wrong_session; return; }
        uint32_t d=p.seq-b->status.last_seq;
        if (d==0) { ++b->status.duplicate; return; }
        if (d>=UINT32_C(0x80000000)) { ++b->status.reordered; return; }
    }
    if (b->pending) { ++b->status.overflow; rb_fault(b,RB_QUEUE_OVERFLOW); return; }
    b->have_seq=true; b->status.session_id=p.body.report.tx_boot_id;
    b->status.last_seq=p.seq; ++b->status.rx_valid;
    memcpy(b->pending_raw,raw,n); b->pending_len=n; b->pending=true;
}
bool rb_take_tx(rb_core_t *b, uint32_t now, const uint8_t **raw, size_t *len, uint32_t *ticket)
{
    if (raw==NULL || len==NULL || ticket==NULL || !b->initialized ||
        b->status.fault!=RB_OK || b->active || !b->pending) return false;
    if (b->ticket==UINT32_MAX) { rb_fault(b,RB_TICKET_EXHAUSTED); return false; }
    memcpy(b->active_raw,b->pending_raw,b->pending_len);
    b->active_len=b->pending_len; b->pending=false; b->active=true;
    b->started_ms=now; ++b->ticket; ++b->status.tx_started;
    if (b->hand) { b->awaiting=true; b->reply_ms=now; }
    *raw=b->active_raw; *len=b->active_len; *ticket=b->ticket; return true;
}
void rb_send_result(rb_core_t *b, bool accepted)
{
    if (!accepted) { ++b->status.send_errors; rb_fault(b,RB_SEND_ERROR); }
}
void rb_complete(rb_core_t *b, uint32_t ticket, bool success)
{
    if (b->status.fault!=RB_OK || !b->active || ticket!=b->ticket) {
        ++b->status.stale_callbacks;
        rb_fault(b,RB_CALLBACK_ERROR); return;
    }
    b->active=false;
    if (success) ++b->status.tx_mac_ok;
    else { ++b->status.tx_mac_fail; b->awaiting=false; }
}
