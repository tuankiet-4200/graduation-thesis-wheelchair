#include "hand_gesture.h"
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <float.h>

static unsigned checks,tests;
#define CHECK(x) do { ++checks; if(!(x)) { fprintf(stderr,"FAIL line %d: %s\n",__LINE__,#x); exit(1); } } while(0)
typedef struct { hand_gesture_t g; uint32_t now; } sim_t;
static bool motion(hg_state_t s) { return s>=HG_FORWARD && s<=HG_RIGHT; }
/* Independent synthetic gravity from a known attitude, in sensor coordinates.
 * This tests geometry; it does not establish physical Hand direction mapping. */
static hg_sample_t pose(float p,float r)
{
    const float rad=0.017453292519943295f;
    return (hg_sample_t){{-sinf(p*rad),cosf(p*rad)*sinf(r*rad),cosf(p*rad)*cosf(r*rad)},
                         {-0.8f,1.0f,0.1f},true};
}
static hg_state_t feed(sim_t *s,hg_sample_t in)
{
    hg_state_t r=hg_update(&s->g,&in,s->now,s->now); s->now+=20; return r;
}
static void hold(sim_t *s,float p,float r,unsigned n)
{ for(unsigned i=0;i<n;++i) (void)feed(s,pose(p,r)); }
static void init(sim_t *s,hg_config_t c,uint32_t start)
{
    *s=(sim_t){.now=start}; CHECK(hg_init(&s->g,c));
    CHECK(hg_begin_calibration(&s->g,start));
}
static void calibrate(sim_t *s,hg_config_t c)
{
    init(s,c,0);
    for(unsigned i=0;i<61;++i) { CHECK(!motion(feed(s,pose(0,90)))); }
    CHECK(s->g.calibrated && !s->g.calibrating);
    CHECK(fabsf(s->g.reference_pitch_deg)<0.01f && fabsf(s->g.reference_roll_deg-90)<0.01f);
    hold(s,0,90,7); CHECK(s->g.state==HG_NEUTRAL && !s->g.need_neutral);
}
static hg_config_t verified(void)
{ hg_config_t c=hg_default_config(); c.mapping_verified=true; return c; }
static void ramp(sim_t *s,float p,float r)
{
    for(unsigned i=1;i<=30;++i) hold(s,p*(float)i/30.0f,90+r*(float)i/30.0f,1);
    hold(s,p,90+r,30);
}
static void stable_calibration(void)
{
    sim_t s; calibrate(&s,verified());
    /* The actual D4.1A stationary orientation is chiefly +Y, not +Z. */
    init(&s,verified(),0); hg_sample_t measured={{0.10f,1.01f,0.145f},{-0.8f,1.1f,0.1f},true};
    for(unsigned i=0;i<68;++i) CHECK(!motion(feed(&s,measured)));
    CHECK(s.g.calibrated && s.g.state==HG_NEUTRAL);
    CHECK(s.g.reference_roll_deg>80 && s.g.reference_roll_deg<83);
}
/* Deterministic synthetic samples spanning the user-reported ranges, not a
 * recording of the startup sample which originally caused CAL_MOTION. */
