#include "hand_button.h"
static void physical_step(fixture_t *f,hand_button_t *b,hg_state_t state,
                          uint32_t acquired,uint32_t now,bool high)
{ hc_snapshot_t s=sample(state,acquired); hb_step(b,&f->i,&f->h,&s,high,now); }
static fixture_t physical_arm(hand_button_t *b)
{
    fixture_t f=init(); *b=(hand_button_t){0};
    for (uint32_t t=0;t<=20;++t) physical_step(&f,b,HG_NEUTRAL,t,t,true);
    C(b->physical.state==MB_RELEASED);
    grant(&f,PROTO_PROBE,20); physical_step(&f,b,HG_NEUTRAL,21,21,true);
    report(&f,21,PROTO_STOP,0);
    grant(&f,PROTO_ARM_GATE,40); physical_step(&f,b,HG_NEUTRAL,41,41,true);
    report(&f,41,PROTO_STOP,0); C(b->physical.state==MB_RELEASED && f.h.arm_released);
    for (uint32_t t=42;t<=61;++t) {
        if (t==60) grant(&f,PROTO_ARM_GATE,t);
        physical_step(&f,b,HG_NEUTRAL,41,t,false); C(!b->arm_level);
    }
    physical_step(&f,b,HG_NEUTRAL,62,62,false);
    C(b->physical.state==MB_HELD && b->arm_level);
    report(&f,62,PROTO_STOP,PROTO_ARM_EDGE); C(f.h.arm_sent);
    return f;
}
static void button_debounce(void)
{
    momentary_button_t b={0};
    for (uint32_t t=0;t<100;++t) C(!mb_poll(&b,false,t).pressed);
    C(b.state==MB_NEED_RELEASE);
    C(!mb_poll(&b,true,100).pressed); (void)mb_poll(&b,true,119); C(b.state==MB_NEED_RELEASE);
    (void)mb_poll(&b,true,120); C(b.state==MB_RELEASED);
    (void)mb_poll(&b,false,121); (void)mb_poll(&b,false,140); C(b.state==MB_RELEASED);
    C(mb_poll(&b,false,141).pressed && b.state==MB_HELD);
    C(mb_poll(&b,true,142).released && b.state==MB_NEED_RELEASE);
    for (uint32_t t=143;t<200;++t) C(!mb_poll(&b,false,t).pressed);
    C(b.state==MB_NEED_RELEASE);
    mb_reset(&b); (void)mb_poll(&b,true,UINT32_MAX-10u);
    (void)mb_poll(&b,true,8); C(b.state==MB_NEED_RELEASE);
    (void)mb_poll(&b,true,9); C(b.state==MB_RELEASED);
    (void)mb_poll(&b,false,10); (void)mb_poll(&b,true,29); /* press bounce */
    (void)mb_poll(&b,false,30); C(!mb_poll(&b,false,49).pressed);
    C(mb_poll(&b,false,50).pressed); ++groups;
}
static void physical_hand_lifecycle(void)
{
    hand_button_t b; fixture_t f=physical_arm(&b);
    grant(&f,PROTO_RUN,80); physical_step(&f,&b,HG_NEUTRAL,81,81,false);
    report(&f,81,PROTO_STOP,0); C(!f.h.direction_created);
    grant(&f,PROTO_RUN,100); physical_step(&f,&b,HG_LEFT,101,101,false);
    report(&f,101,PROTO_LEFT,PROTO_ENABLE_HELD);
    /* Repeated cached gesture cannot delay raw release. */
    physical_step(&f,&b,HG_LEFT,101,102,true);
    C(f.h.status.blocked && b.physical.state==MB_NEED_RELEASE);
    C(take(&f,102).type==PROTO_STOP_REQUEST);
    for (uint32_t t=103;t<120;++t) physical_step(&f,&b,HG_LEFT,101,t,false);
    C(!b.arm_level && !f.h.arm_sent); none(&f,119);
    grant_id(&f,PROTO_PROBE,120,101,99);
    for (uint32_t t=121;t<=140;++t) physical_step(&f,&b,HG_NEUTRAL,t,t,false);
    C(!b.arm_level && b.physical.state==MB_NEED_RELEASE && f.h.status.locked);
    ++groups;
}
static void physical_rejections(void)
{
    for (unsigned mode=0;mode<6;++mode) {
        hand_button_t b; fixture_t f=physical_arm(&b);
        if (mode==0) { /* Release during ARM_GATE, before direction. */
            physical_step(&f,&b,HG_NEUTRAL,62,63,true);
            C(take(&f,63).type==PROTO_STOP_REQUEST); C(f.h.status.blocked);
        } else if (mode==1 || mode==2) {
            grant(&f,PROTO_RUN,80); physical_step(&f,&b,HG_FORWARD,81,81,false);
            report(&f,81,PROTO_FORWARD,PROTO_ENABLE_HELD);
            hc_snapshot_t s=sample(HG_FORWARD,81);
            if (mode==1) s.ready=false;
            else grant(&f,PROTO_RUN,159); /* isolate stale99/100 from watchdog */
            hb_step(&b,&f.i,&f.h,&s,false,mode==1?82u:181u);
            C(take(&f,mode==1?82u:181u).type==PROTO_STOP_REQUEST);
        } else if (mode==3) {
            grant_id(&f,PROTO_PROBE,80,101,77); physical_step(&f,&b,HG_NEUTRAL,81,81,false);
            C(!b.arm_level && b.physical.state==MB_NEED_RELEASE && f.h.status.locked);
        } else if (mode==4) {
            hp_complete(&f.h,(hp_token_t){f.h.status.generation,f.h.arm_serial},false);
            physical_step(&f,&b,HG_NEUTRAL,63,63,false);
            C(!b.arm_level && !f.h.arm_sent);
        } else {
            hp_fault(&f.h); physical_step(&f,&b,HG_NEUTRAL,63,63,false);
            C(!b.arm_level && b.physical.state==MB_NEED_RELEASE);
        }
    }
    ++groups;
}
static void physical_no_saved_press(void)
{
    for (unsigned mode=0;mode<5;++mode) {
        fixture_t f=init(); hand_button_t b={0};
        grant(&f,PROTO_PROBE,0);
        for (uint32_t t=1;t<=21;++t) physical_step(&f,&b,HG_NEUTRAL,t,t,true);
        if (f.h.report_pending) report(&f,21,PROTO_STOP,0);
        grant(&f,mode==4?PROTO_PROBE:PROTO_ARM_GATE,22);
        physical_step(&f,&b,HG_NEUTRAL,23,23,true);
        report(&f,23,PROTO_STOP,0);
        for (uint32_t t=24;t<=44;++t) {
            if (t==42 && mode!=0) grant(&f,PROTO_ARM_GATE,42);
            hg_state_t state=mode==1?HG_FORWARD:HG_NEUTRAL;
            /* mode2 press is eligible but no new post-Grant sample arrives. */
            uint32_t acquired=(mode==2 || (mode==3 && t<44))?23u:t;
            physical_step(&f,&b,state,acquired,t,false);
        }
        if (mode==3) { /* Valid press produced ARM, but TX slot never submitted it. */
            C(f.h.report_pending && !f.h.arm_sent && f.h.report.body.report.flags==PROTO_ARM_EDGE);
        }
        grant(&f,PROTO_ARM_GATE,62);
        physical_step(&f,&b,HG_NEUTRAL,63,63,mode==3);
        C(!f.h.arm_sent && !b.arm_level);
        if (mode==3) C(take(&f,63).type==PROTO_STOP_REQUEST);
        if (f.h.report_pending) C(f.h.report.body.report.flags==0);
    }
    ++groups;
}
