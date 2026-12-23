/* Actual Bridge loop+Voice dispatcher, real RF4/Hand/central cores; fake IO. */
#include "icr.h"
#include "hand_rf.h"
#include "espnow_link.h"
static bool radio_event(rl_event_t *,uint32_t);
static void runtime_tick(void);
static void uart_packet(const icr_packet_t *);
static bool skip_uart(const icr_packet_t *);
static bool status_allowed(void);
#define BRIDGE_RADIO_EVENT radio_event
#define BRIDGE_RUNTIME_HOOK runtime_tick
#define BRIDGE_UART_PACKET_HOOK uart_packet
#define BRIDGE_SKIP_UART skip_uart
#define BRIDGE_STATUS_ALLOWED status_allowed
#define main old_main
#include "../icr_lite/test_bridge_app.c"
#undef main
static const char *which;
static hr_hand_t sender;
static uint32_t last_submit;
static hm_hand_t remote;static unsigned controls,modes,acks,dropped_ack,mode_inputs;
static bool named(const char *s){return !strcmp(which,s);}
static bool motion_input_case(void){return named("motion_metadata");}
bool rl_use_latest(void){return true;}
bool rl_send_latest(const uint8_t *raw,size_t n,uint32_t now)
{
    hr_packet_t c;CHECK(hr_decode(raw,n,&c)==1);++rf_statuses;
    if(c.type==HR_MODE_RESULT){
        if(named("ack_submission_fail") && !dropped_ack){++dropped_ack;return false;}
        CHECK(hm_hand_result(&remote,&c,30));++acks;return true;
    }
    CHECK(c.type==HR_CHALLENGE);
    if(named("rf_pressure") && now>=150 && now<175)return false;
    CHECK((uint32_t)(now-last_submit)>=HR_PERIOD_MS || !last_submit);last_submit=now;
    (void)hr_hand_challenge(&sender,&publisher,&c,now);return true;
}
static bool radio_event(rl_event_t *e,uint32_t now)
{
    if(rf_once)return false;
    hr_packet_t report;
    if(hm_hand_packet(&remote,&sender,30,now-1,now,true,&report)){
        rf_once=true;++controls;remote.assembling=false;remote.waiting=true;remote.sent_at=now;
        *e=(rl_event_t){.at_ms=now,.length=HR_BYTES};CHECK(hr_encode(&report,e->raw));return true;
    }
    if(!rf_once && sender.have && now%20u==2u){
        hr_packet_t p={.type=HR_REPORT,.session=sender.challenge.session,.bridge=20,.hand=30,
            .challenge=sender.challenge.challenge,.seq=now,.flags=HR_SAMPLE|HR_INPUT_VALID,
            .after=(uint16_t)(now-sender.received_at),.age=0};
        if(motion_input_case()){
            p.flags|=ICR_VALID;
            if(now>=100 && now<450){
                p.flags|=ICR_PRESS|HR_INPUT_HELD;p.intent=1;
                if(now<200 || now>=300)p.flags|=ICR_ENABLE;
                else p.flags=(uint8_t)(HR_SAMPLE|HR_INPUT_VALID|HR_INPUT_HELD|ICR_PRESS);
                if(now>=300)p.command=1;
            }
        }
        if(p.after && p.after<HR_TTL_MS){rf_once=true;*e=(rl_event_t){.at_ms=now,.length=HR_BYTES};CHECK(hr_encode(&p,e->raw));return true;}
    }
    return false;
}
static bool skip_uart(const icr_packet_t *p)
{return named("lost_stop") && p->type==ICR_STOP;}
static bool status_allowed(void){return !(named("uart_loss") && tick>=181);}
static void uart_packet(const icr_packet_t *p)
{
    if(p->type==ICR_COMMAND && (p->flags&ICR_INPUT_VALID))++mode_inputs;
    if(p->type==ICR_MODE)++modes;
    if(p->type==ICR_MODE || p->type==ICR_VOICE_REQUEST){
        icr_packet_t result=icr_voice_receive(&controller,p,true,tick);
        uint8_t frame[ICR_FRAME_SIZE];size_t n=icr_frame(&result,frame);CHECK(n==ICR_FRAME_SIZE && rx_n+n<=sizeof rx);
        memcpy(rx+rx_n,frame,n);rx_n+=n;
    }
}
static void runtime_tick(void)
{
    if(motion_input_case()){
        if(tick==180)CHECK(controller.hand_control && controller.hand_neutral && !controller.starts);
        return;
    }
    if(named("idle_input_only") || named("armed_input_suppressed")){
        if(named("armed_input_suppressed")){voice.phase=VBL_ARMED;voice.arm_at=tick;voice.protocol.bound=true;}
        CHECK(!controller.starts && !controller.authorized);return;
    }
    hm_hand_tick(&remote,tick);
    /* Retained fake loop ends at650ms: first request early enough to
     * observe the unchanged500ms UI deadline and one later manual query. */
    if(tick==(named("ack_submission_fail")?10u:100u) || tick==(named("ack_submission_fail")?550u:450u))hm_hand_gesture(&remote,20,tick);
    if(tick==400)CHECK(controller.selected==ICR_VOICE && acks==(named("ack_submission_fail")?0u:1u));
    if(tick>=700 && !named("ack_submission_fail"))CHECK(controller.selected==ICR_HAND && acks==2);
    CHECK(!controller.starts && !controller.authorized);
}
int __wrap_fcntl(int fd,int cmd,...){(void)fd;(void)cmd;return 0;}
ssize_t __wrap_read(int fd,void *p,size_t n){(void)fd;(void)p;(void)n;return -1;}
void vudp_listener_init(vudp_listener_t *p){memset(p,0,sizeof *p);p->fd=-1;}
void vudp_listener_poll(vudp_listener_t *p,bool online,uint32_t generation,uint32_t at,uint16_t port)
{(void)p;(void)online;(void)generation;(void)at;(void)port;}
int main(int argc,char **argv)
{
    assert(argc==2);which=argv[1];scenario="rf_contract";icr_init(&controller,session);icr_hand_init(&publisher,30);
    if(setjmp(done)==0)app_main();
    CHECK(!bridge.fault && !controller.fault && !controller.authorized);
    if(motion_input_case()){
        CHECK(controller.starts==1 && !controller.authorized && !controller.intent);
        printf("PASS actual Bridge held Neutral/restrict/direction/release metadata START=%u\n",controller.starts);return 0;
    }
    if(named("idle_input_only") || named("armed_input_suppressed")){
        CHECK(!controller.starts && !controls && !modes);
        CHECK(named("idle_input_only")?mode_inputs>0:mode_inputs==0);
        printf("PASS actual Bridge %s mode-only UART packets=%u; no START/lease credit\n",which,mode_inputs);return 0;
    }
    CHECK(!controller.starts && controls==2 && !hmb_busy(&hand_mode_control));
    CHECK(modes==(named("ack_submission_fail")?1u:2u) && acks==(named("ack_submission_fail")?1u:2u));
    if(named("ack_submission_fail"))CHECK(dropped_ack==1 && controller.selected==ICR_VOICE);
    printf("PASS actual Bridge Triple Click %s checks=%u modes=%u ACK=%u START=0\n",which,checks,modes,acks);return 0;
}