static hg_sample_t observed(unsigned i)
{
    return (hg_sample_t){{0.77f+0.01f*(float)(i%3u),0.66f+0.01f*(float)(i%2u),
                         0.22f+0.01f*(float)(i%4u)},
                        {-0.5f-0.1f*(float)(i%7u),0.9f+0.1f*(float)(i%6u),
                         0.1f*(float)(i%4u)},true};
}
static void reported_stationary_bias(void)
{
    sim_t s;init(&s,hg_default_config(),0);
    for(unsigned i=0;i<68;++i) CHECK(!motion(feed(&s,observed(i))));
    CHECK(s.g.calibrated && s.g.state==HG_NEUTRAL);
    CHECK(s.g.reference_pitch_deg>-49 && s.g.reference_pitch_deg<-47);
    CHECK(s.g.reference_roll_deg>69 && s.g.reference_roll_deg<72);
    /* A verified reference does not verify physical direction mapping. */
    float p=s.g.reference_pitch_deg,r=s.g.reference_roll_deg;
    for(unsigned i=1;i<=30;++i) (void)feed(&s,pose(p,r+(float)i));
    for(unsigned i=0;i<30;++i) (void)feed(&s,pose(p,r+30));
    CHECK(s.g.state==HG_INVALID && s.g.reason==HG_MAPPING);
    hg_sample_t disconnected=observed(0);disconnected.valid=false;
    CHECK(feed(&s,disconnected)==HG_INVALID && s.g.reason==HG_IO);
}
/* Synthetic engineering scenarios, not a recorded wearable sensor trace. */
static void wearable_tremor(void)
{
    sim_t s;init(&s,hg_default_config(),0);
    for(unsigned i=0;i<68;++i) {
        float phase=6.28318530718f*4.0f*(float)i*0.02f;
        hg_sample_t in=pose(0.8f*sinf(phase),90+1.2f*cosf(phase));
        in.gyro_dps[0]=1.2f+30.0f*sinf(phase);
        in.gyro_dps[1]=-0.8f+20.0f*cosf(phase);
        CHECK(!motion(feed(&s,in)));
    }
    CHECK(s.g.calibrated && s.g.state==HG_NEUTRAL);
    CHECK(s.g.cal_restarts==0 && s.g.cal_rejects[HG_CAL_GYRO]==0);
    CHECK(s.g.cal_rms_deg<2 && s.g.cal_spread_deg<6);
}
static void calibration_window_retry(void)
{
    sim_t s;init(&s,hg_default_config(),0);
    for(unsigned i=0;i<68;++i) {
        hg_sample_t in=observed(i);
        if(i==25) in.gyro_dps[0]=40; /* Isolated sample, not sustained rotation. */
        CHECK(!motion(feed(&s,in)));
    }
    CHECK(s.g.calibrated && s.g.state==HG_NEUTRAL && s.g.cal_restarts==0);
    /* Modest norm variation alone is not orientation instability. */
    init(&s,hg_default_config(),0);
    for(unsigned i=0;i<68;++i) {
        hg_sample_t in=observed(0);
        for(unsigned axis=0;axis<3;++axis) in.accel_g[axis]*=i%2u?1.05f:0.95f;
        CHECK(!motion(feed(&s,in)));
    }
    CHECK(s.g.calibrated && s.g.cal_restarts==0);
    /* A substantial orientation change discards the window, all axes included. */
    init(&s,hg_default_config(),0);hold(&s,0,90,20);
    CHECK(feed(&s,pose(10,90))==HG_INVALID && s.g.reason==HG_CAL_MOTION);
    CHECK(s.g.cal_restarts==1 && s.g.cal_rejects[HG_CAL_ACCEL_VARIATION]==1);
    for(unsigned i=0;i<50;++i) { CHECK(!motion(feed(&s,pose(0,90))));CHECK(!s.g.calibrated); }
    (void)feed(&s,pose(0,90));CHECK(s.g.calibrated);
    hold(&s,0,90,7);CHECK(s.g.state==HG_NEUTRAL);
    /* Wrap, absolute deadline, no silent retry and deliberate safe recalibration. */
    init(&s,hg_default_config(),UINT32_MAX-500u);
    hg_sample_t rotating=pose(0,90);rotating.gyro_dps[0]=6;
    for(unsigned i=0;i<151;++i) { CHECK(feed(&s,rotating)==HG_INVALID); CHECK(!s.g.calibrated); }
    CHECK(!s.g.calibrating && s.g.reason==HG_CAL_TIMEOUT);
    CHECK(s.g.cal_rejects[HG_CAL_GYRO]>0 && s.g.cal_rejects[HG_CAL_OTHER]==1);
    for(unsigned i=0;i<100;++i) (void)feed(&s,observed(i));
    CHECK(!s.g.calibrated);
    CHECK(hg_begin_calibration(&s.g,s.now));
    CHECK(s.g.cal_restarts==0 && s.g.cal_rejects[HG_CAL_GYRO]==0);
    for(unsigned i=0;i<68;++i) (void)feed(&s,observed(i));
    CHECK(s.g.calibrated && s.g.state==HG_NEUTRAL);
}
static void calibration_rejection(void)
{
    sim_t s;init(&s,verified(),0);
    /* Intentional wrist bend, even if the gyro is biased low. */
    for(unsigned i=0;i<151;++i) {
        CHECK(!motion(feed(&s,pose((float)i*0.5f,90)))); CHECK(!s.g.calibrated);
    }
    CHECK(s.g.reason==HG_CAL_TIMEOUT && s.g.cal_rejects[HG_CAL_ACCEL_VARIATION]>0);
    /* Alternating yaw can have zero mean: bounded gyro excursion still rejects. */
    init(&s,verified(),0);
    for(unsigned i=0;i<151;++i) {
        hg_sample_t in=pose(0,90);in.gyro_dps[2]=i%60u<30u?30.0f:-30.0f;
        CHECK(!motion(feed(&s,in)));CHECK(!s.g.calibrated);
    }
    CHECK(s.g.reason==HG_CAL_TIMEOUT && s.g.cal_rejects[HG_CAL_GYRO]>0);
    /* Spread can fit 6deg while RMS still exceeds the 2deg limit. */
    init(&s,verified(),0);
    for(unsigned i=0;i<151;++i) { CHECK(!motion(feed(&s,pose(i%2u?2.5f:-2.5f,90))));CHECK(!s.g.calibrated); }
    CHECK(s.g.reason==HG_CAL_TIMEOUT && s.g.cal_rejects[HG_CAL_ACCEL_VARIATION]>0);
    init(&s,verified(),0);hold(&s,0,90,10);hg_invalidate(&s.g,HG_IO);
    CHECK(s.g.cal_rejects[HG_CAL_OTHER]==1);hold(&s,0,90,151);
    CHECK(!s.g.calibrated && s.g.state==HG_INVALID);
    init(&s,verified(),0);hg_poll(&s.g,3000);CHECK(s.g.reason==HG_CAL_TIMEOUT && !s.g.calibrating);
    init(&s,verified(),0);hold(&s,80,0,68);CHECK(!s.g.calibrated && s.g.state==HG_INVALID);
    CHECK(s.g.cal_rejects[HG_CAL_OTHER]==1);
}
static void calibration_diagnostics(void)
{
    for(unsigned mode=0;mode<6;++mode) {
        sim_t s;init(&s,hg_default_config(),0);hg_sample_t in=pose(0,90);
        if(mode==0) in.accel_g[0]=2;
        if(mode==1) in.accel_g[0]=NAN;
        if(mode==2) in.gyro_dps[0]=121;
        if(mode==3) in.valid=false;
        if(mode==4) in.gyro_dps[0]=NAN;
        if(mode==5) s.g.cal_rejects[HG_CAL_GYRO]=UINT32_MAX,in.gyro_dps[0]=121;
        CHECK(feed(&s,in)==HG_INVALID && !s.g.calibrating && !s.g.calibrated);
        hg_cal_cause_t cause=mode<2?HG_CAL_INVALID_ACCEL:(mode==2 || mode==5?HG_CAL_GYRO:HG_CAL_OTHER);
        CHECK(s.g.cal_rejects[cause]==(mode==5?UINT32_MAX:1u));
        for(unsigned j=0;j<HG_CAL_CAUSES;++j) if(j!=(unsigned)cause) CHECK(s.g.cal_rejects[j]==0);
    }
    sim_t s;init(&s,hg_default_config(),0);
    for(unsigned i=0;i<10;++i) {
        CHECK(feed(&s,pose(0,90))==HG_INVALID && s.g.reason==HG_CAL_SETTLING);
        CHECK(s.g.cal_count==0 && !s.g.calibrated);
    }
    s.g.cal_restarts=UINT32_MAX;s.g.cal_rejects[HG_CAL_ACCEL_VARIATION]=UINT32_MAX;
    hold(&s,0,90,1);(void)feed(&s,pose(10,90));
    CHECK(s.g.cal_restarts==UINT32_MAX && s.g.cal_rejects[HG_CAL_ACCEL_VARIATION]==UINT32_MAX);
}
static void directions_and_mapping(void)
{
    const float p[]={30,-30,0,0},r[]={0,0,30,-30};
    const hg_state_t expected[]={HG_FORWARD,HG_BACKWARD,HG_LEFT,HG_RIGHT};
    for(unsigned axis=0;axis<2;++axis) for(int fs=-1;fs<=1;fs+=2) for(int ls=-1;ls<=1;ls+=2)
        for(unsigned d=0;d<4;++d) {
            hg_config_t c=verified();c.forward_axis=axis;c.forward_sign=fs;c.left_sign=ls;
            sim_t s;calibrate(&s,c);
            float forward=d<2?(d==0?30.0f:-30.0f):0;
            float left=d>=2?(d==2?30.0f:-30.0f):0;
            ramp(&s,axis==0?forward*(float)fs:left*(float)ls,
                    axis==1?forward*(float)fs:left*(float)ls);
            CHECK(s.g.state==expected[d]);
            CHECK(fabsf(s.g.pitch_deg-(axis==0?forward*(float)fs:left*(float)ls))<0.1f);
        }
    for(unsigned d=0;d<4;++d) {
        sim_t s;calibrate(&s,hg_default_config());ramp(&s,p[d],r[d]);
        CHECK(s.g.state==HG_INVALID && s.g.reason==HG_MAPPING);
    }
}
static void dwell_hysteresis_noise(void)
{
    hg_config_t c=verified();c.filter_tau_ms=0.001f;sim_t s;calibrate(&s,c);
    /* A <=20 degree jump in two stages stays below the raw-motion gate. */
    (void)feed(&s,pose(15,90));uint32_t since=s.now;
    for(unsigned i=0;i<6;++i) CHECK(feed(&s,pose(30,90))!=HG_FORWARD);
    CHECK(s.g.pending_since_ms==since); CHECK(feed(&s,pose(30,90))==HG_FORWARD);
    for(unsigned i=0;i<100;++i) CHECK(feed(&s,pose(i%2?19.5f:20.5f,90))==HG_FORWARD);
    CHECK(feed(&s,pose(15,90))==HG_FORWARD); CHECK(feed(&s,pose(11,90))==HG_FORWARD);
    CHECK(!motion(feed(&s,pose(9,90)))); hold(&s,0,90,20); CHECK(s.g.state==HG_NEUTRAL);
    for(unsigned i=0;i<100;++i) CHECK(!motion(feed(&s,pose(i%2?19.5f:20.5f,90))));
}
static void low_pass(void)
{
    sim_t s;calibrate(&s,verified()); (void)feed(&s,pose(10,90));
    CHECK(s.g.pitch_deg>1 && s.g.pitch_deg<3); /* alpha=.2 at dt20/tau80. */
    hold(&s,10,90,50);CHECK(fabsf(s.g.pitch_deg-10)<0.01f);
}
static void diagonal_and_transitions(void)
{
    sim_t s;calibrate(&s,verified());ramp(&s,30,0);CHECK(s.g.state==HG_FORWARD);
    for(unsigned i=1;i<=30;++i) hold(&s,30,90+(float)i,1);
    hold(&s,30,120,30);CHECK(s.g.state==HG_AMBIGUOUS && s.g.pending==HG_INVALID);
    for(unsigned i=1;i<=30;++i) hold(&s,30,120-(float)i,1);
    hold(&s,30,90,40);CHECK(s.g.state==HG_FORWARD);
    hg_invalidate(&s.g,HG_IO);CHECK(s.g.state==HG_INVALID);
    hold(&s,30,90,50);CHECK(s.g.state==HG_INVALID); /* Must visit neutral first. */
    hold(&s,0,90,50);CHECK(s.g.state==HG_NEUTRAL);ramp(&s,-30,0);CHECK(s.g.state==HG_BACKWARD);
}
static void bad_data_and_stale(void)
{
    for(unsigned mode=0;mode<8;++mode) {
        sim_t s;calibrate(&s,verified());ramp(&s,30,0);CHECK(motion(s.g.state));
        hg_sample_t in=pose(30,90);
        if(mode==0) in.valid=false;
        if(mode==1) in.accel_g[1]=NAN;
        if(mode==2) in.gyro_dps[0]=INFINITY;
        if(mode==3) for(unsigned i=0;i<3;++i) in.accel_g[i]=0;
        if(mode==4) in.accel_g[2]=2;
        if(mode==5) in.gyro_dps[0]=121;
        if(mode==6) in.accel_g[0]=FLT_MAX;
        if(mode==7) in=pose(-30,90);
        CHECK(feed(&s,in)==HG_INVALID && !motion(s.g.state));
        hold(&s,30,90,20);CHECK(!motion(s.g.state));hold(&s,0,90,50);CHECK(s.g.state==HG_NEUTRAL);
    }
    sim_t s;calibrate(&s,verified());ramp(&s,30,0);
    hg_poll(&s.g,s.g.last_sample_ms+99);CHECK(s.g.state==HG_FORWARD);
    hg_poll(&s.g,s.g.last_sample_ms+100);CHECK(s.g.state==HG_INVALID && s.g.reason==HG_STALE);
    hg_sample_t in=pose(0,90);CHECK(hg_update(&s.g,&in,20,120)==HG_INVALID);
}
static void clocks_and_recalibration(void)
{
    sim_t s;init(&s,verified(),UINT32_MAX-600u);hold(&s,0,90,68);
    CHECK(s.g.calibrated && s.g.state==HG_NEUTRAL);ramp(&s,30,0);CHECK(s.g.state==HG_FORWARD);
    hg_sample_t in=pose(30,90);uint32_t at=s.g.last_sample_ms;
    CHECK(hg_update(&s.g,&in,at,at)==HG_INVALID && s.g.reason==HG_TIME);
    CHECK(hg_update(&s.g,&in,s.now+1u,s.now)==HG_INVALID);
    hold(&s,0,90,60);ramp(&s,30,0);float ref=s.g.reference_pitch_deg;
    CHECK(ref==0);CHECK(hg_begin_calibration(&s.g,s.now));CHECK(s.g.state==HG_INVALID && !s.g.calibrated);
    hold(&s,30,90,68);CHECK(s.g.calibrated && s.g.state==HG_NEUTRAL);
    CHECK(fabsf(s.g.reference_pitch_deg-30)<0.01f);
}
static void bad_config(void)
{
    hand_gesture_t g;hg_config_t c=verified();CHECK(!hg_init(NULL,c));
    c.enter_deg=NAN;CHECK(!hg_init(&g,c));c=verified();c.enter_deg=10;CHECK(!hg_init(&g,c));
    c=verified();c.forward_sign=0;CHECK(!hg_init(&g,c));c=verified();c.forward_axis=2;CHECK(!hg_init(&g,c));
    c=verified();c.cal_deadline_ms=1200;CHECK(!hg_init(&g,c));
    c=verified();c.cal_window_ms=999;CHECK(!hg_init(&g,c));
    c=verified();c.cal_settle_ms=1001;CHECK(!hg_init(&g,c));
    c=verified();c.cal_spread_deg=NAN;CHECK(!hg_init(&g,c));
    c=verified();c.cal_rms_deg=c.cal_spread_deg;CHECK(!hg_init(&g,c));
    c=verified();c.cal_mean_gyro_dps=INFINITY;CHECK(!hg_init(&g,c));
    c=verified();c.cal_gyro_excursion_deg=0;CHECK(!hg_init(&g,c));
    CHECK(hg_update(NULL,NULL,0,0)==HG_INVALID);hg_poll(NULL,0);hg_invalidate(NULL,HG_IO);
    CHECK(!hg_begin_calibration(&g,0));
}
/* D4.1C explicit expectation from user-measured relative angles. These are
 * converted to synthetic gravity, not treated as a recorded hardware stream. */
