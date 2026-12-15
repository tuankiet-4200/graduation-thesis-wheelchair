/* Real portable authority/Motion/Monitor/PI, only acquired feedback/IO modeled. */
#define main retained_motion_main
#include "../icr_motion/test_motion.c"
#undef main
static void vstep(fixture_t *f,int32_t a,int32_t b,bool transmit)
{
    uint32_t id=f->feedback.right_speed.sample_count+1u;f->now+=10;sample(f,a,b);
    f->feedback.feedback.right_a.sample_count=f->feedback.feedback.left_b.sample_count=id;
    f->feedback.right_speed.sample_count=f->feedback.left_speed.sample_count=id;
    if(transmit && id%2u==0u){icr_packet_t p=packet(f,1,7);(void)icr_receive(&f->r,&p,f->now);b2_restrict(&f->b,&f->r,f->now);}
    b2_step(&f->b,&f->r,&f->feedback,f->now);
}
static void begun(fixture_t *f){init(f,true);start(f,1);CHECK(f->r.hand_control && f->b.motion.duration_ms==30000);}
static void running(fixture_t *f,unsigned count){for(unsigned i=0;i<count;++i)vstep(f,7,7,true);}
int main(void)
{
    fixture_t f;
    CASE("normal30s expiry retires control; held Neutral cannot reauthorize");
    begun(&f);uint32_t t=f.now;running(&f,3000);
    CHECK(f.b.motion.stop_ms-t==30000 && f.b.motion.output.pending_result==MOTION_REASON_TIMEOUT);
    CHECK(!f.output && !f.r.authorized && !f.r.hand_control && !f.b.faults);
    for(unsigned i=0;i<40;++i)vstep(&f,0,0,true);
    CHECK(!f.b.faults && f.b.motion.output.state==MOTION_DISABLED && f.b.starts==1);
    CASE("running Monitor fault exactly at cap retains first cause");
    begun(&f);t=f.now;running(&f,2979);
    for(unsigned i=0;i<21;++i)vstep(&f,0,7,true);
    CHECK(f.r.fault==ICR_MOTION && f.b.first.origin==B2_MONITOR && f.b.first.tick-t==30000);
    CHECK(f.b.first.monitor_reason==MM_RUNNING_NO_MOTION && !f.output && !f.r.hand_control);
    CASE("feedback fault at cap is not normal expiry");
    begun(&f);running(&f,2999);f.now+=10;sample(&f,7,7);f.feedback.right_speed.valid=0;
    b2_step(&f.b,&f.r,&f.feedback,f.now);CHECK(f.r.fault==ICR_MOTION && f.b.first.origin==B2_MOTION && !f.output);
    CASE("settle fault after normal expiry remains latched");
    begun(&f);running(&f,3000);running(&f,100);
    CHECK(f.r.fault==ICR_MOTION && f.b.first.motion_reason==MOTION_REASON_SETTLE_TIMEOUT && !f.output);
    CASE("communication loss near cap revokes and cannot be relabeled normal completion");
    begun(&f);running(&f,2984);
    for(unsigned i=0;i<16;++i)vstep(&f,7,7,false);
    CHECK(!f.r.authorized && !f.r.hand_control && f.r.comm_hold && !f.output);
    CHECK(f.b.motion.output.pending_result!=MOTION_REASON_TIMEOUT);
    CASE("hard fault before cap remains hard");
    begun(&f);running(&f,2999);icr_fault(&f.r,ICR_TRANSPORT);vstep(&f,7,7,true);
    CHECK(f.r.fault==ICR_TRANSPORT && !f.output && !f.r.hand_control);
    printf("PASS HAND V2 actual cap/fault priority: %u cases/%u checks\n",cases,checks);return 0;
}
