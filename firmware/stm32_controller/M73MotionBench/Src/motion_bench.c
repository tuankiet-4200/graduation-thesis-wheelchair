#include "motion_bench.h"
#include <float.h>
#include <limits.h>
#include <math.h>
#include <string.h>
const m73_geometry_t g_m73_geometry={M73_DIAMETER_RIGHT_M,M73_DIAMETER_LEFT_M,M73_TRACK_M,M73_TURN_RESERVE_MS,
    M73_CPR_RIGHT,M73_CPR_LEFT,M73_GEOMETRY_KIND,M73_GEOMETRY_CONFIRMED,M73_MEASURED_MASK,M73_GEOMETRY_REVISION,0,0};
m73_mailbox_t g_m73_input;
volatile m73_status_t g_m73_status,g_m73_snapshot;
volatile uint32_t g_m73_snapshot_request;
volatile m73_trace_t g_m73_trace;
static uint32_t begin(volatile uint32_t *p)
{ uint32_t n=*p;if(!(n&1u))++n;*p=n;__DMB();return n; }
static void end(volatile uint32_t *p,uint32_t n){__DMB();*p=n+1u;}
static bool moving(const m73_bench_t *b){return b->motion_ready&&b->motion.output.drive_permit;}
static void halt(m73_bench_t *b,uint32_t flags)
{
    m73_output_off(b);b->faults|=flags;b->authorized=false;
    if(b->motion_ready)motion_fault(&b->motion,b->faults);
}
static dd_geometry_t geometry(void)
{ return (dd_geometry_t){g_m73_geometry.diameter_right_m,g_m73_geometry.diameter_left_m,g_m73_geometry.track_m,g_m73_geometry.cpr_right,g_m73_geometry.cpr_left}; }
static bool metadata_valid(void)
{
    return g_m73_geometry.kind<=M73_GEOM_PHYSICAL&&g_m73_geometry.confirmed<=1&&
        !(g_m73_geometry.measured_mask&~31u)&&g_m73_geometry.revision!=0&&
        isfinite(g_m73_geometry.turn_reserve_ms)&&g_m73_geometry.turn_reserve_ms>=0.0&&g_m73_geometry.turn_reserve_ms<=4000.0;
}
static bool dimensions_usable(void)
{
    return isfinite(g_m73_geometry.diameter_right_m)&&g_m73_geometry.diameter_right_m>=FLT_MIN&&g_m73_geometry.diameter_right_m<=FLT_MAX&&
        isfinite(g_m73_geometry.diameter_left_m)&&g_m73_geometry.diameter_left_m>=FLT_MIN&&g_m73_geometry.diameter_left_m<=FLT_MAX&&
        g_m73_geometry.cpr_right&&g_m73_geometry.cpr_left;
}
static void reject(m73_bench_t *b,uint32_t reason)
{
    b->status.reject_reason=reason;m73_output_off(b);
    if(moving(b))halt(b,M73_F_MAILBOX);
    else if(b->motion_ready)motion_stop(&b->motion,b->input.now_ms);
    b->authorized=b->input.authorized=false;
}
static void acquire(m73_bench_t *b,uint32_t now)
{
    uint32_t gap=now-b->last_poll;
    if(gap<10u)return;
    b->last_poll=now;b->status.record.sample_gap_ms=gap;++b->sample_id;
    encoder_speed_sample_t raw[2];
    for(unsigned i=0;i<2;++i){
        if(!stm32_encoder_read(&b->adapters[i],&b->raw[i]))b->raw_error[i]|=0x100u;
        if(gap>100u)b->raw_error[i]|=0x200u;
        if(!b->raw_error[i])b->raw_error[i]=(uint32_t)encoder_count_sample(&b->counters[i],b->raw[i]);
        raw[i]=(encoder_speed_sample_t){b->counters[i].position,b->raw_error[i]?0:b->counters[i].delta,now,b->sample_id,b->raw_error[i]?0u:1u,b->raw_error[i],b->raw_error[i]};
    }
    if(b->raw_error[0]||b->raw_error[1])halt(b,M73_F_RAW);
    if(!wheel_feedback_normalize(&raw[0],&raw[1],b->acquisition_epoch,&b->input.feedback))halt(b,M73_F_NORMALIZE);
    wheel_speed_update(&b->speeds,&b->input.feedback.right_a,&b->input.feedback.left_b);
}
static void inputs(m73_bench_t *b,uint32_t now,bool stop,bool revoke)
{
    wheel_speed_result_t s;wheel_speed_get(&b->speeds,now,&s);
    b->input.right_speed=s.right_a;b->input.left_speed=s.left_b;b->input.now_ms=now;
    b->input.stop=stop;b->input.authorized=b->authorized&&!revoke;
    b->input.external_fault=b->faults&~(uint32_t)M73_F_MOTION;
}
static bool configuration_ok(const m73_bench_t *b)
{
    if(!dimensions_usable())return false;
    for(unsigned i=0;i<2;++i){
        const pi_speed_config_t *p=&b->pi[i].config;
        const encoder_speed_config_t *s=i==0?&b->speeds.right_a.config:&b->speeds.left_b.config;
        if(p->kp!=4.0f||p->ki!=10.0f||p->max_duty_permille!=200||p->max_dt_ms!=100||
           s->cpr!=(i==0?g_m73_geometry.cpr_right:g_m73_geometry.cpr_left)||
           s->diameter_m!=(float)(i==0?g_m73_geometry.diameter_right_m:g_m73_geometry.diameter_left_m)||
           s->direction_sign!=1||s->window_ms!=100||s->max_gap_ms!=100||s->stale_ms!=100)return false;
    }
    if(b->motion_ready){
        const motion_config_t *m=&b->motion.config;const dd_geometry_t *g=&m->odometry.geometry;
        const dd_geometry_t *o=&b->motion.odometry.config.geometry;
        if(g->diameter_right_m!=g_m73_geometry.diameter_right_m||g->diameter_left_m!=g_m73_geometry.diameter_left_m||
           g->track_m!=g_m73_geometry.track_m||g->cpr_right!=g_m73_geometry.cpr_right||g->cpr_left!=g_m73_geometry.cpr_left||
           o->diameter_right_m!=g->diameter_right_m||o->diameter_left_m!=g->diameter_left_m||o->track_m!=g->track_m||o->cpr_right!=g->cpr_right||o->cpr_left!=g->cpr_left||
           m->nominal_rpm!=30.0f||m->stationary_rpm_max!=0.0f||m->minimum_pivot_fraction!=0.5||m->max_run_ms!=4000||
           m->max_authorization_ms!=5000||m->stationary_ms!=200||m->settle_timeout_ms!=1000||m->feedback_age_ms!=20||m->max_step_gap_ms!=50||
           m->odometry.max_gap_ms!=100||m->odometry.stale_ms!=20||b->motion.odometry.config.max_gap_ms!=100||b->motion.odometry.config.stale_ms!=20)return false;
    }
    return b->motor.allow_output==(M73_ALLOW_VM!=0)&&TIM4->CCR1<=160&&TIM4->CCR2<=160;
}
static void motion_service(m73_bench_t *b)
{
    uint32_t t=m73_cycle_now();
    if(b->motion_ready){motion_step(&b->motion,&b->input,NULL);if(b->motion.output.state==MOTION_FAULT){b->faults|=M73_F_MOTION;b->authorized=false;}}
    b->status.record.motion_cycles=m73_cycle_now()-t;
    if(b->status.record.motion_cycles>b->status.motion_cycles_max)b->status.motion_cycles_max=b->status.record.motion_cycles;
    if(!moving(b))m73_output_off(b);
}
static void trace_start(m73_bench_t *b,uint32_t now,uint32_t request,uint32_t duration)
{
    volatile m73_trace_t *t=&g_m73_trace;
    uint32_t generation=t->generation+1u;
    if(!generation){halt(b,M73_F_RECORDER);return;}
    uint32_t seq=begin(&t->publish_seq);
    /* Header only: never construct/copy an82KB temporary on the stack. */
    volatile unsigned char *p=(volatile unsigned char *)t;
    for(size_t i=0;i<offsetof(m73_trace_t,records);++i)if(i<12||i>=16)p[i]=0;
    t->version=M73_VERSION;t->profile_id=M73_PROFILE;t->allow_vm=M73_ALLOW_VM;t->generation=generation;
    t->capacity=M73_CAPACITY;t->period_ms=M73_TRACE_PERIOD_MS;t->start_ms=now;t->run_generation=b->motion.output.run_generation;
    t->request_word=request;t->authorization_generation=b->input.authorization_generation;t->authorization_deadline_ms=b->input.authorization_deadline_ms;
    t->duration_ms=duration;t->geometry_valid=b->status.geometry_valid;t->powered_geometry_allowed=b->status.powered_geometry_allowed;t->min_turn_ms=b->status.min_turn_ms;
    t->records_offset=t->header_bytes=(uint32_t)offsetof(m73_trace_t,records);t->record_bytes=sizeof(m73_record_t);
    t->target_rpm=30;t->control_ms=20;t->settle_ms=1000;t->tail_ms=M73_TAIL_MS;t->geometry=g_m73_geometry;
    t->kp_right=t->kp_left=4.0f;t->ki_right=t->ki_left=10.0f;end(&t->publish_seq,seq);
    b->tracing=true;b->tail_active=false;b->trace_state=UINT32_MAX;b->trace_last_ms=now;
    b->status.trace_acknowledged=0;
}
static bool trace_available(const m73_bench_t *b)
{ return !g_m73_trace.generation||(g_m73_trace.complete==1&&b->status.trace_acknowledged==g_m73_trace.generation); }
static void command(m73_bench_t *b,uint32_t now,uint32_t word)
{
    uint32_t code=word&255u,sequence=word>>8;
    if(word==b->last_request)return;
    b->last_request=word;b->status.acknowledged=word;
    if(sequence==0||sequence<=b->status.last_sequence){reject(b,M73_R_SEQUENCE);return;}
    b->status.last_sequence=sequence;b->status.reject_reason=M73_R_NONE;
    if(code==M73_STOP||code==M73_REVOKE)return;
    if(!b->geometry_gate){reject(b,M73_R_GEOMETRY);return;}
    if(b->faults||!b->motion_ready){reject(b,M73_R_NOT_READY);return;}
    if(!trace_available(b)||b->tracing){reject(b,M73_R_TRACE_BUSY);return;}
    if(code==M73_ARM){
        if(b->motion.output.state!=MOTION_DISABLED){reject(b,M73_R_STATE);return;}
        b->authorized=true;b->input.authorized=true;b->input.authorization_generation=sequence;
        b->input.authorization_deadline_ms=now+5000u;
        if(!motion_arm(&b->motion,&b->input)){b->authorized=false;b->input.authorized=false;reject(b,M73_R_NOT_READY);}
        return;
    }
    if(code<M73_FORWARD||code>M73_RIGHT){reject(b,M73_R_STATE);return;}
    uint32_t duration=g_m73_input.duration_ms,binding=g_m73_input.binding;__DMB();
    if(binding!=word||g_m73_input.request!=word||g_m73_input.binding!=binding){reject(b,M73_R_BINDING);return;}
    uint32_t remaining=b->input.authorization_deadline_ms-now;
    if(duration==0||duration>4000||remaining>5000||duration+1000u>remaining){reject(b,M73_R_DURATION);return;}
    if(code>=M73_LEFT&&(b->status.min_turn_ms==0||duration<b->status.min_turn_ms)){reject(b,M73_R_FEASIBILITY);return;}
    motion_request_t request={(motion_intent_t)(code-M73_FORWARD+MOTION_INTENT_FORWARD),sequence,duration};
    if(!motion_start(&b->motion,&request,&b->input)){reject(b,M73_R_STATE);return;}
    b->start_request=word;b->duration=duration;trace_start(b,now,word,duration);
    if(!moving(b))return;
    for(unsigned i=0;i<2;++i){
        float target=i==0?b->motion.output.targets.right_rpm:b->motion.output.targets.left_rpm;
        b->directions[i]=target>0?1:-1;pi_speed_reset(&b->pi[i]);
        if(pi_speed_enable(&b->pi[i],b->directions[i])!=PI_ENABLED){halt(b,M73_F_PI);return;}
        if(i==0)++b->status.pi_enable_count_a;else ++b->status.pi_enable_count_b;
    }
    if(!m73_output_arm(b)){halt(b,M73_F_DRIVER);return;}
    b->pi_generation=b->motion.output.run_generation;b->last_control=now;
    b->control_samples[0]=b->input.right_speed.sample_count;b->control_samples[1]=b->input.left_speed.sample_count;
}
static void control(m73_bench_t *b,uint32_t now)
{
    uint32_t dt=now-b->last_control;if(dt<20)return;
    if(dt>50||b->pi_generation!=b->motion.output.run_generation){halt(b,M73_F_TIMING);return;}
    int32_t duty[2];uint32_t cycles=m73_cycle_now();
    for(unsigned i=0;i<2;++i){
        const encoder_speed_result_t *s=i==0?&b->input.right_speed:&b->input.left_speed;
        if(s->sample_count==b->control_samples[i]){halt(b,M73_F_TIMING);return;}
        pi_speed_feedback_t feedback={s->rpm,s->valid,s->fresh};
        float target=i==0?b->motion.output.targets.right_rpm:b->motion.output.targets.left_rpm;
        if(pi_speed_update(&b->pi[i],target,&feedback,dt)!=PI_OK||b->pi[i].result.enabled!=1){halt(b,M73_F_PI);return;}
        duty[i]=b->pi[i].result.signed_duty_permille;
    }
    b->status.record.pi_cycles=m73_cycle_now()-cycles;
    if(b->status.record.pi_cycles>b->status.pi_cycles_max)b->status.pi_cycles_max=b->status.record.pi_cycles;
#ifdef M73_HOST_TEST
    m73_before_apply_hook();
#endif
    uint32_t word=g_m73_input.request,code=word&255u;
    if(g_m73_input.stop||g_m73_input.revoke||code==M73_STOP||code==M73_REVOKE){
        m73_output_off(b);b->authorized=false;
        inputs(b,now,g_m73_input.stop!=0||code==M73_STOP,true);motion_service(b);return;
    }
    if(word!=b->start_request||g_m73_input.binding!=word||g_m73_input.duration_ms!=b->duration){halt(b,M73_F_MAILBOX);return;}
    /* Re-read actual HAL time after software-double/PI work: entry now is not
       permission to write outputs after a deadline expires during computation. */
    uint32_t decision_now=m73_now_ms();
    if((uint32_t)(decision_now-b->last_control)>50u){halt(b,M73_F_TIMING);return;}
    if(decision_now!=now){
        inputs(b,decision_now,false,false);motion_service(b);
        if(!moving(b))return;
    }
    if(g_m73_input.stop||g_m73_input.revoke||g_m73_input.request!=b->start_request||
       g_m73_input.binding!=b->start_request||g_m73_input.duration_ms!=b->duration){
        m73_output_off(b);b->authorized=false;
        inputs(b,decision_now,g_m73_input.stop!=0,g_m73_input.revoke!=0);
        if(!g_m73_input.stop&&!g_m73_input.revoke)halt(b,M73_F_MAILBOX);
        else motion_service(b);
        return;
    }
    if(!m73_output_apply(b,duty[0],duty[1])){halt(b,M73_F_DRIVER);return;}
    b->last_control=now;b->status.record.control_dt_ms=dt;b->status.last_pi_ms=now;
    for(unsigned i=0;i<2;++i){b->logical_duty[i]=duty[i];b->control_samples[i]=i==0?b->input.right_speed.sample_count:b->input.left_speed.sample_count;}
}
static bool subtract(int64_t a,int64_t c,int64_t *out)
{ if((c>0&&a<INT64_MIN+c)||(c<0&&a>INT64_MAX+c))return false;*out=a-c;return true; }
static void record_status(m73_bench_t *b,uint32_t now)
{
    m73_status_t *s=&b->status;m73_record_t *r=&s->record;motion_output_t out={0};
    if(b->motion_ready)(void)motion_get(&b->motion,&out);
    else{out.state=b->faults?MOTION_FAULT:MOTION_DISABLED;out.require_pi_stop=true;}
    r->tick_ms=now;r->state=(uint32_t)out.state;r->reason=(uint32_t)out.reason;r->pending_result=(uint32_t)out.pending_result;r->faults=b->faults|out.external_fault;
    r->request_word=b->start_request;r->run_generation=out.run_generation;
    r->permit_flags=(out.drive_permit?1u:0u)|(b->input.authorized?2u:0u)|(b->motor.enabled?4u:0u)|(b->stby?8u:0u)|
        (b->motion_ready&&b->motion.odometry.result.valid?16u:0u)|(out.turn_crossed?32u:0u)|(out.final_heading_valid?64u:0u);
    r->stationary_ms=out.stationary_ms;r->trace_generation=g_m73_trace.generation;
    r->odom_reason=b->motion_ready?(uint32_t)b->motion.odometry.result.reason:ODOM_NO_REFERENCE;r->turn_crossed=out.turn_crossed?1u:0u;
    r->center_signed_m=b->motion_ready?b->motion.odometry.result.center_signed_m:0.0;r->heading_rad=b->motion_ready?b->motion.odometry.result.heading_rad:0.0;
    r->turn_start_heading_rad=b->motion_ready?b->motion.start_heading:0.0;r->relative_heading_rad=out.relative_heading_rad;
    r->crossing_heading_rad=out.crossing_relative_heading_rad;r->final_heading_rad=out.final_relative_heading_rad;r->overshoot_rad=out.overshoot_rad;
    for(unsigned i=0;i<2;++i){
        m73_wheel_record_t *w=&r->wheel[i];const encoder_speed_sample_t *n=i==0?&b->input.feedback.right_a:&b->input.feedback.left_b;
        const encoder_speed_result_t *v=i==0?&b->input.right_speed:&b->input.left_speed;const pi_speed_result_t *p=&b->pi[i].result;
        w->raw_position=b->counters[i].position;w->normalized_position=n->position;w->target_rpm=i==0?out.targets.right_rpm:out.targets.left_rpm;
        w->measured_rpm=v->rpm;w->p_permille=p->p_permille;w->integral_permille=p->integral_permille;
        w->logical_duty=b->logical_duty[i];w->electrical_duty=i==0?-b->logical_duty[i]:b->logical_duty[i];w->compare=i==0?TIM4->CCR1:TIM4->CCR2;
        w->sample_count=n->sample_count;w->age_ms=v->age_ms;w->raw_count=b->raw[i];w->error=b->raw_error[i];
        w->flags=(!b->raw_error[i]?1u:0u)|(n->valid==1?2u:0u)|(v->valid==1?4u:0u)|(v->fresh==1?8u:0u)|(p->enabled==1?16u:0u);
        int64_t delta;int64_t start=i==0?b->motion.start_right_count:b->motion.start_left_count;
        w->contribution_m=0.0;
        if(b->motion_ready&&subtract(n->position,start,&delta)){
            int32_t direction=b->directions[i];double scale=i==0?b->motion.odometry.scale_right:b->motion.odometry.scale_left;
            w->contribution_m=(double)direction*(double)delta*scale;
        }
    }
    s->authorization_generation=b->input.authorization_generation;s->authorization_deadline_ms=b->input.authorization_deadline_ms;
    s->run_start_ms=b->motion_ready?b->motion.start_ms:0;s->run_deadline_ms=s->run_start_ms+b->duration;s->stop_start_ms=b->motion_ready?b->motion.stop_ms:0;
}
static void trace_step(m73_bench_t *b,uint32_t now)
{
    if(!b->tracing)return;
    volatile m73_trace_t *t=&g_m73_trace;m73_record_t *r=&b->status.record;
    uint32_t signature=r->state|(r->reason<<8)|(r->pending_result<<16);
    bool due=t->count==0||signature!=b->trace_state||(uint32_t)(now-b->trace_last_ms)>=M73_TRACE_PERIOD_MS;
    uint32_t seq=begin(&t->publish_seq);
    if(!(r->permit_flags&1u)&&!t->stop_state){t->termination_ms=now;t->stop_state=r->state;}
    if(r->state==MOTION_DISABLED||r->state==MOTION_FAULT){if(!b->tail_active){b->tail_active=true;b->tail_since=now;}}
    if(due){
        if(t->count==M73_CAPACITY){
            if(t->dropped!=UINT32_MAX)++t->dropped;
            halt(b,M73_F_RECORDER);t->faults|=M73_F_RECORDER;t->complete=1;t->final_state=MOTION_FAULT;b->tracing=false;
        }else{t->records[t->count]=*r;++t->count;b->trace_last_ms=now;b->trace_state=signature;}
    }
    t->end_ms=now;t->faults|=r->faults;t->reason=(b->faults&M73_F_RECORDER)?MOTION_REASON_EXTERNAL_FAULT:r->reason;t->final_state=(b->faults&M73_F_RECORDER)?MOTION_FAULT:r->state;
    if(b->tail_active&&(uint32_t)(now-b->tail_since)>=M73_TAIL_MS){t->complete=1;b->tracing=false;}
    end(&t->publish_seq,seq);
}
static void publish(volatile m73_status_t *out,const m73_status_t *s,uint32_t id)
{
    uint32_t seq=begin(&out->publish_seq);volatile unsigned char *p=(volatile unsigned char *)out;const unsigned char *in=(const unsigned char *)s;
    for(size_t i=0;i<sizeof(*s);++i)if(i<12||i>=16)p[i]=in[i];
    out->snapshot_id=id;end(&out->publish_seq,seq);
}
static void diagnostics(m73_bench_t *b,uint32_t now)
{
    record_status(b,now);trace_step(b,now);
    /* Recorder failure may have removed permits; refresh live diagnostics. */
    if(b->faults&M73_F_RECORDER)record_status(b,now);
    b->status.trace_generation=g_m73_trace.generation;b->status.trace_count=g_m73_trace.count;b->status.trace_complete=g_m73_trace.complete;
    b->status.trace_dropped=g_m73_trace.dropped;b->status.trace_ready=trace_available(b)?1u:0u;
    publish(&g_m73_status,&b->status,0);
    uint32_t id=g_m73_snapshot_request;if(id&&id!=b->last_snapshot){b->last_snapshot=id;publish(&g_m73_snapshot,&b->status,id);}
}
bool m73_bench_init(m73_bench_t *b,uint32_t now)
{
    dual_hw_force_safe();if(b==NULL)return false;*b=(m73_bench_t){0};
    g_m73_input=(m73_mailbox_t){1,0,3000,0,0,0};g_m73_status=(m73_status_t){0};g_m73_snapshot=(m73_status_t){0};g_m73_snapshot_request=0;
    uint32_t seq=begin(&g_m73_trace.publish_seq);volatile unsigned char *p=(volatile unsigned char *)&g_m73_trace;
    for(size_t i=0;i<offsetof(m73_trace_t,records);++i)if(i<12||i>=16)p[i]=0;
    g_m73_trace.version=M73_VERSION;g_m73_trace.profile_id=M73_PROFILE;g_m73_trace.allow_vm=M73_ALLOW_VM;g_m73_trace.capacity=M73_CAPACITY;
    g_m73_trace.period_ms=M73_TRACE_PERIOD_MS;g_m73_trace.header_bytes=g_m73_trace.records_offset=208;g_m73_trace.record_bytes=272;end(&g_m73_trace.publish_seq,seq);
    b->last_poll=b->last_service=b->last_control=now;b->last_stop=true;b->acquisition_epoch=1;
    b->status.version=M73_VERSION;b->status.profile_id=M73_PROFILE;b->status.allow_vm=M73_ALLOW_VM;b->status.geometry=g_m73_geometry;b->status.geometry_revision=g_m73_geometry.revision;
    b->status.cycle_counter_available=m73_cycle_available()?1u:0u;
    dd_geometry_t g=geometry();b->status.geometry_valid=dd_geometry_valid(&g)&&metadata_valid()&&dimensions_usable()?1u:0u;
    b->status.powered_geometry_allowed=b->status.geometry_valid&&g_m73_geometry.kind==M73_GEOM_PHYSICAL&&g_m73_geometry.confirmed==1&&(g_m73_geometry.measured_mask&1u)?1u:0u;
    b->geometry_gate=b->status.geometry_valid&&(M73_ALLOW_VM?b->status.powered_geometry_allowed!=0:(g_m73_geometry.kind==M73_GEOM_SYNTHETIC||b->status.powered_geometry_allowed));
    if(b->status.geometry_valid){
        motion_config_t c=motion_defaults(&g);b->motion_ready=motion_init(&b->motion,&c);
        double v=fmin(g.diameter_right_m,g.diameter_left_m)*DD_PI*0.5;
        double minimum=ceil((DD_PI*g.track_m/(4.0*v))*1000.0+g_m73_geometry.turn_reserve_ms);
        b->status.min_turn_ms=isfinite(minimum)&&minimum>0.0&&minimum<=UINT32_MAX?(uint32_t)minimum:UINT32_MAX;
        if(!b->motion_ready)b->faults|=M73_F_INIT;
    }
    wheel_speed_config_t c=wheel_speed_defaults();
    if(dimensions_usable()){
        c.right_a.cpr=g.cpr_right;c.left_b.cpr=g.cpr_left;c.right_a.diameter_m=(float)g.diameter_right_m;c.left_b.diameter_m=(float)g.diameter_left_m;
    }else b->faults|=M73_F_CONFIG;
    c.right_a.direction_sign=c.left_b.direction_sign=1;if(!wheel_speed_init(&b->speeds,&c))b->faults|=M73_F_INIT;
    if(!dual_motor_init(&b->motor,M73_ALLOW_VM!=0))b->faults|=M73_F_DRIVER;
    encoder_speed_sample_t raw[2];
    for(unsigned i=0;i<2;++i){
        pi_speed_config_t pc={4.0f,10.0f,200,100};if(!pi_speed_init(&b->pi[i],&pc))b->faults|=M73_F_PI;
        se_error_t e=i==0?stm32_encoder_init(&b->adapters[i]):dual_encoder_b_init(&b->adapters[i]);
        if(e!=SE_OK||!stm32_encoder_read(&b->adapters[i],&b->raw[i]))b->raw_error[i]=0x100u;
        else b->raw_error[i]=(uint32_t)encoder_count_reset(&b->counters[i],i==0?32:16,b->raw[i]);
        raw[i]=(encoder_speed_sample_t){0,0,now,0,b->raw_error[i]?0u:1u,b->raw_error[i],b->raw_error[i]};
        if(b->raw_error[i])b->faults|=M73_F_RAW;
    }
    if(!wheel_feedback_normalize(&raw[0],&raw[1],1,&b->input.feedback))b->faults|=M73_F_NORMALIZE;
    wheel_speed_update(&b->speeds,&b->input.feedback.right_a,&b->input.feedback.left_b);
    inputs(b,now,true,false);motion_service(b);m73_output_off(b);b->status.init_state=b->faults?0u:1u;diagnostics(b,now);
    return b->status.init_state==1;
}
void m73_bench_step(m73_bench_t *b,uint32_t now)
{
    if(b==NULL){dual_hw_force_safe();return;}
    uint32_t cycles=m73_cycle_now(),word=g_m73_input.request,code=word&255u;
    bool stop=g_m73_input.stop!=0||code==M73_STOP,revoke=g_m73_input.revoke!=0||code==M73_REVOKE;
    if(stop||revoke){
        if(b->motor.enabled||b->stby||TIM4->CCR1||TIM4->CCR2||moving(b))m73_output_off(b);
        b->authorized=false;
    }
    bool run_expired=moving(b)&&(uint32_t)(now-b->motion.start_ms)>=b->duration;
    if(run_expired)m73_output_off(b);
    bool due=run_expired||(moving(b)&&(uint32_t)(now-b->last_control)>=20u)||(uint32_t)(now-b->last_poll)>=10u||word!=b->last_request||stop!=b->last_stop||revoke!=b->last_revoke||
        (g_m73_snapshot_request&&g_m73_snapshot_request!=b->last_snapshot)||
        (g_m73_input.trace_ack&&g_m73_input.trace_ack!=b->status.trace_acknowledged);
    uint32_t remain=b->input.authorization_deadline_ms-now;
    if(b->authorized&&(remain==0||remain>=UINT32_C(0x80000000))){m73_output_off(b);due=true;}
    if(b->motion_ready&&b->motion.output.state==MOTION_STOPPING&&(uint32_t)(now-b->motion.stop_ms)>=1000u)due=true;
    if(!due)return;
    b->status.record.step_gap_ms=now-b->last_service;b->last_service=now;b->last_stop=stop;b->last_revoke=revoke;
    b->status.record.control_dt_ms=b->status.record.pi_cycles=0;
    if(moving(b)&&(uint32_t)(now-b->last_control)>50u)halt(b,M73_F_TIMING);
    if(!configuration_ok(b))halt(b,M73_F_CONFIG);
    if((moving(b)||(b->motion_ready&&b->motion.output.state==MOTION_STOPPING))&&!stop&&!revoke&&
       (word!=b->start_request||g_m73_input.binding!=b->start_request||g_m73_input.duration_ms!=b->duration))halt(b,M73_F_MAILBOX);
    acquire(b,now);inputs(b,now,stop,revoke);motion_service(b);
    if(g_m73_trace.complete==1&&!b->tracing&&!b->motor.enabled&&g_m73_input.trace_ack==g_m73_trace.generation)
        b->status.trace_acknowledged=g_m73_input.trace_ack;
    if(!stop&&!revoke)command(b,now,word);
    else if(word!=b->last_request){b->last_request=word;b->status.acknowledged=word;uint32_t n=word>>8;if(n>b->status.last_sequence)b->status.last_sequence=n;}
    if(moving(b))control(b,now);else m73_output_off(b);
    if(b->motion_ready&&(b->motion.output.state==MOTION_DISABLED||b->motion.output.state==MOTION_FAULT))b->authorized=b->input.authorized=false;
    b->status.record.step_cycles=m73_cycle_now()-cycles;
    if(b->status.record.step_cycles>b->status.step_cycles_max)b->status.step_cycles_max=b->status.record.step_cycles;
    uint32_t publish_start=m73_cycle_now();diagnostics(b,now);
    uint32_t publish_cycles=m73_cycle_now()-publish_start;
    if(publish_cycles>b->status.publish_cycles_max)b->status.publish_cycles_max=publish_cycles;
}
void m73_bench_fatal(m73_bench_t *b,uint32_t now)
{ dual_hw_force_safe();if(b!=NULL){halt(b,M73_F_INIT);diagnostics(b,now);} }