static hg_config_t glove_mapping(void)
{
    hg_config_t c=hg_default_config();
    c.mapping_verified=true;c.forward_axis=1;c.forward_sign=-1;c.left_sign=-1;
    c.enter_deg=12;c.neutral_deg=6;c.dwell_ms=120;
    return c;
}
static void measured_glove_directions(void)
{
    const float p[]={0,1,2,-22,24},r[]={0,-14,16,-4,-1};
    const hg_state_t expected[]={HG_NEUTRAL,HG_FORWARD,HG_BACKWARD,HG_LEFT,HG_RIGHT};
    for(unsigned mount=0;mount<2;++mount) for(unsigned d=0;d<5;++d) {
        sim_t s;hg_config_t c=glove_mapping();
        float np=mount?-20.0f:0,nr=mount?70.0f:90;
        init(&s,c,0);hold(&s,np,nr,68);CHECK(s.g.state==HG_NEUTRAL);
        for(unsigned i=1;i<=30;++i)
            (void)feed(&s,pose(np+p[d]*(float)i/30,nr+r[d]*(float)i/30));
        hold(&s,np+p[d],nr+r[d],30);
        CHECK(s.g.state==expected[d]);
        CHECK(fabsf(s.g.pitch_deg-p[d])<0.05f && fabsf(s.g.roll_deg-r[d])<0.05f);
        for(unsigned i=29;i>0;--i)
            (void)feed(&s,pose(np+p[d]*(float)i/30,nr+r[d]*(float)i/30));
        hold(&s,np,nr,30);CHECK(s.g.state==HG_NEUTRAL);
    }
}
static void glove_dwell_noise_hysteresis(void)
{
    sim_t s;hg_config_t c=glove_mapping();c.filter_tau_ms=0.001f;
    calibrate(&s,c);uint32_t since=s.now;
    for(unsigned i=0;i<6;++i) CHECK(feed(&s,pose(1,76))!=HG_FORWARD);
    CHECK(s.g.pending_since_ms==since);CHECK(feed(&s,pose(1,76))==HG_FORWARD);
    /* Held direction survives enter-threshold noise while above release. */
    for(unsigned i=0;i<100;++i) CHECK(feed(&s,pose(1,90-(i%2u?11.5f:12.5f)))==HG_FORWARD);
    CHECK(feed(&s,pose(1,82))==HG_FORWARD); /* 8deg: hysteresis band. */
    CHECK(!motion(feed(&s,pose(0,85))));hold(&s,0,90,7);CHECK(s.g.state==HG_NEUTRAL);
    /* Fresh direction cannot dwell if it repeatedly drops below enter. */
    for(unsigned i=0;i<100;++i) CHECK(!motion(feed(&s,pose(1,90-(i%2u?11.5f:12.5f)))));
    hold(&s,0,90,7);CHECK(s.g.state==HG_NEUTRAL);
    /* Noise around release produces no stale active direction. */
    (void)feed(&s,pose(1,76));hold(&s,1,76,7);CHECK(s.g.state==HG_FORWARD);
    CHECK(!motion(feed(&s,pose(0,84.5f))));
    for(unsigned i=0;i<100;++i) CHECK(!motion(feed(&s,pose(0,90-(i%2u?5.5f:6.5f)))));
    hold(&s,0,90,7);CHECK(s.g.state==HG_NEUTRAL);
}
static void glove_ambiguous_faults_recovery(void)
{
    sim_t s;hg_config_t c=glove_mapping();calibrate(&s,c);ramp(&s,1,-14);
    CHECK(s.g.state==HG_FORWARD);
    for(unsigned i=1;i<=30;++i) (void)feed(&s,pose(1-15*(float)i/30,76));
    hold(&s,-14,76,30);CHECK(s.g.state==HG_AMBIGUOUS && !motion(s.g.state));
    for(unsigned fault=0;fault<4;++fault) {
        calibrate(&s,c);ramp(&s,1,-14);CHECK(s.g.state==HG_FORWARD);
        hg_sample_t in=pose(1,76);
        if(fault==0) in.valid=false;
        if(fault==1) in.accel_g[1]=NAN;
        if(fault==2) in.gyro_dps[0]=121;
        if(fault<3) CHECK(feed(&s,in)==HG_INVALID);
        else hg_poll(&s.g,s.g.last_sample_ms+100);
        CHECK(s.g.state==HG_INVALID && s.g.need_neutral);
        if(fault==3) s.now=s.g.last_sample_ms+120;
        hold(&s,1,76,30);CHECK(!motion(s.g.state));
        hold(&s,0,90,30);CHECK(s.g.state==HG_NEUTRAL);
        ramp(&s,2,16);CHECK(s.g.state==HG_BACKWARD);
    }
    CHECK(hg_begin_calibration(&s.g,s.now));CHECK(!s.g.calibrated && s.g.state==HG_INVALID);
    hg_sample_t lost=pose(0,90);lost.valid=false;
    CHECK(feed(&s,lost)==HG_INVALID && !s.g.calibrating);
    hold(&s,1,76,100);CHECK(!s.g.calibrated && !motion(s.g.state));
    CHECK(hg_begin_calibration(&s.g,s.now));hold(&s,0,90,68);
    CHECK(s.g.calibrated && s.g.state==HG_NEUTRAL);
    ramp(&s,24,-1);CHECK(s.g.state==HG_RIGHT);
}
static void run(const char *name,void (*fn)(void)) { fn();++tests;printf("PASS %s\n",name); }
int main(void)
{
    run("D4.1C measured glove angles map to all five states at two neutral mounts",measured_glove_directions);
    run("D4.1C 12/6deg thresholds, 120ms dwell and noise hysteresis",glove_dwell_noise_hysteresis);
    run("D4.1C diagonal, IO/NaN/fast/stale faults and safe neutral/recalibration recovery",glove_ambiguous_faults_recovery);
    run("synthetic hand tremor calibrates without per-sample gyro resets",wearable_tremor);
    run("calibration cause counters, saturation and settling",calibration_diagnostics);
    run("reported stationary ranges and nonzero gyro bias calibrate; mapping/disconnect safe",reported_stationary_bias);
    run("isolated gyro spike, pose-window reset, deadline and explicit retry",calibration_window_retry);
    run("stable neutral, +Y mounting and safe startup",stable_calibration);
    run("motion never calibrates; terminal error/timeout needs explicit retry",calibration_rejection);
    run("four directions, both axes/signs and unverified mapping gate",directions_and_mapping);
    run("120ms dwell, 20/10 hysteresis and boundary noise",dwell_hysteresis_noise);
    run("low-pass filters raw accelerometer before tilt",low_pass);
    run("diagonal clears old direction and invalid recovery requires neutral",diagonal_and_transitions);
    run("I2C/NaN/infinity/acceleration/gyro impulses and 99/100 stale boundary",bad_data_and_stale);
    run("tick wrap, duplicate/future samples and deliberate recalibration",clocks_and_recalibration);
    run("invalid configuration and null arguments fail closed",bad_config);
    printf("RESULT: gesture %u tests PASS, %u checks (host geometry only)\n",tests,checks);return 0;
}
