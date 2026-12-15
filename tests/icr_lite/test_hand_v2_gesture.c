/* Actual production classifier/hc_capture -> Hand -> Bridge -> central core.
 * Calibration reference/poses/radio are modeled, no MPU or hardware IO. */
#define main retained_lite_main
#include "test_lite.c"
#undef main
#include "hand_control_input.h"
#include <math.h>
static hand_gesture_t classifier;
static uint32_t acquired;
static void pose_step(unsigned ms,uint8_t d)
{
    for(unsigned j=0;j<ms;++j){
        ++now;icr_tick(&r,now);
        if(now%40u==0u){icr_packet_t p=icr_status(&r,now);icr_bridge_status(&b,&p,now);icr_hand_status(&h,&b.status,now);}
        if(now%20u==0u){
            float pitch=0,roll=0;
            if(d==1)roll=-18;else if(d==2)roll=18;else if(d==3)pitch=-18;else if(d==4)pitch=18;
            const float rad=.017453292519943295f;
            hg_sample_t sample={.valid=true,.accel_g={-sinf(pitch*rad),sinf(roll*rad)*cosf(pitch*rad),cosf(roll*rad)*cosf(pitch*rad)}};
            acquired=now;(void)hg_update(&classifier,&sample,now,now);
        }
        hc_snapshot_t s=hc_capture(&classifier,true,acquired);
        bool ok=s.ready && s.state>=HG_NEUTRAL && s.state<=HG_RIGHT;
        icr_hand_input(&h,high,ok,s.transitioning,ok?(uint8_t)(s.state-HG_NEUTRAL):0,acquired,now);
        icr_packet_t p;if(icr_hand_take(&h,now,acquired,ok,&p))(void)icr_bridge_receive(&b,&p,now,now);
        if(icr_bridge_take(&b,now,&p))wire(p);
    }
}
int main(void)
{
    reset();hg_config_t c=hg_default_config();c.enter_deg=12;c.neutral_deg=10;
    c.forward_axis=1;c.forward_sign=-1;c.left_sign=-1;c.mapping_verified=true;
    CHECK(hg_init(&classifier,c));classifier.calibrated=true;
    pose_step(240,0);CHECK(classifier.state==HG_NEUTRAL && r.released);
    high=false;pose_step(40,0);CHECK(h.active && r.hand_control && !r.authorized);
    for(uint8_t d=1;d<=4;++d){
        uint32_t before=r.starts;pose_step(450,d);CHECK(r.authorized && r.command==d && r.starts==before+1);
        uint64_t epoch=r.session;uint32_t t=now;
        do{pose_step(1,0);}while(classifier.state!=HG_NEUTRAL && now-t<499u);
        CHECK(classifier.state==HG_NEUTRAL && now-t>=120u && now-t<500u);
        pose_step(1,0);CHECK(h.active && r.hand_control && !r.authorized && r.session==epoch);
        printf("Neutral recognition after filtered pose change: %u ms; no extra Neutral dwell\n",now-t);
    }
    high=true;pose_step(1,0);CHECK(!h.active && !r.authorized);
    printf("PASS actual classifier/HAND V2 four successive held gestures: %u checks;20ms samples/120ms dwell unchanged\n",checks);
    return 0;
}
