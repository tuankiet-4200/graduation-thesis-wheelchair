#include "idf_shim.h"
#ifdef TEST_AP_STA_PROFILE
#include "ap_sta.h"
typedef ap_sta_status_t bridge_sta_status_t;
static bool bridge_sta_init(void) { return ap_sta_init(CONFIG_BRIDGE_UDP_SSID,CONFIG_BRIDGE_UDP_PASSWORD); }
#define bridge_sta_poll ap_sta_poll
#else
#include "bridge_wifi_sta.h"
#endif
#include "bridge_udp_observer.h"
#include "voice_udp_protocol.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static unsigned checks,locked,connects,rf_init,channel_sets;
#define C(x) do { ++checks; if(!(x)) { fprintf(stderr,"line %d: %s\n",__LINE__,#x); assert(x); } } while(0)
const char *WIFI_EVENT="wifi",*IP_EVENT="ip";
static esp_event_handler_t wifi_event,ip_event;
static esp_now_recv_cb_t rf_receive;
#ifndef TEST_AP_CHANNEL
#define TEST_AP_CHANNEL 6
#endif
static uint8_t channel=TEST_AP_CHANNEL;
static uint32_t tick;
static bool connect_error;
static const uint8_t peer[6]={2,1,2,3,4,5},local[6]={2,6,7,8,9,10};
static struct { unsigned size,count; uint8_t *data; } mailbox;
void fake_lock(void) { C(!locked); locked=1; }
void fake_unlock(void) { C(locked==1); locked=0; }
esp_err_t nvs_flash_init(void) { return ESP_OK; }
esp_err_t esp_netif_init(void) { return ESP_OK; }
esp_err_t esp_event_loop_create_default(void) { return ESP_OK; }
void *esp_netif_create_default_wifi_sta(void) { return &mailbox; }
esp_err_t esp_wifi_init(const wifi_init_config_t *c) { C(c); return ESP_OK; }
esp_err_t esp_wifi_set_storage(int x) { C(x==WIFI_STORAGE_RAM); return ESP_OK; }
esp_err_t esp_wifi_set_mode(int x) { C(x==WIFI_MODE_STA); return ESP_OK; }
esp_err_t esp_event_handler_instance_register(esp_event_base_t base,int32_t id,esp_event_handler_t fn,void *arg,esp_event_handler_instance_t *instance)
{
    C(!locked && fn && !arg && instance && id==ESP_EVENT_ANY_ID);
    if(base==WIFI_EVENT) wifi_event=fn; else { C(base==IP_EVENT); ip_event=fn; }
    *instance=&mailbox; return ESP_OK;
}
esp_err_t esp_wifi_set_config(int iface,const wifi_config_t *c)
{
    C(iface==WIFI_IF_STA && c && c->sta.threshold.authmode==WIFI_AUTH_WPA2_PSK);
    C(memcmp(c->sta.ssid,CONFIG_BRIDGE_UDP_SSID,strlen(CONFIG_BRIDGE_UDP_SSID))==0);
    C(memcmp(c->sta.password,CONFIG_BRIDGE_UDP_PASSWORD,strlen(CONFIG_BRIDGE_UDP_PASSWORD))==0);
    return ESP_OK;
}
esp_err_t esp_wifi_start(void) { C(wifi_event); wifi_event(NULL,WIFI_EVENT,WIFI_EVENT_STA_START,NULL); return ESP_OK; }
esp_err_t esp_wifi_set_ps(int x) { C(x==WIFI_PS_NONE); return ESP_OK; }
esp_err_t esp_wifi_connect(void) { C(!locked); ++connects; return connect_error?ESP_ERR_INVALID_STATE:ESP_OK; }
esp_err_t esp_wifi_set_channel(uint8_t c,wifi_second_chan_t s) { (void)c; (void)s; ++channel_sets; C(false); return ESP_OK; }
esp_err_t esp_wifi_get_channel(uint8_t *c,wifi_second_chan_t *s) { *c=channel; *s=WIFI_SECOND_CHAN_NONE; return ESP_OK; }
esp_err_t esp_wifi_sta_get_ap_info(wifi_ap_record_t *ap)
{ memset(ap->bssid,0x22,6); return ESP_OK; }
esp_err_t esp_wifi_get_mac(int iface,uint8_t *out) { C(iface==WIFI_IF_STA); memcpy(out,local,6); return ESP_OK; }
esp_err_t esp_now_init(void) { ++rf_init; return ESP_OK; }
esp_err_t esp_now_add_peer(const esp_now_peer_info_t *p) { C(p && p->channel==0 && p->ifidx==WIFI_IF_STA && !p->encrypt && memcmp(p->peer_addr,peer,6)==0); return ESP_OK; }
esp_err_t esp_now_register_recv_cb(esp_now_recv_cb_t cb) { C(cb); rf_receive=cb; return ESP_OK; }
const char *esp_err_to_name(esp_err_t e) { (void)e; return "fixture"; }
int64_t esp_timer_get_time(void) { return (int64_t)tick*1000; }
QueueHandle_t xQueueCreateStatic(unsigned capacity,unsigned size,uint8_t *data,StaticQueue_t *control)
{ C(capacity==1 && data && control); mailbox.size=size; mailbox.data=data; return &mailbox; }
int xQueueOverwrite(QueueHandle_t q,const void *data)
{ C(!locked && q==&mailbox && data); memcpy(mailbox.data,data,mailbox.size); mailbox.count=1; return pdTRUE; }
int xQueueReceive(QueueHandle_t q,void *data,unsigned timeout)
{ C(!locked && q==&mailbox && !timeout); if(!mailbox.count) return 0; memcpy(data,mailbox.data,mailbox.size); mailbox.count=0; return pdTRUE; }
static void got_ip(void)
{ ip_event_got_ip_t e={.ip_info.ip.addr=0x0100007fu}; ip_event(NULL,IP_EVENT,IP_EVENT_STA_GOT_IP,&e); }
static void inject(uint32_t seq,uint8_t ch,bool corrupt,bool control)
{
    proto_packet_t p={.version=1,.type=PROTO_GESTURE_OBSERVATION,.source=PROTO_GESTURE,.seq=seq};
    p.body.observation.hand_boot_id=123; p.body.observation.sample_ms=tick;
    p.body.observation.state=PROTO_OBS_NEUTRAL; p.body.observation.status=PROTO_OBS_CALIBRATED|PROTO_OBS_READY;
    uint8_t raw[PROTO_RAW_MAX],src[6],dst[6]; size_t n;
    C(proto_raw_encode(&p,raw,sizeof raw,&n)==PROTO_OK);
    if(corrupt) raw[n-1]^=1;
    if(control) raw[1]=PROTO_REPORT;
    memcpy(src,peer,6); memcpy(dst,local,6);
    wifi_pkt_rx_ctrl_t rx={.channel=ch}; esp_now_recv_info_t info={src,dst,&rx};
    rf_receive(&info,raw,(int)n);
}
int main(void)
{
    C(bridge_sta_init()); C(!bridge_sta_init()); C(!bridge_sta_poll(0).online && connects==1);
    C(bridge_udp_observer_init() && rf_init==1);
    got_ip(); bridge_sta_status_t link=bridge_sta_poll(10);
    C(link.online && link.channel==TEST_AP_CHANNEL && link.ip && link.generation==1);
    C(bridge_udp_observer_poll(link.online,link.channel,10).ready);
    tick=200; inject(1,TEST_AP_CHANNEL,false,false); (void)bridge_udp_observer_poll(true,TEST_AP_CHANNEL,tick);
    C(g_bridge_udp_observation_status.accepted==1 && g_bridge_udp_observation_status.available);
    /* Source/destination allowlist is unchanged even on the AP's channel. */
    uint8_t raw[PROTO_RAW_MAX+1]={0},src[6],dst[6];
    memcpy(src,peer,6); memcpy(dst,local,6);
    wifi_pkt_rx_ctrl_t rx={.channel=TEST_AP_CHANNEL};
    esp_now_recv_info_t info={src,dst,&rx};
    src[5]^=1;
    rf_receive(&info,raw,(int)PROTO_RAW_MIN);
    C(bridge_udp_observer_poll(true,TEST_AP_CHANNEL,tick).bad_peer==1);
    src[5]^=1; dst[5]^=1;
    rf_receive(&info,raw,(int)PROTO_RAW_MIN);
    C(bridge_udp_observer_poll(true,TEST_AP_CHANNEL,tick).bad_peer==2);
    dst[5]^=1;
    rf_receive(&info,NULL,0);
    rf_receive(&info,raw,(int)sizeof raw);
    C(bridge_udp_observer_poll(true,TEST_AP_CHANNEL,tick).bad_length==2);
    C(g_bridge_udp_observation_status.accepted==1);
    /* UDP schema handling interleaved with observation owner; no UART/rl TX
     * implementation is linked into this executable. */
    vudp_t protocol={0}; vudp_peer_t remote={1,2}; char response[513];
    const char *open="{\"v\":1,\"type\":\"OPEN\",\"source\":\"VOICE\",\"session\":\"11111111111111111111111111111111\",\"request\":1}";
    C(vudp_receive(&protocol,open,strlen(open),remote,tick,response,sizeof response)>0);
    C(strstr(response,"INHIBITED"));
    inject(1,TEST_AP_CHANNEL,false,false); (void)bridge_udp_observer_poll(true,TEST_AP_CHANNEL,tick); C(g_bridge_udp_observation_status.duplicate==1);
    tick=210; inject(2,TEST_AP_CHANNEL,true,false); (void)bridge_udp_observer_poll(true,TEST_AP_CHANNEL,tick); C(g_bridge_udp_observation_status.malformed==1);
    inject(2,TEST_AP_CHANNEL,false,true); C(bridge_udp_observer_poll(true,TEST_AP_CHANNEL,tick).control_dropped==1);
    inject(2,TEST_AP_CHANNEL==7?6:7,false,false); C(bridge_udp_observer_poll(true,TEST_AP_CHANNEL,tick).channel_dropped==1);
    tick=600; (void)bridge_udp_observer_poll(true,TEST_AP_CHANNEL,tick); C(!g_bridge_udp_observation_status.available);
    channel=11; link=bridge_sta_poll(601); C(link.channel==11);
    (void)bridge_udp_observer_poll(true,11,tick);
    inject(3,11,false,false); (void)bridge_udp_observer_poll(true,11,tick); C(g_bridge_udp_observation_status.available);
    uint32_t connected_generation=link.generation;
    inject(4,11,false,false); /* queued pre-disconnect data must not survive */
    wifi_event(NULL,WIFI_EVENT,WIFI_EVENT_STA_DISCONNECTED,NULL);
    link=bridge_sta_poll(700); C(!link.online && link.generation==connected_generation+1 && connects==1);
    (void)bridge_udp_observer_poll(false,0,700); C(!g_bridge_udp_observation_status.available);
    (void)bridge_sta_poll(1999); C(connects==1);
    connect_error=true; (void)bridge_sta_poll(2000); C(connects==2);
    (void)bridge_sta_poll(3999); C(connects==2);
    connect_error=false; (void)bridge_sta_poll(4000); C(connects==3);
    got_ip(); link=bridge_sta_poll(4001); C(link.online && link.channel==11 && link.generation==connected_generation+2);
    ip_event(NULL,IP_EVENT,IP_EVENT_STA_LOST_IP,NULL); C(!bridge_sta_poll(4002).online);
    got_ip(); C(bridge_sta_poll(4003).online);
#ifdef TEST_AP_STA_PROFILE
    /* Disconnect+reconnect on the same channel can occur between owner polls.
     * Explicit generation invalidation must discard the queued old sample. */
    tick=4100; (void)bridge_udp_observer_poll(true,11,tick);
    inject(5,11,false,false); (void)bridge_udp_observer_poll(true,11,tick);
    C(g_bridge_udp_observation_status.available);
    tick=4101; inject(6,11,false,false);
    uint32_t before=bridge_sta_poll(tick).generation;
    wifi_event(NULL,WIFI_EVENT,WIFI_EVENT_STA_DISCONNECTED,NULL); got_ip();
    link=bridge_sta_poll(tick);
    C(link.online && link.generation==before+2 && link.channel==11);
    bridge_udp_observer_invalidate();
    (void)bridge_udp_observer_poll(link.online,link.channel,tick);
    C(!g_bridge_udp_observation_status.available && g_bridge_udp_observation_status.accepted==0);
    tick=4102; inject(7,11,false,false); (void)bridge_udp_observer_poll(true,11,tick);
    C(g_bridge_udp_observation_status.available && g_bridge_udp_observation_status.accepted==1);
#endif
    C(channel_sets==0 && locked==0);
    printf("PASS STA/ESP-NOW SDK mocks: channel=%u %u checks; not RF hardware evidence\n",(unsigned)TEST_AP_CHANNEL,checks); return 0;
}
