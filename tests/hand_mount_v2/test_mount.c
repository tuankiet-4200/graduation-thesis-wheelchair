#include "hand_mounting.h"
#include "hand_control_input.h"
#include "mpu6050.h"
#include "icr.h"
#include "measured_poses.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned checks,cases;
#define CHECK(x) do {++checks;if(!(x)){fprintf(stderr,"FAIL line%d %s\n",__LINE__,#x);exit(1);}}while(0)
#define CASE(x) do {++cases;puts(x);}while(0)
static hg_config_t config(void)
{hg_config_t c=hg_default_config();c.enter_deg=12;c.neutral_deg=10;c.forward_axis=1;c.forward_sign=c.left_sign=-1;c.mapping_verified=true;return c;}
static hg_sample_t measured(unsigned i)
{hg_sample_t s={.gyro_dps={-1.45f,1.15f,.05f},.valid=true};memcpy(s.accel_g,measured_accel[i],sizeof s.accel_g);return s;}
/* Independent body gravity, converted to sensor using inverse R=R. */
static hg_sample_t pose(float pitch,float roll)
{
    float k=.017453292519943295f;
    float body[3]={-sinf(pitch*k),cosf(pitch*k)*sinf(roll*k),cosf(pitch*k)*cosf(roll*k)};
    return (hg_sample_t){.accel_g={-body[1],-body[0],-body[2]},.valid=true};
}
typedef struct {hand_gesture_t g;icr_runtime_t r;icr_hand_t h;icr_bridge_t b;uint32_t now;bool high,send;} sim_t;
static void init(sim_t *s,bool high)
{
    *s=(sim_t){.high=high,.send=true};CHECK(hg_init(&s->g,config()));CHECK(hg_begin_calibration(&s->g,0));
    icr_init(&s->r,1000);icr_hand_init(&s->h,30);icr_bridge_init(&s->b,20);
}
static void step(sim_t *s,hg_sample_t native,unsigned count)
{
    for(unsigned i=0;i<count;++i){
        s->now+=20;hg_sample_t input=native;hg_final_mount_v2(&input);
        (void)hg_update(&s->g,&input,s->now,s->now);icr_tick(&s->r,s->now);
        if(s->now%40==0){icr_packet_t p=icr_status(&s->r,s->now);icr_bridge_status(&s->b,&p,s->now);icr_hand_status(&s->h,&s->b.status,s->now);}
        hc_snapshot_t sample=hc_capture(&s->g,true,s->now);
        uint8_t command=sample.ready?(uint8_t)(sample.state-HG_NEUTRAL):0;
        icr_hand_input(&s->h,s->high,sample.ready,sample.transitioning,command,s->now,s->now);
        icr_packet_t p;
        if(s->send && icr_hand_take(&s->h,s->now,s->now,sample.ready,&p)){
            CHECK(icr_bridge_receive(&s->b,&p,s->now,s->now));
            if(icr_bridge_take(&s->b,s->now,&p)){
                uint8_t raw[ICR_RAW_SIZE];icr_packet_t decoded;CHECK(icr_encode(&p,raw));CHECK(icr_decode(raw,sizeof raw,&decoded));
                (void)icr_receive(&s->r,&decoded,s->now);
            }
        }
        CHECK(s->r.output_inhibited); /* Pure ICR model; no hardware/PI. */
    }
}
static void boot(sim_t *s)
{init(s,true);step(s,measured(0),85);CHECK(s->g.calibrated && s->g.state==HG_NEUTRAL && !s->g.need_neutral);CHECK(s->r.state==ICR_READY && !s->r.authorized);}
static void start(sim_t *s,unsigned i)
{
    s->high=false;step(s,measured(0),6);CHECK(s->h.active && !s->r.authorized);
    /* Real gestures move through intermediate gravity; an instantaneous0.5g
     * fixture jump must correctly fail the existing FAST_MOTION detector. */
    for(unsigned n=1;n<=50;++n){hg_sample_t in=measured(0);for(unsigned k=0;k<3;++k)in.accel_g[k]+=(measured_accel[i][k]-measured_accel[0][k])*(float)n/50.0f;step(s,in,1);}
    step(s,measured(i),35);CHECK(s->r.authorized && s->r.command==i);
}
static float dot(const float *a,const float *b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
int main(void)
{
    CASE("proper signed permutation, both vectors, valid bit, decoder limits");
    hg_sample_t a={.accel_g={1,2,3},.gyro_dps={4,5,6},.valid=false};hg_final_mount_v2(&a);
    CHECK(a.accel_g[0]==-2 && a.accel_g[1]==-1 && a.accel_g[2]==-3);CHECK(a.gyro_dps[0]==-5 && a.gyro_dps[1]==-4 && a.gyro_dps[2]==-6 && !a.valid);
    CHECK(dot(a.accel_g,a.accel_g)==14);hg_final_mount_v2(&a);CHECK(a.accel_g[0]==1 && a.accel_g[1]==2 && a.accel_g[2]==3);
    hg_sample_t basis[3]={{{1,0,0},{0},true},{{0,1,0},{0},true},{{0,0,1},{0},true}};
    for(unsigned i=0;i<3;++i){hg_final_mount_v2(&basis[i]);for(unsigned j=0;j<=i;++j)CHECK(dot(basis[i].accel_g,basis[j].accel_g)==(i==j?1:0));}
    float cross[3]={basis[0].accel_g[1]*basis[1].accel_g[2]-basis[0].accel_g[2]*basis[1].accel_g[1],basis[0].accel_g[2]*basis[1].accel_g[0]-basis[0].accel_g[0]*basis[1].accel_g[2],basis[0].accel_g[0]*basis[1].accel_g[1]-basis[0].accel_g[1]*basis[1].accel_g[0]};
    CHECK(dot(cross,basis[2].accel_g)==1);
    uint8_t raw[14]={0x80,0,0x7f,0xff,0,0,0,0,0x80,0,0x7f,0xff,0,0};mpu_sample_t decoded;
    CHECK(mpu6050_decode(raw,sizeof raw,&decoded)==MPU_OK);a=(hg_sample_t){.valid=decoded.valid};memcpy(a.accel_g,decoded.accel_g,sizeof a.accel_g);memcpy(a.gyro_dps,decoded.gyro_dps,sizeof a.gyro_dps);hg_final_mount_v2(&a);CHECK(a.accel_g[1]==2 && a.gyro_dps[1]>250 && a.valid);
    CASE("measured Neutral calibration, all four independently qualified directions");
    sim_t s;
    for(unsigned i=1;i<=4;++i){boot(&s);CHECK(fabsf(s.g.reference_pitch_deg)<1 && fabsf(s.g.reference_roll_deg+2.314f)<.1f);start(&s,i);s.high=true;step(&s,measured(i),6);CHECK(!s.r.authorized && !s.h.active);step(&s,measured(5),20);CHECK(s.g.state==HG_NEUTRAL);}
    CASE("Neutral10/enter12 hysteresis and dwell; no entry from gap");
    init(&s,true);step(&s,pose(0,0),85);step(&s,pose(0,-9.9f),30);CHECK(s.g.state==HG_NEUTRAL);
    step(&s,pose(0,-11.9f),30);CHECK(s.g.state==HG_AMBIGUOUS);
    step(&s,pose(0,-12.1f),3);CHECK(s.g.state!=HG_FORWARD);step(&s,pose(0,-12.1f),30);CHECK(s.g.state==HG_FORWARD);
    step(&s,pose(0,-11),30);CHECK(s.g.state==HG_FORWARD);step(&s,pose(0,-9.9f),30);CHECK(s.g.state==HG_NEUTRAL);
    CASE("cross-axis allowance10 and existing diagonal gap10");
    init(&s,true);step(&s,pose(0,0),85);step(&s,pose(9.9f,-13),35);CHECK(s.g.state==HG_FORWARD);
    step(&s,pose(11,-16),35);CHECK(s.g.state==HG_AMBIGUOUS);step(&s,pose(11,-24),35);CHECK(s.g.state==HG_FORWARD);
    step(&s,pose(9.9f,9.9f),35);CHECK(s.g.state==HG_NEUTRAL);
    CASE("physical release STOP, fresh new press required");
    boot(&s);start(&s,1);uint32_t starts=s.r.starts;s.high=true;step(&s,measured(1),6);CHECK(!s.r.authorized && s.r.starts==starts);
    s.high=false;step(&s,measured(1),35);CHECK(!s.r.authorized);s.high=true;step(&s,measured(0),30);start(&s,1);CHECK(s.r.starts==starts+1);
    CASE("Neutral STOP, returning direction while held cannot resume");
    boot(&s);start(&s,1);starts=s.r.starts;step(&s,measured(0),35);CHECK(!s.r.authorized && !s.h.active);step(&s,measured(1),35);CHECK(!s.r.authorized && s.r.starts==starts);
    CASE("INVALID pose/gyro/NaN/stale protections and no held resume");
    boot(&s);start(&s,1);step(&s,pose(61,0),35);CHECK(s.g.state==HG_INVALID && s.g.reason==HG_POSE && !s.r.authorized && s.g.need_neutral);
    step(&s,measured(0),35);step(&s,measured(1),35);CHECK(!s.r.authorized);
    hg_sample_t bad=measured(0);bad.gyro_dps[2]=121;step(&s,bad,1);CHECK(s.g.reason==HG_FAST_MOTION);
    bad=measured(0);bad.accel_g[0]=NAN;step(&s,bad,1);CHECK(s.g.reason==HG_NONFINITE);
    bad=measured(0);hg_final_mount_v2(&bad);(void)hg_update(&s.g,&bad,s.now,s.now+100);CHECK(s.g.reason==HG_STALE && !s.r.authorized);
    CASE("held boot cannot authorize, release+Neutral+fresh press works");
    init(&s,false);step(&s,measured(0),85);step(&s,measured(1),35);CHECK(!s.r.authorized && s.r.starts==0 && !s.h.active);
    s.high=true;step(&s,measured(0),30);start(&s,1);CHECK(s.r.starts==1);
    CASE("source silence and session renewal never resume held input");
    boot(&s);start(&s,1);starts=s.r.starts;s.send=false;step(&s,measured(1),11);CHECK(!s.r.authorized && s.r.comm_hold);
    s.send=true;step(&s,measured(0),30);step(&s,measured(1),35);CHECK(!s.r.authorized && s.r.starts==starts);
    s.high=true;step(&s,measured(0),30);start(&s,1);CHECK(s.r.starts==starts+1);
    printf("PASS final mount V2: %u cases/%u checks, measured held medians + synthetic host timing; no hardware\n",cases,checks);
    return 0;
}
