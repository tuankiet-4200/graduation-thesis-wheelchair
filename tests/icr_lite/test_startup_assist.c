/* Production B2/PI/Monitor/core, real source selection; IO/encoder are fake. */
#define main retained_backend_main
#include "../icr_motion/test_motion.c"
#undef main
#include <math.h>

static void voice_begin(fixture_t *f,uint8_t command)
{
    init(f,true);
    icr_packet_t p={.type=ICR_MODE,.source=ICR_BRIDGE,.bridge=33,
        .session=f->r.session,.beacon=f->now,.seq=1,.command=ICR_VOICE};
    CHECK(icr_voice_receive(&f->r,&p,true,f->now).flags==ICR_R_MODE);
    b2_restrict(&f->b,&f->r,f->now);
    p=(icr_packet_t){.type=ICR_VOICE_REQUEST,.source=ICR_VOICE,.bridge=33,.hand=99,
        .session=f->r.session,.beacon=f->now,.seq=++f->seq,.flags=ICR_V_OPEN};
    CHECK(icr_voice_receive(&f->r,&p,true,f->now).flags==ICR_R_AUTHORIZED);
    p.seq=++f->seq;p.flags=ICR_V_START;p.intent=p.seq;p.command=command;
    CHECK(icr_voice_receive(&f->r,&p,true,f->now).flags==ICR_R_ACCEPTED);
    sample(f,0,0);b2_step(&f->b,&f->r,&f->feedback,f->now);
    CHECK(f->b.active && f->b.starts==1 && f->apply_calls==0);
}
static void voice_step(fixture_t *f,int32_t a,int32_t b,bool keep)
{
    f->now+=10;sample(f,a,b);
    if(keep && f->now%20u==0u) {
        icr_packet_t p={.type=ICR_VOICE_REQUEST,.source=ICR_VOICE,.bridge=33,.hand=99,
            .session=f->r.session,.beacon=f->now,.seq=++f->seq,.flags=ICR_V_KEEP,
            .intent=f->r.voice_active,.command=f->r.command};
        CHECK(icr_voice_receive(&f->r,&p,false,f->now).flags==ICR_R_CONTINUING);
    }
    b2_step(&f->b,&f->r,&f->feedback,f->now);
}
static void safe(const fixture_t *f)
{
    CHECK(!f->output && !f->b.startup_assist_a);
    CHECK(!f->b.pi[0].result.enabled && !f->b.pi[1].result.enabled);
    CHECK(f->applied[0]==0 && f->applied[1]==0);
}
int main(void)
{
    fixture_t f;
    CASE("first permitted20ms cycle, right only, integral held, genuine left PI");
    voice_begin(&f,1);CHECK(f.b.startup_assist_a);
    voice_step(&f,0,0,true);CHECK(f.apply_calls==0);
    voice_step(&f,0,0,true);
    CHECK(f.applied[0]==200 && f.applied[1]==126);
    CHECK(f.b.pi[0].result.integral_permille==0 && f.b.pi[0].result.integration_blocked);
    CHECK(fabsf(f.b.pi[1].result.integral_permille-6)<.0001f && f.b.pi[1].result.signed_duty_permille==126);
    CHECK(f.b.pi_enables==2 && f.b.generation==1);

    CASE("Monitor confirmation consumes assist early; independent A dt and B cadence");
    voice_begin(&f,1);
    pi_speed_t left;pi_speed_config_t cfg={4,10,200,100};CHECK(pi_speed_init(&left,&cfg));
    CHECK(pi_speed_enable(&left,1)==PI_ENABLED);
    for(unsigned i=1;i<=12;++i) {
        voice_step(&f,2,2,true);
        if(i%2u==0u) {
            pi_speed_feedback_t fb={f.feedback.left_speed.rpm,1,1};
            CHECK(pi_speed_update(&left,30,&fb,20)==PI_OK);
        }
        CHECK(f.b.pi[1].result.signed_duty_permille==left.result.signed_duty_permille);
        CHECK(f.b.pi[1].result.integral_permille==left.result.integral_permille);
        if(i<=6)CHECK(f.b.startup_assist_a && f.b.pi[0].result.integral_permille==0);
        if(i==7) {
            CHECK((f.b.monitor.output.confirmed_mask&MM_WHEEL_A)!=0u);
            CHECK(!f.b.startup_assist_a && f.applied[0]<200);
            CHECK(f.b.pi[0].result.elapsed_ms==10);
            CHECK(f.b.pi[0].result.integral_permille>2 && f.b.pi[0].result.integral_permille<3);
        }
        if(i==8)CHECK(f.b.pi[0].result.elapsed_ms==10); /* no double time credit */
    }
    CHECK(!f.b.startup_assist_a && f.b.starts==1 && f.b.pi_enables==2);

    CASE("valid A target-speed exit before Monitor confirmation and before next PI cycle");
    voice_begin(&f,1);voice_step(&f,0,0,true);voice_step(&f,0,0,true);
    int32_t previous_left=f.applied[1];uint32_t left_time=f.b.last_control;
    voice_step(&f,7,0,true);
    CHECK(f.feedback.right_speed.rpm==30 && !(f.b.monitor.output.confirmed_mask&MM_WHEEL_A));
    CHECK(!f.b.startup_assist_a && f.applied[0]==0);
    CHECK(f.applied[1]==previous_left && f.b.last_control==left_time);
    CHECK(f.b.pi[0].result.integral_permille==0);
    voice_step(&f,1,0,true);CHECK(!f.b.startup_assist_a && f.applied[0]<200);
    CHECK(f.b.pi[0].result.elapsed_ms==10);

    CASE("overshoot releases boost immediately, no residual integral or rearm");
    voice_begin(&f,1);voice_step(&f,0,0,true);voice_step(&f,0,0,true);
    voice_step(&f,8,0,true);CHECK(!f.b.startup_assist_a && f.applied[0]==0);
    CHECK(f.b.pi[0].result.integral_permille==0);
    for(unsigned i=0;i<5;++i)voice_step(&f,1,2,true);
    CHECK(!f.b.startup_assist_a && f.b.starts==1);

    CASE("same-clock target exit recomputes P without inventing elapsed time");
    voice_begin(&f,1);voice_step(&f,0,0,true);
    f.late_ms=10;voice_step(&f,0,0,true);CHECK(f.applied[0]==200);
    f.late_ms=0;voice_step(&f,7,0,true);
    CHECK(!f.b.startup_assist_a && f.applied[0]==0 && !f.r.fault);
    CHECK(f.b.pi[0].result.elapsed_ms==0 && f.b.pi[0].result.integral_permille==0);
    pi_speed_t p;CHECK(pi_speed_init(&p,&cfg));CHECK(pi_speed_enable(&p,1)==PI_ENABLED);
    pi_speed_feedback_t fb={30,1,1};
    CHECK(pi_speed_update_hold_integral(&p,30,&fb,0)==PI_OK);
    CHECK(p.result.integral_permille==0 && p.result.signed_duty_permille==0);
    CHECK(pi_speed_update(&p,30,&fb,0)==PI_BAD_DT);

    CASE("STOP before first effort and during assist, fresh generation only rearm");
    voice_begin(&f,1);voice_step(&f,0,0,true);stop(&f);safe(&f);CHECK(!f.apply_calls);
    voice_begin(&f,1);voice_step(&f,0,0,true);voice_step(&f,0,0,true);stop(&f);safe(&f);
    uint32_t n=f.b.starts;
    for(unsigned i=0;i<25;++i)step(&f,0,0,false,0,0);
    CHECK(f.b.starts==n && !f.b.startup_assist_a);
    icr_packet_t open={.type=ICR_VOICE_REQUEST,.source=ICR_VOICE,.bridge=33,.hand=100,
        .session=f.r.session,.beacon=f.now,.seq=++f.seq,.flags=ICR_V_OPEN};
    CHECK(icr_voice_receive(&f.r,&open,true,f.now).flags==ICR_R_AUTHORIZED);
    open.seq=++f.seq;open.flags=ICR_V_START;open.intent=open.seq;open.command=1;
    CHECK(icr_voice_receive(&f.r,&open,true,f.now).flags==ICR_R_ACCEPTED);
    sample(&f,0,0);b2_step(&f.b,&f.r,&f.feedback,f.now);
    CHECK(f.b.starts==n+1 && f.b.startup_assist_a);

    CASE("source expiry, mode change and transport hard fault cancel without restart");
    voice_begin(&f,1);
    for(unsigned i=0;i<16;++i)voice_step(&f,0,0,false);
    safe(&f);CHECK(f.r.comm_hold && !f.r.authorized);
    voice_begin(&f,1);voice_step(&f,0,0,true);voice_step(&f,0,0,true);
    icr_mode(&f.r,ICR_HAND);b2_restrict(&f.b,&f.r,f.now);safe(&f);
    voice_begin(&f,1);voice_step(&f,0,0,true);voice_step(&f,0,0,true);
    icr_fault(&f.r,ICR_TRANSPORT);b2_restrict(&f.b,&f.r,f.now);safe(&f);

    CASE("driver failure, command restriction and service gap cancel assist");
    voice_begin(&f,1);f.driver_fail=true;
    voice_step(&f,0,0,true);voice_step(&f,0,0,true);safe(&f);
    CHECK(f.b.faults==B2_DRIVER);
    voice_begin(&f,1);voice_step(&f,0,0,true);voice_step(&f,0,0,true);
    f.r.command=2;b2_restrict(&f.b,&f.r,f.now);safe(&f);
    voice_begin(&f,1);f.now+=51;sample(&f,0,0);
    b2_step(&f.b,&f.r,&f.feedback,f.now);safe(&f);CHECK(f.r.fault==ICR_MOTION);

    CASE("bad/stale/NaN feedback cannot qualify target exit or produce assisted effort");
    for(unsigned kind=0;kind<3;++kind) {
        voice_begin(&f,1);voice_step(&f,0,0,true);voice_step(&f,0,0,true);
        f.now+=10;sample(&f,7,0);
        if(kind==0)f.feedback.right_speed.valid=0;
        if(kind==1){f.feedback.right_speed.timestamp_ms-=21;f.feedback.right_speed.age_ms=21;}
        if(kind==2)f.feedback.right_speed.rpm=NAN;
        b2_step(&f.b,&f.r,&f.feedback,f.now);safe(&f);CHECK(f.r.fault==ICR_MOTION);
    }

    CASE("startup still fails exactly440ms, no integral windup or rearm");
    voice_begin(&f,1);uint32_t begin=f.now;
    for(unsigned i=0;i<43;++i) {
        voice_step(&f,0,0,true);CHECK(f.b.startup_assist_a);
        CHECK(f.b.pi[0].result.integral_permille==0);
        CHECK(f.applied[0]<=200 && f.applied[1]<=200);
    }
    voice_step(&f,0,0,true);safe(&f);
    CHECK(f.b.monitor.output.reason==MM_STARTUP_FAILURE && f.b.first.tick-begin==440);
    CHECK(f.b.first.origin==B2_MONITOR && f.b.starts==1);

    CASE("clock crosses startup440 during PI: no assisted commit at deadline");
    voice_begin(&f,1);begin=f.now;
    for(unsigned i=0;i<41;++i)voice_step(&f,0,0,true);
    n=f.apply_calls;f.late_ms=20;voice_step(&f,0,0,true);safe(&f);
    CHECK(f.b.monitor.output.trip_ms-begin==440 && f.apply_calls==n);

    CASE("4second motion bound unchanged after target exit");
    voice_begin(&f,1);
    for(unsigned i=0;i<400;++i)voice_step(&f,7,7,true);
    safe(&f);CHECK(!f.r.authorized && f.b.starts==1);
    CHECK(f.b.motion.output.reason==MOTION_REASON_TIMEOUT);

    CASE("all Hand directions and other Voice directions retain normal independent PI");
    for(uint8_t c=1;c<=4;++c) {
        init(&f,true);start(&f,c);CHECK(!f.b.startup_assist_a);
        step(&f,0,0,true,c,7);step(&f,0,0,true,c,7);
        CHECK(abs(f.applied[0])==126 && abs(f.applied[1])==126);
        CHECK(fabsf(f.b.pi[0].result.integral_permille-6)<.0001f && fabsf(f.b.pi[1].result.integral_permille-6)<.0001f);
        stop(&f);safe(&f);
    }
    for(uint8_t c=2;c<=4;++c) {
        voice_begin(&f,c);CHECK(!f.b.startup_assist_a);
        voice_step(&f,0,0,true);voice_step(&f,0,0,true);
        CHECK(abs(f.applied[0])==126 && abs(f.applied[1])==126);
    }
    printf("PASS startup assist: %u cases/%u checks; fake IO only\n",cases,checks);
    return 0;
}
