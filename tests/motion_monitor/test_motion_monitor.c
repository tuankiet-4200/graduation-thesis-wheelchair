#include "motion_monitor.h"
#include <float.h>
#include <inttypes.h>
#include <limits.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned checks,cases;
#define CHECK(x) do { ++checks; if (!(x)) { fprintf(stderr,"FAIL %s:%d: %s\n",__FILE__,__LINE__,#x); exit(1); } } while (0)
#define CASE(s) do { ++cases; puts(s); } while (0)
typedef struct { mm_t m; mm_input_t in; mm_output_t out; } fixture_t;
static fixture_t fixture(float r,float l,uint32_t now)
{
    fixture_t f={0}; mm_config_t c=mm_defaults();
    CHECK(mm_init(&f.m,&c)); CHECK(f.m.output.state==MM_INACTIVE && f.m.output.inhibit);
    f.in=(mm_input_t){.now_ms=now,.run_generation=1u,.acquisition_epoch=1u,
        .sample_ms={now,now},.target_rpm={r,l},.drive_permit=true,.upstream_feedback_ok=true};
    CHECK(mm_begin(&f.m,&f.in));
    CHECK(mm_update(&f.m,&f.in,&f.out)==MM_OK);
    return f;
}
static void step(fixture_t *f,uint32_t ms,float r,float l,int64_t dr,int64_t dl)
{
    f->in.now_ms+=ms;
    for (unsigned i=0;i<2u;++i) { f->in.sample_ms[i]=f->in.now_ms; ++f->in.sample_id[i]; }
    f->in.position[0]+=dr; f->in.position[1]+=dl;
    f->in.measured_rpm[0]=r; f->in.measured_rpm[1]=l;
    CHECK(mm_update(&f->m,&f->in,&f->out)==MM_OK);
}
static int64_t sign(float f) { return f < 0.0f ? -1 : f > 0.0f ? 1 : 0; }
static void good(fixture_t *f,uint32_t ms)
{
    step(f,ms,f->in.target_rpm[0],f->in.target_rpm[1],sign(f->in.target_rpm[0])*10,sign(f->in.target_rpm[1])*10);
}
static fixture_t running(float r,float l)
{
    fixture_t f=fixture(r,l,0u);
    for (unsigned i=0;i<5u;++i) good(&f,20u);
    CHECK(f.out.state==MM_RUNNING && !f.out.inhibit);
    return f;
}
static void until(fixture_t *f,uint32_t elapsed)
{
    while (f->in.now_ms-f->out.start_ms < elapsed) {
        uint32_t left=elapsed-(f->in.now_ms-f->out.start_ms);
        good(f,left < 20u ? left : 20u);
    }
}
static void fault(const fixture_t *f,mm_reason_t reason,uint32_t mask)
{
    CHECK(f->out.state==MM_FAULT_LATCHED && f->out.inhibit);
    CHECK(f->out.reason==reason && f->out.wheel_mask==mask && f->out.status==MM_OK);
}
static void invalid(fixture_t *f,mm_status_t status)
{
    CHECK(mm_update(&f->m,&f->in,&f->out)==status);
    CHECK(f->out.inhibit && f->out.state==MM_FAULT_LATCHED);
    CHECK(f->out.status==status && f->out.reason==MM_NONE);
}
static void defaults_and_api(void)
{
    CASE("configuration, null API, safe zero/init, immutable default identity");
    mm_config_t c=mm_defaults(); mm_t m={0}; mm_output_t o;
    CHECK(c.startup_rpm==5 && c.startup_confirm_ms==60 && c.startup_confirm_counts==6);
    CHECK(c.startup_timeout_ms==440 && c.running_min_rpm==2 && c.running_persist_ms==200);
    CHECK(c.mismatch_rpm==8 && c.mismatch_grace_ms==1000 && c.mismatch_persist_ms==300);
    CHECK(c.wrong_rpm==2 && c.wrong_persist_ms==100 && c.wrong_counts==4);
    CHECK(c.period_ms==20 && c.feedback_age_ms==20 && c.max_service_gap_ms==50 && c.recovery_stationary_ms==200);
    CHECK(!mm_init(NULL,&c)); CHECK(!mm_init(&m,NULL));
    CHECK(!mm_get(NULL,&o) && o.inhibit); CHECK(!mm_get(&m,NULL));
    CHECK(mm_update(NULL,NULL,&o)==MM_BAD_INPUT && o.inhibit);
    CHECK(mm_update(&m,NULL,&o)==MM_BAD_CONFIG && o.inhibit);
    mm_disarm(NULL); CHECK(!mm_clear_fault(NULL,true)); CHECK(!mm_begin(NULL,NULL));
    CHECK(mm_init(&m,&c)); CHECK(mm_get(&m,&o) && o.state==MM_INACTIVE && o.inhibit);
    CHECK(!mm_clear_fault(&m,true)); CHECK(!mm_begin(&m,NULL));
    CHECK(mm_get(&m,&o) && o.inhibit && o.status==MM_BAD_INPUT);
    CHECK(mm_init(&m,&m.config)); CHECK(mm_update(&m,NULL,&o)==MM_BAD_INPUT && o.inhibit);
    m=(mm_t){0}; CHECK(!mm_get(&m,&o) && o.inhibit);
    CHECK(mm_update(&m,NULL,&o)==MM_BAD_CONFIG && o.inhibit);
}
static void config_rejection(void)
{
    CASE("invalid threshold/time configuration, NaN/infinity and relationships");
    mm_config_t base=mm_defaults();
    for (unsigned i=0;i<22u;++i) {
        mm_config_t c=base; mm_t m;
        switch(i) {
        case 0:c.startup_rpm=NAN;break; case 1:c.startup_rpm=INFINITY;break;
        case 2:c.startup_rpm=0;break; case 3:c.startup_rpm=21;break;
        case 4:c.running_min_rpm=-1;break; case 5:c.running_min_rpm=5;break;
        case 6:c.running_min_rpm=NAN;break; case 7:c.mismatch_rpm=-1;break;
        case 8:c.mismatch_rpm=INFINITY;break; case 9:c.wrong_rpm=NAN;break;
        case 10:c.period_ms=0;break; case 11:c.period_ms=51;break;
        case 12:c.startup_confirm_ms=441;break; case 13:c.startup_timeout_ms=UINT32_C(0x80000000);break;
        case 14:c.startup_confirm_counts=0;break; case 15:c.running_persist_ms=0;break;
        case 16:c.mismatch_grace_ms=UINT32_C(0x7fffffff);break; case 17:c.mismatch_persist_ms=0;break;
        case 18:c.wrong_counts=0;break; case 19:c.recovery_stationary_ms=0;break;
        case 20:c.feedback_age_ms=21;break; default:c.max_service_gap_ms=51;break;
        }
        CHECK(!mm_init(&m,&c)); CHECK(m.output.inhibit && !m.configured);
    }
}
static void target_rejection(void)
{
    CASE("unsupported/zero/NaN/infinite targets and feedback are restrictive");
    const float values[]={0,1,19.99f,30.01f,FLT_MAX,NAN,INFINITY,-INFINITY};
    for (unsigned i=0;i<sizeof(values)/sizeof(values[0]);++i) {
        mm_t m; mm_config_t c=mm_defaults(); CHECK(mm_init(&m,&c));
        mm_input_t in={.target_rpm={values[i],0},.run_generation=1,.acquisition_epoch=1,
            .drive_permit=true,.upstream_feedback_ok=true};
        CHECK(!mm_begin(&m,&in)); CHECK(m.output.inhibit);
    }
    for (unsigned i=0;i<4u;++i) {
        fixture_t f=fixture(30,30,0);
        if (i==0) f.in.measured_rpm[0]=NAN;
        if (i==1) f.in.measured_rpm[1]=INFINITY;
        if (i==2) f.in.upstream_feedback_ok=false;
        if (i==3) f.in.acquisition_epoch=0;
        invalid(&f,MM_BAD_INPUT);
    }
    fixture_t f=fixture(30,30,0); f.in.drive_permit=false;
    mm_disarm(&f.m); CHECK(!mm_begin(&f.m,&f.in)); CHECK(f.m.output.inhibit);
}
static void healthy_directions(void)
{
    CASE("healthy forward/backward/pivots/unequal targets/single wheels; grace nontrip");
    const float targets[][2]={{30,30},{-30,-30},{30,-30},{-30,30},{30,-20},{-20,-30},{30,0},{0,-20}};
    for (unsigned i=0;i<sizeof(targets)/sizeof(targets[0]);++i) {
        fixture_t f=running(targets[i][0],targets[i][1]); until(&f,1600);
        CHECK(f.out.state==MM_RUNNING && !f.out.inhibit);
        CHECK(f.out.mismatch_rpm==0.0f);
        CHECK(f.out.confirmed_mask==(targets[i][0]==0 ? MM_WHEEL_B : targets[i][1]==0 ? MM_WHEEL_A : MM_BOTH));
    }
}
static void startup_boundaries(void)
{
    CASE("startup duration60 and count6 boundaries; isolated samples/bursts/noise");
    fixture_t f=fixture(30,30,0);
    step(&f,20,5,5,0,0); step(&f,20,5,5,2,2); step(&f,20,5,5,2,2);
    CHECK(f.out.confirmed_mask==0);
    step(&f,19,5,5,1,1); CHECK(f.out.confirmed_mask==0);
    step(&f,1,5,5,0,0); CHECK(f.out.confirmed_mask==0); /*60ms but only5 counts*/
    step(&f,1,5,5,1,1); CHECK(f.out.confirmed_mask==MM_BOTH);
    CHECK(f.m.wheel[0].confirmed_ms==81);
    f=fixture(30,30,0);
    step(&f,20,20,20,20,20); step(&f,20,0,0,0,0);
    for (unsigned i=0;i<8u;++i) step(&f,20,5,5,0,0);
    CHECK(f.out.confirmed_mask==0 && !f.out.inhibit); /* rolling plateau, no new counts */
    f=fixture(30,30,0);
    for (unsigned i=0;i<21u;++i) step(&f,20,(i%2u)?0.4f:0.0f,0,1,0);
    CHECK(!f.out.inhibit); step(&f,20,0,0,0,0); fault(&f,MM_STARTUP_FAILURE,MM_BOTH);
    CHECK(f.out.trip_ms==440);
}
static void startup_deadline(void)
{
    CASE("asymmetric startup, exact440 success,441 rejection, one/both wheel failure");
    fixture_t f=fixture(30,30,0);
    for (unsigned i=0;i<18u;++i) step(&f,20,0,30,0,10);
    CHECK(f.out.confirmed_mask==MM_WHEEL_B);
    for (unsigned i=0;i<4u;++i) step(&f,20,5,30,2,10);
    CHECK(f.out.confirmed_mask==MM_BOTH && f.m.wheel[0].confirmed_ms==440 && !f.out.inhibit);
    f=fixture(30,30,0);
    for (unsigned i=0;i<19u;++i) step(&f,20,0,30,0,10);
    for (unsigned i=0;i<2u;++i) step(&f,20,5,30,3,10);
    step(&f,21,5,30,3,10); fault(&f,MM_STARTUP_FAILURE,MM_WHEEL_A); CHECK(f.out.trip_ms==441);
    for (unsigned bad=0;bad<2u;++bad) {
        f=fixture(30,30,0);
        for (unsigned i=0;i<22u;++i) step(&f,20,bad==0?0:30,bad==1?0:30,bad==0?0:10,bad==1?0:10);
        fault(&f,MM_STARTUP_FAILURE,1u<<bad); CHECK(f.out.trip_ms==440);
    }
}
static void duplicates_and_refresh(void)
{
    CASE("duplicate samples add no persistence; repeated begin/target refresh cannot renew deadline");
    fixture_t f=fixture(30,30,0); uint32_t start=f.out.start_ms;
    step(&f,20,5,5,0,0);
    for (unsigned i=0;i<20u;++i) {
        ++f.in.now_ms; CHECK(mm_update(&f.m,&f.in,&f.out)==MM_OK);
        CHECK(f.out.confirmed_mask==0); CHECK(!mm_begin(&f.m,&f.in)); CHECK(f.m.output.start_ms==start);
    }
    CHECK(f.m.wheel[0].startup_since==20);
    f=fixture(30,30,0);
    for (unsigned i=0;i<21u;++i) { CHECK(!mm_begin(&f.m,&f.in)); step(&f,20,0,30,0,10); }
    /* A duplicate at420+20 remains fresh enough and must not delay timeout. */
    f.in.now_ms+=20; CHECK(mm_update(&f.m,&f.in,&f.out)==MM_OK);
    fault(&f,MM_STARTUP_FAILURE,MM_WHEEL_A); CHECK(f.out.trip_ms==440);
    f=fixture(30,30,0); f.in.now_ms=21; invalid(&f,MM_BAD_INPUT); /* stale duplicate */
    f=fixture(30,30,0); f.in.position[0]=1; invalid(&f,MM_BAD_INPUT);
}
static void running_loss(void)
{
    CASE("one/two-wheel running loss exact200ms, threshold equality, transient reset, other startup");
    for (unsigned mask=1;mask<=3u;++mask) {
        fixture_t f=running(30,30); uint32_t first=f.in.now_ms+20;
        step(&f,20,(mask&1u)?0:30,(mask&2u)?0:30,0,0);
        for (unsigned i=0;i<9u;++i) { step(&f,20,(mask&1u)?0:30,(mask&2u)?0:30,0,0); CHECK(!f.out.inhibit); }
        step(&f,19,(mask&1u)?0:30,(mask&2u)?0:30,0,0); CHECK(!f.out.inhibit);
        step(&f,1,(mask&1u)?0:30,(mask&2u)?0:30,0,0);
        fault(&f,MM_RUNNING_NO_MOTION,mask); CHECK(f.out.trip_ms==first+200);
    }
    fixture_t f=running(30,30);
    for (unsigned i=0;i<12u;++i) step(&f,20,2,2,0,0);
    CHECK(!f.out.inhibit);
    for (unsigned i=0;i<10u;++i) step(&f,20,1.99f,30,0,10);
    CHECK(!f.out.inhibit); step(&f,20,2,30,0,10);
    for (unsigned i=0;i<10u;++i) step(&f,20,0,30,0,10);
    CHECK(!f.out.inhibit); step(&f,20,0,30,0,10); fault(&f,MM_RUNNING_NO_MOTION,MM_WHEEL_A);
    f=fixture(30,30,0);
    for (unsigned i=0;i<4u;++i) step(&f,20,30,0,10,0);
    CHECK(f.out.state==MM_STARTUP && f.out.confirmed_mask==MM_WHEEL_A);
    for (unsigned i=0;i<11u;++i) step(&f,20,0,0,0,0);
    fault(&f,MM_RUNNING_NO_MOTION,MM_WHEEL_A); CHECK(f.out.trip_ms==300);
}
static void mismatch(void)
{
    CASE("signed/scaled mismatch, strict8 threshold, grace1000, exact300 persistence/transient reset");
    fixture_t f=running(30,-30);
    while (f.in.now_ms<980) step(&f,20,30,-10,10,-2);
    CHECK(!f.out.inhibit); step(&f,20,30,-10,10,-2);
    CHECK(f.m.mismatch_since==1000);
    for (unsigned i=0;i<14u;++i) { step(&f,20,30,-10,10,-2); CHECK(!f.out.inhibit); }
    step(&f,19,30,-10,10,-2); CHECK(!f.out.inhibit);
    step(&f,1,30,-10,10,-2); fault(&f,MM_SPEED_MISMATCH,MM_BOTH); CHECK(f.out.trip_ms==1300);
    f=running(30,30); until(&f,1000);
    for (unsigned i=0;i<20u;++i) step(&f,20,30,22,10,5);
    CHECK(!f.out.inhibit); /* equality8 */
    for (unsigned i=0;i<15u;++i) step(&f,20,30,21.9f,10,5);
    CHECK(!f.out.inhibit);
    step(&f,20,30,30,10,10); CHECK(!f.m.mismatch_candidate);
    for (unsigned i=0;i<16u;++i) step(&f,20,30,21.9f,10,5);
    fault(&f,MM_SPEED_MISMATCH,MM_BOTH);
    f=running(30,-20); until(&f,1000);
    step(&f,20,30,-20,10,-5); CHECK(f.out.mismatch_rpm==0);
    for (unsigned i=0;i<16u;++i) step(&f,20,30,-10,10,-5);
    fault(&f,MM_SPEED_MISMATCH,MM_BOTH); CHECK(fabsf(f.out.mismatch_rpm-10)<0.0001f);
}
static void wrong_direction(void)
{
    CASE("wrong-direction speed/count/duration thresholds, both signs, isolated noise and priority");
    for (unsigned bad=0;bad<2u;++bad) {
        fixture_t f=running(30,-30); uint32_t first=f.in.now_ms+20;
        for (unsigned i=0;i<6u;++i) {
            step(&f,20,bad==0?-3:30,bad==1?3:-30,bad==0?-1:10,bad==1?1:-10);
            if (i<5u) CHECK(!f.out.inhibit);
        }
        fault(&f,MM_WRONG_DIRECTION,1u<<bad); CHECK(f.out.trip_ms==first+100);
    }
    fixture_t f=running(30,30);
    for (unsigned i=0;i<8u;++i) step(&f,20,-2,30,-1,10);
    CHECK(!f.out.inhibit); /* equality -2 is not wrong direction */
    step(&f,20,30,30,10,10);
    for (unsigned i=0;i<6u;++i) step(&f,20,-3,30,0,10);
    CHECK(!f.out.inhibit); /* persistence alone, zero reverse counts */
    step(&f,1,-3,30,-3,0); CHECK(!f.out.inhibit);
    step(&f,1,-3,30,-1,0); fault(&f,MM_WRONG_DIRECTION,MM_WHEEL_A);
    f=running(30,30);
    for (unsigned i=0;i<5u;++i) step(&f,20,-3,30,-1,10);
    good(&f,20); CHECK(!f.out.inhibit && !f.m.wheel[0].wrong_candidate);
    /* Startup and wrong-direction become true together: wrong wins. */
    f=fixture(30,30,0);
    for (unsigned i=0;i<16u;++i) step(&f,20,0,30,0,10);
    for (unsigned i=0;i<6u;++i) step(&f,20,-3,30,-1,10);
    fault(&f,MM_WRONG_DIRECTION,MM_WHEEL_A); CHECK(f.out.trip_ms==440);
    f=running(30,30);
    for (unsigned i=0;i<6u;++i) step(&f,20,-3,-3,-1,-1);
    fault(&f,MM_WRONG_DIRECTION,MM_BOTH);
}
static void simultaneous_faults(void)
{
    CASE("simultaneous startup over running; wrong over running/mismatch; running over mismatch");
    fixture_t f=fixture(30,30,0);
    for (unsigned i=0;i<11u;++i) step(&f,20,30,0,10,0);
    for (unsigned i=0;i<11u;++i) step(&f,20,0,0,0,0);
    fault(&f,MM_STARTUP_FAILURE,MM_WHEEL_B); CHECK(f.out.trip_ms==440);
    for (unsigned wrong=0;wrong<2u;++wrong) {
        f=running(30,30); until(&f,980);
        for (unsigned i=0;i<5u;++i) step(&f,20,10,30,2,10); /* mismatch starts1000 */
        for (unsigned i=0;i<5u;++i) step(&f,20,0,30,0,10); /* low starts1100 */
        for (unsigned i=0;i<6u;++i) step(&f,20,wrong!=0u?-3.0f:0.0f,30,wrong!=0u?-1:0,10);
        fault(&f,wrong!=0u?MM_WRONG_DIRECTION:MM_RUNNING_NO_MOTION,MM_WHEEL_A);
        CHECK(f.out.trip_ms==1300);
    }
}
static void acquisition_clock_semantics(void)
{
    CASE("sample timestamp persistence vs wall deadlines, nonzero age and grace boundary");
    fixture_t f=fixture(30,30,0);
    /*20ms record,15ms acquisition => confirmation uses acquisition clock. */
    for (unsigned j=0;j<4u;++j) {
        f.in.now_ms+=20; f.in.sample_ms[0]=f.in.sample_ms[1]=f.in.now_ms-5u;
        ++f.in.sample_id[0];++f.in.sample_id[1];
        f.in.measured_rpm[0]=f.in.measured_rpm[1]=5;
        f.in.position[0]+=2;f.in.position[1]+=2;
        CHECK(mm_update(&f.m,&f.in,&f.out)==MM_OK);
    }
    CHECK(f.out.confirmed_mask==MM_BOTH && f.m.wheel[0].startup_since==15 && f.m.wheel[0].confirmed_ms==80);
    until(&f,980);
    for (unsigned j=0;j<17u;++j) {
        f.in.now_ms+=20;f.in.sample_ms[0]=f.in.sample_ms[1]=f.in.now_ms-5u;
        ++f.in.sample_id[0];++f.in.sample_id[1];f.in.measured_rpm[0]=30;f.in.measured_rpm[1]=10;
        f.in.position[0]+=10;f.in.position[1]+=2;
        CHECK(mm_update(&f.m,&f.in,&f.out)==MM_OK);
        if (j<16u) CHECK(!f.out.inhibit);
    }
    fault(&f,MM_SPEED_MISMATCH,MM_BOTH);CHECK(f.out.trip_ms==1320);
    f=fixture(30,30,0);f.in.position[0]=1;invalid(&f,MM_BAD_INPUT);
}
static void restriction_priority(void)
{
    CASE("STOP/auth-loss/deadline/completion preempt startup/running/mismatch and retain latch");
    for (unsigned reason=0;reason<4u;++reason) { /* same owner permit boundary for all */
        fixture_t f=fixture(30,30,0);
        for (unsigned i=0;i<21u;++i) step(&f,20,0,0,0,0);
        f.in.now_ms=440; f.in.drive_permit=false;
        f.in.measured_rpm[0]=NAN; /* off must win even invalid feedback */
        CHECK(mm_update(&f.m,&f.in,&f.out)==MM_OK);
        CHECK(f.out.state==MM_INACTIVE && f.out.inhibit && f.out.reason==MM_NONE);
        f.in.drive_permit=true; invalid(&f,MM_BAD_INPUT); /* no automatic restart */
    }
    fixture_t f=running(30,30); until(&f,1000);
    for (unsigned i=0;i<10u;++i) step(&f,20,0,30,0,10);
    f.in.now_ms+=20; f.in.drive_permit=false;
    CHECK(mm_update(&f.m,&f.in,&f.out)==MM_OK && f.out.reason==MM_NONE && f.out.inhibit);
    f=running(30,30); until(&f,1000);
    for (unsigned i=0;i<15u;++i) step(&f,20,30,10,10,2);
    f.in.drive_permit=false; f.in.now_ms+=20;
    CHECK(mm_update(&f.m,&f.in,&f.out)==MM_OK && f.out.reason==MM_NONE && f.out.inhibit);
}
static void recovery(void)
{
    CASE("latched fault, denied clear without owner approval/dwell/fresh off, new generation only");
    fixture_t f=fixture(30,30,0);
    for (unsigned i=0;i<22u;++i) step(&f,20,0,0,0,0);
    fault(&f,MM_STARTUP_FAILURE,MM_BOTH); mm_output_t latched=f.out;
    good(&f,20); CHECK(f.out.reason==latched.reason && f.out.trip_ms==latched.trip_ms);
    CHECK(!mm_begin(&f.m,&f.in)); CHECK(!mm_clear_fault(&f.m,true));
    f.in.drive_permit=false; f.in.owner_stationary_ms=199;
    f.in.measured_rpm[0]=f.in.measured_rpm[1]=0;
    CHECK(mm_update(&f.m,&f.in,&f.out)==MM_OK); CHECK(!mm_clear_fault(&f.m,true));
    f.in.owner_stationary_ms=200;
    CHECK(mm_update(&f.m,&f.in,&f.out)==MM_OK); CHECK(!mm_clear_fault(&f.m,false));
    f.in.now_ms+=21; CHECK(mm_update(&f.m,&f.in,&f.out)==MM_OK); CHECK(!mm_clear_fault(&f.m,true));
    f.in.sample_ms[0]=f.in.sample_ms[1]=f.in.now_ms;
    f.in.measured_rpm[1]=0.01f; CHECK(mm_update(&f.m,&f.in,&f.out)==MM_OK); CHECK(!mm_clear_fault(&f.m,true));
    f.in.measured_rpm[1]=0; CHECK(mm_update(&f.m,&f.in,&f.out)==MM_OK);
    CHECK(f.out.trip_ms==latched.trip_ms && f.out.reason==latched.reason);
    CHECK(mm_clear_fault(&f.m,true)); CHECK(mm_get(&f.m,&f.out));
    CHECK(f.out.state==MM_INACTIVE && f.out.inhibit && f.out.confirmed_mask==0 && f.out.reason==MM_NONE);
    CHECK(!mm_begin(&f.m,&f.in)); /* no permit */
    /* Failed begin is restrictive; new reset not a rearm bypass: use explicit recovery again. */
    CHECK(mm_update(&f.m,&f.in,&f.out)==MM_BAD_INPUT); CHECK(mm_clear_fault(&f.m,true));
    f.in.drive_permit=true; CHECK(!mm_begin(&f.m,&f.in)); /* consumed generation */
    ++f.in.run_generation; CHECK(mm_begin(&f.m,&f.in));
    CHECK(mm_update(&f.m,&f.in,&f.out)==MM_OK && f.out.state==MM_STARTUP);
    for (unsigned i=0;i<5u;++i) good(&f,20);
    CHECK(f.out.state==MM_RUNNING && !f.out.inhibit);
}
static void bad_feedback_and_time(void)
{
    CASE("feedback pairing, stale, changed epoch/target/generation, discontinuity and service gaps");
    for (unsigned i=0;i<13u;++i) {
        fixture_t f=fixture(30,30,100);
        switch(i) {
        case 0:f.in.now_ms=121;break;
        case 1:f.in.sample_id[1]=1;break;
        case 2:f.in.sample_ms[1]=99;break;
        case 3:f.in.acquisition_epoch=2;break;
        case 4:f.in.target_rpm[0]=-30;break;
        case 5:f.in.target_rpm[0]=20;break;
        case 6:f.in.run_generation=2;break;
        case 7:f.in.sample_id[0]=f.in.sample_id[1]=UINT32_MAX;break;
        case 8:f.in.sample_id[0]=f.in.sample_id[1]=1;break;
        case 9:f.in.now_ms=151; f.in.sample_ms[0]=f.in.sample_ms[1]=151;break;
        case 10:f.in.now_ms=99;f.in.sample_ms[0]=f.in.sample_ms[1]=99;break;
        case 11:f.in.now_ms+=UINT32_C(0x80000000);f.in.sample_ms[0]=f.in.sample_ms[1]=f.in.now_ms;break;
        default:f.in.measured_rpm[0]=1;break; /* conflicting duplicate */
        }
        invalid(&f,(i>=7u && i<=11u)?MM_BAD_TIME:MM_BAD_INPUT);
    }
    fixture_t f=running(30,30); good(&f,50); CHECK(!f.out.inhibit);
    f.in.now_ms+=51; f.in.sample_ms[0]=f.in.sample_ms[1]=f.in.now_ms; invalid(&f,MM_BAD_TIME);
    f=running(30,30); f.in.now_ms+=20; f.in.sample_ms[0]=f.in.sample_ms[1]=f.in.now_ms;
    invalid(&f,MM_BAD_INPUT); /* sameID changed timestamp */
}
static void wrap_and_arithmetic(void)
{
    CASE("uint32 tick/sample/generation wrap, irregular cadence, int64 endpoints and overflow");
    fixture_t f=fixture(-30,30,UINT32_MAX-100u);
    for (unsigned i=0;i<5u;++i) good(&f,20);
    CHECK(f.out.state==MM_RUNNING); good(&f,17); CHECK(f.in.now_ms==16u && !f.out.inhibit);
    const uint32_t intervals[]={7,13,31,9,40,1,49,20,30};
    for (unsigned i=0;i<sizeof(intervals)/sizeof(intervals[0]);++i) good(&f,intervals[i]);
    CHECK(!f.out.inhibit);
    f=fixture(30,30,UINT32_MAX-100u);
    for (unsigned i=0;i<22u;++i) step(&f,20,0,0,0,0);
    fault(&f,MM_STARTUP_FAILURE,MM_BOTH); CHECK(f.out.trip_ms-f.out.start_ms==440);
    f=fixture(30,30,0); f.m.previous.sample_id[0]=f.m.previous.sample_id[1]=UINT32_MAX;
    f.in.sample_id[0]=f.in.sample_id[1]=UINT32_MAX;good(&f,20);CHECK(!f.out.inhibit);
    f=running(30,30);mm_disarm(&f.m);f.m.last_generation=UINT32_MAX;f.in.run_generation=1;
    CHECK(mm_begin(&f.m,&f.in));
    f=fixture(30,30,0);f.in.now_ms=20;f.in.sample_ms[0]=f.in.sample_ms[1]=20;
    f.in.sample_id[0]=f.in.sample_id[1]=1;f.in.position[0]=INT64_MIN;
    CHECK(mm_update(&f.m,&f.in,&f.out)==MM_OK); /* MIN-0 itself representable */
    f.in.now_ms=40;f.in.sample_ms[0]=f.in.sample_ms[1]=40;f.in.sample_id[0]=f.in.sample_id[1]=2;
    f.in.position[0]=INT64_MAX;invalid(&f,MM_BAD_INPUT);
    f=fixture(-30,0,0);f.in.now_ms=20;f.in.sample_ms[0]=f.in.sample_ms[1]=20;
    f.in.sample_id[0]=f.in.sample_id[1]=1;f.in.measured_rpm[0]=-5;f.in.position[0]=0;
    CHECK(mm_update(&f.m,&f.in,&f.out)==MM_OK);
    f.in.now_ms=40;f.in.sample_ms[0]=f.in.sample_ms[1]=40;f.in.sample_id[0]=f.in.sample_id[1]=2;
    f.in.position[0]=INT64_MIN;invalid(&f,MM_BAD_INPUT); /* directed negation impossible */
    f=running(30,30);until(&f,1000);f.in.now_ms+=20;
    f.in.sample_ms[0]=f.in.sample_ms[1]=f.in.now_ms;++f.in.sample_id[0];++f.in.sample_id[1];
    f.in.measured_rpm[0]=FLT_MAX;invalid(&f,MM_BAD_INPUT); /* finite input, product overflow */
}
int main(void)
{
    defaults_and_api();config_rejection();target_rejection();healthy_directions();startup_boundaries();
    startup_deadline();duplicates_and_refresh();running_loss();mismatch();wrong_direction();
    simultaneous_faults();acquisition_clock_semantics();restriction_priority();recovery();bad_feedback_and_time();wrap_and_arithmetic();
    printf("PASS motion_monitor: %u cases, %u checks; sizeof(mm_t)=%zu, config=%zu, input=%zu, output=%zu bytes\n",cases,checks,sizeof(mm_t),sizeof(mm_config_t),sizeof(mm_input_t),sizeof(mm_output_t));
    return 0;
}
