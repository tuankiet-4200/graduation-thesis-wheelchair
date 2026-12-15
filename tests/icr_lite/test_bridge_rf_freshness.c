/* Actual Bridge loop + Hand publisher + central B-Lite core + RF TX owner.
 * Scripted peripherals and callback latency, not measured radio timing. */
#include "icr.h"
#include "espnow_link.h"
static void contract_tick(void);
static bool contract_idle(void);
static bool contract_send(const uint8_t *,size_t,uint32_t,const icr_packet_t *);
static bool contract_packet(icr_packet_t *,uint32_t);
#define BRIDGE_RUNTIME_HOOK contract_tick
#define BRIDGE_RADIO_IDLE contract_idle
#define BRIDGE_RADIO_SEND contract_send
#define BRIDGE_RF_PACKET_HOOK contract_packet
#define main unused_retained_main
#include "test_bridge_app.c"
#undef main
static const char *test_case;
static rl_tx_t owner;
static uint32_t callback_at,delayed_ticket,loss_at,stop_tick,stops_at_loss;
static unsigned delayed,completed;
static bool recorded_loss;
static bool named(const char *s){return strcmp(test_case,s)==0;}
static bool contract_idle(void){return !owner.active && !owner.fault;}
static void publish_radio(void)
{
    g_rf_link_status.timeouts=owner.timeouts;
    g_rf_link_status.suspensions=owner.timeouts+g_rf_link_status.send_errors;
    g_rf_link_status.tx_suspended=owner.suspended;
    g_rf_link_status.recovered=owner.recovered;
}
static bool contract_send(const uint8_t *raw,size_t n,uint32_t now,const icr_packet_t *p)
{
    CHECK(rl_tx_start(&owner,raw,n,now));
    /* RF receipt is distinct from its completion notification at the sender. */
    icr_hand_status(&publisher,p,now);
    callback_at=now+1;
    if(now>=140 && (!delayed || (named("consecutive") && delayed<3))){
        ++delayed;delayed_ticket=owner.ticket;
        callback_at=now+80;
        if(named("missing") || named("release") || named("stop") || named("rearm"))callback_at=0;
        if(named("send_error")){++g_rf_link_status.send_errors;owner.suspended=true;}
    }
    publish_radio();return !named("send_error");
}
static bool contract_packet(icr_packet_t *p,uint32_t now)
{
    if(now>=181){
        if(named("loss"))return false;
        if(named("stale_session"))p->session=999;
        if(named("stale_proof"))p->beacon=1;
        if(named("stop") && now>=221 && !stop_tick){
            CHECK(owner.active && owner.suspended);
            p->type=ICR_STOP;p->command=0;p->flags=0;stop_tick=now;
        }
    }
    return true;
}
static void contract_tick(void)
{
    if(controller.starts && !controller.authorized && !recorded_loss){
        recorded_loss=true;loss_at=tick;stops_at_loss=controller.stops;
    }
    if(callback_at && tick>=callback_at){
        CHECK(owner.active);
        if(owner.suspended)CHECK(owner.ticket==delayed_ticket);
        CHECK(rl_tx_complete(&owner,owner.ticket,true));++completed;callback_at=0;
    }
    rl_tx_poll(&owner,tick);publish_radio();
    if(named("rearm") && tick==401){
        CHECK(owner.active && owner.suspended && recorded_loss);
        CHECK(rl_tx_complete(&owner,owner.ticket,true));++completed;
        CHECK(controller.starts==1 && !controller.authorized);
    }
    bool high=tick<51 || tick>=601;
    uint8_t command=tick>=101?1u:0u;
    if(named("release") && tick>=231)high=true;
    if(named("rearm")){
        if(tick>=421 && tick<461){high=true;command=0;}
        else if(tick>=461 && tick<521){high=false;command=0;}
        else if(tick>=521 && tick<601){high=false;command=1u;}
    }
    icr_hand_input(&publisher,high,true,false,command,tick,tick);
    if(tick==140)CHECK(controller.authorized && controller.starts==1);
    if(tick==201 && (named("delayed") || named("consecutive")))CHECK(controller.authorized);
    if(named("rearm") && tick>=401 && tick<521)CHECK(controller.starts==1 && !controller.authorized);
}
int main(int argc,char **argv)
{
    assert(argc==2);test_case=argv[1];scenario="rf_contract";
    icr_init(&controller,session);icr_hand_init(&publisher,30);
    if(setjmp(done)==0)app_main();
    CHECK(!bridge.fault && !owner.fault && controller.starts>=1);
    if(named("delayed") || named("consecutive")){
        CHECK(controller.starts==1 && !controller.comm_soft && !bridge_stops);
        CHECK(owner.timeouts==(named("consecutive")?3u:1u) && owner.recovered==owner.timeouts);
    }else if(named("missing")){
        CHECK(recorded_loss && controller.comm_soft==1 && !controller.authorized && !bridge_stops);
        CHECK(owner.active && owner.suspended && owner.timeouts==1);
        CHECK(controller.comm_cause==1 && controller.comm_at==controller.comm_beacon+160u);
        CHECK(loss_at==controller.comm_at);
    }else if(named("rearm")){
        CHECK(controller.comm_soft==1 && controller.starts==2 && restarts==1 && !controller.authorized);
    }else if(named("loss") || named("stale_session") || named("stale_proof")){
        CHECK(controller.comm_soft>=1 && controller.starts==1 && !controller.authorized && recorded_loss);
        CHECK(!bridge_stops && loss_at<381);
    }else if(named("release")){
        CHECK(recorded_loss && loss_at<270 && controller.starts==1 && !controller.authorized);
    }else if(named("stop")){
        CHECK(stops>=1 && recorded_loss && loss_at<=stop_tick+6 && controller.starts==1);
    }else if(named("send_error"))CHECK(stops>=1 && recorded_loss && controller.starts==1);
    else CHECK(0);
    CHECK(!controller.authorized && !controller.command && controller.output_inhibited);
    printf("PASS RF freshness %s checks=%u starts=%lu loss=%lu central_stops=%lu bridge_stop=%u timeouts=%lu recovered=%lu callbacks=%u loss_stops=%lu\n",
        test_case,checks,(unsigned long)controller.starts,(unsigned long)loss_at,(unsigned long)controller.stops,bridge_stops,
        (unsigned long)owner.timeouts,(unsigned long)owner.recovered,completed,(unsigned long)stops_at_loss);
    return 0;
}
