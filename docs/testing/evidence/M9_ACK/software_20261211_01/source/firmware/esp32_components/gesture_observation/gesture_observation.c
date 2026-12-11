#include "gesture_observation.h"
#include <string.h>
bool go_prepare(go_sender_t *s,const go_snapshot_t *in,uint32_t now,proto_packet_t *out)
{
    if(!s || !in || !out || !s->boot_id) return false;
    if(s->attempted && (uint32_t)(now-s->last_attempt_ms)<GO_PERIOD_MS) return false;
    s->attempted=true;s->last_attempt_ms=now;
    uint32_t age=now-in->sample_ms;
    if((uint32_t)(now-in->published_ms)>=PROTO_OBS_SAMPLE_AGE_LIMIT_MS ||
       (in->have_sample && age>=PROTO_OBS_SAMPLE_AGE_LIMIT_MS)) { ++s->stale;return false; }
    proto_packet_t p={.version=PROTO_VERSION,.type=PROTO_GESTURE_OBSERVATION,
        .source=PROTO_GESTURE,.seq=s->next_seq};
    p.body.observation.hand_boot_id=s->boot_id;
    p.body.observation.sample_ms=in->have_sample?in->sample_ms:0;
    p.body.observation.sample_age_ms=in->have_sample?(uint16_t)age:PROTO_OBS_NO_SAMPLE_AGE;
    p.body.observation.state=in->state;p.body.observation.status=in->status;
    if(proto_packet_validate(&p)!=PROTO_OK) { ++s->invalid;return false; }
    ++s->next_seq;++s->prepared;s->last=p;*out=p;return true;
}
void go_attempt_end(go_sender_t *s,uint32_t now)
{
    if(s && s->attempted) s->last_attempt_ms=now;
}
void go_poll(go_receiver_t *r,uint32_t now)
{
    if(r && r->status.available && (uint32_t)(now-r->status.received_ms)>=GO_STALE_MS)
        r->status.available=false;
}
bool go_receive(go_receiver_t *r,const uint8_t peer[6],const uint8_t *raw,size_t n,
                uint32_t ingress,uint32_t now)
{
    if(!r) return false;
    go_poll(r,now);
    if(!peer || memcmp(peer,r->peer,6)) { ++r->status.bad_peer;return false; }
    proto_packet_t p;
    /* Observation-specific ingress; all legacy control allowlists stay closed. */
    if(proto_raw_decode(raw,n,&p)!=PROTO_OK || p.type!=PROTO_GESTURE_OBSERVATION ||
       p.source!=PROTO_GESTURE) { ++r->status.malformed;return false; }
    uint32_t queue_age=now-ingress;
    uint32_t known_age=p.body.observation.sample_age_ms;
    if(queue_age>=GO_QUEUE_MS ||
       (known_age!=PROTO_OBS_NO_SAMPLE_AGE && known_age+queue_age>=PROTO_OBS_SAMPLE_AGE_LIMIT_MS)) {
        ++r->status.stale;return false;
    }
    bool session=!r->bound || p.body.observation.hand_boot_id!=r->status.packet.body.observation.hand_boot_id;
    if(session) {
        for(unsigned i=0;i<4;++i) if(r->retired[i]==p.body.observation.hand_boot_id) {
            ++r->status.retired;return false;
        }
    } else {
        uint32_t d=p.seq-r->status.packet.seq;
        if(d==0) { ++r->status.duplicate;return false; }
        if(d>=UINT32_C(0x80000000)) { ++r->status.reordered;return false; }
    }
    bool present=known_age!=PROTO_OBS_NO_SAMPLE_AGE;
    if(!session && present && r->have_sample_time) {
        uint32_t d=p.body.observation.sample_ms-r->last_sample_ms;
        if(d==0 || d>=UINT32_C(0x80000000)) { ++r->status.stale;return false; }
    }
    if(session) {
        if(r->bound) {
            r->retired[r->retired_next]=r->status.packet.body.observation.hand_boot_id;
            r->retired_next=(r->retired_next+1u)%4u;
        }
        ++r->status.sessions;r->have_sample_time=false;r->bound=true;
    }
    if(present) { r->last_sample_ms=p.body.observation.sample_ms;r->have_sample_time=true; }
    r->status.packet=p;r->status.received_ms=ingress;
    r->status.known_age_ms=present?known_age+queue_age:PROTO_OBS_NO_SAMPLE_AGE;
    ++r->status.accepted;r->status.available=true;return true;
}
const char *go_state_name(uint8_t state)
{
    static const char *const names[]={"INVALID","NEUTRAL","FORWARD","BACKWARD","LEFT","RIGHT","AMBIGUOUS"};
    return state<7?names[state]:"UNKNOWN";
}
