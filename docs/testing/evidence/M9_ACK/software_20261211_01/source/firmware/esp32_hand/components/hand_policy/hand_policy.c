#include "hand_policy.h"
#include <string.h>
static bool newer(uint32_t a, uint32_t b) { uint32_t d=a-b; return d!=0 && d<UINT32_C(0x80000000); }
static void invalidate(hand_policy_t *h)
{
    h->report_pending=false; h->grant_unused=false; h->arm_sent=false;
    h->arm_released=false; h->arm_serial=0; h->direction_created=false;
    h->status.locked=true;
    if (h->status.generation==UINT32_MAX) h->status.fault=true;
    else ++h->status.generation;
}
bool hp_init(hand_policy_t *h, uint64_t id, const uint8_t peer[6])
{
    if (h==NULL || h->initialized || id==0 || peer==NULL) return false;
    uint8_t any=0; for (unsigned i=0;i<6;++i) any|=peer[i];
    if (!any || (peer[0]&1u)) return false;
    *h=(hand_policy_t){.boot_id=id,.initialized=true};
    h->status.generation=1; h->status.locked=true; memcpy(h->peer,peer,6); return true;
}
void hp_stop(hand_policy_t *h)
{
    if (!h->initialized) return;
    invalidate(h); h->status.blocked=true; h->stop_pending=true; ++h->status.stops;
}
void hp_fault(hand_policy_t *h) { hp_stop(h); h->status.fault=true; }
void hp_poll(hand_policy_t *h, uint32_t now)
{
    if (!h->initialized || h->status.fault) return;
    if (h->status.bound && !h->status.blocked && (uint32_t)(now-h->last_grant_ms)>=HP_SILENCE_MS) {
        ++h->status.timeouts; hp_stop(h);
    }
    if (h->report_pending && (uint32_t)(now-h->report_ms)>=HP_QUEUE_MS) {
        h->report_pending=false; ++h->status.expired;
    }
    if (h->grant_unused && (uint32_t)(now-h->last_grant_ms)>=HP_QUEUE_MS) {
        h->grant_unused=false; ++h->status.expired;
    }
}
bool hp_grant(hand_policy_t *h, const uint8_t peer[6], const uint8_t *raw,
              size_t n, uint32_t at, uint32_t now)
{
    proto_packet_t p;
    if (!h->initialized || h->status.fault) return false;
    hp_poll(h,now);
    if (peer==NULL || memcmp(peer,h->peer,6)!=0 ||
        proto_raw_decode(raw,n,&p)!=PROTO_OK || proto_validate_ingress(&p,PROTO_HAND_FROM_BRIDGE_RF)!=PROTO_OK) {
        ++h->status.rejected; return false;
    }
    if ((uint32_t)(now-at)>=HP_QUEUE_MS) { ++h->status.stale; return false; }
    bool session=!h->status.bound || p.epoch!=h->status.epoch || p.body.grant.bridge_boot_id!=h->status.bridge_id;
    if (session) {
        if (p.body.grant.phase!=PROTO_PROBE) { ++h->status.phase_errors; return false; }
        invalidate(h);
        if (h->status.fault) return false;
        h->status.bound=true; h->status.blocked=false;
        h->status.epoch=p.epoch; h->status.bridge_id=p.body.grant.bridge_boot_id;
        h->status.phase=PROTO_PROBE;
        /* Keep a pending STOP across the session change. It is never age-dropped. */
    } else {
        if (p.seq==h->status.seq) { ++h->status.duplicate; return false; }
        if (!newer(p.seq,h->status.seq)) { ++h->status.stale; return false; }
        uint8_t phase=p.body.grant.phase;
        if (phase<h->status.phase || phase>h->status.phase+1u ||
            (phase==PROTO_RUN && (!h->arm_sent || h->status.blocked))) {
            ++h->status.phase_errors; return false;
        }
        if (phase!=h->status.phase) {
            h->report_pending=false; h->grant_unused=false;
            if (phase==PROTO_ARM_GATE) { h->arm_released=false; h->arm_sent=false; }
            if (phase==PROTO_RUN) h->status.locked=false;
            h->status.phase=phase;
        }
    }
    h->status.seq=p.seq; h->last_grant_ms=at;
    h->grant_unused=true; h->report_pending=false; ++h->status.grants; return true;
}
void hp_sample(hand_policy_t *h, hp_input_t in, uint32_t now)
{
    if (!h->initialized || h->status.fault) return;
    hp_poll(h,now);
    bool stop_edge=in.stop && !h->stop_down;
    bool arm_edge=in.arm && !h->arm_down;
    h->stop_down=in.stop; h->arm_down=in.arm;
    bool neutral=in.valid && in.command==PROTO_STOP && !in.enable;
    bool direction=in.valid && in.command>=PROTO_FORWARD && in.command<=PROTO_RIGHT && in.enable;
    if (stop_edge || (h->direction_created && !direction)) { hp_stop(h); return; }
    if (in.stop) return;
    if (h->status.phase==PROTO_ARM_GATE && in.valid && !in.arm) h->arm_released=true;
    if (!h->grant_unused) return;
    /* One acquired sample per GRANT; invalid/unauthorized input consumes local
     * opportunity rather than producing a delayed old-input report. */
    h->grant_unused=false;
    uint8_t flags=0;
    if (neutral) {
        if (h->status.phase==PROTO_ARM_GATE && !h->status.blocked && arm_edge && h->arm_released) {
            flags=PROTO_ARM_EDGE; h->arm_released=false;
        }
    } else if (direction && h->status.phase==PROTO_RUN && !h->status.locked &&
               !h->status.blocked && h->arm_sent) {
        flags=PROTO_ENABLE_HELD; h->direction_created=true;
    } else return;
    if (h->serial==UINT32_MAX) { hp_fault(h); return; }
    h->report=(proto_packet_t){.version=PROTO_VERSION,.type=PROTO_REPORT,.source=PROTO_GESTURE,
        .epoch=h->status.epoch,.seq=h->status.seq};
    h->report.body.report.tx_boot_id=h->boot_id;
    h->report.body.report.command_id=in.command; h->report.body.report.flags=flags;
    h->report_token=(hp_token_t){h->status.generation,++h->serial};
    if (flags==PROTO_ARM_EDGE) h->arm_serial=h->serial;
    h->report_ms=h->last_grant_ms; /* Sampling does not refresh the queue-age origin. */
    h->report_pending=true; ++h->status.reports;
}
bool hp_take(hand_policy_t *h, uint32_t now, proto_packet_t *p, hp_token_t *token)
{
    if (p==NULL || token==NULL || !h->initialized) return false;
    hp_poll(h,now);
    if (h->stop_pending) {
        h->stop_pending=false;
        *p=(proto_packet_t){.version=PROTO_VERSION,.type=PROTO_STOP_REQUEST,.source=PROTO_GESTURE};
        *token=(hp_token_t){h->status.generation,0}; return true;
    }
    if (!h->report_pending || h->status.fault) return false;
    *p=h->report; *token=h->report_token; h->report_pending=false; return true;
}
void hp_sent(hand_policy_t *h, hp_token_t t, bool accepted)
{
    if (t.generation!=h->status.generation) { ++h->status.late_events; return; }
    if (!accepted) { hp_fault(h); return; }
    if (t.serial!=0 && t.serial==h->arm_serial && h->status.phase==PROTO_ARM_GATE && !h->status.blocked)
        h->arm_sent=true;
}
void hp_complete(hand_policy_t *h, hp_token_t t, bool success)
{
    if (t.generation!=h->status.generation) { ++h->status.late_events; return; }
    if (!success && h->direction_created) hp_stop(h);
    else if (!success && t.serial!=0 && t.serial==h->arm_serial) {
        if (h->status.phase==PROTO_RUN) hp_stop(h);
        else {
            /* No retry of the lost ARM token. Still in ARM_GATE: require a
             * newly observed release and fresh press on a later GRANT. */
            h->arm_sent=false; h->arm_released=false; h->arm_serial=0;
            h->status.locked=true;
        }
    }
    /* MAC success never advances phase, renews freshness, or unlocks direction. */
}
