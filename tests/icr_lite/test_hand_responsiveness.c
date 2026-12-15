/* Real classifier -> Hand -> Bridge -> STM32 core; genuine20ms trajectories. */
#define main retained_core_main
#include "test_lite.c"
#undef main
#include "hand_control_input.h"
#include <math.h>
static hand_gesture_t g;
static float pitch,roll;
static uint32_t acquisition;
static uint32_t first_neutral;
static float pose_step=1.8f;
static void pose(unsigned ms,float target_pitch,float target_roll)
{
    for(unsigned j=0;j<ms;++j){
        ++now;icr_tick(&r,now);
        if(now%40u==0u){icr_packet_t p=icr_status(&r,now);icr_bridge_status(&b,&p,now);icr_hand_status(&h,&b.status,now);}
        if(now%20u==0u){
            /* Bounded90deg/s approach, below unchanged120deg/s invalid threshold. */
            float dp=fmaxf(-pose_step,fminf(pose_step,target_pitch-pitch));
            float dr=fmaxf(-pose_step,fminf(pose_step,target_roll-roll));
            float length=sqrtf(dp*dp+dr*dr);
            if(length>pose_step){dp*=pose_step/length;dr*=pose_step/length;}
            pitch+=dp;roll+=dr;
            const float rad=.017453292519943295f;
            hg_sample_t s={.valid=true,.accel_g={-sinf(pitch*rad),sinf(roll*rad)*cosf(pitch*rad),cosf(roll*rad)*cosf(pitch*rad)},
                .gyro_dps={dr*50.0f,dp*50.0f,0}};
            acquisition=now;(void)hg_update(&g,&s,now,now);
            if(g.state==HG_NEUTRAL && !first_neutral)first_neutral=now;
        }
        hc_snapshot_t s=hc_capture(&g,true,acquisition);bool valid_pose=s.ready;
        icr_hand_input(&h,high,valid_pose,s.transitioning,valid_pose?(uint8_t)(s.state-HG_NEUTRAL):0,acquisition,now);
        icr_packet_t p;
        if(icr_hand_take(&h,now,acquisition,valid_pose,&p))(void)icr_bridge_receive(&b,&p,now,now);
        if(icr_bridge_take(&b,now,&p))wire(p);
    }
}
static void configured(bool optimized)
{
    reset();pitch=roll=0;acquisition=0;first_neutral=0;
    hg_config_t c=hg_default_config();c.enter_deg=optimized?14:12;c.neutral_deg=optimized?12:10;
    c.neutral_dwell_ms=optimized?40u:0u;c.forward_axis=1;c.forward_sign=-1;c.left_sign=-1;c.mapping_verified=true;
    CHECK(hg_init(&g,c));g.calibrated=true;pose(240,0,0);CHECK(g.state==HG_NEUTRAL && r.released);
    high=false;pose(40,0,0);CHECK(h.active && r.hand_control);
}
static void direction(uint8_t d,unsigned ms)
{pose(ms,d==3?-20.0f:d==4?20.0f:0,d==1?-20.0f:d==2?20.0f:0);}
int main(void)
{
    CASE("old10deg Neutral rejects imperfect11/11deg, candidate12deg accepts without motion");
    for(unsigned optimized=0;optimized<=1;++optimized){
        configured(optimized!=0);direction(1,600);CHECK(r.authorized);
        pose(500,11,-11);
        CHECK(!r.authorized && h.active);
        CHECK((g.state==HG_NEUTRAL)==(optimized!=0));
        printf("profile%u imperfect Neutral state=%s control=%u\n",optimized,hg_state_name(g.state),h.active);
    }
    CASE("four natural imperfect-Neutral transitions, continuously held");
    configured(true);uint64_t session=r.session;
    for(uint8_t d=1;d<=4;++d){
        direction(d,650);CHECK(r.authorized && r.command==d && r.session==session && !high);
        pose(500,11,-11);CHECK(g.state==HG_NEUTRAL && !r.authorized && h.active && r.session==session);
    }
    CHECK(r.starts==4);
    CASE("slow/fast qualified Neutral trajectories reduce recognition latency without changing direction dwell");
    for(unsigned speed=0;speed<2;++speed){
        uint32_t latency[2];pose_step=speed?1.8f:.6f;
        for(unsigned optimized=0;optimized<2;++optimized){
            configured(optimized!=0);direction(1,1000);CHECK(r.authorized);
            first_neutral=0;uint32_t begin=now;pose(1000,0,0);
            CHECK(first_neutral && !r.authorized && h.active);latency[optimized]=first_neutral-begin;
        }
        CHECK(latency[1]<latency[0]);
        printf("modeled%udeg/s Neutral old=%ums new=%ums\n",speed?90:30,latency[0],latency[1]);
    }
    pose_step=1.8f;
    CASE("direct direction failure stops, cannot resume old gesture; genuine Neutral recovers");
    configured(true);direction(1,600);uint32_t starts=r.starts;session=r.session;
    /* Wide diagonal trajectory avoids a valid Neutral region. */
    pose(400,-20,-20);pose(700,-20,20);direction(2,650);CHECK(!r.authorized && h.active && r.hand_control && h.need_neutral);
    pose(400,20,20);pose(700,20,-20);direction(1,400);CHECK(!r.authorized && r.starts==starts);
    pose(500,0,0);direction(3,650);CHECK(r.authorized && r.starts==starts+1 && r.session==session);
    CASE("boundary noise and low-amplitude natural motion never initiate direction");
    configured(true);starts=r.starts;
    for(unsigned i=0;i<100;++i)pose(20,11.5f+(i%2u?.7f:-.7f),-11.5f);
    CHECK(!r.authorized && r.starts==starts && !r.fault);
    pose(300,0,0);pose(800,0,-13);CHECK(!r.authorized); /* Below entry14. */
    CASE("Neutral needs3 distinct samples40ms; retained direction dwell120ms");
    hg_config_t c=hg_default_config();c.enter_deg=14;c.neutral_deg=12;c.neutral_dwell_ms=40;c.mapping_verified=true;
    CHECK(hg_init(&g,c));g.calibrated=true;g.need_neutral=false;
    hg_sample_t s={.valid=true,.accel_g={0,0,1}};
    CHECK(hg_update(&g,&s,100,100)!=HG_NEUTRAL);
    CHECK(hg_update(&g,&s,120,120)!=HG_NEUTRAL);
    CHECK(hg_update(&g,&s,140,140)==HG_NEUTRAL);
    /* Duplicate acquisition invalidates, never earns dwell. */
    CHECK(hg_update(&g,&s,140,140)==HG_INVALID);
    c.neutral_dwell_ms=20;CHECK(!hg_init(&g,c));c.neutral_dwell_ms=121;CHECK(!hg_init(&g,c));
    CASE("release/freshness failure during ordinary recovery still revokes");
    configured(true);direction(1,600);pose(400,-20,-20);CHECK(h.active);
    high=true;pose(1,-20,-20);CHECK(!h.active && !r.authorized);
    high=false;pose(500,0,0);direction(1,500);CHECK(!r.authorized);
    printf("PASS responsive classifier/control: %u cases/%u checks; modeled inputs only\n",cases,checks);return 0;
}
