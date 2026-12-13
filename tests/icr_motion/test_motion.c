#include "icr_motion.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned checks,cases;
#define CHECK(x) do { ++checks;if(!(x)) { fprintf(stderr,"FAIL line%d:%s\n",__LINE__,#x);exit(1); } } while(0)
#define CASE(s) do { ++cases;printf("CASE %s\n",s); } while(0)
typedef struct {
    b2_motion_t b;icr_runtime_t r;motion_inputs_t feedback;
    uint32_t now,seq,off_calls,begin_calls,apply_calls,late_ms;
    int64_t right,left;int32_t directions[2],applied[2];
    bool enabled,output,allow,driver_fail,transport_on_apply;
} fixture_t;
static void io_off(void *p) { fixture_t *f=p;++f->off_calls;f->enabled=false;f->output=false;f->applied[0]=f->applied[1]=0; }
static bool io_begin(void *p,int32_t a,int32_t b)
{ fixture_t *f=p;CHECK(!f->enabled);CHECK(a==1||a==-1);CHECK(b==1||b==-1);++f->begin_calls;f->directions[0]=a;f->directions[1]=b;f->enabled=true;return !f->driver_fail; }
static bool io_apply(void *p,int32_t a,int32_t b)
{
    fixture_t *f=p;CHECK(f->enabled);CHECK(f->r.authorized && !f->r.fault);
    CHECK(f->b.motion.output.drive_permit && !f->b.monitor.output.inhibit);
    CHECK(a>=-200 && a<=200 && b>=-200 && b<=200);
    CHECK(a==0 || (a>0?1:-1)==f->directions[0]);CHECK(b==0 || (b>0?1:-1)==f->directions[1]);
    if(f->transport_on_apply) { icr_fault(&f->r,ICR_TRANSPORT);io_off(f);return false; }
    ++f->apply_calls;f->applied[0]=a;f->applied[1]=b;f->output=f->allow&&(a||b);return !f->driver_fail;
}
static uint32_t io_now(void *p) { fixture_t *f=p;return f->now+f->late_ms; }
static icr_packet_t packet(fixture_t *f,uint8_t command,uint8_t flags)
{ return (icr_packet_t){.type=ICR_COMMAND,.source=ICR_HAND,.session=f->r.session,.bridge=33,.hand=44,.seq=++f->seq,.intent=(flags&ICR_ENABLE)?1u:0u,.beacon=f->now,.command=command,.flags=flags}; }
static void send(fixture_t *f,uint8_t command,uint8_t flags)
{ icr_packet_t p=packet(f,command,flags);CHECK(icr_receive(&f->r,&p,f->now));b2_restrict(&f->b,&f->r,f->now); }
static void sample(fixture_t *f,int32_t a,int32_t b)
{
    f->right+=a;f->left+=b;
    f->feedback.feedback=(wheel_feedback_t){
        .right_a={f->right,a,f->now,f->now/10u+1u,1,0,0},
        .left_b={f->left,b,f->now,f->now/10u+1u,1,0,0},.acquisition_epoch=1};
    f->feedback.right_speed=(encoder_speed_result_t){.rpm=(float)a*(60000.0f/14000.0f),.timestamp_ms=f->now,.interval_ms=100,.sample_count=f->now/10u+1u,.valid=1,.fresh=1,.status=ES_VALID};
    f->feedback.left_speed=f->feedback.right_speed;f->feedback.left_speed.rpm=(float)b*(60000.0f/14000.0f);
}
static void step(fixture_t *f,int32_t a,int32_t b,bool heartbeat,uint8_t command,uint8_t flags)
{
    f->now+=10;sample(f,a,b);
    if(heartbeat && f->now%20u==0u) send(f,command,flags);
    b2_step(&f->b,&f->r,&f->feedback,f->now);
}
static void init(fixture_t *f,bool allow)
{
    *f=(fixture_t){.allow=allow};icr_init(&f->r,100);
    b2_io_t io={f,io_off,io_begin,io_apply,io_now};dd_geometry_t g={.043,.043,.120,1400,1400};
    CHECK(b2_init(&f->b,&g,&io));
    icr_packet_t p={.type=ICR_HELLO,.source=ICR_BRIDGE,.bridge=33};CHECK(icr_receive(&f->r,&p,0));
    p=(icr_packet_t){.type=ICR_HELLO,.source=ICR_HAND,.bridge=33,.hand=44,.session=f->r.session};CHECK(icr_receive(&f->r,&p,0));
    for(unsigned i=0;i<32;++i) step(f,0,0,true,0,ICR_VALID);
    CHECK(!f->r.fault);CHECK(f->r.state==ICR_READY);CHECK(!f->enabled);
}
static void start(fixture_t *f,uint8_t command)
{
    send(f,0,7);send(f,command,7);sample(f,0,0);b2_step(&f->b,&f->r,&f->feedback,f->now);
    CHECK(f->r.authorized);CHECK(f->b.active);CHECK(f->b.motion.output.drive_permit);CHECK(f->begin_calls>0);
}
static void run(fixture_t *f,unsigned n,uint8_t command)
{
    for(unsigned i=0;i<n;++i) {
        int32_t a=f->directions[0]*5,b=f->directions[1]*5;
        step(f,a,b,true,command,7);
    }
}
static void stop(fixture_t *f)
{
    icr_packet_t p={.type=ICR_STOP,.source=ICR_HAND};CHECK(icr_receive(&f->r,&p,f->now));
    b2_restrict(&f->b,&f->r,f->now);CHECK(!f->enabled && !f->output);CHECK(!f->b.active);
    CHECK(!f->b.pi[0].result.enabled && !f->b.pi[1].result.enabled);
}
int main(void)
{
    fixture_t f;
    CASE("safe boot and deterministic four direction signs");
    const int signs[4][2]={{1,1},{-1,-1},{1,-1},{-1,1}};
    for(uint8_t c=1;c<=4;++c) {
        init(&f,false);CHECK(!f.b.starts && !f.apply_calls);start(&f,c);
        CHECK(f.directions[0]==signs[c-1][0] && f.directions[1]==signs[c-1][1]);
        run(&f,20,c);CHECK(!f.output);CHECK(f.apply_calls>0);CHECK(f.b.pi_enables==2);stop(&f);
    }
    CASE("refresh preserves startup PI monitor odometry and request generation");
    init(&f,true);start(&f,1);uint32_t begun=f.b.motion.start_ms,mmstart=f.b.monitor.output.start_ms;
    run(&f,30,1);CHECK(f.output);CHECK(f.b.starts==1 && f.b.request==1 && f.b.generation==1);
    CHECK(f.begin_calls==1 && f.b.pi_enables==2 && f.b.motion.output.run_generation==1);
    CHECK(f.b.motion.start_ms==begun && f.b.monitor.output.start_ms==mmstart);
    CHECK(f.b.refreshes>=14 && f.b.monitor.output.state==MM_RUNNING);
    CHECK(f.b.pi[0].result.integral_permille>=0);CHECK(f.b.pi[0].config.kp==4 && f.b.pi[0].config.ki==10);
    CASE("direction change synchronously off then stationary dwell new request");
    send(&f,4,7);b2_step(&f.b,&f.r,&f.feedback,f.now);
    CHECK(!f.output && !f.enabled);CHECK(f.b.motion.output.state==MOTION_STOPPING);
    uint32_t oldgen=f.b.motion.output.run_generation;
    for(unsigned i=0;i<19;++i) { step(&f,0,0,true,4,7);CHECK(!f.output);CHECK(f.b.motion.output.run_generation==oldgen); }
    for(unsigned i=0;i<5 && !f.b.active;++i) step(&f,0,0,true,4,7);
    CHECK(f.b.active && f.b.motion.output.run_generation==oldgen+1);CHECK(f.b.changes==1);
    CHECK(f.b.pi_enables==4 && f.directions[0]==-1 && f.directions[1]==1);run(&f,10,4);
    CASE("explicit repeated STOP never extends settling or restarts");
    stop(&f);uint32_t stop_ms=f.b.motion.stop_ms;stop(&f);CHECK(f.b.motion.stop_ms==stop_ms);
    uint32_t starts=f.b.starts;
    for(unsigned i=0;i<30;++i)step(&f,0,0,true,0,ICR_VALID);
    CHECK(f.b.starts==starts && !f.output && !f.r.authorized);
    CASE("deadman disable and INVALID revoke synchronously");
    init(&f,true);start(&f,1);run(&f,5,1);send(&f,0,ICR_VALID);CHECK(!f.output && !f.b.active && !f.r.authorized);
    init(&f,true);start(&f,1);run(&f,5,1);send(&f,0,0);CHECK(!f.output && !f.b.active && !f.r.fault);
    CASE("genuine silence source beacon expiry and duplicate stale rejection");
    init(&f,true);start(&f,1);run(&f,10,1);icr_packet_t stale=packet(&f,1,7);
    CHECK(icr_receive(&f.r,&stale,f.now));CHECK(!icr_receive(&f.r,&stale,f.now));
    for(unsigned i=0;i<16;++i)step(&f,7,7,false,0,0);
    CHECK((ICR_LITE?(!f.r.fault && f.r.comm_hold):f.r.fault==ICR_LINK_TIMEOUT) && !f.output && !f.b.active);
    CHECK(!icr_receive(&f.r,&stale,f.now));CHECK(!f.r.authorized);
    CASE("held reconnect cannot produce intent or START");
    init(&f,true);icr_packet_t p=packet(&f,1,7);p.session--;CHECK(!icr_receive(&f.r,&p,f.now));
    CHECK(!f.r.authorized && !f.b.starts);stop(&f);
    p=packet(&f,1,7);CHECK(!icr_receive(&f.r,&p,f.now));CHECK(!f.r.authorized);
    CASE("motion feedback fault propagates to ICR and explicit recovery cannot resume");
    init(&f,true);start(&f,1);f.feedback.feedback.right_a.valid=0;
    b2_step(&f.b,&f.r,&f.feedback,f.now);CHECK(f.r.fault==ICR_MOTION && !f.enabled);
    for(unsigned i=0;i<35;++i)step(&f,0,0,true,0,ICR_VALID);
    CHECK(!b2_recover(&f.b,&f.r,false,true,f.now));CHECK(b2_recover(&f.b,&f.r,true,true,f.now));
    CHECK(!f.r.authorized && !f.b.active && !f.output);uint32_t n=f.b.starts;
    for(unsigned i=0;i<25;++i)step(&f,0,0,true,0,ICR_VALID);
    CHECK(f.b.starts==n);
    start(&f,1);CHECK(f.b.starts==n+1);
    CASE("zero encoder startup fault remains exactly440ms despite refresh");
    init(&f,true);start(&f,1);uint32_t t=f.b.monitor.output.start_ms;
    for(unsigned i=0;i<43;++i)step(&f,0,0,true,1,7);
    CHECK(!f.r.fault && f.b.monitor.output.start_ms==t);step(&f,0,0,true,1,7);
    CHECK(f.b.monitor.output.reason==MM_STARTUP_FAILURE && f.b.monitor.output.trip_ms-t==440);
    CHECK(f.r.fault==ICR_MOTION && !f.output && !f.b.active && f.begin_calls==1);
    for(unsigned i=0;i<25;++i)step(&f,0,0,true,0,ICR_VALID);
    CHECK(b2_recover(&f.b,&f.r,true,true,f.now));CHECK(!f.r.authorized && !f.b.faults);
    CASE("deadline crossing during PI computation prevents apply");
    init(&f,true);start(&f,1);f.late_ms=200;
    step(&f,7,7,true,1,7);step(&f,7,7,true,1,7);
    CHECK((ICR_LITE?(!f.r.fault && f.r.comm_hold):f.r.fault==ICR_LINK_TIMEOUT) && !f.apply_calls && !f.output);
    CASE("commit guard transport revoke retains cause not driver failure");
    init(&f,true);start(&f,1);f.transport_on_apply=true;
    run(&f,2,1);CHECK(f.r.fault==ICR_TRANSPORT && !f.b.faults && !f.output && !f.b.active);
    CASE("driver failure reset-only and exhaustion fail closed");
    init(&f,true);f.driver_fail=true;send(&f,0,7);send(&f,1,7);sample(&f,0,0);
    b2_step(&f.b,&f.r,&f.feedback,f.now);CHECK(f.b.faults&B2_DRIVER);CHECK(!f.enabled);
    CHECK(!b2_recover(&f.b,&f.r,true,true,f.now));
    init(&f,true);f.b.generation=UINT32_MAX;send(&f,0,7);send(&f,1,7);sample(&f,0,0);
    b2_step(&f.b,&f.r,&f.feedback,f.now);CHECK(f.b.faults&B2_SEQUENCE);CHECK(!f.enabled);
    CASE("bounded run completion never rolls into a new run on periodic refresh");
    init(&f,true);start(&f,1);for(unsigned i=0;i<400;++i)step(&f,7,7,true,1,7);
    CHECK(!f.r.authorized && !f.output && f.b.starts==1 && f.b.motion.start_ms==320);
    CHECK(f.b.motion.output.reason==MOTION_REASON_TIMEOUT);
    printf("PASS B2: %u cases/%u checks; no hardware\n",cases,checks);return 0;
}
