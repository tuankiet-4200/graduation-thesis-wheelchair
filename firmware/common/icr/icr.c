/* CubeIDE's historical Shared root recursively discovers new directories.
 * Old STM32 profiles must compile no ICR code and need no new include paths.
 * ESP-IDF selects this component explicitly; host tests compile the full core. */
#if defined(STM32F407xx) && !STM32_ICR_RUNTIME
typedef int icr_excluded_from_legacy_profile_t;
#else
#include "icr.h"
#include "protocol.h"
#include "cobs.h"
#include <string.h>
static void put(uint8_t *p,uint64_t v,unsigned n) { for(unsigned i=0;i<n;++i) p[i]=(uint8_t)(v>>(8u*i)); }
static uint64_t get(const uint8_t *p,unsigned n) { uint64_t v=0;for(unsigned i=0;i<n;++i) v|=(uint64_t)p[i]<<(8u*i);return v; }
static bool schema(const icr_packet_t *p)
{
    if(p->command>4 || p->age>ICR_SAMPLE_MS) return false;
    switch(p->type) {
#if ICR_LITE
    case ICR_MODE:
        return p->source==ICR_BRIDGE && !p->flags && !p->state && !p->age &&
            !p->hand && !p->intent && p->bridge && p->seq &&
            (p->command==0 || p->command==ICR_HAND || p->command==ICR_VOICE);
    case ICR_VOICE_REQUEST:
        return p->source==ICR_VOICE && p->flags<=ICR_V_MODE_VOICE && !p->age && !p->state &&
            p->bridge && p->hand && p->seq &&
            ((p->flags==ICR_V_START || p->flags==ICR_V_KEEP)?
                (p->command>=1 && p->command<=4 && p->intent!=0):(!p->command && !p->intent));
    case ICR_RESULT:
        return p->source==ICR_STM32 && p->flags<=ICR_R_STATUS &&
            (p->flags==ICR_R_STATUS?p->age<=31u:!p->age) &&
            p->state<=ICR_FAULT &&
            (p->command==0 || p->command==ICR_HAND || p->command==ICR_VOICE);
#endif
    case ICR_COMMAND: return p->source==ICR_HAND && (!ICR_LITE || p->hand!=0) && p->state==0 && (p->flags&~(ICR_LITE?31u:7u))==0 &&
        (!(p->flags&ICR_INPUT_HELD) || (p->flags&ICR_INPUT_VALID)) &&
        (!(p->flags&ICR_ENABLE) || ((p->flags&(ICR_VALID|ICR_PRESS))==(ICR_VALID|ICR_PRESS) && p->intent!=0)) &&
        (!p->command || (p->flags&ICR_ENABLE));
    case ICR_HELLO: return (p->source==ICR_HAND || p->source==ICR_BRIDGE) && !p->flags && !p->command && !p->state;
    case ICR_STOP: case ICR_LINK_FAULT:
        return (p->source==ICR_HAND || p->source==ICR_BRIDGE) && !p->flags && !p->command && !p->state &&
            (p->type!=ICR_LINK_FAULT || p->source==ICR_BRIDGE);
    case ICR_STATUS: return p->source==ICR_STM32 && !p->flags && p->state<=ICR_FAULT;
    default: return false;
    }
}
bool icr_encode(const icr_packet_t *p,uint8_t raw[ICR_RAW_SIZE])
{
    if(!p || !raw || !schema(p)) return false;
    memset(raw,0,ICR_RAW_SIZE); raw[0]=ICR_WIRE_VERSION;raw[1]=p->type;raw[2]=p->source;raw[3]=p->flags;
    put(raw+4,p->session,8);put(raw+12,p->bridge,8);put(raw+20,p->hand,8);
    put(raw+28,p->seq,4);put(raw+32,p->intent,4);put(raw+36,p->beacon,4);
    put(raw+40,p->age,2);raw[42]=p->command;raw[43]=p->state;
    uint16_t crc=0;(void)proto_crc16(raw,44,&crc);put(raw+44,crc,2);return true;
}
int icr_decode_result(const uint8_t *raw,size_t n,icr_packet_t *p)
{
    uint16_t crc=0;if(!raw || !p) return ICR_PARSE_INTERNAL;
    if(n!=ICR_RAW_SIZE) return ICR_PARSE_LENGTH;
    (void)proto_crc16(raw,44,&crc);if(crc!=get(raw+44,2)) return ICR_PARSE_CRC;
    if(raw[0]!=ICR_WIRE_VERSION) return ICR_PARSE_SCHEMA;
    icr_packet_t v={.type=raw[1],.source=raw[2],.flags=raw[3],.session=get(raw+4,8),
        .bridge=get(raw+12,8),.hand=get(raw+20,8),.seq=(uint32_t)get(raw+28,4),
        .intent=(uint32_t)get(raw+32,4),.beacon=(uint32_t)get(raw+36,4),
        .age=(uint16_t)get(raw+40,2),.command=raw[42],.state=raw[43]};
    if(!schema(&v)) return ICR_PARSE_SCHEMA;
    *p=v;return 1;
}
bool icr_decode(const uint8_t *raw,size_t n,icr_packet_t *p)
{ return icr_decode_result(raw,n,p)==1; }
size_t icr_frame(const icr_packet_t *p,uint8_t out[ICR_FRAME_SIZE])
{
    uint8_t raw[ICR_RAW_SIZE];size_t n=0;if(!out || !icr_encode(p,raw)) return 0;
    out[0]=0;if(proto_cobs_encode(raw,sizeof raw,out+1,ICR_FRAME_SIZE-2,&n)!=PROTO_OK) return 0;
    out[n+1]=0;return n+2;
}
int icr_expire(icr_parser_t *p,uint32_t now)
{
    if(!p) return ICR_PARSE_INTERNAL;
    if(p->used>sizeof p->encoded) { p->used=0;p->collecting=false;++p->rejected;return ICR_PARSE_INTERNAL; }
    if(p->used && (uint32_t)(now-p->last_ms)>=10u) { p->used=0;p->collecting=false;++p->rejected;return ICR_PARSE_PARTIAL; }return 0;
}
int icr_parse(icr_parser_t *p,uint8_t byte,uint32_t at,icr_packet_t *out)
{
    if(!p || !out) return ICR_PARSE_INTERNAL;
    int expired=icr_expire(p,at);
    if(!p->collecting) { if(!byte) p->collecting=true;return expired; }
    if(!byte) {
        if(!p->used) return expired;
        uint8_t raw[ICR_RAW_SIZE];size_t n=0;
        proto_status_t status=proto_cobs_decode(p->encoded,p->used,raw,sizeof raw,&n);
        int result=status==PROTO_OK?icr_decode_result(raw,n,out):
            (status==PROTO_ERR_COBS?ICR_PARSE_COBS:
             (status==PROTO_ERR_CAPACITY?ICR_PARSE_CAPACITY:ICR_PARSE_INTERNAL));
        p->used=0;if(result==1) { ++p->packets;return 1; }++p->rejected;return result;
    }
    if(p->used==sizeof p->encoded) { p->used=0;p->collecting=false;++p->rejected;return ICR_PARSE_CAPACITY; }
    p->encoded[p->used++]=byte;p->last_ms=at;return expired;
}
#if !ICR_LITE
static void revoke(icr_runtime_t *r)
{
    r->authorized=false;r->command=0;r->released=false;r->have_seq=false;r->have_rx=false;
    r->intent=0;r->floor=0;r->output_inhibited=true;
    if(r->session==UINT64_MAX || !r->session) { r->session=0;r->fault=ICR_EXHAUSTED; }
    else ++r->session;
    r->state=r->fault?ICR_FAULT:ICR_IDLE;
    if(r->fault) r->comm_hold=false; /* Includes exhaustion caused by STOP/HELLO while resyncing. */
}
void icr_init(icr_runtime_t *r,uint64_t seed)
{
    *r=(icr_runtime_t){.session=seed,.selected=ICR_HAND,.output_inhibited=true};
    if(!seed || seed==UINT64_MAX) icr_fault(r,ICR_EXHAUSTED);
}
void icr_fault(icr_runtime_t *r,uint8_t reason)
{ if(!r->fault) { r->fault=reason?reason:ICR_TRANSPORT;r->comm_hold=false;revoke(r); } }
bool icr_parse_recoverable(int result)
{ return result==ICR_PARSE_COBS || result==ICR_PARSE_LENGTH ||
         result==ICR_PARSE_CRC || result==ICR_PARSE_PARTIAL; }
