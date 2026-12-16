#if defined(STM32F407xx) && !STM32_OBSTACLE
typedef int obstacle_owner_disabled_t;
#else
#include "obstacle_owner.h"
#include <stddef.h>
bool obstacle_owner_init(obstacle_owner_t *o,const om_config_t *c,uint32_t now,uint64_t generation)
{
    if(!o)return false;
    *o=(obstacle_owner_t){0};
    o->initialized=om_init(&o->monitor,c,now,generation);(void)om_get(&o->monitor,&o->output);
    return o->initialized;
}
static uint32_t direction(uint8_t command)
{ return command>=1u&&command<=4u?UINT32_C(1)<<(command-1u):0u; }
uint32_t obstacle_owner_mask(const obstacle_owner_t *o,uint32_t now)
{
    if(!o||!o->initialized||o->output.stop_required||o->output.incident_reasons ||
        (uint32_t)(now-o->output.evaluated_at_ms)>o->monitor.config.max_service_gap_ms)return OM_INHIBIT_ALL;
    uint32_t mask=0;
    for(unsigned i=0;i<2;++i){
        const om_sensor_output_t *s=&o->output.sensor[i];
        bool available=(s->state==OM_CLEAR||s->state==OM_BLOCKED)&&s->measurement.valid &&
            (uint32_t)(now-s->measurement.last_good.acquired_ms)<=o->monitor.config.sensor[i].stale_timeout_ms;
        if(!available){if(o->monitor.config.availability_policy!=OM_POLICY_DEMO_DEGRADED)return OM_INHIBIT_ALL;}
        else if(s->state==OM_BLOCKED)mask|=i==0?OM_INHIBIT_FORWARD:OM_INHIBIT_BACKWARD;
    }
    return mask;
}
bool obstacle_owner_permits(const obstacle_owner_t *o,uint8_t command,uint32_t now)
{ return command==0u || (direction(command)!=0u && (obstacle_owner_mask(o,now)&direction(command))==0u); }
void obstacle_owner_update(obstacle_owner_t *o,b2_motion_t *b,icr_runtime_t *r,const om_event_t *event,uint32_t now)
{
    bool possible=b->active||b->motion.output.state==MOTION_STOPPING;
    om_input_t in={.now_ms=now,.motion={.motion_possible=possible,
        .intent=possible?(motion_intent_t)b->command:MOTION_INTENT_STOP}};
    if(event)in.event=*event;
    (void)om_update(&o->monitor,&in,&o->output);
    bool denied=r->authorized&&!obstacle_owner_permits(o,r->command,now);
    if((o->output.stop_required&&o->stops_consumed!=o->output.stop_id)||denied){
        /* Safe hardware off precedes authority/software/logging. */
        b->io.off(b->io.context);
#if ICR_LITE
        icr_voice_end(r,ICR_R_REVOKED);
#endif
        icr_stop_local(r);b2_restrict(b,r,now);o->stops_consumed=o->output.stop_id;
    }
}
bool obstacle_owner_receive(obstacle_owner_t *o,icr_runtime_t *r,const icr_packet_t *p,uint32_t now)
{
    if(p&&p->type==ICR_COMMAND){
        icr_runtime_t next=*r;bool ok=icr_receive(&next,p,now);
        if(ok&&next.authorized&&!obstacle_owner_permits(o,next.command,now)){
            ++o->rejections;++r->rejected;icr_stop_local(r);return false;
        }
        *r=next;return ok;
    }
    return icr_receive(r,p,now);
}
#if ICR_LITE
icr_packet_t obstacle_owner_voice(obstacle_owner_t *o,icr_runtime_t *r,const icr_packet_t *p,bool stationary,uint32_t now)
{
    icr_runtime_t next=*r;icr_packet_t reply=icr_voice_receive(&next,p,stationary,now);
    if(reply.flags==ICR_R_ACCEPTED&&!obstacle_owner_permits(o,next.command,now)){
        ++o->rejections;++r->rejected;icr_stop_local(r);
        reply.flags=ICR_R_REJECTED;reply.session=r->session;reply.state=r->state;return reply;
    }
    *r=next;return reply;
}
#endif
bool obstacle_owner_ack(obstacle_owner_t *o,const b2_motion_t *b,const icr_runtime_t *r,bool physical_off,uint32_t now)
{
    if(!o->output.stop_required)return false;
    bool stationary=b->configured&&!b->active&&b->motion.output.state==MOTION_DISABLED&&
        b->motion.output.stationary_ms>=b->motion.config.stationary_ms;
    if(!stationary)return false;
    om_input_t in={.now_ms=now,.motion={.intent=MOTION_INTENT_STOP}};
    (void)om_update(&o->monitor,&in,&o->output);
    om_stop_proof_t p={.context_generation=o->output.context_generation,.stop_id=o->output.stop_id,
        .evaluation_id=o->output.evaluation_id,.verified_at_ms=now,.output_safe_off=physical_off,
        .pi_safe_off=!b->pi[0].result.enabled&&!b->pi[1].result.enabled,
        .authority_revoked=!r->authorized&&!r->command,.stationary_qualified=stationary,
        .no_motion_active=!b->active,.no_motion_queued=!r->command};
    return om_ack_stopped(&o->monitor,&p,now,&o->output);
}
#endif
