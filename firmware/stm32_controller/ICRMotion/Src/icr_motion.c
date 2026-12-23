#if defined(STM32F407xx) && !STM32_ICR_MOTION
typedef int b2_excluded_from_other_profiles_t;
#else
#include "icr_motion.h"
#ifndef B2_HAND_CONTINUOUS
#define B2_HAND_CONTINUOUS 0
#endif
static bool continuous_hand(const icr_runtime_t *r)
{
    return B2_HAND_CONTINUOUS && ICR_LITE && r->selected==ICR_HAND &&
           (r->command==MOTION_INTENT_FORWARD || r->command==MOTION_INTENT_BACKWARD);
}
#include <limits.h>
#include <stddef.h>
static bool eligible(const icr_runtime_t *r)
{
    return r && !r->fault && r->state==ICR_RUNNING && r->authorized &&
        (r->selected==ICR_HAND
#if ICR_LITE
         || r->selected==ICR_VOICE
#endif
        ) && r->session && r->bridge &&
        (r->selected==ICR_HAND?r->hand:
#if ICR_LITE
         r->voice
#else
         0
#endif
        ) &&
        r->have_rx && r->have_seq && r->intent && r->intent==r->floor &&
        r->command>=1 && r->command<=4;
}
static void terminal(icr_runtime_t *r,bool completed)
{
#if ICR_LITE
#if ICR_HAND_INTERACTIVE_V2
    /* Genuine Hand turn completion consumes this intent, not the control hold.
     * Duration expiry and every safety revocation still retire the session. */
    if(completed && r->command>=MOTION_INTENT_TURN_LEFT && icr_hand_complete(r))return;
#endif
    icr_voice_end(r,completed?ICR_R_COMPLETED:ICR_R_LIMIT);
#else
    (void)completed;
#endif
    icr_stop_local(r);
}
static void off(b2_motion_t *b)
{
    if(b->io.off) b->io.off(b->io.context); /* STBY first, then software PI stop. */
    b->startup_assist_a=false;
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
#if ICR_LITE
    mc.bounded_demo=true;mc.max_run_ms=B2_HAND_DEMO_MS;
    mc.max_authorization_ms=B2_HAND_DEMO_MS+1000u;
#endif
    pi_speed_config_t pc={4.0f,10.0f,PI_SPEED_DUTY_CAP,100};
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
#if ICR_LITE
#if ICR_HAND_INTERACTIVE_V2
    /* A Neutral/new-intent packet serviced exactly at the old motion cap must
     * not turn an already-expired run into a continuously held reauthorization.
     * Leave the ordinary active path to Motion/Monitor (fault priority intact). */
    if(!b->motion.continuous_hand && b->active && b->have_budget && b->budget_source==ICR_HAND && r->hand_control &&
       (!eligible(r) || !same) && (uint32_t)(now-b->budget_deadline)<UINT32_C(0x80000000))
        icr_stop_local(r);
#endif
    /* A direction transition/settling cannot renew the same held intent budget.
     * Active Motion enforces its own remaining duration before any apply. */
    if(!continuous_hand(r) && !b->active && b->have_budget && same && b->budget_source==r->selected && eligible(r) &&
       (uint32_t)(now-b->budget_deadline)<UINT32_C(0x80000000)) {
        off(b);icr_voice_end(r,ICR_R_LIMIT);icr_stop_local(r);
    }
#endif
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
    uint32_t duration=4000u;
#if ICR_LITE
    if(r->selected==ICR_HAND && !continuous_hand(r))duration=B2_HAND_DEMO_MS;
    if(!continuous_hand(r) && (!b->have_budget || b->session!=r->session || b->intent!=r->intent || b->budget_source!=r->selected)) {
        b->budget_deadline=now+duration;b->budget_source=r->selected;b->have_budget=true;
    }
    if(continuous_hand(r))b->have_budget=false;
    duration=continuous_hand(r)?4000u:b->budget_deadline-now;
    if(!duration || duration>=UINT32_C(0x80000000)) {
        off(b);icr_voice_end(r,ICR_R_LIMIT);icr_stop_local(r);return false;
    }
#endif
    b->input.authorized=true;b->input.authorization_generation=b->generation+1u;
    b->input.hand_live=continuous_hand(r) && eligible(r);
    /* Fixed backend envelope, never refreshed/restarted by periodic commands.
     * ICR independently gates every step/apply using its120/160/200ms proof. */
    b->input.authorization_deadline_ms=now+duration+1000u;
    if(!motion_arm(&b->motion,&b->input)) return false;
    ++b->generation;++b->request;
    motion_request_t request={(motion_intent_t)r->command,b->request,duration};
    bool started;
#if ICR_LITE
    bool normal_limit=r->selected==ICR_HAND || (r->selected==ICR_VOICE && r->command<=MOTION_INTENT_BACKWARD);
    started=continuous_hand(r)?motion_start_hand_continuous(&b->motion,&request,&b->input):
        normal_limit?motion_start_bounded(&b->motion,&request,&b->input):motion_start(&b->motion,&request,&b->input);
#else
    started=motion_start(&b->motion,&request,&b->input);
#endif
    if(!started) {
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
#if ICR_LITE
    b->startup_assist_a=r->selected==ICR_VOICE && r->command==MOTION_INTENT_FORWARD;
#endif
    b->last_control=b->last_control_a=now;++b->starts;return true;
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
    b->input.hand_live=continuous_hand(r) && b->input.authorized;
    if(b->active && r->command!=b->command) {
        off(b);motion_stop(&b->motion,now);mm_disarm(&b->monitor);
        b->active=false;b->input.authorized=false;++b->changes;
    }
    bool was_active=b->active;
    mm_input_t before_step=monitor_input(b,now);
    b->stage=B2_AT_STEP;
    motion_step(&b->motion,&b->input,NULL);
    if(b->motion.output.state==MOTION_FAULT) {
        if(!b->faults) b2_trip(b,r,B2_MOTION);
    }
    if(was_active && !b->motion.output.drive_permit) {
        if(b->motion.normal_duration_end && b->motion.output.pending_result==MOTION_REASON_TIMEOUT && !b->faults) {
            /* Output off immediately; a detector already due at this sample
             * must retain priority over the normal duration terminal. */
            b->io.off(b->io.context);
            if(mm_update(&b->monitor,&before_step,NULL)!=MM_OK || b->monitor.output.state==MM_FAULT_LATCHED) {
                b->stage=B2_AT_MONITOR;b2_trip(b,r,B2_MONITOR);
            }
        }
        off(b);b->active=false;mm_disarm(&b->monitor);
        if(!r->fault && eligible(r)) {
            terminal(r,b->motion.output.reason==MOTION_REASON_COMPLETED ||
                b->motion.output.pending_result==MOTION_REASON_COMPLETED);
        } /* Complete/timeout is terminal for this intent. */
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
    /* Motion/Monitor have already validated current paired feedback. Consume
     * immediately, even between ordinary20ms PI cycles; never extend boost to
     * smooth a target-speed handover or reactivate it after a speed drop. */
    bool assist_end=b->startup_assist_a &&
        ((b->monitor.output.confirmed_mask&MM_WHEEL_A)!=0u ||
         b->input.right_speed.rpm>=b->motion.output.targets.right_rpm);
    if(assist_end) b->startup_assist_a=false;
    uint32_t dt=now-b->last_control;
    if(dt<20u && !assist_end) return;
    if(dt>50u) { b2_trip(b,r,B2_TIMING);return; }
    b->stage=B2_AT_PI;
    for(unsigned i=0;i<2;++i) {
        const encoder_speed_result_t *s=i==0?&b->input.right_speed:&b->input.left_speed;
        pi_speed_feedback_t fb={s->rpm,s->valid,s->fresh};
        float target=i==0?b->motion.output.targets.right_rpm:b->motion.output.targets.left_rpm;
        /* B keeps its original20ms cadence, including an early A handover. */
        if(i==1u && dt<20u) continue;
        uint32_t elapsed=i==0u?now-b->last_control_a:dt;
        pi_speed_reason_t result=(i==0u && (b->startup_assist_a || elapsed==0u))?
            pi_speed_update_hold_integral(&b->pi[i],target,&fb,elapsed):
            pi_speed_update(&b->pi[i],target,&fb,elapsed);
        if(result!=PI_OK) { b2_trip(b,r,B2_PI);return; }
        b->duty[i]=b->pi[i].result.signed_duty_permille;
        if(i==0u && b->startup_assist_a) b->duty[i]=200; /* Retained A-only startup assist; never scale with PI ceiling. */
    }
    /* Time can advance during floating-point control. Revalidate actual clock
     * and backend BEFORE apply; hardware callback also checks ISR error under IRQ lock. */
    uint32_t decision=b->io.now(b->io.context);
    b2_restrict(b,r,decision);
    if(!b->active) return;
    retime_feedback(&b->input,decision,b->motion.config.feedback_age_ms);
    b->stage=B2_AT_COMMIT_STEP;
    mm_input_t before_commit=monitor_input(b,decision);
    motion_step(&b->motion,&b->input,NULL);
    if(!b->motion.output.drive_permit) {
        b->io.off(b->io.context);
        if(b->motion.output.state==MOTION_FAULT) b2_trip(b,r,B2_MOTION);
        else if(b->motion.normal_duration_end && b->motion.output.pending_result==MOTION_REASON_TIMEOUT &&
                (mm_update(&b->monitor,&before_commit,NULL)!=MM_OK || b->monitor.output.state==MM_FAULT_LATCHED)) {
            b->stage=B2_AT_MONITOR;b2_trip(b,r,B2_MONITOR);
        }
        else { off(b);b->active=false;
            terminal(r,b->motion.output.reason==MOTION_REASON_COMPLETED ||
                b->motion.output.pending_result==MOTION_REASON_COMPLETED); }
        return;
    }
    if(b->startup_assist_a) {
        /* No assisted apply past original startup deadline if time advanced
         * during PI. Duplicate acquisition earns no Monitor dwell. */
        mm_input_t commit=monitor_input(b,decision);
        if(mm_update(&b->monitor,&commit,NULL)!=MM_OK || b->monitor.output.state==MM_FAULT_LATCHED) {
            b->stage=B2_AT_MONITOR;b2_trip(b,r,B2_MONITOR);return;
        }
    }
    b->stage=B2_AT_APPLY;
    if(!b->io.apply(b->io.context,b->duty[0],b->duty[1])) {
        /* UART/freshness can revoke at the hardware commit guard. Preserve that
         * first cause; do not misclassify it as a reset-only motor-driver failure. */
        if(r->fault || !eligible(r)) b2_restrict(b,r,b->io.now(b->io.context));
        else b2_trip(b,r,B2_DRIVER);
        return;
    }
    /* Early A-only handover must not shift B's normal schedule/integration dt. */
    if(dt>=20u) b->last_control=decision;
    b->last_control_a=decision;
    ++b->controls;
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
bool b2_recovery_stationary(const b2_motion_t *b,uint32_t now)
{
    if(!b || !b->configured || b->active || b->input.authorized ||
       (b->faults&(B2_CONFIG|B2_DRIVER|B2_SEQUENCE)) ||
       b->pi[0].result.enabled || b->pi[1].result.enabled || b->duty[0] || b->duty[1] ||
       b->motion.output.drive_permit ||
       (b->motion.output.state!=MOTION_DISABLED && b->motion.output.state!=MOTION_FAULT))return false;
    float limit=b->motion.config.stationary_rpm_max;
    if(!(b->input.right_speed.rpm>=-limit && b->input.right_speed.rpm<=limit &&
         b->input.left_speed.rpm>=-limit && b->input.left_speed.rpm<=limit))return false;
    motion_t probe=b->motion;motion_inputs_t in=b->input;
    retime_feedback(&in,now,b->motion.config.feedback_age_ms);
    in.authorized=false;in.stop=false;in.external_fault=0;
    /* Reuse Motion's existing paired-feedback/stationary/reset qualification on
     * a COPY. Never clear the live Motion/Monitor/ICR/first-cause record. */
    if(probe.output.state==MOTION_FAULT)return motion_reset_fault(&probe,&in);
    motion_step(&probe,&in,NULL);
    return probe.output.state==MOTION_DISABLED &&
        probe.output.stationary_ms>=probe.config.stationary_ms;
}

#endif
