#define _POSIX_C_SOURCE 200809L
#define main retained_hand_fixture_main
#include "../icr_motion/test_motion.c"
#undef main
#include "voice_b_lite.h"
#include "voice_udp_listener.h"
#include <time.h>
static uint32_t clock_ms(void)
{
    struct timespec t;CHECK(clock_gettime(CLOCK_MONOTONIC,&t)==0);
    return (uint32_t)((uint64_t)t.tv_sec*1000u+(uint64_t)t.tv_nsec/1000000u);
}
static icr_packet_t wire(icr_packet_t p,uint32_t now)
{
    uint8_t data[ICR_FRAME_SIZE];icr_parser_t parser={0};icr_packet_t q={0};
    size_t n=icr_frame(&p,data);CHECK(n==ICR_FRAME_SIZE);
    for(size_t i=0;i<n;++i){int result=icr_parse(&parser,data[i],now,&q);if(i+1==n)CHECK(result==1);}
    return q;
}
int main(int argc,char **argv)
{
    CHECK(argc==2);const char *scenario=argv[1];
    fixture_t f;init(&f,true);vbl_t v;vbl_init(&v,33);
    icr_packet_t status=icr_status(&f.r,f.now),p;
    vbl_status(&v,&status,f.now);CHECK(vbl_mode(&v,ICR_VOICE,f.now));CHECK(vbl_take(&v,f.now,&p));
    icr_packet_t result=icr_voice_receive(&f.r,&p,true,f.now);vbl_result(&v,&result);
    vudp_listener_t listener;vudp_listener_init(&listener);
    listener.context=&v;listener.receive=vbl_receive;listener.reply=vbl_reply;listener.reset=vbl_reset;
    vudp_listener_poll(&listener,true,1,f.now,0);
    CHECK(listener.fd>=0);printf("{\"port\":%u}\n",listener.bound_port);fflush(stdout);
    uint32_t base=clock_ms(),last=f.now,report_at=0,result_at=0;bool delayed=false,dropped=false,revoked=false;
    icr_packet_t delayed_result={0};
    uint32_t sample_seq=f.feedback.feedback.right_a.sample_count;
    bool fault_logged=false;
    while((uint32_t)(clock_ms()-base)<6500){
        f.now=320u+clock_ms()-base;
        if(f.now-last>=10u){
            sample(&f,f.b.active?f.directions[0]*7:0,f.b.active?f.directions[1]*7:0);
            ++sample_seq;
            f.feedback.feedback.right_a.sample_count=sample_seq;
            f.feedback.feedback.left_b.sample_count=sample_seq;
            f.feedback.right_speed.sample_count=sample_seq;
            f.feedback.left_speed.sample_count=sample_seq;
            b2_step(&f.b,&f.r,&f.feedback,f.now);last=f.now;
        }
        if(f.r.fault && !fault_logged){
            fprintf(stderr,"FAULT now=%u origin=%u motion=%u odom=%u monitor=%u stage=%u\n",f.now,
                f.b.first.origin,f.b.first.motion_reason,f.b.first.odom_reason,f.b.first.monitor_reason,f.b.first.stage);
            fault_logged=true;
        }
        if(f.now-report_at>=40u){status=wire(icr_status(&f.r,f.now),f.now);vbl_status(&v,&status,f.now);report_at=f.now;}
        if(!strcmp(scenario,"revoke") && f.b.active && !revoked && f.now-f.b.motion.start_ms>=120u){
            icr_packet_t stop_packet={.type=ICR_STOP,.source=ICR_HAND};
            CHECK(icr_receive(&f.r,&stop_packet,f.now));b2_restrict(&f.b,&f.r,f.now);revoked=true;
        }
        if(delayed && f.now>=result_at){vbl_result(&v,&delayed_result);delayed=false;}
        vudp_listener_poll(&listener,true,1,f.now,0);vbl_tick(&v,f.now);
        if(vbl_take(&v,f.now,&p)){
            p=wire(p,f.now);
            if(p.type==ICR_STOP){CHECK(icr_receive(&f.r,&p,f.now));b2_restrict(&f.b,&f.r,f.now);}
            else{
                bool stationary=!f.b.active && f.b.motion.output.state==MOTION_DISABLED &&
                    f.b.motion.output.stationary_ms>=f.b.motion.config.stationary_ms;
                result=icr_voice_receive(&f.r,&p,stationary,f.now);
                b2_restrict(&f.b,&f.r,f.now);
                if(f.r.fault && result.flags<=ICR_R_CONTINUING)result.flags=ICR_R_FAULT;
                result=wire(result,f.now);
                bool drop=!dropped && ((!strcmp(scenario,"drop-start") && p.flags==ICR_V_START) ||
                    (!strcmp(scenario,"drop-keep") && p.flags==ICR_V_KEEP));
                if(drop)dropped=true;
                else if(!strcmp(scenario,"delay")){delayed_result=result;delayed=true;result_at=f.now+20u;}
                else vbl_result(&v,&result);
            }
        }
        struct timespec pause={0,1000000};(void)nanosleep(&pause,NULL);
    }
    vudp_listener_close(&listener);icr_stop_local(&f.r);b2_restrict(&f.b,&f.r,f.now);
    printf("{\"starts\":%lu,\"fault\":%u,\"authorized\":%s,\"output\":%s}\n",
        (unsigned long)f.b.starts,f.r.fault,f.r.authorized?"true":"false",f.output?"true":"false");
    return 0;
}
