/* Read-only motor proof: existing Motion qualification on copies, no HAL/IO. */
#define main retained_motion_main
#include "../icr_motion/test_motion.c"
#undef main
int main(void)
{
    fixture_t f;init(&f,true);start(&f,1);run(&f,8,1);
    icr_fault(&f.r,ICR_TRANSPORT);b2_restrict(&f.b,&f.r,f.now);
    for(unsigned i=0;i<50;++i)step(&f,0,0,true,0,ICR_VALID);
    CHECK(b2_recovery_stationary(&f.b,f.now));b2_motion_t saved=f.b;
    CHECK(b2_recovery_stationary(&f.b,f.now));CHECK(!memcmp(&saved,&f.b,sizeof saved));
    CHECK(!b2_recovery_stationary(&f.b,f.now+f.b.motion.config.feedback_age_ms+1u));
    CHECK(!b2_recovery_stationary(&f.b,f.now-1u));
    for(unsigned k=0;k<9;++k){
        b2_motion_t probe=f.b;
        switch(k){
        case 0:probe.active=true;break;
        case 1:probe.input.authorized=true;break;
        case 2:probe.pi[0].result.enabled=true;break;
        case 3:probe.duty[1]=1;break;
        case 4:probe.motion.output.drive_permit=true;break;
        case 5:probe.input.feedback.right_a.valid=0;break;
        case 6:probe.input.left_speed.valid=0;break;
        case 7:probe.faults|=B2_DRIVER;break;
        default:probe.input.right_speed.rpm=1;break;
        }
        CHECK(!b2_recovery_stationary(&probe,f.now));
    }
    /* Pure central policy gates independent of trusting the HW predicate. */
    f.r.selected=ICR_VOICE;
    icr_packet_t p={.type=ICR_MODE,.source=ICR_BRIDGE,.bridge=33,.session=f.r.session,
        .seq=100,.beacon=f.now,.command=ICR_HAND};
    for(unsigned k=0;k<6;++k){
        icr_runtime_t runtime=f.r;icr_packet_t q=p;bool proof=true;
        if(k==0)proof=false;
        if(k==1)--q.session;
        if(k==2)q.beacon=f.now-ICR_BEACON_MS-1u;
        if(k==3){runtime.mode_bridge=33;runtime.mode_seq=100;}
        if(k==4)q.command=ICR_VOICE;
        if(k==5)q.command=0;
        icr_packet_t reply=icr_recovery_mode_hand(&runtime,&q,proof,f.now);
        CHECK(reply.flags==ICR_R_REJECTED&&runtime.fault==f.r.fault&&runtime.selected==ICR_VOICE);
        CHECK(!runtime.authorized&&!runtime.command&&runtime.starts==f.r.starts);
    }
    icr_runtime_t runtime=f.r;icr_packet_t reply=icr_recovery_mode_hand(&runtime,&p,true,f.now);
    CHECK(reply.flags==ICR_R_MODE&&reply.state==ICR_FAULT&&runtime.selected==ICR_HAND);
    CHECK(runtime.fault==f.r.fault&&!runtime.authorized&&!runtime.source_released&&!runtime.released);
    p=(icr_packet_t){.type=ICR_STOP,.source=ICR_HAND};CHECK(icr_receive(&runtime,&p,f.now));CHECK(runtime.fault&&!runtime.authorized);
    printf("PASS F-01 read-only/stale/invalid/authority proof gates %u checks; host only\n",checks);return 0;
}
