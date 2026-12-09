#include "../m73_test_support.h"
#include "motion_controller.h"
#include "wheel_speed.h"
#include "pi_speed.h"
#include <limits.h>
typedef struct { motion_t m;motion_inputs_t in;uint32_t id;int64_t r,l; } fixture_t;
static void speeds(fixture_t *f,float r,float l)
{
    encoder_speed_result_t s={0};s.rpm=r;s.valid=s.fresh=1;s.status=ES_VALID;
    s.interval_ms=100;s.timestamp_ms=f->in.now_ms;s.sample_count=f->id;
    f->in.right_speed=s;s.rpm=l;f->in.left_speed=s;
}
static fixture_t initialized(uint32_t now)
{
    fixture_t f={0};dd_geometry_t g=fixture_geometry();motion_config_t c=motion_defaults(&g);
    CHECK(motion_init(&f.m,&c));f.in.now_ms=now;f.in.feedback=feedback(now,0,0,0,0,0);speeds(&f,0,0);
    motion_step(&f.m,&f.in,NULL);CHECK(f.m.output.state==MOTION_DISABLED);CHECK(!f.m.output.drive_permit);return f;
}
static void advance(fixture_t *f,uint32_t ms,int32_t r,int32_t l,float rr,float lr)
{
    f->in.now_ms+=ms;++f->id;f->r+=r;f->l+=l;
    f->in.feedback=feedback(f->in.now_ms,f->id,f->r,f->l,r,l);speeds(f,rr,lr);
    motion_step(&f->m,&f->in,NULL);
}
static void settle(fixture_t *f)
{ for(unsigned i=0;i<22;++i)advance(f,10,0,0,0,0); }
static void arm(fixture_t *f,uint32_t generation)
{
    f->in.authorized=true;f->in.authorization_generation=generation;f->in.authorization_deadline_ms=f->in.now_ms+5000u;
    CHECK(motion_arm(&f->m,&f->in));CHECK(f->m.output.state==MOTION_ARMED_IDLE);CHECK(!f->m.output.drive_permit);
}
static void start(fixture_t *f,motion_intent_t intent,uint32_t id,uint32_t duration)
{
    motion_request_t r={intent,id,duration};CHECK(motion_start(&f->m,&r,&f->in));
    CHECK(f->m.output.drive_permit && !f->m.output.require_pi_stop);CHECK(f->m.output.run_generation!=0);
}
static fixture_t running(motion_intent_t intent)
{ fixture_t f=initialized(0);settle(&f);arm(&f,1);start(&f,intent,1,4000);return f; }
static void lifecycle(void)
{
    CASE("safe init, four starts, explicit stop/settle/rearm lifecycle");
    motion_t m={0};motion_output_t out;
    CHECK(!motion_get(&m,&out));CHECK(out.require_pi_stop && !out.drive_permit);
    motion_step(NULL,NULL,&out);CHECK(out.state==MOTION_FAULT && !out.drive_permit && out.require_pi_stop);
    CHECK(!motion_get(NULL,&out));CHECK(!motion_get(&m,NULL));motion_step(&m,NULL,&out);CHECK(out.state==MOTION_FAULT && out.require_pi_stop);
    motion_stop(NULL,0);motion_fault(NULL,1);CHECK(!motion_init(NULL,NULL));CHECK(!motion_init(&m,NULL));
    CHECK(!motion_arm(NULL,NULL));CHECK(!motion_start(NULL,NULL,NULL));CHECK(!motion_reset_fault(NULL,NULL));
    const motion_intent_t intents[]={MOTION_INTENT_FORWARD,MOTION_INTENT_BACKWARD,MOTION_INTENT_TURN_LEFT,MOTION_INTENT_TURN_RIGHT};
    for(unsigned i=0;i<4;++i){
        fixture_t f=running(intents[i]);motion_get(&f.m,&out);
        CHECK((out.targets.right_rpm>0)==(i==0 || i==2));CHECK((out.targets.left_rpm>0)==(i==0 || i==3));
        motion_stop(&f.m,f.in.now_ms);CHECK(!f.m.output.drive_permit && f.m.output.targets.right_rpm==0 && f.m.output.targets.left_rpm==0);
        CHECK(f.m.output.state==MOTION_STOPPING);uint32_t stopped=f.m.stop_ms;
        for(unsigned j=0;j<10;++j){motion_stop(&f.m,f.in.now_ms);advance(&f,10,0,0,0,0);}
        CHECK(f.m.stop_ms==stopped && f.m.output.state==MOTION_STOPPING);
        settle(&f);CHECK(f.m.output.state==MOTION_DISABLED && f.m.output.reason==MOTION_REASON_STOPPED);
        motion_request_t req={intents[i],2,100};CHECK(!motion_start(&f.m,&req,&f.in));CHECK(!motion_arm(&f.m,&f.in));
        arm(&f,2);start(&f,intents[i],2,100);CHECK(f.m.output.run_generation==2);
    }
}
static void pivots(void)
{
    CASE("relative left/right90 crossing, coasting, frozen final overshoot and unwrapped reference");
    for(unsigned side=0;side<2;++side){
        fixture_t f=running(side==0?MOTION_INTENT_TURN_LEFT:MOTION_INTENT_TURN_RIGHT);int32_t q=side==0?1:-1;
        advance(&f,10,q*1399,-q*1399,(float)q*30,-(float)q*30);CHECK(f.m.output.drive_permit && !f.m.output.turn_crossed);
        advance(&f,10,q,-q,(float)q*30,-(float)q*30);
        /* Floating threshold is one-sided; a later count may be needed at equality. */
        if(f.m.output.drive_permit)advance(&f,10,q,-q,(float)q*30,-(float)q*30);
        CHECK(f.m.output.turn_crossed && f.m.output.state==MOTION_STOPPING);CHECK(f.m.output.pending_result==MOTION_REASON_COMPLETED);
        CHECK(!f.m.output.drive_permit && f.m.output.targets.right_rpm==0 && f.m.output.require_pi_stop);
        double crossing=f.m.output.crossing_relative_heading_rad;
        advance(&f,10,q*70,-q*70,(float)q*10,-(float)q*10);CHECK(!f.m.output.drive_permit);
        settle(&f);CHECK(f.m.output.state==MOTION_DISABLED && f.m.output.reason==MOTION_REASON_COMPLETED);
        CHECK(f.m.output.final_heading_valid && f.m.output.overshoot_rad>0);
        CHECK(f.m.output.crossing_relative_heading_rad==crossing);
        NEAR(f.m.output.final_relative_heading_rad,f.m.output.relative_heading_rad);
        double final=f.m.output.final_relative_heading_rad;advance(&f,10,q,-q,0,0);CHECK(f.m.output.final_relative_heading_rad==final);
    }
    fixture_t f=initialized(0);advance(&f,10,5600,-5600,30,-30);settle(&f);NEAR(f.m.odometry.result.heading_rad,2*DD_PI);
    arm(&f,1);start(&f,MOTION_INTENT_TURN_RIGHT,1,4000);NEAR(f.m.start_heading,2*DD_PI);
    advance(&f,10,-1401,1401,-30,30);CHECK(f.m.output.turn_crossed && !f.m.output.drive_permit);
    NEAR(f.m.output.relative_heading_rad,-(DD_PI/2)*1401.0/1400.0);
}
static void pivot_failure(void)
{
    CASE("single wheel and tiny contribution cannot complete pivot");
    const int32_t r[]={2801,0,2800,2100,2101},l[]={0,-2801,-1,-701,-700};
    for(unsigned i=0;i<5;++i){
        fixture_t f=running(MOTION_INTENT_TURN_LEFT);advance(&f,10,r[i],l[i],30,-30);
        CHECK(f.m.output.turn_crossed && !f.m.output.drive_permit);
        CHECK(f.m.output.pending_result==(i>=3?MOTION_REASON_COMPLETED:MOTION_REASON_PIVOT_INCOMPLETE));
        settle(&f);CHECK(f.m.output.state==(i>=3?MOTION_DISABLED:MOTION_FAULT));
    }
    fixture_t f=running(MOTION_INTENT_TURN_LEFT);advance(&f,10,-1400,1400,-30,30);
    CHECK(f.m.output.progress_rad<0 && !f.m.output.turn_crossed && f.m.output.drive_permit);
    for(unsigned i=0;i<400;++i)advance(&f,10,0,0,0,0);
    CHECK(!f.m.output.drive_permit && f.m.output.reason!=MOTION_REASON_COMPLETED);
}
static void restrictions(void)
{
    CASE("STOP priority, authorization binding, deadline and settling bounds");
    fixture_t f=running(MOTION_INTENT_TURN_LEFT);f.in.stop=true;
    advance(&f,10,1401,-1401,30,-30);CHECK(!f.m.output.turn_crossed && f.m.output.pending_result==MOTION_REASON_STOPPED);
    motion_request_t req={MOTION_INTENT_BACKWARD,2,100};CHECK(!motion_start(&f.m,&req,&f.in));CHECK(!f.m.output.drive_permit);
    f=initialized(0);settle(&f);arm(&f,1);f.in.stop=true;CHECK(!motion_start(&f.m,&req,&f.in));CHECK(!f.m.output.drive_permit);
    for(unsigned i=0;i<3;++i){
        f=running(MOTION_INTENT_FORWARD);
        if(i==0)f.in.authorized=false;else if(i==1)++f.in.authorization_generation;else ++f.in.authorization_deadline_ms;
        motion_step(&f.m,&f.in,NULL);CHECK(!f.m.output.drive_permit && f.m.output.pending_result==MOTION_REASON_AUTH_LOST);
        settle(&f);CHECK(f.m.output.state==MOTION_FAULT && f.m.output.reason==MOTION_REASON_AUTH_LOST);
    }
    f=initialized(0);settle(&f);arm(&f,1);start(&f,MOTION_INTENT_FORWARD,1,20);
    advance(&f,10,7,7,30,30);CHECK(f.m.output.drive_permit);
    advance(&f,10,7,7,30,30);CHECK(!f.m.output.drive_permit && f.m.output.pending_result==MOTION_REASON_TIMEOUT);
    settle(&f);CHECK(f.m.output.state==MOTION_FAULT && f.m.output.reason==MOTION_REASON_TIMEOUT);
    f=running(MOTION_INTENT_FORWARD);motion_stop(&f.m,f.in.now_ms);
    for(unsigned i=0;i<100;++i)advance(&f,10,1,1,1,1);
    CHECK(f.m.output.state==MOTION_FAULT && f.m.output.reason==MOTION_REASON_SETTLE_TIMEOUT);
    f=initialized(0);settle(&f);f.in.authorized=true;f.in.authorization_generation=1;f.in.authorization_deadline_ms=f.in.now_ms;
    CHECK(!motion_arm(&f.m,&f.in));f.in.authorization_deadline_ms=f.in.now_ms+5001;CHECK(!motion_arm(&f.m,&f.in));
    f.in.authorization_deadline_ms=f.in.now_ms+20;CHECK(motion_arm(&f.m,&f.in));advance(&f,20,0,0,0,0);
    CHECK(f.m.output.state==MOTION_DISABLED && !f.m.output.drive_permit);
}
static void faults_and_recovery(void)
{
    CASE("invalid feedback, clock faults, explicit recovery, repeated START/reversal");
    fixture_t f;
    for(unsigned i=0;i<5;++i){
        f=running(MOTION_INTENT_FORWARD);
        if(i==0){f.in.now_ms+=21;f.in.right_speed.age_ms=f.in.left_speed.age_ms=21;}
        if(i==1)f.in.left_speed.valid=0;
        if(i==2)f.in.feedback.right_a.valid=0;
        if(i==3)f.in.external_fault=7;
        if(i==4)f.in.right_speed.rpm=NAN;
        motion_step(&f.m,&f.in,NULL);CHECK(f.m.output.state==MOTION_FAULT && !f.m.output.drive_permit);
        f.in.external_fault=0;settle(&f);CHECK(f.m.output.state==MOTION_FAULT);
        CHECK(motion_reset_fault(&f.m,&f.in));CHECK(f.m.output.state==MOTION_DISABLED && f.m.output.require_pi_stop);
        CHECK(!motion_arm(&f.m,&f.in));settle(&f);CHECK(!motion_arm(&f.m,&f.in));
        arm(&f,2);start(&f,MOTION_INTENT_FORWARD,2,100);
    }
    for(unsigned i=0;i<2;++i){
        f=running(MOTION_INTENT_FORWARD);motion_request_t req={i==0?MOTION_INTENT_FORWARD:MOTION_INTENT_BACKWARD,i==0?1u:2u,100};
        CHECK(!motion_start(&f.m,&req,&f.in));CHECK(f.m.output.state==MOTION_STOPPING && !f.m.output.drive_permit);
        settle(&f);CHECK(f.m.output.state==MOTION_FAULT && f.m.output.reason==MOTION_REASON_BAD_REQUEST);
    }
    f=running(MOTION_INTENT_FORWARD);advance(&f,51,0,0,0,0);CHECK(f.m.output.state==MOTION_FAULT && f.m.output.reason==MOTION_REASON_CLOCK);
    f=running(MOTION_INTENT_FORWARD);--f.in.now_ms;motion_step(&f.m,&f.in,NULL);CHECK(f.m.output.state==MOTION_FAULT && !f.m.output.drive_permit);
    f=running(MOTION_INTENT_FORWARD);++f.in.feedback.acquisition_epoch;motion_step(&f.m,&f.in,NULL);CHECK(f.m.output.state==MOTION_FAULT);
    f=running(MOTION_INTENT_FORWARD);motion_step(&f.m,NULL,NULL);CHECK(f.m.output.state==MOTION_FAULT && !f.m.output.drive_permit);
    f=running(MOTION_INTENT_FORWARD);motion_fault(&f.m,99);CHECK(f.m.output.external_fault==99 && !f.m.output.drive_permit);
}
static void boundary(void)
{
    CASE("invalid configuration/request, ID/time wraps and no unlimited authority");
    dd_geometry_t g=fixture_geometry();motion_config_t base=motion_defaults(&g),c;motion_t m;
    for(unsigned i=0;i<11;++i){c=base;
        switch(i){case 0:c.odometry.geometry.track_m=0;break;case 1:c.nominal_rpm=NAN;break;case 2:c.minimum_pivot_fraction=0;break;
        case 3:c.minimum_pivot_fraction=1.01;break;case 4:c.stationary_ms=0;break;case 5:c.settle_timeout_ms=200;break;
        case 6:c.max_run_ms=4001;break;case 7:c.max_authorization_ms=5001;break;case 8:c.feedback_age_ms=21;break;
        case 9:c.max_step_gap_ms=51;break;case 10:c.stationary_rpm_max=INFINITY;break;}
        CHECK(!motion_init(&m,&c));CHECK(!m.output.drive_permit && m.output.require_pi_stop);
    }
    c=base;c.odometry.geometry.diameter_left_m=.086;CHECK(!motion_init(&m,&c));
    fixture_t f;
    for(unsigned i=0;i<5;++i){
        f=initialized(0);settle(&f);arm(&f,1);motion_request_t req={MOTION_INTENT_FORWARD,1,100};
        if(i==0)req.intent=(motion_intent_t)99;
        if(i==1)req.duration_ms=0;
        if(i==2)req.duration_ms=4001;
        if(i==3)req.request_id=0;
        CHECK(!motion_start(&f.m,i==4?NULL:&req,&f.in));CHECK(!f.m.output.drive_permit);
    }
    f=initialized(UINT32_MAX-230u);settle(&f);arm(&f,UINT32_MAX);start(&f,MOTION_INTENT_FORWARD,UINT32_MAX,40);
    for(unsigned i=0;i<4;++i)advance(&f,10,0,0,0,0);
    CHECK(!f.m.output.drive_permit && f.m.output.pending_result==MOTION_REASON_TIMEOUT);
    settle(&f);CHECK(motion_reset_fault(&f.m,&f.in));settle(&f);arm(&f,1);start(&f,MOTION_INTENT_BACKWARD,1,100);
    CHECK(f.m.output.run_generation==2);
    f=initialized(0);settle(&f);arm(&f,1);f.m.output.run_generation=UINT32_MAX;
    motion_request_t req={MOTION_INTENT_FORWARD,1,100};CHECK(!motion_start(&f.m,&req,&f.in));CHECK(f.m.output.reason==MOTION_REASON_SEQUENCE);
}
static void gen9_replay(void)
{
    CASE("SYNTHETIC gen9-like right-A nonmovement, left-B response, faults0 input");
    fixture_t f=running(MOTION_INTENT_FORWARD);
    for(unsigned i=0;i<399;++i){advance(&f,10,0,7,0,30);CHECK(f.m.output.drive_permit);}
    advance(&f,10,0,7,0,30);CHECK(!f.m.output.drive_permit && f.m.output.pending_result==MOTION_REASON_TIMEOUT);
    settle(&f);CHECK(f.m.output.reason==MOTION_REASON_TIMEOUT && f.m.output.state==MOTION_FAULT);
    CHECK(f.r==0 && f.l==2800); /* No claim of early no-motion detection or root cause. */
}
static void late_restrictions(void)
{
    CASE("STOP/revoke/invalid during completion, backward coast and corrupt state fail closed");
    for(unsigned mode=0;mode<4;++mode){
        fixture_t f=running(MOTION_INTENT_TURN_LEFT);
        advance(&f,10,1401,-1401,30,-30);CHECK(f.m.output.pending_result==MOTION_REASON_COMPLETED);
        if(mode==0)f.in.stop=true;
        if(mode==1)f.in.authorized=false;
        if(mode==2)f.in.right_speed.valid=0;
        if(mode==3)advance(&f,10,-100,100,-10,10);
        motion_step(&f.m,&f.in,NULL);CHECK(!f.m.output.drive_permit);
        settle(&f);CHECK(f.m.output.reason!=MOTION_REASON_COMPLETED);
        CHECK(f.m.output.state==MOTION_FAULT || f.m.output.reason==MOTION_REASON_STOPPED);
    }
    fixture_t f=running(MOTION_INTENT_FORWARD);f.m.output.state=(motion_state_t)99;
    motion_step(&f.m,&f.in,NULL);CHECK(f.m.output.state==MOTION_FAULT && !f.m.output.drive_permit);
}
static void asymmetric_pivot(void)
{
    CASE("asymmetric geometry and configurable100percent per-wheel contribution");
    fixture_t f=initialized(0);dd_geometry_t g={.04,.06,.16,1000,2000};
    motion_config_t c=motion_defaults(&g);c.minimum_pivot_fraction=1.0;
    CHECK(motion_init(&f.m,&c));motion_step(&f.m,&f.in,NULL);settle(&f);arm(&f,1);
    start(&f,MOTION_INTENT_TURN_LEFT,1,4000);
    NEAR(f.m.output.targets.right_rpm,30);NEAR(f.m.output.targets.left_rpm,-20);
    advance(&f,10,1001,-1334,30,-20);CHECK(f.m.output.pending_result==MOTION_REASON_COMPLETED);
    settle(&f);CHECK(f.m.output.state==MOTION_DISABLED && f.m.output.final_heading_valid);
}
static void pi_contract(void)
{
    CASE("existing PI integration contract, normalized speed sign+1, lifecycle generation");
    fixture_t f=initialized(0);wheel_speed_config_t sc=wheel_speed_defaults();sc.right_a.direction_sign=sc.left_b.direction_sign=1;
    wheel_speed_t speed;CHECK(wheel_speed_init(&speed,&sc));pi_speed_t p[2];pi_speed_config_t pc={4,10,200,100};
    CHECK(pi_speed_init(&p[0],&pc));CHECK(pi_speed_init(&p[1],&pc));
    settle(&f);arm(&f,1);start(&f,MOTION_INTENT_TURN_LEFT,1,4000);
    CHECK(pi_speed_enable(&p[0],1)==PI_ENABLED);CHECK(pi_speed_enable(&p[1],-1)==PI_ENABLED);
    for(uint32_t i=0;i<=12;++i){
        encoder_speed_sample_t a={-(int64_t)i*7,-7,i*10u,i,1,0,0},b={-(int64_t)i*7,-7,i*10u,i,1,0,0};wheel_feedback_t normalized;
        CHECK(wheel_feedback_normalize(&a,&b,1,&normalized));
        wheel_speed_update(&speed,&normalized.right_a,&normalized.left_b);
        wheel_speed_result_t s;wheel_speed_get(&speed,i*10u,&s);
        if(i>=10 && (i%2u)==0){
            pi_speed_feedback_t rf={s.right_a.rpm,s.right_a.valid,s.right_a.fresh},lf={s.left_b.rpm,s.left_b.valid,s.left_b.fresh};
            CHECK(pi_speed_update(&p[0],f.m.output.targets.right_rpm,&rf,20)==PI_OK);
            CHECK(pi_speed_update(&p[1],f.m.output.targets.left_rpm,&lf,20)==PI_OK);
        }
    }
    motion_stop(&f.m,f.in.now_ms);CHECK(f.m.output.require_pi_stop && !f.m.output.drive_permit);
    pi_speed_stop(&p[0]);pi_speed_stop(&p[1]);CHECK(!p[0].result.enabled && !p[1].result.enabled);
    CHECK(p[0].config.kp==4 && p[0].config.ki==10 && p[0].config.max_duty_permille==200);
}
int main(void){lifecycle();pivots();pivot_failure();restrictions();faults_and_recovery();boundary();gen9_replay();late_restrictions();asymmetric_pivot();pi_contract();report("motion_controller");return 0;}
