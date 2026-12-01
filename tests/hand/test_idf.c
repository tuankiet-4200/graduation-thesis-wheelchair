#include "idf_shim.h"
#include "espnow_link.h"
#include "hand_policy.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned checks,locked,count,head,tail,capacity,item_size,calls;
static uint8_t *storage;
static uint8_t *obs_storage;
static bool obs_full;
static uint32_t tick;
static int send_result;
static uint32_t send_delay_ms;
static bool inline_callback;
static bool wifi_started,now_started;
static esp_now_recv_cb_t rx_callback;
static esp_now_send_cb_t tx_callback;
static const uint8_t peer_mac[6]={2,1,2,3,4,5}, local_mac[6]={2,6,7,8,9,10};
#define C(x) do { ++checks; if (!(x)) { fprintf(stderr,"FAIL SDK mock %d %s\n",__LINE__,#x); exit(1); } } while(0)
void fake_lock(void) { C(!locked); locked=1; }
void fake_unlock(void) { C(locked==1); locked=0; }
QueueHandle_t xQueueCreateStatic(unsigned cap,unsigned size,uint8_t *s,StaticQueue_t *control)
{
    C(control!=NULL && size==sizeof(rl_event_t));
    if(cap==1) { C(obs_storage==NULL);obs_storage=s;return s; }
    C(cap==8);capacity=cap;item_size=size;storage=s;return s;
}
int xQueueSend(QueueHandle_t q,const void *p,unsigned timeout)
{ C(!locked && q==storage && timeout==0); if(count==capacity)return 0; memcpy(storage+head*item_size,p,item_size); head=(head+1)%capacity; ++count; return pdTRUE; }
int xQueueReceive(QueueHandle_t q,void *p,unsigned timeout)
{
 C(!locked && timeout==0);
 if(q==obs_storage && obs_storage) { if(!obs_full)return 0;memcpy(p,obs_storage,sizeof(rl_event_t));obs_full=false;return pdTRUE; }
 C(q==storage);if(!count)return 0;memcpy(p,storage+tail*item_size,item_size);tail=(tail+1)%capacity;--count;return pdTRUE;
}
int xQueueOverwrite(QueueHandle_t q,const void *p)
{ C(!locked && obs_storage && q==obs_storage);memcpy(obs_storage,p,sizeof(rl_event_t));obs_full=true;return pdTRUE; }
unsigned uxQueueMessagesWaiting(QueueHandle_t q) { C(!locked && q==storage);return count; }
int64_t esp_timer_get_time(void) { return (int64_t)tick*1000; }
esp_err_t esp_read_mac(uint8_t *m,int kind) { C(kind==ESP_MAC_WIFI_STA); memcpy(m,local_mac,6); return ESP_OK; }
esp_err_t nvs_flash_init(void) { return ESP_OK; }
esp_err_t esp_netif_init(void) { return ESP_OK; }
esp_err_t esp_event_loop_create_default(void) { return ESP_OK; }
esp_err_t esp_wifi_init(const wifi_init_config_t *c) { C(c!=NULL); return ESP_OK; }
esp_err_t esp_wifi_set_storage(int i) { C(i==WIFI_STORAGE_RAM); return ESP_OK; }
esp_err_t esp_wifi_set_mode(int i) { C(i==WIFI_MODE_STA); return ESP_OK; }
esp_err_t esp_wifi_start(void) { wifi_started=true; return ESP_OK; }
esp_err_t esp_wifi_set_channel(uint8_t ch,wifi_second_chan_t s) { C(wifi_started && ch==6 && s==WIFI_SECOND_CHAN_NONE); return ESP_OK; }
esp_err_t esp_wifi_set_ps(int p) { C(p==WIFI_PS_NONE); return ESP_OK; }
esp_err_t esp_wifi_get_channel(uint8_t *ch,wifi_second_chan_t *s) { *ch=6; *s=WIFI_SECOND_CHAN_NONE; return ESP_OK; }
esp_err_t esp_wifi_get_mac(int i,uint8_t *m) { C(i==WIFI_IF_STA); memcpy(m,local_mac,6); return ESP_OK; }
esp_err_t esp_now_init(void) { C(wifi_started); now_started=true; return ESP_OK; }
esp_err_t esp_now_add_peer(const esp_now_peer_info_t *p) { C(now_started && p->channel==6 && p->ifidx==WIFI_IF_STA && !p->encrypt && memcmp(p->peer_addr,peer_mac,6)==0); return ESP_OK; }
esp_err_t esp_now_register_recv_cb(esp_now_recv_cb_t cb) { rx_callback=cb; return ESP_OK; }
esp_err_t esp_now_register_send_cb(esp_now_send_cb_t cb) { tx_callback=cb; return ESP_OK; }
esp_err_t esp_now_send(const uint8_t *p,const uint8_t *raw,size_t n) {
 C(!locked && memcmp(p,peer_mac,6)==0 && raw!=NULL && (n==18 || n==27 || n==34));
 ++calls;tick+=send_delay_ms;
 if(inline_callback) tx_callback(peer_mac,ESP_NOW_SEND_SUCCESS);
 return send_result;
}
static void init(void)
{ uint8_t peer[6]; C(rl_init(peer)); C(memcmp(peer,peer_mac,6)==0 && rl_idle() && rx_callback && tx_callback); }
static void inject(uint8_t byte)
{
    uint8_t src[6],dest[6],raw[27]; memcpy(src,peer_mac,6); memcpy(dest,local_mac,6); memset(raw,byte,sizeof raw);
    wifi_pkt_rx_ctrl_t ctrl={.channel=6}; esp_now_recv_info_t info={src,dest,&ctrl};
    rx_callback(&info,raw,sizeof raw);
    memset(raw,0,sizeof raw); memset(src,0,sizeof src); memset(dest,0,sizeof dest); ctrl.channel=0;
}
static proto_packet_t packet(void)
{ proto_packet_t p={.version=1,.type=PROTO_GRANT,.source=PROTO_STM32,.epoch=123,.seq=5}; p.body.grant.bridge_boot_id=99; return p; }
static void copy_and_overflow(void)
{
    init(); tick=7; inject(0xaa); rl_event_t e; C(rl_event(&e,7));
    C(!e.tx && e.at_ms==7 && e.length==27 && memcmp(e.peer,peer_mac,6)==0);
    for(size_t i=0;i<e.length;++i)C(e.raw[i]==0xaa); /* No pointers survived callback. */
    uint8_t src[6],dest[6],raw[34]={0}; memcpy(src,peer_mac,6); memcpy(dest,local_mac,6);
    wifi_pkt_rx_ctrl_t ctrl={.channel=6}; esp_now_recv_info_t info={src,dest,&ctrl};
    rx_callback(&info,raw,-1); rx_callback(&info,raw,35);
    src[0]=4; rx_callback(&info,raw,27); rl_poll(7);
    C(g_rf_link_status.bad_length==2 && g_rf_link_status.bad_peer==1 && !count);
    for(unsigned i=0;i<8;++i)inject((uint8_t)(0x80u+i)); /* Control FIFO, not observation type hint. */
    rl_poll(7); C(rl_healthy()); inject(9); rl_poll(7);
    C(!rl_healthy() && g_rf_link_status.overflow==1); C(!rl_event(&e,7));
    proto_packet_t p=packet(); C(!rl_send(&p,7) && calls==0);
}
static void callback_timeout(void)
{
    init(); proto_packet_t p=packet(); C(rl_send(&p,0)); C(!rl_idle());
    rl_poll(49); C(rl_healthy()); tick=50; tx_callback(peer_mac,ESP_NOW_SEND_SUCCESS);
    rl_event_t e; C(!rl_event(&e,50)); C(!rl_healthy() && g_rf_link_status.timeouts==1);
    C(!rl_send(&p,100) && calls==1); uint8_t peer[6]; C(!rl_init(peer));
}
static void duplicate_callback(void)
{
    init(); proto_packet_t p=packet(); C(rl_send(&p,0)); tick=1; tx_callback(peer_mac,ESP_NOW_SEND_SUCCESS);
    rl_event_t e; C(rl_event(&e,1) && e.tx && e.success && e.ticket==1); C(rl_idle());
    tx_callback(peer_mac,ESP_NOW_SEND_SUCCESS); rl_poll(2); C(!rl_healthy());
    C(!rl_send(&p,3) && calls==1);
}
static void immediate_error(void)
{
    init(); send_result=1; proto_packet_t p=packet(); C(!rl_send(&p,0));
    C(!rl_idle() && g_rf_link_status.send_errors==1 && calls==1);
    tick=1; tx_callback(peer_mac,0); rl_event_t e; C(!rl_event(&e,1)); C(!rl_send(&p,2) && calls==1);
}
static proto_packet_t observation_packet(void)
{
    proto_packet_t p={.version=1,.type=PROTO_GESTURE_OBSERVATION,.source=PROTO_GESTURE};
    p.body.observation.hand_boot_id=123;p.body.observation.state=PROTO_OBS_INVALID;
    p.body.observation.sample_age_ms=PROTO_OBS_NO_SAMPLE_AGE;return p;
}
static void multiplex(void)
{
    init();proto_packet_t control=packet(),obs=observation_packet();rl_event_t e;
    C(!rl_send(&obs,0));C(rl_send(&control,0));C(!rl_send_observation(&obs,0));
    tick=1;tx_callback(peer_mac,0);C(rl_event(&e,1) && e.owner==RL_CONTROL && e.ticket==1);
    C(rl_send_observation(&obs,1));C(!rl_send(&control,1)); /* Pending STOP/control waits for physical completion. */
    tick=2;tx_callback(peer_mac,0);C(rl_event(&e,2) && e.owner==RL_OBSERVATION && e.ticket==2);
    C(rl_send(&control,2));tick=3;tx_callback(peer_mac,0);
    C(rl_event(&e,3) && e.owner==RL_CONTROL && e.ticket==3);
}
static void observation_mailbox(void)
{
    init();proto_packet_t p=observation_packet();uint8_t raw[34];size_t n;
    uint8_t src[6],dst[6];memcpy(src,peer_mac,6);memcpy(dst,local_mac,6);
    wifi_pkt_rx_ctrl_t ctrl={.channel=6};esp_now_recv_info_t info={src,dst,&ctrl};
    for(unsigned i=0;i<100;++i) { p.seq=i;C(proto_raw_encode(&p,raw,sizeof raw,&n)==PROTO_OK);rx_callback(&info,raw,(int)n); }
    C(count==0 && obs_full);inject(0xaa);rl_event_t e;
    C(!rl_observation_event(&e,0));C(rl_event(&e,0) && !e.tx && e.raw[0]==0xaa);
    C(rl_observation_event(&e,0) && e.length==34);proto_packet_t decoded;
    C(proto_raw_decode(e.raw,e.length,&decoded)==PROTO_OK && decoded.seq==99);
    rl_poll(0);C(rl_healthy() && g_rf_link_status.observation_rx==100 && !count);
}
static void observation_timeout(void)
{
    init();proto_packet_t p=observation_packet(),control=packet();rl_event_t e;
    C(rl_send_observation(&p,0));rl_poll(50);C(!rl_healthy());
    tick=51;tx_callback(peer_mac,0);C(!rl_event(&e,51));C(!rl_send(&control,52));
    C(!rl_send_observation(&p,100) && calls==1); /* Never reuse unknown ownership. */
}
static void stale_owner(void)
{
    init();proto_packet_t control=packet(),obs=observation_packet();rl_event_t old;
    C(rl_send(&control,0));tick=1;tx_callback(peer_mac,0);
    C(rl_event(&old,1) && old.owner==RL_CONTROL && old.ticket==1);
    C(rl_send_observation(&obs,2));
    /* Replay an already-tagged event while the next physical owner is active. */
    C(xQueueSend(storage,&old,0)==pdTRUE);rl_event_t e;
    C(!rl_event(&e,3) && !rl_healthy() && !rl_idle());
    tick=4;tx_callback(peer_mac,0);C(!rl_event(&e,4));C(!rl_send(&control,5) && calls==2);
}
static void stop_during_observation(void)
{
    init();hand_policy_t h={0};C(hp_init(&h,42,peer_mac));
    proto_packet_t obs=observation_packet(),stop;hp_token_t token;rl_event_t e;
    C(rl_send_observation(&obs,0));hp_stop(&h);
    C(h.stop_pending && h.status.locked && !rl_idle());
    tick=1;tx_callback(peer_mac,0);C(rl_event(&e,1) && e.owner==RL_OBSERVATION);
    /* The owner is not a CONTROL completion. The Hand token stays untouched. */
    C(h.stop_pending && !h.arm_sent && h.status.late_events==0 && h.status.reports==0);
    C(rl_idle() && hp_take(&h,1,&stop,&token) && stop.type==PROTO_STOP_REQUEST);
    C(rl_send(&stop,1));hp_sent(&h,token,true);
    tick=2;tx_callback(peer_mac,0);C(rl_event(&e,2) && e.owner==RL_CONTROL);
    hp_complete(&h,token,e.success);
    C(h.status.locked && !h.arm_sent && h.status.reports==0 && h.status.grants==0);
}
static void off(void)
{ init();proto_packet_t p=observation_packet();rl_event_t e;C(!rl_send_observation(&p,0));C(!rl_send(&p,0));C(!rl_observation_event(&e,0));C(rl_idle() && calls==0); }
static void five_then_sixth_timeout(void)
{
    init();proto_packet_t p=observation_packet(),control=packet();rl_event_t e;
    for(unsigned i=0;i<5;++i) {
        tick=100u+i*200u;p.seq=i;C(rl_send_observation(&p,tick));
        C(!rl_send(&control,tick));tick+=2;tx_callback(peer_mac,ESP_NOW_SEND_SUCCESS);
        ++tick;C(rl_event(&e,tick) && e.owner==RL_OBSERVATION && e.ticket==i+1u);
    }
    C(g_rf_link_status.sends==5 && g_rf_link_status.mac_ok==5 && g_rf_link_status.timeouts==0);
    tick=1100;p.seq=5;C(rl_send_observation(&p,tick));
    C(!rl_send(&control,tick) && !rl_send_observation(&p,tick));
    tick=1149;rl_poll(tick);C(rl_healthy());
    tick=1150;rl_poll(tick);C(!rl_healthy() && !rl_idle());
    rl_timeout_diag_t f=g_rf_link_status.diagnostic.first_timeout;
    C(f.valid && f.ticket==6 && f.owner==RL_OBSERVATION && f.at_ms==1150);
    C(f.message_type==5 && f.sequence==5 && f.start_ms==1100 && f.submit_ms==1100 && f.return_ms==1100);
    C(f.callback.count==5 && f.callback.queued==5 && f.callback.dropped==0 && f.consumed==5);
    C(f.callback.ticket==5 && f.callback_waiting && f.queue_depth==0);
    C(g_rf_link_status.sends==6 && g_rf_link_status.mac_ok==5 && g_rf_link_status.timeouts==1);
    tick=1160;tx_callback(peer_mac,ESP_NOW_SEND_SUCCESS);C(!rl_event(&e,tick));
    C(g_rf_link_status.diagnostic.callback.count==6 && g_rf_link_status.diagnostic.callback.latency_ms==60);
    C(g_rf_link_status.diagnostic.consumed==5 && !rl_send(&control,tick) && !rl_send_observation(&p,tick));
    C(calls==6 && g_rf_link_status.timeouts==1);
    C(memcmp(&f,(const void *)&g_rf_link_status.diagnostic.first_timeout,sizeof f)==0);
}
static void queued_completion_delay(void)
{
    init();proto_packet_t p=packet();rl_event_t e;tick=100;C(rl_send(&p,tick));
    tick=102;tx_callback(peer_mac,ESP_NOW_SEND_SUCCESS);
    tick=150;C(!rl_event(&e,tick)); /* Existing policy checks timeout before dequeue. */
    rl_timeout_diag_t f=g_rf_link_status.diagnostic.first_timeout;
    C(f.valid && f.owner==RL_CONTROL && f.callback.ticket==f.ticket);
    C(f.callback.at_ms==102 && f.callback.latency_ms==2 && f.callback.queued==1);
    C(f.callback.result==ESP_NOW_SEND_SUCCESS);
    C(!f.callback_waiting && f.queue_depth==1 && f.consumed==0 && f.poll_gap_ms==50);
    C(!rl_send(&p,151) && calls==1 && !rl_healthy());
}
static void callback_late(void)
{
    init();proto_packet_t p=packet();tick=100;C(rl_send(&p,tick));
    tick=151;tx_callback(peer_mac,ESP_NOW_SEND_FAIL);rl_poll(tick);
    rl_timeout_diag_t f=g_rf_link_status.diagnostic.first_timeout;
    C(f.valid && f.callback.ticket==f.ticket && f.callback.latency_ms==51);
    C(f.callback.queued==1 && !f.callback_waiting && !rl_healthy());
    C(f.callback.result==ESP_NOW_SEND_FAIL && g_rf_link_status.mac_fail==0);
}
static void callback_queue_drop(void)
{
    init();proto_packet_t p=packet();tick=100;C(rl_send(&p,tick));
    for(unsigned i=0;i<RL_EVENTS;++i) inject(0x80);
    tick=101;tx_callback(peer_mac,ESP_NOW_SEND_SUCCESS);rl_poll(tick);
    C(!rl_healthy() && g_rf_link_status.overflow==1);
    C(g_rf_link_status.diagnostic.callback.count==1 && g_rf_link_status.diagnostic.callback.dropped==1);
    C(g_rf_link_status.diagnostic.callback.queued==0 && !g_rf_link_status.diagnostic.first_timeout.valid);
}
static void slow_submit(void)
{
    init();proto_packet_t p=packet();tick=100;send_delay_ms=60;C(rl_send(&p,tick));
    rl_poll(tick);C(!rl_healthy());
    const volatile rl_diag_t *d=&g_rf_link_status.diagnostic;
    C(d->submit_ms==100 && d->return_ms==160 && d->call_ms==60 && d->send_result==0);
    C(d->first_timeout.valid && d->first_timeout.return_ms==160 && d->first_timeout.callback.count==0);
}
static void callback_during_submit_wrap(void)
{
    init();proto_packet_t p=packet();tick=UINT32_MAX-2u;send_delay_ms=4;inline_callback=true;
    C(rl_send(&p,tick));C(tick==1);rl_event_t e;C(rl_event(&e,tick) && e.owner==RL_CONTROL);
    C(rl_idle() && g_rf_link_status.diagnostic.call_ms==4);
    C(g_rf_link_status.diagnostic.callback.latency_ms==4 && g_rf_link_status.diagnostic.max_event_lag_ms==0);
    C(!g_rf_link_status.diagnostic.first_timeout.valid);
}
static void caller_clock_delay(void)
{
    init();proto_packet_t p=packet();tick=110;
    C(rl_send(&p,100)); /* Caller sampled before preemption/codec work. */
    tick=149;rl_poll(tick);C(rl_healthy());
    tick=150;rl_poll(tick);C(!rl_healthy());
    const volatile rl_diag_t *d=&g_rf_link_status.diagnostic;
    C(d->submit_delay_ms==10 && d->call_ms==0);
    C(d->first_timeout.start_ms==100 && d->first_timeout.submit_ms==110 && d->first_timeout.observed_ms==150);
}
int main(int argc,char **argv)
{
    C(argc==2);
    if(strcmp(argv[1],"queue")==0)copy_and_overflow();
    else if(strcmp(argv[1],"timeout")==0)callback_timeout();
    else if(strcmp(argv[1],"duplicate")==0)duplicate_callback();
    else if(strcmp(argv[1],"send_error")==0)immediate_error();
    else if(strcmp(argv[1],"multiplex")==0)multiplex();
    else if(strcmp(argv[1],"obs_mailbox")==0)observation_mailbox();
    else if(strcmp(argv[1],"obs_timeout")==0)observation_timeout();
    else if(strcmp(argv[1],"stale_owner")==0)stale_owner();
    else if(strcmp(argv[1],"stop_during_obs")==0)stop_during_observation();
    else if(strcmp(argv[1],"obs_off")==0)off();
    else if(strcmp(argv[1],"five_then_sixth")==0)five_then_sixth_timeout();
    else if(strcmp(argv[1],"queued_delay")==0)queued_completion_delay();
    else if(strcmp(argv[1],"callback_late")==0)callback_late();
    else if(strcmp(argv[1],"callback_drop")==0)callback_queue_drop();
    else if(strcmp(argv[1],"slow_submit")==0)slow_submit();
    else if(strcmp(argv[1],"inline_wrap")==0)callback_during_submit_wrap();
    else if(strcmp(argv[1],"caller_clock")==0)caller_clock_delay();
    else C(false);
    printf("RESULT: actual ESP-NOW adapter %s PASS, %u checks (SDK mocked, no RF hardware)\n",argv[1],checks); return 0;
}
