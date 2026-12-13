#if defined(STM32F407xx) && !STM32_ICR_MOTION
typedef int b2_excluded_from_other_profiles_t;
#else
#include "icr_motion.h"
#include <limits.h>
#include <stddef.h>
static bool eligible(const icr_runtime_t *r)
{
    return r && !r->fault && r->state==ICR_RUNNING && r->authorized &&
        r->selected==ICR_HAND && r->session && r->bridge && r->hand &&
        r->have_rx && r->have_seq && r->intent && r->intent==r->floor &&
        r->command>=1 && r->command<=4;
}
static void off(b2_motion_t *b)
{
    if(b->io.off) b->io.off(b->io.context); /* STBY first, then software PI stop. */
    for(unsigned i=0;i<2;++i) { pi_speed_stop(&b->pi[i]);b->duty[i]=0; }
}
/* age_ms describes the evaluation clock, not the immutable acquisition. A
 * second Motion evaluation must carry matching age metadata. Never change
 * timestamp/sample/position/valid/status or promote a stale/invalid proof. */
static void retime_feedback(motion_inputs_t *in,uint32_t now,uint32_t limit)
{
    uint32_t previous=in->now_ms;
    encoder_speed_result_t *speed[2]={&in->right_speed,&in->left_speed};
    for(unsigned i=0;i<2;++i) {
        encoder_speed_result_t *s=speed[i];
        bool consistent=s->age_ms==(uint32_t)(previous-s->timestamp_ms);
        uint32_t age=now-s->timestamp_ms;
        s->fresh=(s->fresh==1 && s->valid==1 && consistent &&
            (uint32_t)(now-previous)<UINT32_C(0x80000000) && age<=limit)?1u:0u;
        s->age_ms=age;
    }
    in->now_ms=now;
}
void b2_trip(b2_motion_t *b,icr_runtime_t *r,uint32_t fault)
{
    /* Physical off FIRST, while Motion/Monitor/PI causes are still untouched. */
    if(b->io.off) b->io.off(b->io.context);
    if(!b->first.valid) {
        b->first=(b2_first_fault_t){.valid=1,.tick=b->io.now?b->io.now(b->io.context):b->input.now_ms,
            .origin=fault,.stage=b->stage,.evaluation_ms=b->input.now_ms,
            .motion_reason=(uint32_t)b->motion.output.reason,.odom_reason=(uint32_t)b->motion.odometry.result.reason,
            .motion_state=(uint32_t)b->motion.output.state,.motion_last_ms=b->motion.last_now,
            .sample_ms=b->input.feedback.right_a.timestamp_ms,.sample_id=b->input.feedback.right_a.sample_count,
            .speed_age=b->input.right_speed.age_ms,.computed_age=b->input.now_ms-b->input.right_speed.timestamp_ms,
            .monitor_state=(uint32_t)b->monitor.output.state,.monitor_reason=(uint32_t)b->monitor.output.reason,
            .monitor_status=(uint32_t)b->monitor.output.status,.monitor_start_ms=b->monitor.output.start_ms,
            .monitor_trip_ms=b->monitor.output.trip_ms,
            .pi_right_reason=(uint32_t)b->pi[0].result.reason,.pi_left_reason=(uint32_t)b->pi[1].result.reason};
    }
    off(b);b->active=false;b->faults|=fault;
    if(b->motion.output.state!=MOTION_FAULT) motion_fault(&b->motion,b->faults);
    mm_disarm(&b->monitor);
    icr_fault(r,ICR_MOTION);r->output_inhibited=true;
}
bool b2_init(b2_motion_t *b,const dd_geometry_t *geometry,const b2_io_t *io)
{
    if(!b || !io) return false;
    *b=(b2_motion_t){0};b->io=*io;b->stage=B2_AT_INIT;off(b);
    motion_config_t mc=motion_defaults(geometry);mm_config_t mm=mm_defaults();
    pi_speed_config_t pc={4.0f,10.0f,200,100};
    bool ok=io->off && io->begin && io->apply && io->now;
    ok=motion_init(&b->motion,&mc) && ok;
    ok=mm_init(&b->monitor,&mm) && ok;
    for(unsigned i=0;i<2;++i) ok=pi_speed_init(&b->pi[i],&pc) && ok;
    b->configured=ok;if(!ok) b->faults=B2_CONFIG;
    return ok;
}
void b2_restrict(b2_motion_t *b,icr_runtime_t *r,uint32_t now)
{
    icr_tick(r,now);
    bool same=b->session==r->session && b->intent==r->intent;
    if(b->active && eligible(r) && same && r->command!=b->command) {
        off(b);motion_stop(&b->motion,now);mm_disarm(&b->monitor);
        b->active=false;b->input.authorized=false;r->output_inhibited=true;++b->changes;
    }
    if(!eligible(r) || (b->active && !same) || b->faults) {
        off(b);motion_stop(&b->motion,now);mm_disarm(&b->monitor);
        b->active=false;b->input.authorized=false;r->output_inhibited=true;
    }
}
static mm_input_t monitor_input(const b2_motion_t *b,uint32_t now)
{
    const motion_inputs_t *in=&b->input;
    return (mm_input_t){.now_ms=now,.run_generation=b->motion.output.run_generation,
        .acquisition_epoch=in->feedback.acquisition_epoch,
        .sample_id={in->feedback.right_a.sample_count,in->feedback.left_b.sample_count},
        .sample_ms={in->right_speed.timestamp_ms,in->left_speed.timestamp_ms},
        .position={in->feedback.right_a.position,in->feedback.left_b.position},
        .target_rpm={b->motion.output.targets.right_rpm,b->motion.output.targets.left_rpm},
        .measured_rpm={in->right_speed.rpm,in->left_speed.rpm},
        .owner_stationary_ms=b->motion.output.stationary_ms,
        .drive_permit=b->active && b->motion.output.drive_permit,
        .upstream_feedback_ok=wheel_feedback_valid(&in->feedback) &&
            in->right_speed.valid==1 && in->left_speed.valid==1 &&
            in->right_speed.fresh==1 && in->left_speed.fresh==1};
}
static bool start(b2_motion_t *b,icr_runtime_t *r,uint32_t now)
{
    b->stage=B2_AT_START;
    if(b->generation==UINT32_MAX || b->request==UINT32_MAX) {
        b2_trip(b,r,B2_SEQUENCE);return false;
    }
    b->input.authorized=true;b->input.authorization_generation=b->generation+1u;
    /* Fixed backend envelope, never refreshed/restarted by periodic commands.
     * ICR independently gates every step/apply using its120/160/200ms proof. */
    b->input.authorization_deadline_ms=now+5000u;
    if(!motion_arm(&b->motion,&b->input)) return false;
    ++b->generation;++b->request;
    motion_request_t request={(motion_intent_t)r->command,b->request,4000};
    if(!motion_start(&b->motion,&request,&b->input)) {
        b2_trip(b,r,B2_MOTION);return false;
    }
    b->session=r->session;b->intent=r->intent;b->command=r->command;
    b->last_seq=r->seq;b->active=true;
    mm_input_t mi=monitor_input(b,now);
    if(!mm_begin(&b->monitor,&mi)) { b2_trip(b,r,B2_MONITOR);return false; }
    int32_t direction[2]={b->motion.output.targets.right_rpm>0?1:-1,
                          b->motion.output.targets.left_rpm>0?1:-1};
    for(unsigned i=0;i<2;++i) {
        pi_speed_reset(&b->pi[i]);
        if(pi_speed_enable(&b->pi[i],direction[i])!=PI_ENABLED) { b2_trip(b,r,B2_PI);return false; }
    }
    b->pi_enables+=2u;
    if(!b->io.begin(b->io.context,direction[0],direction[1])) { b2_trip(b,r,B2_DRIVER);return false; }
    b->last_control=now;++b->starts;return true;
}
void b2_step(b2_motion_t *b,icr_runtime_t *r,const motion_inputs_t *feedback,uint32_t now)
{
    if(!b->configured || !feedback) { b2_trip(b,r,B2_CONFIG);return; }
    b2_restrict(b,r,now);
    b->input.feedback=feedback->feedback;b->input.right_speed=feedback->right_speed;
    b->input.left_speed=feedback->left_speed;b->input.now_ms=now;b->input.stop=false;
    /* Faulted Motion still observes stationary feedback for explicit recovery.
     * Do not overwrite its original reason with our secondary propagation. */
    b->input.external_fault=b->motion.output.state==MOTION_FAULT?0u:b->faults;
    b->input.authorized=b->active && eligible(r);
    if(b->active && r->command!=b->command) {
        off(b);motion_stop(&b->motion,now);mm_disarm(&b->monitor);
        b->active=false;b->input.authorized=false;++b->changes;
    }
    bool was_active=b->active;
    b->stage=B2_AT_STEP;
    motion_step(&b->motion,&b->input,NULL);
    if(b->motion.output.state==MOTION_FAULT) {
        if(!b->faults) b2_trip(b,r,B2_MOTION);
    }
    if(was_active && !b->motion.output.drive_permit) {
        off(b);b->active=false;mm_disarm(&b->monitor);
        if(!r->fault && eligible(r)) icr_stop_local(r); /* Complete/timeout is terminal for this intent. */
    }
    mm_input_t mi=monitor_input(b,now);
    b->stage=B2_AT_MONITOR;
    if(mm_update(&b->monitor,&mi,NULL)!=MM_OK || b->monitor.output.state==MM_FAULT_LATCHED) {
        if(!b->faults) b2_trip(b,r,B2_MONITOR);
    }
    if(b->faults) { icr_fault(r,ICR_MOTION);off(b);return; }
    if(!b->active && eligible(r) && b->motion.output.state==MOTION_DISABLED &&
        b->motion.output.stationary_ms>=b->motion.config.stationary_ms) (void)start(b,r,now);
    if(!b->active || !eligible(r)) { off(b);return; }
    if(r->seq!=b->last_seq) { ++b->refreshes;b->last_seq=r->seq; }
    uint32_t dt=now-b->last_control;
    if(dt<20u) return;
    if(dt>50u) { b2_trip(b,r,B2_TIMING);return; }
    b->stage=B2_AT_PI;
    for(unsigned i=0;i<2;++i) {
        const encoder_speed_result_t *s=i==0?&b->input.right_speed:&b->input.left_speed;
        pi_speed_feedback_t fb={s->rpm,s->valid,s->fresh};
        float target=i==0?b->motion.output.targets.right_rpm:b->motion.output.targets.left_rpm;
        if(pi_speed_update(&b->pi[i],target,&fb,dt)!=PI_OK) { b2_trip(b,r,B2_PI);return; }
        b->duty[i]=b->pi[i].result.signed_duty_permille;
    }
    /* Time can advance during floating-point control. Revalidate actual clock
     * and backend BEFORE apply; hardware callback also checks ISR error under IRQ lock. */
    uint32_t decision=b->io.now(b->io.context);
    b2_restrict(b,r,decision);
    if(!b->active) return;
    retime_feedback(&b->input,decision,b->motion.config.feedback_age_ms);
    b->stage=B2_AT_COMMIT_STEP;
    motion_step(&b->motion,&b->input,NULL);
    if(!b->motion.output.drive_permit) {
        off(b);b->active=false;
        if(b->motion.output.state==MOTION_FAULT) b2_trip(b,r,B2_MOTION);
        else icr_stop_local(r);
        return;
    }
    b->stage=B2_AT_APPLY;
    if(!b->io.apply(b->io.context,b->duty[0],b->duty[1])) {
        /* UART/freshness can revoke at the hardware commit guard. Preserve that
         * first cause; do not misclassify it as a reset-only motor-driver failure. */
        if(r->fault || !eligible(r)) b2_restrict(b,r,b->io.now(b->io.context));
        else b2_trip(b,r,B2_DRIVER);
        return;
    }
    b->last_control=decision;++b->controls;
}
bool b2_recover(b2_motion_t *b,icr_runtime_t *r,bool pressed,bool transport_ok,uint32_t now)
{
    if(!pressed || !transport_ok || !r->fault) return false;
    off(b);
    /* Transactional recovery: failed K0 cannot partly reset either authority or
     * consumed generation watermarks. Config/driver/sequence failures require reset/repair. */
    if(b->faults&(B2_CONFIG|B2_DRIVER|B2_SEQUENCE)) return false;
    icr_runtime_t next=*r;
    if(!icr_recover(&next,true,true,now)) return false;
    if(b->faults) {
        motion_t motion=b->motion;mm_t monitor=b->monitor;
        motion_inputs_t in=b->input;retime_feedback(&in,now,b->motion.config.feedback_age_ms);
        in.authorized=false;in.stop=false;in.external_fault=0;
        motion_step(&motion,&in,NULL);
        mm_input_t mi=monitor_input(b,now);mi.drive_permit=false;
        mi.owner_stationary_ms=motion.output.stationary_ms;
        if(mm_update(&monitor,&mi,NULL)!=MM_OK) return false;
        if(monitor.output.state==MM_FAULT_LATCHED && !mm_clear_fault(&monitor,true)) return false;
        if(!motion_reset_fault(&motion,&in)) return false;
        b->motion=motion;b->monitor=monitor;b->faults=0;
        for(unsigned i=0;i<2;++i) pi_speed_reset(&b->pi[i]);
    }
    *r=next;b->active=false;b->input.authorized=false;return true;
}
#endif
