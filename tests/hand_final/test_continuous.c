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
static void initialized(fixture_t *f,uint32_t at,uint8_t command)
{
    *f=(fixture_t){.allow=true,.now=at};icr_init(&f->r,100);
    f->feedback.right_speed.sample_count=at/10u+1u;
    b2_io_t io={f,io_off,io_begin,io_apply,io_now};dd_geometry_t g={.043,.043,.120,1400,1400};
    CHECK(b2_init(&f->b,&g,&io));
    for(unsigned i=0;i<32;++i)demo_step(f,0,0,0,ICR_VALID,true);
    CHECK(f->r.state==ICR_READY && !f->b.faults);start(f,command);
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
 fixture_t f;initialized(&f,0,1);uint32_t generation=f.b.generation,start_at=f.now;
 hand_run(&f,3500);CHECK(f.b.active && f.enabled && f.b.motion.output.drive_permit && f.r.authorized && f.b.starts==1 && f.b.generation==generation);
 CHECK((uint32_t)(f.now-start_at)==35000 && f.b.motion.continuous_hand);
 send(&f,0,ICR_VALID);CHECK(!f.output && !f.b.active && !f.r.authorized);
 for(unsigned i=0;i<30;++i){demo_step(&f,0,0,1,7,true);}
 CHECK(f.b.starts==1 && !f.output);
 initialized(&f,UINT32_MAX-1000u,1);hand_run(&f,3500);CHECK(f.b.starts==1 && f.b.active);
 uint32_t at=f.now;for(unsigned i=0;i<16;++i)demo_step(&f,7,7,1,7,false);
 CHECK(f.now-at==160 && !f.output && f.r.comm_hold && !f.r.authorized);
 for(unsigned i=0;i<30;++i){demo_step(&f,0,0,1,7,true);}
 CHECK(f.b.starts==1 && !f.output);
 initialized(&f,0,1);hand_run(&f,3500);icr_fault(&f.r,ICR_TRANSPORT);b2_restrict(&f.b,&f.r,f.now);CHECK(!f.output && !f.b.active);
 initialized(&f,0,2);for(unsigned i=0;i<3500;++i){demo_step(&f,-7,-7,2,7,true);}
 CHECK(f.b.active && f.r.authorized && f.b.starts==1 && f.b.motion.continuous_hand);
 send(&f,0,ICR_VALID);CHECK(!f.output && !f.b.active);
 initialized(&f,0,1);hand_run(&f,3500);send(&f,0,0);CHECK(!f.output && !f.r.authorized);
 initialized(&f,0,1);hand_run(&f,3500);f.feedback.right_speed.valid=0;
 b2_step(&f.b,&f.r,&f.feedback,f.now);CHECK(f.r.fault==ICR_MOTION && !f.output);
 for(uint8_t c=1;c<=2;++c){voice_begin(&f,c);CHECK(!f.b.motion.continuous_hand);for(unsigned i=0;i<400;++i)voice_step(&f,c==1?7:-7,c==1?7:-7);expired(&f);}
 for(uint8_t c=3;c<=4;++c){voice_begin(&f,c);CHECK(!f.b.motion.continuous_hand && f.b.motion.turn_sign==(c==3?1:-1));}
 puts("PASS HAND continuous35s/wrap/release/loss/no-restart/fault; VOICE4s and turn scope retained");return 0;
}
