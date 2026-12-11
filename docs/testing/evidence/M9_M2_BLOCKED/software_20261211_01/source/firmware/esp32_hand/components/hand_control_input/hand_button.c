#include "hand_button.h"
static void lock_button(hand_button_t *b)
{
    mb_reset(&b->physical); b->arm_level=false; b->arm_offered=false;
}
void hb_step(hand_button_t *b,hand_control_input_t *i,hand_policy_t *h,
             const hc_snapshot_t *s,bool high,uint32_t now)
{
    /* Preserve raw release even if this same iteration invalidates an unsent
     * ARM because a new Grant/generation arrived. Restriction always wins. */
    bool raw_release=b->initialized && b->physical.state==MB_HELD && high;
    hp_poll(h,now);
    if (!b->initialized || b->generation!=h->status.generation) {
        lock_button(b); b->generation=h->status.generation; b->initialized=true;
    }
    /* A press begun before ARM_GATE is never promoted when the phase changes. */
    if (h->status.phase==PROTO_ARM_GATE && b->phase!=PROTO_ARM_GATE && !high)
        lock_button(b);
    b->phase=h->status.phase;
    if (b->arm_level && !h->arm_sent &&
        (h->status.seq!=b->arm_seq || (uint32_t)(now-h->last_grant_ms)>=HP_QUEUE_MS ||
         (b->arm_offered && !h->report_pending))) lock_button(b);
    mb_event_t edge=mb_poll(&b->physical,high,now);
    hc_operator_t op={0};
    if (edge.released || raw_release) {
        ++b->releases; b->arm_level=false; b->arm_offered=false;
        op.stop=true; /* Also cancels ARM before first directional REPORT. */
    }
    if (edge.pressed) {
        ++b->presses;
        bool neutral=s && s->have_sample && s->ready && s->state==HG_NEUTRAL &&
            s->stale_ms>0 && s->stale_ms<=1000u &&
            (uint32_t)(now-s->acquired_ms)<s->stale_ms;
        if (neutral && i->neutral_seen && i->generation==h->status.generation &&
            h->status.bound && !h->status.blocked && !h->status.fault &&
            h->status.phase==PROTO_ARM_GATE && h->arm_released && h->grant_unused &&
            (uint32_t)(now-h->last_grant_ms)<HP_QUEUE_MS) {
            b->arm_level=true; b->arm_seq=h->status.seq;
        } else { ++b->rejected; lock_button(b); }
    }
    op.arm=b->arm_level;
    op.enable=b->physical.state==MB_HELD && b->arm_level && h->arm_sent &&
        !h->status.locked && !h->status.blocked && !h->status.fault &&
        h->status.phase==PROTO_RUN && s && s->state>=HG_FORWARD && s->state<=HG_RIGHT;
    hc_step(i,h,s,op,now);
    if (b->arm_level && h->report_pending && h->report.body.report.flags==PROTO_ARM_EDGE)
        b->arm_offered=true;
}