void icr_frame_error(icr_runtime_t *r,int result,uint32_t now)
{
    icr_tick(r,now); /* An expired source wins; a frame error cannot restart time. */
    if(r->fault) return; /* Never downgrade, clear or churn an existing latch. */
    if(!icr_parse_recoverable(result) || r->comm_hold) {
        ++r->comm_hard;icr_fault(r,ICR_TRANSPORT);return;
    }
    r->comm_saved_rx=r->have_rx;r->comm_rx=r->last_rx;r->comm_beacon=r->beacon;
    r->comm_since=now;r->comm_hold=true;++r->comm_soft;
    icr_stop_local(r); /* Once per incident; all pending/active intent is gone. */
}
void icr_stop_local(icr_runtime_t *r)
{ ++r->stops;revoke(r); }
void icr_mode(icr_runtime_t *r,uint8_t source)
{ if(r->selected!=source) { revoke(r);r->selected=source; } }
void icr_tick(icr_runtime_t *r,uint32_t now)
{
    r->output_inhibited=true;
    if(r->have_rx && ((uint32_t)(now-r->last_rx)>=ICR_TIMEOUT_MS ||
        (uint32_t)(now-r->beacon)>=ICR_DEADLINE_MS)) icr_fault(r,ICR_LINK_TIMEOUT);
    if(r->comm_hold) {
        if(r->comm_saved_rx) {
            if((uint32_t)(now-r->comm_rx)>=ICR_TIMEOUT_MS ||
               (uint32_t)(now-r->comm_beacon)>=ICR_DEADLINE_MS) icr_fault(r,ICR_LINK_TIMEOUT);
        } else if((uint32_t)(now-r->comm_since)>=ICR_TIMEOUT_MS) {
            ++r->comm_hard;icr_fault(r,ICR_TRANSPORT);
        }
    }
    if(r->fault || r->state!=ICR_RUNNING || r->selected!=ICR_HAND) { r->authorized=false;r->command=0; }
}
static bool tuple(const icr_runtime_t *r,const icr_packet_t *p)
{ return r->session && p->session==r->session && p->bridge==r->bridge && r->bridge && p->hand==r->hand && r->hand; }
bool icr_receive(icr_runtime_t *r,const icr_packet_t *p,uint32_t now)
{
    icr_tick(r,now);
    if(!schema(p)) { ++r->rejected;return false; }
    if(p->type==ICR_STOP) { ++r->stops;revoke(r);return true; }
    if(p->type==ICR_LINK_FAULT) { icr_fault(r,ICR_TRANSPORT);return true; }
    if(p->type==ICR_HELLO && p->source==ICR_BRIDGE && p->bridge) {
        if(p->bridge!=r->bridge) { revoke(r);r->bridge=p->bridge;r->hand=0; }return true;
    }
    if(p->type==ICR_HELLO && p->source==ICR_HAND && p->session==r->session && p->bridge==r->bridge && r->bridge && p->hand) {
        if(p->hand!=r->hand) { revoke(r);r->hand=p->hand; }return true;
    }
    if(p->type!=ICR_COMMAND || !tuple(r,p) || r->selected!=ICR_HAND ||
        (r->have_seq && p->seq<=r->seq) || (uint32_t)(now-p->beacon)>ICR_BEACON_MS) { ++r->rejected;return false; }
    r->seq=p->seq;r->have_seq=true;r->last_rx=now;r->beacon=p->beacon;r->have_rx=true;++r->accepted;
    if(r->comm_hold) { r->comm_hold=false;++r->comm_resyncs; }
    /* Fresh source liveness is independent of gesture eligibility. Sequence,
     * tuple and STM32 beacon bounds still apply to INVALID messages. They can
     * never sustain motion, qualify release, or clear a fault. A never-started
     * Neutral intent alone may wait for the classifier's first direction. */
    if(!(p->flags&ICR_VALID)) {
        if(r->authorized || r->floor || (r->intent && p->intent!=r->intent)) revoke(r);
        else if(!r->intent) { r->released=false;if(!r->fault) r->state=ICR_IDLE; }
        return true;
    }
    if(!(p->flags&ICR_ENABLE)) {
        if(r->authorized || r->intent) { revoke(r);return true; }
        if(!p->command) { r->released=true;if(!r->fault) r->state=ICR_READY; }return true;
    }
    if(r->fault) { r->released=false;return false; }
    if(!r->released || !p->intent || p->intent<r->floor) return false;
    if(r->intent && p->intent!=r->intent) { revoke(r);return false; }
    if(!r->intent) { if(p->intent<=r->floor) return false;r->intent=p->intent; }
    if(!p->command) { if(r->authorized) revoke(r);return true; }
    if(!r->authorized) ++r->starts;
    r->floor=p->intent;r->command=p->command;r->authorized=true;r->state=ICR_RUNNING;return true;
}
bool icr_recover(icr_runtime_t *r,bool press,bool transport_ok,uint32_t now)
{
    icr_tick(r,now);
    if(!press || !transport_ok || !r->fault || r->fault==ICR_EXHAUSTED || !r->released || !r->have_rx ||
        (uint32_t)(now-r->last_rx)>ICR_SAMPLE_MS || (uint32_t)(now-r->beacon)>ICR_BEACON_MS) return false;
    r->fault=ICR_OK;revoke(r);return true;
}
icr_packet_t icr_status(const icr_runtime_t *r,uint32_t now)
{ return (icr_packet_t){.type=ICR_STATUS,.source=ICR_STM32,.session=r->session,.bridge=r->bridge,.hand=r->hand,
    .beacon=now,.state=r->state,.intent=r->fault,.command=r->command}; }
