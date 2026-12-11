#include "mpu_observation.h"
go_snapshot_t mpu_observation_sample(const hand_gesture_t *g,bool have_sample,uint32_t at,uint32_t now)
{
    go_snapshot_t s={.state=PROTO_OBS_INVALID,.sample_ms=at,.published_ms=now,.have_sample=have_sample};
    if(!g) return s;
    switch(g->state) {
    case HG_NEUTRAL:s.state=PROTO_OBS_NEUTRAL;break;
    case HG_FORWARD:s.state=PROTO_OBS_FORWARD;break;
    case HG_BACKWARD:s.state=PROTO_OBS_BACKWARD;break;
    case HG_LEFT:s.state=PROTO_OBS_LEFT;break;
    case HG_RIGHT:s.state=PROTO_OBS_RIGHT;break;
    case HG_AMBIGUOUS:s.state=PROTO_OBS_AMBIGUOUS;break;
    case HG_INVALID:default:break;
    }
    if(g->calibrated) s.status=PROTO_OBS_CALIBRATED;
    if(!have_sample || !g->calibrated) s.state=PROTO_OBS_INVALID;
    if(have_sample && g->calibrated && !g->need_neutral && g->config.mapping_verified &&
       s.state>=PROTO_OBS_NEUTRAL && s.state<=PROTO_OBS_RIGHT)
        s.status|=PROTO_OBS_READY;
    /* Never claim a directional label until the classifier is neutral-ready. */
    if(s.state>=PROTO_OBS_FORWARD && s.state<=PROTO_OBS_RIGHT && !(s.status&PROTO_OBS_READY))
        s.state=PROTO_OBS_INVALID;
    return s;
}
