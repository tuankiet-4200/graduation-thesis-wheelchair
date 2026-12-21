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
#include "test_bridge_app.c"
#undef main
static const char *which;
static hr_hand_t sender;
static uint32_t off_at,last_submit;
static bool inject_stop;
static unsigned commands_before_voice;
static bool named(const char *s){return !strcmp(which,s);}
bool rl_use_latest(void){return true;}
bool rl_send_latest(const uint8_t *raw,size_t n,uint32_t now)
{
    hr_packet_t c;CHECK(hr_decode(raw,n,&c)==1 && c.type==HR_CHALLENGE);++rf_statuses;
    CHECK(c.command==(bridge.status.state==ICR_RUNNING?ICR_RUNNING:HR_OUTPUT_OFF));
    if(named("rf_pressure") && now>=150 && now<175)return false;
    CHECK((uint32_t)(now-last_submit)>=HR_PERIOD_MS || !last_submit);last_submit=now;
    (void)hr_hand_challenge(&sender,&publisher,&c,now);return true;
}
static bool radio_event(rl_event_t *e,uint32_t now)
{
    if(rf_once || now%20u!=1u)return false;
    rf_once=true;
    if(named("loss") && now>=181)return false;
    if(!hr_hand_fresh(&sender,now))return false;
    if(!hr_hand_sample(&sender,now-1,now) && !publisher.stop_pending)return false;
    icr_packet_t p;hr_packet_t report;
    if(!icr_hand_take(&publisher,now,now-1,true,&p))return false;
    p.hand=30;CHECK(hr_hand_report(&sender,&p,now-1,now,true,&report));
    if(named("stale_session") && now>=181)report.session=999;
    if(named("replay") && now>=181)report.seq=1;
    if(inject_stop){report.type=HR_STOP;report.flags=0;report.command=0;report.after=report.age=0;inject_stop=false;}
    *e=(rl_event_t){.at_ms=now,.length=HR_BYTES};
    if(named("queued_rf") && now>=181)e->at_ms=now-21;
    CHECK(hr_encode(&report,e->raw));return true;
}
static bool skip_uart(const icr_packet_t *p)
{return named("lost_stop") && p->type==ICR_STOP;}
static bool status_allowed(void){return !(named("uart_loss") && tick>=181);}
static void uart_packet(const icr_packet_t *p)
{
    if(p->type==ICR_MODE || p->type==ICR_VOICE_REQUEST){
        icr_packet_t result=icr_voice_receive(&controller,p,true,tick);
        uint8_t frame[ICR_FRAME_SIZE];size_t n=icr_frame(&result,frame);CHECK(n==ICR_FRAME_SIZE && rx_n+n<=sizeof rx);
        memcpy(rx+rx_n,frame,n);rx_n+=n;
    }
}
static void runtime_tick(void)
{
    if(tick==180){
        CHECK(controller.starts==1);
        CHECK(controller.authorized!= (named("mode_voice") || named("mode_voice_held")));
        if(named("uart_queue"))busy_until=400;
    }
    if(tick>=180 && controller.starts && !controller.authorized && !off_at)off_at=tick;
    bool high=tick<51 || tick>=601;
    uint8_t command=tick>=101?1u:0u;
    if(named("release") && tick>=201)high=true;
    if(named("stop") && tick==200)inject_stop=true;
    if(named("lost_stop") && tick>=181 && tick<500)radio_healthy=true;
    if(named("lost_stop") && tick==180)sender.have=false;
    if(named("callbacks") && tick==180){g_rf_link_status.tx_suspended=true;g_rf_link_status.suspensions=8;}
    if(named("mode_voice") || named("mode_voice_held")){
        if(tick>=161)command=0;
        if(tick>=181 && named("mode_voice"))high=true;
        if(tick==201){CHECK(vbl_mode(&voice,ICR_VOICE,tick));hr_bridge_invalidate(&hand_rf);commands_before_voice=commands;}
        if(tick>=250)CHECK(voice.mode==ICR_VOICE && controller.selected==ICR_VOICE && !controller.authorized);
    }
    if(named("fault_recover")){
        if(tick==200)icr_fault(&controller,ICR_MOTION);
        if(tick>=251 && tick<441){high=true;command=0;}
        if(tick>=441 && tick<501){high=false;command=0;}
        if(tick>=501 && tick<601){high=false;command=1;}
        if(tick>200 && tick<330)CHECK(controller.fault==ICR_MOTION && !controller.authorized);
        if(tick==330)CHECK(icr_recover(&controller,true,true,tick) && !controller.authorized);
        if(tick>330 && tick<501)CHECK(!controller.authorized && controller.starts==1);
    }
    icr_hand_input(&publisher,high,true,false,command,tick-1,tick);
    if(named("lost_stop") && tick>=181 && tick<500)sender.have=false;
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
    CHECK(controller.starts==(named("fault_recover")?2u:1u) && restarts==(named("fault_recover")?1u:0u));
    if(named("normal") || named("callbacks") || named("rf_pressure"))CHECK(!controller.comm_soft && !bridge_stops);
    else CHECK(off_at && off_at<=180+308);
    if(named("release"))CHECK(off_at<=221);
    if(named("stop"))CHECK(off_at<=227);
    if(named("mode_voice") || named("mode_voice_held"))CHECK(commands==commands_before_voice && controller.selected==ICR_VOICE);
    printf("PASS actual Bridge RF%u %s checks=%u START=%u off=%u STOP=%u soft=%u\n",HR_VERSION,which,checks,controller.starts,off_at,stops,controller.comm_soft);return 0;
}