void icr_hand_init(icr_hand_t *h,uint64_t id)
{ *h=(icr_hand_t){.id=id};mb_reset(&h->button); }
static void hand_revoke(icr_hand_t *h)
{
    if(h->active) h->stop_pending=true;
    h->active=false;h->moved=false;h->qualified=false;h->command=0;mb_reset(&h->button);
}
void icr_hand_status(icr_hand_t *h,const icr_packet_t *p,uint32_t now)
{
    if(!schema(p) || p->type!=ICR_STATUS || !p->session || !p->bridge) return;
    if(p->session!=h->context.session || p->bridge!=h->context.bridge || p->hand!=h->context.hand) {
        hand_revoke(h);h->seq=0;h->intent=0;
        /* New session already revoked old motion; no old-session STOP storm. */
        h->stop_pending=false;
    }
    if(p->state==ICR_FAULT) hand_revoke(h);
    h->context=*p;h->last_status=now;h->connected=p->hand==h->id;
}
void icr_hand_input(icr_hand_t *h,bool high,bool valid,bool transition,uint8_t command,uint32_t acquired,uint32_t now)
{
    bool fresh=valid && command<=4 && (uint32_t)(now-acquired)<=ICR_SAMPLE_MS;
    bool waiting=transition && !valid && (uint32_t)(now-acquired)<=ICR_SAMPLE_MS;
    if((uint32_t)(now-h->last_status)>=ICR_TIMEOUT_MS) { hand_revoke(h);h->connected=false; }
    mb_event_t edge=mb_poll(&h->button,high,now);
    if(!h->connected) { hand_revoke(h);h->reason=ICR_H_WAIT_LINK;return; }
    if(h->context.state==ICR_FAULT) { hand_revoke(h);h->reason=ICR_H_FAULT;return; }
    if(edge.released) { hand_revoke(h);h->reason=ICR_H_NEED_RELEASE;return; }
    if(!fresh) {
        if(waiting && h->active && !h->moved && !high) {
            h->command=0;h->reason=ICR_H_WAIT_DIRECTION;return;
        }
        if(waiting && !h->active && !edge.pressed) {
            /* Observe release debounce independently of classifier ambiguity,
             * but do not qualify a press until fresh Neutral while released. */
            h->qualified=false;h->reason=ICR_H_NEED_NEUTRAL;return;
        }
        hand_revoke(h);h->reason=ICR_H_INPUT_INVALID;return;
    }
    if(high && h->button.state==MB_RELEASED && command==0) h->qualified=true;
    if(edge.pressed) {
        if(!h->qualified || command!=0 || h->intent==UINT32_MAX) { hand_revoke(h);h->reason=ICR_H_NEED_NEUTRAL;return; }
        ++h->intent;h->active=true;h->moved=false;h->qualified=false;
    }
    if(h->active) {
        if(!command && h->moved) { hand_revoke(h);h->reason=ICR_H_NEED_RELEASE;return; }
        h->command=command;if(command) h->moved=true;
    } else h->command=0;
    h->reason=h->active?(h->moved?ICR_H_ACTIVE:ICR_H_WAIT_DIRECTION):
        (h->button.state!=MB_RELEASED?ICR_H_NEED_RELEASE:(command?ICR_H_NEED_NEUTRAL:ICR_H_WAIT_PRESS));
}
bool icr_hand_take(icr_hand_t *h,uint32_t now,uint32_t acquired,bool valid,icr_packet_t *out)
{
    if(!h->context.session || !h->context.bridge) return false;
    if(h->stop_pending || h->seq==UINT32_MAX) {
        *out=(icr_packet_t){.type=ICR_STOP,.source=ICR_HAND};h->stop_pending=false;
        hand_revoke(h);h->stop_pending=false;h->connected=false;h->seq=0;return true;
    }
    if(h->sent && (uint32_t)(now-h->last_publish)<ICR_PERIOD_MS) return false;
    *out=(icr_packet_t){.type=ICR_HELLO,.source=ICR_HAND,.session=h->context.session,.bridge=h->context.bridge,.hand=h->id};
    if(h->connected) {
        bool fresh=valid && (uint32_t)(now-acquired)<=ICR_SAMPLE_MS;
        out->type=ICR_COMMAND;out->seq=++h->seq;out->intent=h->intent;out->beacon=h->context.beacon;
        out->age=fresh?(uint16_t)(now-acquired):0;out->flags=fresh?ICR_VALID:0;
        if(h->active && fresh) { out->flags|=ICR_ENABLE|ICR_PRESS;out->command=h->command; }
    }
    h->last_publish=now;h->sent=true;return true;
}
void icr_bridge_init(icr_bridge_t *b,uint64_t id) { *b=(icr_bridge_t){.id=id}; }
void icr_bridge_status(icr_bridge_t *b,const icr_packet_t *p,uint32_t now)
{
    if(!schema(p) || p->type!=ICR_STATUS || p->bridge!=b->id || !p->session) return;
    if(!b->have_status || p->session!=b->status.session || p->hand!=b->status.hand) { b->have_pending=false;b->have_seq=false; }
    b->status=*p;b->status_at=now;b->have_status=true;
}
void icr_bridge_fault(icr_bridge_t *b)
{
    b->fault=true;b->have_pending=false;b->have_stop=true;
    b->stop=(icr_packet_t){.type=ICR_LINK_FAULT,.source=ICR_BRIDGE,.bridge=b->id};
}
bool icr_bridge_receive(icr_bridge_t *b,const icr_packet_t *p,uint32_t arrived,uint32_t now)
{
    if(!schema(p) || p->source!=ICR_HAND) { ++b->rejected;return false; }
    if(p->type==ICR_STOP) { b->stop=*p;b->have_stop=true;b->have_pending=false;return true; }
    if(b->fault || b->have_stop || !b->have_status || (uint32_t)(now-arrived)>ICR_QUEUE_MS ||
        (uint32_t)(now-b->status_at)>=ICR_TIMEOUT_MS || p->bridge!=b->id || p->session!=b->status.session) { ++b->rejected;return false; }
    if(p->type!=ICR_HELLO && (p->type!=ICR_COMMAND || p->hand!=b->status.hand ||
        (b->have_seq && p->seq<=b->seq))) { ++b->rejected;return false; }
    if(p->type==ICR_COMMAND) { b->seq=p->seq;b->have_seq=true; }
    b->pending=*p;b->pending_at=arrived;b->have_pending=true;return true;
}
bool icr_bridge_take(icr_bridge_t *b,uint32_t now,icr_packet_t *out)
{
    if(b->have_stop) { *out=b->stop;b->have_stop=false;++b->forwarded;return true; }
    if(!b->have_pending) return false;
    b->have_pending=false;
    if((uint32_t)(now-b->pending_at)>ICR_QUEUE_MS || (uint32_t)(now-b->status_at)>=ICR_TIMEOUT_MS) { ++b->rejected;return false; }
    *out=b->pending;++b->forwarded;return true;
}

#endif /* !ICR_LITE: legacy ICR runtime retained */
#endif
