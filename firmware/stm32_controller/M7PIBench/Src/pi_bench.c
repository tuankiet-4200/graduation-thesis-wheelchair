#include "pi_bench.h"
#include <math.h>
pi_bench_mailbox_t g_m72_input;
volatile pi_bench_status_t g_m72_status,g_m72_snapshot;
volatile uint32_t g_m72_snapshot_request;
volatile pi_bench_trace_t g_m72_trace;

static uint32_t seq_begin(volatile uint32_t *p)
{ uint32_t n=*p; if ((n&1u)==0) ++n; *p=n; __DMB(); return n; }
static void seq_end(volatile uint32_t *p,uint32_t n) { __DMB(); *p=n+1u; }
static pi_speed_config_t expected_config(unsigned i)
{ return (pi_speed_config_t){i==0?M72_RIGHT_KP:M72_LEFT_KP,i==0?M72_RIGHT_KI:M72_LEFT_KI,200,100}; }
static void terminate(pi_bench_t *b,uint32_t now,uint32_t reason)
{
    pi_driver_off(b); /* STBY FIRST, before PI/observation/trace work. */
    pi_bench_status_t *s=&b->status;
    if (s->state==MB_RUNNING && s->run_ended==0) {
        s->run_end_ms=now; s->run_ended=1; s->run_reason=reason;
    }
    pi_speed_stop(&b->controllers[0]); pi_speed_stop(&b->controllers[1]);
    s->logical_duty[0]=s->logical_duty[1]=0;
    s->electrical_duty[0]=s->electrical_duty[1]=0;
    s->active_mask=0;s->state=s->faults!=0?MB_FAULT:MB_DISABLED; s->reason=reason;
}
static void latch(pi_bench_t *b,uint32_t now,uint32_t flags)
{ b->status.faults|=flags; terminate(b,now,MR_FAULT); }
static void acquire(pi_bench_t *b,uint32_t now)
{
    uint32_t gap=now-b->last_poll;
    if (gap>=DUAL_POLL_MS) {
        b->last_poll=now;
        for (unsigned i=0;i<2;++i) {
            dual_encoder_status_t *r=&b->status.raw[i];
            ++r->samples; r->tick_ms=now; r->gap_ms=gap; r->delta=0;
            if (!b->adapters[i].ready || !stm32_encoder_read(&b->adapters[i],&r->raw)) {
                if (r->error==0) r->error=D_HW_ERROR;
            } else if (r->error==0) {
                r->error=gap>DUAL_MAX_GAP_MS?D_GAP_ERROR:(uint32_t)encoder_count_sample(&b->counters[i],r->raw);
                r->position=b->counters[i].position;
                if (r->error==0) r->delta=b->counters[i].delta;
            }
            r->valid=r->error==0?1u:0u;
            if (!r->valid) { r->faults|=r->error==D_GAP_ERROR?DE_GAP:DE_HW; b->status.faults|=i==0?MF_RAW_A:MF_RAW_B; }
            encoder_speed_sample_t input={r->position,r->delta,r->tick_ms,r->samples,r->valid,r->error,r->faults};
            (void)encoder_speed_update(i==0?&b->speeds.right_a:&b->speeds.left_b,&input);
        }
    }
    wheel_speed_result_t result; wheel_speed_get(&b->speeds,now,&result);
    b->status.speed[0]=result.right_a; b->status.speed[1]=result.left_b;
    bool stationary=true;
    for (unsigned i=0;i<2;++i) {
        const encoder_speed_result_t *s=&b->status.speed[i];
        stationary=stationary && s->valid==1 && s->fresh==1 && isfinite(s->rpm) &&
            s->age_ms<=M72_FEEDBACK_AGE_MS && s->rpm==0.0f && b->status.raw[i].delta==0;
    }
    if (!stationary) b->stationary_candidate=false;
    else if (!b->stationary_candidate) { b->stationary_candidate=true; b->stationary_since=now; }
    b->status.stationary_ms=b->stationary_candidate?now-b->stationary_since:0;
    b->status.stationary=b->stationary_candidate && b->status.stationary_ms>=M72_STATIONARY_MS?1u:0u;
}
static uint32_t observation_faults(const pi_bench_t *b)
{
    uint32_t flags=0;
    bool required=b->status.state==MB_ARMED || b->status.state==MB_RUNNING;
    for (unsigned i=0;i<2;++i) {
        const dual_encoder_status_t *r=&b->status.raw[i];const encoder_speed_result_t *s=&b->status.speed[i];
        if (r->valid!=1 || r->error!=0 || r->faults!=0) flags|=i==0?MF_RAW_A:MF_RAW_B;
        bool good=s->valid==1 && s->fresh==1 && s->age_ms<=M72_FEEDBACK_AGE_MS && isfinite(s->rpm);
        if (!good && (required || s->status!=ES_WARMUP)) flags|=i==0?MF_SPEED_A:MF_SPEED_B;
    }
    return flags;
}
static bool config_and_state_ok(const pi_bench_t *b)
{
    if (b->status.state>MB_FAULT || b->motor.allow_output!=(M72_ALLOW_VM!=0)) return false;
    for (unsigned i=0;i<2;++i) {
        pi_speed_config_t e=expected_config(i),c=b->controllers[i].config;
        if (c.kp!=e.kp || c.ki!=e.ki || c.max_duty_permille!=e.max_duty_permille || c.max_dt_ms!=e.max_dt_ms) return false;
        bool active=b->status.state==MB_RUNNING && (b->status.active_mask&(1u<<i))!=0;
        if (b->controllers[i].result.enabled!=(active?1u:0u)) return false;
    }
    if (b->status.state==MB_RUNNING) {
        if (!b->motor.ready || !b->motor.enabled || TIM4->CCR1>160 || TIM4->CCR2>160) return false;
        for (unsigned i=0;i<2;++i) {
            int32_t d=b->status.logical_duty[i];
            if (d < -200 || d>200) return false;
            uint32_t expected=M72_ALLOW_VM?(800u*(uint32_t)(d<0?-d:d))/1000u:0;
            if ((i==0?TIM4->CCR1:TIM4->CCR2)!=expected) return false;
        }
        return true;
    }
    return !b->motor.enabled && !b->motor.running && !b->stby && TIM4->CCR1==0 && TIM4->CCR2==0;
}
static bool targets(uint32_t code,uint32_t magnitude,float out[2],int32_t direction[2])
{
    if (magnitude<20 || magnitude>30 || code<MC_RIGHT_FORWARD || code>MC_BOTH_BACKWARD) return false;
    int32_t sign=(code==MC_RIGHT_BACKWARD || code==MC_LEFT_BACKWARD || code==MC_BOTH_BACKWARD)?-1:1;
    direction[0]=(code==MC_RIGHT_FORWARD || code==MC_RIGHT_BACKWARD || code>=MC_BOTH_FORWARD)?sign:0;
    direction[1]=(code==MC_LEFT_FORWARD || code==MC_LEFT_BACKWARD || code>=MC_BOTH_FORWARD)?sign:0;
    for (unsigned i=0;i<2;++i) out[i]=(float)direction[i]*(float)magnitude;
    return true;
}
static void start(pi_bench_t *b,uint32_t now,uint32_t request,uint32_t code,uint32_t duration,uint32_t magnitude)
{
    pi_bench_status_t *s=&b->status;float values[2];int32_t dir[2];
    uint32_t lease=now-b->armed_ms;
    if (s->state!=MB_ARMED || !s->stationary || b->tracing || duration==0 || duration>M72_MAX_RUN_MS ||
        lease>=M72_LEASE_MS || duration>M72_LEASE_MS-lease || !targets(code,magnitude,values,dir)) {
        terminate(b,now,MR_REJECTED);return;
    }
    for (unsigned i=0;i<2;++i) {
        b->direction[i]=dir[i];s->target[i]=values[i];pi_speed_reset(&b->controllers[i]);
        if (dir[i]!=0 && pi_speed_enable(&b->controllers[i],dir[i])!=PI_ENABLED) {
            s->pi_failure[i]=(uint32_t)b->controllers[i].result.reason; latch(b,now,i==0?MF_PI_A:MF_PI_B);return;
        }
    }
    if (!pi_driver_arm(b)) { latch(b,now,MF_DRIVER);return; }
    s->active_mask=(dir[0]!=0?1u:0u)|(dir[1]!=0?2u:0u);s->command=code;
    s->duration_ms=duration;s->target_magnitude=magnitude;s->run_sequence=request>>8;
    s->run_start_ms=now;s->run_end_ms=0;s->run_deadline_ms=now+duration;s->run_started=1;s->run_ended=0;s->run_reason=0;
    s->state=MB_RUNNING;s->reason=MR_STARTED;b->last_control=now;
    for (unsigned i=0;i<2;++i) s->control_samples[i]=s->speed[i].sample_count;
}
static void control(pi_bench_t *b,uint32_t now)
{
    pi_bench_status_t *s=&b->status;uint32_t dt=now-b->last_control;
    if (dt<M72_CONTROL_MS) return;
    if (dt>M72_CONTROL_GAP_MS) { latch(b,now,MF_TIMING);return; }
    int32_t duty[2]={0,0};
    for (unsigned i=0;i<2;++i) {
        if (s->speed[i].sample_count==s->control_samples[i]) { latch(b,now,MF_TIMING);return; }
        if ((s->active_mask&(1u<<i))==0) continue;
        pi_speed_feedback_t f={s->speed[i].rpm,s->speed[i].valid,s->speed[i].fresh};
        pi_speed_reason_t reason=pi_speed_update(&b->controllers[i],s->target[i],&f,dt);
        pi_speed_result_t p=b->controllers[i].result;
        if (reason!=PI_OK || p.fault!=PI_OK || p.enabled!=1 || p.signed_duty_permille < -200 || p.signed_duty_permille>200 ||
            (p.signed_duty_permille!=0 && ((p.signed_duty_permille>0?1:-1)!=b->direction[i]))) {
            s->pi_failure[i]=(uint32_t)reason;latch(b,now,i==0?MF_PI_A:MF_PI_B);return;
        }
        duty[i]=p.signed_duty_permille;
    }
    /* Both requested PI results are validated before any hardware update. */
    uint32_t pending=g_m72_input.request;
    if (g_m72_input.stop!=0 || (pending&255u)==MC_STOP || (pending&255u)==MC_DISABLE) { terminate(b,now,MR_STOP);return; }
    if (pending!=b->last_request || g_m72_input.binding!=pending || g_m72_input.duration_ms!=s->duration_ms ||
        g_m72_input.target_rpm!=s->target_magnitude) { latch(b,now,MF_STATE);return; }
    if (!pi_driver_apply(b,duty[0],duty[1])) { latch(b,now,MF_DRIVER);return; }
    b->last_control=now;s->control_dt_ms=dt;
    for (unsigned i=0;i<2;++i) { s->control_samples[i]=s->speed[i].sample_count;s->logical_duty[i]=duty[i]; }
    s->electrical_duty[0]=-duty[0];s->electrical_duty[1]=duty[1];
}
static void trace_record(pi_bench_t *b,uint32_t now)
{
    volatile pi_bench_trace_t *t=&g_m72_trace;pi_bench_status_t *s=&b->status;
    uint32_t seq=seq_begin(&t->publish_seq);
    if (t->count<M72_TRACE_CAPACITY) {
        pi_bench_record_t r={0};r.tick_ms=now;r.run_sequence=s->run_sequence;r.generation=t->generation;
        r.state=s->state;r.reason=s->run_ended?s->run_reason:s->reason;r.faults=s->faults;r.control_dt_ms=s->control_dt_ms;
        r.authorization=((s->state==MB_ARMED || s->state==MB_RUNNING)?1u:0u)|(b->motor.enabled?2u:0u)|(b->stby?4u:0u);
        for (unsigned i=0;i<2;++i) {
            pi_bench_wheel_record_t *w=&r.wheel[i];pi_bench_pi_t p=s->pi[i];encoder_speed_result_t e=s->speed[i];
            w->position=s->raw[i].position;w->target=s->target[i];w->measured=e.rpm;
            w->error=p.error_rpm;w->proportional=p.p_permille;w->integral=p.integral_permille;w->unsaturated=p.unsaturated_permille;
            w->requested_duty=p.signed_duty_permille;w->logical_duty=s->logical_duty[i];w->electrical_duty=s->electrical_duty[i];
            w->applied_permille=s->applied_permille[i];w->compare=s->compare[i];
            w->feedback_flags=(s->raw[i].valid?1u:0u)|(e.valid?2u:0u)|(e.fresh?4u:0u);
            w->age_ms=e.age_ms;w->sample_count=e.sample_count;
            w->pi_flags=p.enabled|(p.integration_blocked<<1)|(p.integral_limited<<2)|((uint32_t)p.saturation<<8);
            w->pi_reason=(uint32_t)p.reason|((uint32_t)p.fault<<16);
        }
        t->records[t->count]=r;++t->count;
    } else if (t->dropped!=UINT32_MAX) ++t->dropped;
    t->end_ms=now;seq_end(&t->publish_seq,seq);b->trace_last_ms=now;b->trace_state=s->state;
}
static void trace_step(pi_bench_t *b,uint32_t now)
{
    volatile pi_bench_trace_t *t=&g_m72_trace;pi_bench_status_t *s=&b->status;
    if (s->run_started && s->run_sequence!=t->run_sequence) {
        uint32_t seq=seq_begin(&t->publish_seq);++t->generation;if (!t->generation)++t->generation;
        t->run_sequence=s->run_sequence;t->count=t->complete=t->dropped=0;
        t->start_ms=s->run_start_ms;t->termination_ms=t->reason=0;t->duration_ms=s->duration_ms;
        t->lease_deadline_ms=s->lease_deadline_ms;t->run_deadline_ms=s->run_deadline_ms;
        t->target[0]=s->target[0];t->target[1]=s->target[1];
        t->kp_right=M72_RIGHT_KP;t->ki_right=M72_RIGHT_KI;t->kp_left=M72_LEFT_KP;t->ki_left=M72_LEFT_KI;
        seq_end(&t->publish_seq,seq);b->tracing=true;b->trace_terminated=false;trace_record(b,now);
    }
    if (!b->tracing) return;
    bool ended=s->run_ended && !b->trace_terminated;
    if (ended) {
        uint32_t seq=seq_begin(&t->publish_seq);t->termination_ms=s->run_end_ms;t->reason=s->run_reason;
        seq_end(&t->publish_seq,seq);b->trace_terminated=true;
    }
    if (ended || b->trace_state!=s->state || (uint32_t)(now-b->trace_last_ms)>=M72_CONTROL_MS) trace_record(b,now);
    if (b->trace_terminated && (uint32_t)(now-t->termination_ms)>=M72_POST_MS) {
        uint32_t seq=seq_begin(&t->publish_seq);t->complete=1;seq_end(&t->publish_seq,seq);b->tracing=false;
    }
}
static void publish(volatile pi_bench_status_t *out,const pi_bench_status_t *s,uint32_t id)
{
    uint32_t seq=seq_begin(&out->publish_seq);volatile unsigned char *dst=(volatile unsigned char *)out;
    const unsigned char *src=(const unsigned char *)s;
    for (size_t i=0;i<sizeof(*s);++i) if (i<12 || i>=16) dst[i]=src[i];
    out->snapshot_id=id;seq_end(&out->publish_seq,seq);
}
static void diagnostics(pi_bench_t *b,uint32_t now)
{
    pi_bench_status_t *s=&b->status;s->tick_ms=now;s->driver_enabled=b->motor.enabled?1u:0u;s->stby_commanded=b->stby?1u:0u;
    s->compare[0]=TIM4->CCR1;s->compare[1]=TIM4->CCR2;
    for (unsigned i=0;i<2;++i) {
        pi_speed_result_t p;(void)pi_speed_get(&b->controllers[i],&p);
        s->pi[i]=(pi_bench_pi_t){p.target_rpm,p.measured_rpm,p.error_rpm,p.p_permille,p.integral_permille,p.unsaturated_permille,
            p.signed_duty_permille,p.permitted_direction,p.enabled,p.target_valid,p.feedback_usable,p.elapsed_ms,
            p.integration_blocked,p.integral_limited,(uint32_t)p.saturation,(uint32_t)p.reason,(uint32_t)p.fault};
        s->config[i]=b->controllers[i].config;
        s->applied_permille[i]=b->stby?(float)b->direction[i]*(float)s->compare[i]*1.25f:0.0f;
    }
    trace_step(b,now);s->trace_generation=g_m72_trace.generation;s->trace_count=g_m72_trace.count;
    s->trace_complete=g_m72_trace.complete;s->trace_dropped=g_m72_trace.dropped;
    publish(&g_m72_status,s,0);uint32_t id=g_m72_snapshot_request;
    if (id!=0 && id!=b->last_snapshot) { b->last_snapshot=id;publish(&g_m72_snapshot,s,id); }
}
bool pi_bench_init(pi_bench_t *b,uint32_t now)
{
    dual_hw_force_safe();if (b==NULL) return false;*b=(pi_bench_t){0};
    g_m72_input=(pi_bench_mailbox_t){1,0,100,30,0};g_m72_status=(pi_bench_status_t){0};g_m72_snapshot=(pi_bench_status_t){0};g_m72_snapshot_request=0;
    b->last_poll=now;b->status.version=M72_VERSION;b->status.profile_id=M72_PROFILE;b->status.allow_vm=M72_ALLOW_VM;
    uint32_t seq=seq_begin(&g_m72_trace.publish_seq);
    /* Only header zeroing; never allocate a41kB trace temporary on the stack. */
    volatile unsigned char *header=(volatile unsigned char *)&g_m72_trace;
    for (size_t i=0;i<offsetof(pi_bench_trace_t,records);++i) if (i<12 || i>=16) header[i]=0;
    g_m72_trace.version=M72_VERSION;g_m72_trace.profile_id=M72_PROFILE;g_m72_trace.allow_vm=M72_ALLOW_VM;
    g_m72_trace.capacity=M72_TRACE_CAPACITY;g_m72_trace.period_ms=M72_CONTROL_MS;seq_end(&g_m72_trace.publish_seq,seq);
    wheel_speed_config_t cfg=wheel_speed_defaults();if (!wheel_speed_init(&b->speeds,&cfg)) b->status.faults|=MF_PLATFORM;
    if (!dual_motor_init(&b->motor,M72_ALLOW_VM!=0)) b->status.faults|=MF_DRIVER;
    for (unsigned i=0;i<2;++i) {
        pi_speed_config_t p=expected_config(i);if (!pi_speed_init(&b->controllers[i],&p)) b->status.faults|=MF_PLATFORM;
        dual_encoder_status_t *r=&b->status.raw[i];r->tick_ms=now;
        se_error_t e=i==0?stm32_encoder_init(&b->adapters[i]):dual_encoder_b_init(&b->adapters[i]);
        if (e!=SE_OK || !stm32_encoder_read(&b->adapters[i],&r->raw)) r->error=D_HW_ERROR|(uint32_t)e;
        else r->error=(uint32_t)encoder_count_reset(&b->counters[i],i==0?32:16,r->raw);
        r->valid=r->error==0?1u:0u;if (!r->valid) { r->faults=DE_HW;b->status.faults|=i==0?MF_RAW_A:MF_RAW_B; }
        encoder_speed_sample_t input={0,0,now,0,r->valid,r->error,r->faults};
        (void)encoder_speed_update(i==0?&b->speeds.right_a:&b->speeds.left_b,&input);
    }
    b->status.init_state=b->status.faults==0?1u:0u;
    terminate(b,now,MR_BOOT);acquire(b,now);diagnostics(b,now);return b->status.init_state==1;
}
void pi_bench_step(pi_bench_t *b,uint32_t now)
{
    if (b==NULL) { dual_hw_force_safe();return; }
    pi_bench_status_t *s=&b->status;s->control_dt_ms=0;
    uint32_t request=g_m72_input.request,code=request&255u,sequence=request>>8;
    bool changed=request!=b->last_request,fresh=changed && sequence>s->last_sequence;
    if (changed) { b->last_request=request;s->acknowledged=request;if (fresh) s->last_sequence=sequence; }
    bool stop=g_m72_input.stop!=0 || code==MC_STOP || code==MC_DISABLE;
    if (stop) terminate(b,now,MR_STOP);
    acquire(b,now);
    uint32_t faults=observation_faults(b);
    if (!config_and_state_ok(b)) faults|=MF_STATE;
    if (faults || s->faults) latch(b,now,faults);
    else if (!stop) {
        if (s->state==MB_RUNNING && (uint32_t)(now-b->last_control)>M72_CONTROL_GAP_MS) latch(b,now,MF_TIMING);
        else if ((s->state==MB_ARMED || s->state==MB_RUNNING) && (uint32_t)(now-b->armed_ms)>=M72_LEASE_MS) terminate(b,now,MR_LEASE);
        else if (s->state==MB_RUNNING && (uint32_t)(now-s->run_start_ms)>=s->duration_ms) terminate(b,now,MR_DEADLINE);
        else if (changed) {
            if (!fresh) terminate(b,now,MR_REJECTED);
            else if (code==MC_ENABLE && s->state==MB_DISABLED && s->stationary && !b->tracing) {
                b->armed_ms=now;s->lease_deadline_ms=now+M72_LEASE_MS;s->state=MB_ARMED;s->reason=MR_ARMED;
            } else {
                uint32_t duration=g_m72_input.duration_ms,target=g_m72_input.target_rpm,binding=g_m72_input.binding;__DMB();
                if (binding!=request || g_m72_input.request!=request || g_m72_input.binding!=binding) terminate(b,now,MR_REJECTED);
                else start(b,now,request,code,duration,target);
            }
        } else if (s->state==MB_RUNNING) {
            if (g_m72_input.duration_ms!=s->duration_ms || g_m72_input.target_rpm!=s->target_magnitude || g_m72_input.binding!=request)
                latch(b,now,MF_STATE);
            else control(b,now);
        }
    }
    diagnostics(b,now);
}
void pi_bench_fatal(pi_bench_t *b,uint32_t now)
{
    dual_hw_force_safe();if (b==NULL) return;
    latch(b,now,MF_PLATFORM);diagnostics(b,now);
}
