/* Approved HAND30/VOICE4 B2 demo policy, real core/Motion/Monitor/PI, fake IO. */
#define main retained_backend_main
#include "../icr_motion/test_motion.c"
#undef main

static void demo_step(fixture_t *f,int32_t a,int32_t b,uint8_t command,uint8_t flags,bool transmit)
{
    uint32_t id=f->feedback.right_speed.sample_count+1u;
    f->now+=10;sample(f,a,b);
    f->feedback.feedback.right_a.sample_count=f->feedback.feedback.left_b.sample_count=id;
    f->feedback.right_speed.sample_count=f->feedback.left_speed.sample_count=id;
    if(transmit && id%2u==0u) {
        icr_packet_t p=packet(f,command,flags);(void)icr_receive(&f->r,&p,f->now);
        b2_restrict(&f->b,&f->r,f->now);
    }
    b2_step(&f->b,&f->r,&f->feedback,f->now);
}
static void initialized(fixture_t *f,uint32_t at)
{
    *f=(fixture_t){.allow=true,.now=at};icr_init(&f->r,100);
    f->feedback.right_speed.sample_count=at/10u+1u;
    b2_io_t io={f,io_off,io_begin,io_apply,io_now};dd_geometry_t g={.043,.043,.120,1400,1400};
    CHECK(b2_init(&f->b,&g,&io));
    for(unsigned i=0;i<32;++i)demo_step(f,0,0,0,ICR_VALID,true);
    CHECK(f->r.state==ICR_READY && !f->b.faults);start(f,1);
}
static void hand_run(fixture_t *f,unsigned steps)
{for(unsigned i=0;i<steps;++i)demo_step(f,7,7,1,7,true);}
static void expired(fixture_t *f)
{
    CHECK(!f->r.authorized && !f->output && !f->b.active && !f->b.faults && !f->r.fault);
    CHECK(f->b.motion.output.pending_result==MOTION_REASON_TIMEOUT);
    CHECK(!f->b.startup_assist_a && f->b.pi[0].result.enabled==0 && f->b.pi[1].result.enabled==0);
}
static void voice_begin(fixture_t *f,uint8_t command)
{
    init(f,true);
    icr_packet_t p={.type=ICR_MODE,.source=ICR_BRIDGE,.bridge=33,
        .session=f->r.session,.beacon=f->now,.seq=1,.command=ICR_VOICE};
    CHECK(icr_voice_receive(&f->r,&p,true,f->now).flags==ICR_R_MODE);
    p=(icr_packet_t){.type=ICR_VOICE_REQUEST,.source=ICR_VOICE,.bridge=33,.hand=99,
        .session=f->r.session,.beacon=f->now,.seq=++f->seq,.flags=ICR_V_OPEN};
    CHECK(icr_voice_receive(&f->r,&p,true,f->now).flags==ICR_R_AUTHORIZED);
    p.seq=++f->seq;p.flags=ICR_V_START;p.intent=p.seq;p.command=command;
    CHECK(icr_voice_receive(&f->r,&p,true,f->now).flags==ICR_R_ACCEPTED);
    sample(f,0,0);b2_step(&f->b,&f->r,&f->feedback,f->now);CHECK(f->b.active);
}
static void voice_step(fixture_t *f,int32_t a,int32_t b)
{
    f->now+=10;sample(f,a,b);
    if(f->r.authorized && f->now%20u==0u){
        icr_packet_t p={.type=ICR_VOICE_REQUEST,.source=ICR_VOICE,.bridge=33,.hand=99,
            .session=f->r.session,.beacon=f->now,.seq=++f->seq,.intent=f->r.voice_active,
            .flags=ICR_V_KEEP,.command=f->r.command};
        CHECK(icr_voice_receive(&f->r,&p,false,f->now).flags==ICR_R_CONTINUING);
    }
    b2_step(&f->b,&f->r,&f->feedback,f->now);
}
int main(void)
{
    fixture_t f;
    CASE("HAND exactly30s fixed authorization, no refresh renewal");
    initialized(&f,0);uint32_t t=f.now,deadline=f.b.input.authorization_deadline_ms;
    CHECK(f.b.motion.duration_ms==30000 && deadline==t+31000 && f.b.budget_deadline==t+30000);
    hand_run(&f,2999);CHECK(f.r.authorized && !f.r.fault && f.b.motion.start_ms==t);
    CHECK(f.b.input.authorization_deadline_ms==deadline && f.b.starts==1);
    hand_run(&f,1);expired(&f);CHECK(f.b.motion.stop_ms-t==30000);

    CASE("held deadman after expiry cannot restart; fresh release/press can");
    for(unsigned i=0;i<40;++i)demo_step(&f,0,0,1,7,true);
    CHECK(f.b.starts==1 && !f.r.authorized && !f.r.fault && !f.b.faults);
    CHECK(f.b.motion.output.state==MOTION_DISABLED);
    for(unsigned i=0;i<25;++i)demo_step(&f,0,0,0,ICR_VALID,true);
    start(&f,2);CHECK(f.b.starts==2 && f.b.motion.duration_ms==30000 && f.b.budget_deadline==f.now+30000);

    CASE("deadman release and Neutral stop well before30s");
    for(unsigned mode=0;mode<2;++mode){
        initialized(&f,0);hand_run(&f,20);
        send(&f,0,mode==0?ICR_VALID:7);
        CHECK(!f.r.authorized && !f.output && !f.b.active);
        for(unsigned i=0;i<25;++i)demo_step(&f,0,0,1,7,true);
        CHECK(f.b.starts==1 && !f.r.authorized && !f.r.fault);
    }

    CASE("direction transition stationary gate retains original per-intent budget");
    initialized(&f,0);hand_run(&f,100);deadline=f.b.budget_deadline;
    send(&f,2,7);CHECK(!f.output && !f.b.active);
    for(unsigned i=0;i<19;++i)demo_step(&f,0,0,2,7,true);
    CHECK(f.b.starts==1 && !f.output);
    for(unsigned i=0;i<5 && !f.b.active;++i)demo_step(&f,0,0,2,7,true);
    CHECK(f.b.starts==2 && f.b.active && f.b.budget_deadline==deadline);
    CHECK(f.b.input.authorization_deadline_ms==deadline+1000u);
    CHECK(f.b.motion.start_ms+f.b.motion.duration_ms==deadline);

    CASE("30s cap wraps uint32 clocks safely");
    initialized(&f,UINT32_MAX-2000u);t=f.now;
    hand_run(&f,3000);expired(&f);CHECK((uint32_t)(f.b.motion.stop_ms-t)==30000);

    CASE("VOICE F/B remain4s, normal terminal after settle and fresh new intent");
    for(uint8_t c=1;c<=2;++c){
        voice_begin(&f,c);t=f.now;CHECK(f.b.motion.duration_ms==4000 && f.b.input.authorization_deadline_ms==t+5000);
        for(unsigned i=0;i<400;++i)voice_step(&f,c==1?7:-7,c==1?7:-7);
        expired(&f);CHECK(f.r.voice_outcome==ICR_R_LIMIT && f.b.motion.stop_ms-t==4000);
        for(unsigned i=0;i<30;++i)voice_step(&f,0,0);
        CHECK(f.b.motion.output.state==MOTION_DISABLED && !f.r.fault && !f.b.faults);
    }

    CASE("VOICE turn90 retained, incomplete turn timeout remains fault");
    for(uint8_t c=3;c<=4;++c){
        voice_begin(&f,c);CHECK(f.b.motion.duration_ms==4000 && !f.b.motion.normal_duration_end);
        CHECK(f.b.motion.turn_sign==(c==3?1:-1));
        for(unsigned i=0;i<400;++i){
            int32_t delta=i<10?2:1;
            voice_step(&f,c==3?delta:-delta,c==3?-delta:delta);
        }
        CHECK(!f.r.authorized && !f.output && !f.b.motion.output.turn_crossed);
        for(unsigned i=0;i<30;++i)voice_step(&f,0,0);
        CHECK(f.r.fault==ICR_MOTION && f.b.first.motion_reason==MOTION_REASON_TIMEOUT);
    }

    CASE("Motor Monitor running fault at exact duration wins over normal expiry");
    initialized(&f,0);t=f.now;hand_run(&f,2979);
    for(unsigned i=0;i<21;++i)demo_step(&f,0,7,1,7,true);
    CHECK(f.r.fault==ICR_MOTION && f.b.first.origin==B2_MONITOR);
    CHECK(f.b.first.tick-t==30000 && f.b.first.monitor_reason==MM_RUNNING_NO_MOTION);
    CHECK(!f.output);

    CASE("invalid feedback at expiry remains a real fault");
    initialized(&f,0);hand_run(&f,2999);f.now+=10;sample(&f,7,7);
    f.feedback.right_speed.valid=0;b2_step(&f.b,&f.r,&f.feedback,f.now);
    CHECK(f.r.fault==ICR_MOTION && f.b.first.origin==B2_MOTION && !f.output);

    CASE("communication loss at cap is revocation, not a normal LIMIT substitute");
    initialized(&f,0);hand_run(&f,2984);t=f.now;
    for(unsigned i=0;i<16;++i)demo_step(&f,7,7,1,7,false);
    CHECK(f.now-t==160 && !f.r.authorized && f.r.comm_hold && f.r.comm_soft && !f.output);
    CHECK(f.b.motion.output.pending_result!=MOTION_REASON_TIMEOUT);

    CASE("hard transport fault at expiry retains its first cause");
    initialized(&f,0);hand_run(&f,2999);icr_fault(&f.r,ICR_TRANSPORT);
    demo_step(&f,7,7,1,7,false);CHECK(f.r.fault==ICR_TRANSPORT && !f.output && !f.r.authorized);

    CASE("settle failure after normal duration still latches");
    initialized(&f,0);hand_run(&f,3000);expired(&f);
    for(unsigned i=0;i<100;++i)demo_step(&f,7,7,1,7,true);
    CHECK(f.r.fault==ICR_MOTION && f.b.first.origin==B2_MOTION);
    CHECK(f.b.first.motion_reason==MOTION_REASON_SETTLE_TIMEOUT && !f.output);
    printf("PASS demo HAND30/VOICE4: %u cases/%u checks; host only\n",cases,checks);return 0;
}
