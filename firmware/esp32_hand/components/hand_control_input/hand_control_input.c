#include "hand_control_input.h"

static bool newer(uint32_t a, uint32_t b)
{ uint32_t d=a-b; return d!=0 && d<UINT32_C(0x80000000); }

hc_snapshot_t hc_capture(const hand_gesture_t *g, bool have, uint32_t at)
{
    hc_snapshot_t s={.state=HG_INVALID,.acquired_ms=at,.have_sample=have};
    if (g) {
        s.reference_valid=g->initialized && g->calibrated;
        s.state=g->state; s.stale_ms=g->config.stale_ms;
        s.ready=have && g->initialized && g->calibrated && !g->need_neutral &&
            g->config.mapping_verified && g->state>=HG_NEUTRAL && g->state<=HG_RIGHT;
        s.transitioning=have && g->initialized && g->calibrated && !g->need_neutral &&
            g->config.mapping_verified && g->state==HG_AMBIGUOUS &&
            (g->reason==HG_DWELL || g->reason==HG_DIAGONAL);
    }
    return s;
}
static void sync_generation(hand_control_input_t *i, const hand_policy_t *h)
{
    if (i->generation==h->status.generation) return;
    i->generation=h->status.generation;
    i->have_grant=false; i->neutral_seen=false;
    /* Retain the acquisition watermark: session reset cannot make old data new. */
}
void hc_after_grant(hand_control_input_t *i, const hand_policy_t *h, uint32_t now)
{
    sync_generation(i,h);
    i->after_ms=now; i->have_grant=true;
}
void hc_step(hand_control_input_t *i, hand_policy_t *h, const hc_snapshot_t *s,
             hc_operator_t op, uint32_t now)
{
    hp_poll(h,now);
    sync_generation(i,h);
    hp_input_t in={.command=PROTO_STOP,.stop=op.stop,.arm=op.arm,.enable=op.enable};
    /* STOP never waits for a sensor sample, calibration or a GRANT. */
    if (op.stop) { hp_sample(h,in,now); return; }
    if (h->direction_created && !op.enable) { hp_sample(h,in,now); return; }
    if (!s || !s->have_sample || !s->ready || s->stale_ms==0 ||
        s->stale_ms>1000u || (uint32_t)(now-s->acquired_ms)>=s->stale_ms ||
        s->state<HG_NEUTRAL || s->state>HG_RIGHT ||
        (i->have_sample && s->acquired_ms!=i->last_sample_ms &&
         !newer(s->acquired_ms,i->last_sample_ms))) {
        ++i->rejected; i->neutral_seen=false;
        hp_sample(h,in,now); return;
    }
    if (i->have_sample && s->acquired_ms==i->last_sample_ms) return;
    i->last_sample_ms=s->acquired_ms; i->have_sample=true;
    if (!i->have_grant || !newer(s->acquired_ms,i->after_ms)) {
        /* Restrictive input may stop immediately, but cannot authorize a REPORT
         * using a pre-GRANT sample. */
        if (h->direction_created && s->state==HG_NEUTRAL) hp_sample(h,in,now);
        ++i->waiting; return;
    }
    if (s->state==HG_NEUTRAL && !op.enable) i->neutral_seen=true;
    in.valid=i->neutral_seen;
    switch (s->state) {
    case HG_NEUTRAL: in.command=PROTO_STOP; break;
    case HG_FORWARD: in.command=PROTO_FORWARD; break;
    case HG_BACKWARD: in.command=PROTO_REVERSE; break;
    case HG_LEFT: in.command=PROTO_LEFT; break;
    case HG_RIGHT: in.command=PROTO_RIGHT; break;
    default: in.valid=false; break;
    }
    ++i->accepted;
    hp_sample(h,in,now);
}
