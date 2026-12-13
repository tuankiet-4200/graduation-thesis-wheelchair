/* Include the established fixture, keeping its acquisition/source contracts. */
#define main previous_suite_main
#include "test_motion.c"
#undef main
int main(void)
{
    fixture_t f;init(&f,true);start(&f,1);
    for(unsigned i=0;i<34;++i)step(&f,0,0,true,1,7);
    CHECK(f.b.controls==17 && !f.r.fault);
    motion_t probe=f.b.motion;motion_inputs_t input=f.b.input;
    input.now_ms=f.now+1u;motion_step(&probe,&input,NULL);
    CHECK(probe.output.state==MOTION_FAULT && probe.output.reason==MOTION_REASON_FEEDBACK);
    CHECK(probe.odometry.result.reason==ODOM_DUPLICATE);
    printf("RAW CONTRACT: now=%u timestamp=%u recorded_age=%u computed_age=%u Motion reason=%u odometry=%u\n",
        input.now_ms,input.right_speed.timestamp_ms,input.right_speed.age_ms,
        input.now_ms-input.right_speed.timestamp_ms,(unsigned)probe.output.reason,(unsigned)probe.odometry.result.reason);
    f.late_ms=1;step(&f,0,0,true,1,7);step(&f,0,0,true,1,7);
#ifdef B2_REPRO_OLD
    CHECK(f.r.fault==ICR_MOTION && f.b.faults==B2_MOTION);
    CHECK(f.b.motion.output.reason==MOTION_REASON_EXTERNAL_FAULT);
    CHECK(f.b.controls==17 && f.b.starts==1 && f.b.pi_enables==2);
    CHECK(f.b.monitor.output.trip_ms==0 && !f.output && !f.enabled);
    printf("REPRODUCED OLD BUG: advance1ms -> B2_MOTION, reason14 overwrites7; controls17, starts1, monitor trip0; elapsed%u ms<440\n",f.now-f.b.motion.start_ms);
#else
    CHECK(!f.r.fault && f.b.active && f.b.controls==18);
    CHECK(f.b.input.right_speed.age_ms==1 && f.b.input.left_speed.age_ms==1);
    CHECK(f.b.starts==1 && f.b.pi_enables==2 && !f.b.first.valid);
    printf("PASS corrected control: clock+1ms, same sample, no restart/fault\n");
    /* Same acquisition, later evaluation; duplicate earns no odometry/dwell. */
    f.now+=1;f.late_ms=0;f.feedback.right_speed.age_ms=1;f.feedback.left_speed.age_ms=1;
    uint32_t sample_id=f.feedback.feedback.right_a.sample_count;
    b2_step(&f.b,&f.r,&f.feedback,f.now);
    CHECK(!f.r.fault && f.feedback.feedback.right_a.sample_count==sample_id);
    CHECK(f.b.motion.odometry.result.reason==ODOM_DUPLICATE && f.b.controls==18);
    /* Normal control crosses SysTick repeatedly: still exactly one440ms monitor trip. */
    init(&f,true);start(&f,1);f.late_ms=1;
    for(unsigned i=0;i<43;++i) { step(&f,0,0,true,1,7);CHECK(!f.r.fault); }
    step(&f,0,0,true,1,7);
    CHECK(f.r.fault==ICR_MOTION && f.b.monitor.output.reason==MM_STARTUP_FAILURE);
    CHECK(f.b.monitor.output.trip_ms-f.b.monitor.output.start_ms==440);
    CHECK(f.b.first.valid && f.b.first.origin==B2_MONITOR && f.b.first.stage==B2_AT_MONITOR);
    CHECK(f.b.first.monitor_state==MM_FAULT_LATCHED && f.b.first.monitor_reason==MM_STARTUP_FAILURE);
    CHECK(f.b.first.monitor_trip_ms-f.b.first.monitor_start_ms==440);
    b2_first_fault_t first=f.b.first;
    for(unsigned i=0;i<35;++i)step(&f,0,0,true,0,ICR_VALID);
    CHECK(b2_recover(&f.b,&f.r,true,true,f.now+1u));
    CHECK(!f.r.authorized && !f.output && !memcmp(&first,&f.b.first,sizeof first));
    /* Legitimate stale feedback is still rejected at the unchanged20ms bound. */
    init(&f,true);start(&f,1);f.late_ms=21;
    step(&f,0,0,true,1,7);step(&f,0,0,true,1,7);
    CHECK(f.r.fault==ICR_MOTION && !f.output && !f.enabled);
    CHECK(f.b.first.stage==B2_AT_COMMIT_STEP && f.b.first.motion_reason==MOTION_REASON_ODOMETRY);
    CHECK(f.b.first.odom_reason==ODOM_STALE && f.b.first.speed_age==21 && f.b.first.computed_age==21);
    CHECK(f.b.first.pi_right_reason==PI_OK && f.b.first.pi_left_reason==PI_OK);
    first=f.b.first;
    f.now+=f.late_ms;f.late_ms=0; /* The real clock cannot jump back after PI. */
    for(unsigned i=0;i<5;++i)step(&f,0,0,true,0,ICR_VALID);
    b2_trip(&f.b,&f.r,B2_DRIVER);
    CHECK(!memcmp(&first,&f.b.first,sizeof first));
    CHECK(f.b.motion.output.reason==MOTION_REASON_ODOMETRY);
    /* Bad metadata at FIRST evaluation cannot be repaired into a valid proof. */
    init(&f,true);start(&f,1);f.feedback.right_speed.age_ms=1;
    b2_step(&f.b,&f.r,&f.feedback,f.now);
    CHECK(f.r.fault==ICR_MOTION && f.b.first.stage==B2_AT_STEP);
    CHECK(f.b.first.motion_reason==MOTION_REASON_FEEDBACK && f.b.first.speed_age==1 && f.b.first.computed_age==0);
    /* Changed data under an unchanged acquisition ID remains an integrity fault. */
    init(&f,true);start(&f,1);++f.feedback.feedback.right_a.position;
    b2_step(&f.b,&f.r,&f.feedback,f.now);
    CHECK(f.r.fault==ICR_MOTION && f.b.first.motion_reason==MOTION_REASON_ODOMETRY);
    CHECK(f.b.first.odom_reason==ODOM_DISCONTINUITY && !f.output);
    printf("PASS first-cause/age/duplicate/440ms/recovery regressions: %u checks; no hardware\n",checks);

#endif
    return 0;
}
