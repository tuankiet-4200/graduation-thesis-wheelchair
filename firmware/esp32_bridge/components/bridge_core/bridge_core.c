#include "bridge_core.h"
#include <string.h>

bool br_init(bridge_core_t *b, uint64_t id, const br_port_t *port, uint32_t now)
{
    if (b==NULL || b->initialized || id==0 || port==NULL ||
        port->tx_push==NULL || port->tx_done==NULL) return false;
    *b=(bridge_core_t){0};
    b->port=*port; b->initialized=true;
    b->status.boot_id=id; b->status.online=1; b->status.peer_silent=1;
    b->last_poll_ms=b->last_grant_ms=b->boot_ms=now;
    return proto_uart_parser_init(&b->parser,PROTO_BRIDGE_FROM_STM32_UART)==PROTO_OK;
}

void br_fault(bridge_core_t *b, br_fault_t reason)
{
    if (b==NULL || !b->initialized || !b->status.online || reason==BR_FAULT_NONE) return;
    b->status.fault=reason; b->status.online=0; b->status.peer_silent=1;
    b->status.peer_seen=0; b->status.grant_epoch=0;
    b->pending_len=0; b->tail=b->head;
    ++b->status.stream_faults;
    ++b->status.recovery_requested;
    /* Active storage retained until external driver quiescence/reset. */
    proto_uart_parser_stream_error(&b->parser);
}

bool br_request_hello(bridge_core_t *b)
{
    if (b==NULL || !b->initialized || !b->status.online) return false;
    proto_packet_t hello={.version=PROTO_VERSION,.type=PROTO_BRIDGE_HELLO,.source=PROTO_BRIDGE};
    hello.body.hello.bridge_boot_id=b->status.boot_id;
    ++b->status.hello_attempted;
    if (b->pending_len!=0) ++b->status.hello_coalesced;
    return proto_uart_encode(&hello,b->pending,sizeof b->pending,&b->pending_len)==PROTO_OK;
}

bool br_rx(bridge_core_t *b, const uint8_t *bytes, size_t n, uint32_t at)
{
    if (b==NULL || !b->initialized || !b->status.online || (bytes==NULL && n!=0)) return false;
    if (n>BR_RX_CAPACITY-(uint32_t)(b->head-b->tail)) {
        ++b->status.rx_overflows; br_fault(b,BR_FAULT_RX_OVERFLOW); return false;
    }
    for (size_t i=0;i<n;++i) {
        size_t index=b->head%BR_RX_CAPACITY;
        b->rx[index]=bytes[i]; b->rx_ms[index]=at; ++b->head;
    }
    b->status.rx_bytes+=(uint32_t)n;
    return true;
}

static void rejected(bridge_core_t *b)
{
    br_status_t *s=&b->status;
    ++s->rx_rejected; s->last_reject=b->parser.last_error;
    switch (s->last_reject) {
    case PROTO_ERR_CRC: ++s->crc_errors; break;
    case PROTO_ERR_COBS: ++s->cobs_errors; break;
    case PROTO_ERR_LENGTH: ++s->length_errors; break;
    case PROTO_ERR_INGRESS: ++s->ingress_errors; break;
    case PROTO_ERR_GAP: ++s->gap_errors; break;
    case PROTO_ERR_OVERSIZE: ++s->oversize_errors; break;
    default: ++s->schema_errors; break;
    }
}

static void grant(bridge_core_t *b, const proto_packet_t *p, uint32_t now)
{
    br_status_t *s=&b->status;
    ++s->rx_frames;
    if (p->body.grant.bridge_boot_id!=s->boot_id) { ++s->wrong_boot_id; return; }
    if (s->peer_seen && p->epoch==s->grant_epoch) {
        uint32_t delta=p->seq-s->grant_seq;
        if (delta==0) { ++s->duplicates; return; }
        if (delta>=UINT32_C(0x80000000)) { ++s->reordered; return; }
    } else if (s->peer_seen) ++s->epoch_changes;
    if (s->peer_silent && s->peer_seen) ++s->peer_resumes;
    s->peer_seen=1; s->peer_silent=0;
    s->grant_epoch=p->epoch; s->grant_seq=p->seq; s->grant_phase=p->body.grant.phase;
    ++s->grants;
    if (p->body.grant.phase==PROTO_PROBE) ++s->probes;
    else ++s->unexpected_phase; /* Observe only: M4.1 has no forwarding/REPORT API. */
    b->last_grant_ms=now;
}

static void tx_step(bridge_core_t *b, uint32_t now)
{
    br_status_t *s=&b->status;
    if (!b->tx_active && b->pending_len!=0) {
        memcpy(b->active,b->pending,b->pending_len);
        b->active_len=b->pending_len; b->pending_len=0;
        b->active_sent=0; b->tx_active=true; b->tx_accepted=false; b->tx_started_ms=now;
    }
    if (!b->tx_active) return;
    if ((uint32_t)(now-b->tx_started_ms)>=BR_TX_TIMEOUT_MS) {
        ++s->tx_timeouts; br_fault(b,BR_FAULT_TX_TIMEOUT); return;
    }
    if (b->active_sent<b->active_len) {
        size_t remaining=b->active_len-b->active_sent;
        int n=b->port.tx_push(b->port.context,b->active+b->active_sent,remaining);
        if (n<0 || (size_t)n>remaining) {
            ++s->tx_errors; br_fault(b,BR_FAULT_TX_ERROR); return;
        }
        if (n==0) ++s->tx_busy;
        b->active_sent+=(size_t)n; s->tx_bytes_accepted+=(uint32_t)n;
        if (b->active_sent==b->active_len) { ++s->hello_accepted; b->tx_accepted=true; }
    }
    if (b->tx_accepted) {
        br_tx_result_t done=b->port.tx_done(b->port.context);
        if (done==BR_TX_DONE) { ++s->hello_completed; b->tx_active=false; }
        else if (done!=BR_TX_WAIT) { ++s->tx_errors; br_fault(b,BR_FAULT_TX_ERROR); }
    }
}

void br_poll(bridge_core_t *b, uint32_t now)
{
    if (b==NULL || !b->initialized || !b->status.online) return;
    if ((uint32_t)(now-b->last_poll_ms)>=UINT32_C(0x80000000)) {
        br_fault(b,BR_FAULT_CLOCK); return;
    }
    b->last_poll_ms=now;
    for (size_t i=0;i<BR_RX_BUDGET && b->tail!=b->head;++i) {
        size_t index=b->tail%BR_RX_CAPACITY;
        proto_packet_t p;
        proto_uart_event_t e=proto_uart_parser_feed(&b->parser,b->rx[index],b->rx_ms[index],&p);
        ++b->tail;
        if (e==PROTO_UART_PACKET) grant(b,&p,now);
        else if (e==PROTO_UART_REJECTED) rejected(b);
    }
    if (b->tail==b->head && proto_uart_parser_expire(&b->parser,now)==PROTO_UART_REJECTED) rejected(b);
    if (!b->status.peer_seen && !b->no_peer_reported && (uint32_t)(now-b->boot_ms)>=BR_SILENCE_MS) {
        ++b->status.no_peer_events; b->no_peer_reported=true;
    } else if (b->status.peer_seen && !b->status.peer_silent &&
               (uint32_t)(now-b->last_grant_ms)>=BR_SILENCE_MS) {
        ++b->status.silence_events; b->status.peer_silent=1;
    }
    if (!b->have_hello || (uint32_t)(now-b->last_hello_ms)>=BR_HELLO_MS) {
        (void)br_request_hello(b); b->last_hello_ms=now; b->have_hello=true;
    }
    tx_step(b,now);
}
