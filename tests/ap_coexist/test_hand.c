#include "../voice_udp/idf_shim.h"
#include "ap_sta.h"
#include "hand_ap_tx.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned checks,locked,connects,now_inits,sends;
#define C(x) do { ++checks; if(!(x)) { fprintf(stderr,"FAIL %d: %s\n",__LINE__,#x); exit(1); } } while(0)
const char *WIFI_EVENT="wifi",*IP_EVENT="ip";
static esp_event_handler_t wifi_event,ip_event;
static esp_now_send_cb_t completion;
static uint8_t channel,peer_channel;
static bool wifi_started,inline_callback,send_error;
static const uint8_t peer[6]={2,1,2,3,4,5},local[6]={2,6,7,8,9,10};
static const uint8_t *flight;
static size_t flight_length;
static unsigned queue_size,queue_count;
static uint8_t *queue_data;
static uint32_t tick;
void fake_lock(void) { C(!locked);locked=1; }
void fake_unlock(void) { C(locked==1);locked=0; }
esp_err_t nvs_flash_init(void) { return ESP_OK; }
esp_err_t esp_netif_init(void) { return ESP_OK; }
esp_err_t esp_event_loop_create_default(void) { return ESP_OK; }
void *esp_netif_create_default_wifi_sta(void) { return &queue_size; }
esp_err_t esp_wifi_init(const wifi_init_config_t *c) { C(c);return ESP_OK; }
esp_err_t esp_event_handler_instance_register(esp_event_base_t base,int32_t id,esp_event_handler_t fn,void *arg,esp_event_handler_instance_t *out)
{
    C(id==ESP_EVENT_ANY_ID && fn && !arg && out);
    if(base==WIFI_EVENT) wifi_event=fn;else { C(base==IP_EVENT);ip_event=fn; }
    *out=&queue_size;return ESP_OK;
}
esp_err_t esp_wifi_set_storage(int v) { C(v==WIFI_STORAGE_RAM);return ESP_OK; }
esp_err_t esp_wifi_set_mode(int v) { C(v==WIFI_MODE_STA);return ESP_OK; }
esp_err_t esp_wifi_set_config(int v,const wifi_config_t *c)
{
    C(v==WIFI_IF_STA && c && c->sta.threshold.authmode==WIFI_AUTH_WPA2_PSK);
    C(memcmp(c->sta.ssid,"HOST_TEST_ONLY",14)==0);
    C(memcmp(c->sta.password,"fixtureonly",11)==0);return ESP_OK;
}
esp_err_t esp_wifi_start(void) { C(wifi_event);wifi_started=true;wifi_event(NULL,WIFI_EVENT,WIFI_EVENT_STA_START,NULL);return ESP_OK; }
esp_err_t esp_wifi_set_ps(int v) { C(v==WIFI_PS_NONE);return ESP_OK; }
esp_err_t esp_wifi_connect(void) { C(!locked);++connects;return ESP_OK; }
esp_err_t esp_wifi_get_channel(uint8_t *out,wifi_second_chan_t *second) { *out=channel;*second=WIFI_SECOND_CHAN_NONE;return ESP_OK; }
esp_err_t esp_wifi_sta_get_ap_info(wifi_ap_record_t *ap) { memset(ap->bssid,0x22,6);return ESP_OK; }
esp_err_t esp_wifi_set_channel(uint8_t v,wifi_second_chan_t second) { (void)v;(void)second;C(false);return ESP_OK; }
esp_err_t esp_wifi_get_mac(int iface,uint8_t *out) { C(iface==WIFI_IF_STA);memcpy(out,local,6);return ESP_OK; }
esp_err_t esp_now_init(void) { C(wifi_started);++now_inits;return ESP_OK; }
esp_err_t esp_now_add_peer(const esp_now_peer_info_t *p)
{ C(p && p->ifidx==WIFI_IF_STA && p->channel==0 && !p->encrypt && memcmp(p->peer_addr,peer,6)==0);peer_channel=p->channel;return ESP_OK; }
esp_err_t esp_now_register_send_cb(esp_now_send_cb_t fn) { C(fn);completion=fn;return ESP_OK; }
esp_err_t esp_now_send(const uint8_t *mac,const uint8_t *raw,size_t length)
{
    C(!locked && peer_channel==0 && memcmp(mac,peer,6)==0 && length==34 && raw);
    ++sends;flight=raw;flight_length=length;
    if(inline_callback) completion(peer,ESP_NOW_SEND_SUCCESS);
    return send_error?ESP_ERR_INVALID_STATE:ESP_OK;
}
QueueHandle_t xQueueCreateStatic(unsigned cap,unsigned size,uint8_t *data,StaticQueue_t *control)
{ C(cap==1 && size>0 && size<=32 && data && control);queue_size=size;queue_data=data;return data; }
int xQueueSend(QueueHandle_t q,const void *data,unsigned timeout)
{ C(!locked && q==queue_data && !timeout);if(queue_count)return 0;memcpy(queue_data,data,queue_size);queue_count=1;return pdTRUE; }
int xQueueReceive(QueueHandle_t q,void *data,unsigned timeout)
{ C(!locked && q==queue_data && !timeout);if(!queue_count)return 0;memcpy(data,queue_data,queue_size);queue_count=0;return pdTRUE; }
const char *esp_err_to_name(esp_err_t e) { (void)e;return "fixture"; }
int64_t esp_timer_get_time(void) { return (int64_t)tick*1000; }
static void got_ip(void) { ip_event_got_ip_t e={.ip_info.ip.addr=1};ip_event(NULL,IP_EVENT,IP_EVENT_STA_GOT_IP,&e); }
static proto_packet_t observation(uint32_t sequence)
{
    proto_packet_t p={.version=1,.type=PROTO_GESTURE_OBSERVATION,.source=PROTO_GESTURE,.seq=sequence};
    p.body.observation.hand_boot_id=123;p.body.observation.state=PROTO_OBS_INVALID;
    p.body.observation.sample_age_ms=PROTO_OBS_NO_SAMPLE_AGE;return p;
}
static ap_sta_status_t init(void)
{
    C(!ap_sta_init(NULL,"x"));C(!ap_sta_init("",""));C(!ap_sta_init("x","short"));
    C(ap_sta_init("HOST_TEST_ONLY","fixtureonly"));C(!ap_sta_init("HOST_TEST_ONLY","fixtureonly"));
    C(!hat_init(NULL));C(!hat_init("00:00:00:00:00:00"));C(!hat_init("03:01:02:03:04:05"));
    C(!hat_init("02:06:07:08:09:0a"));C(!hat_init("not-a-mac"));
    C(hat_init("02:01:02:03:04:05"));C(!hat_init("02:01:02:03:04:05"));
    ap_sta_status_t link=ap_sta_poll(0);C(!link.online && connects==1);
    C(!hat_poll(link,0).ready && !hat_idle());proto_packet_t p=observation(1);C(!hat_send(&p,0));
    got_ip();link=ap_sta_poll(1);C(link.online && link.channel==channel);
    C(hat_poll(link,1).ready && hat_idle() && sends==0);return link;
}
static void normal(void)
{
    ap_sta_status_t link=init();proto_packet_t p=observation(1);
    proto_packet_t control={.version=1,.type=PROTO_GRANT,.source=PROTO_STM32,.epoch=1};
    C(!hat_send(&control,1));C(hat_send(&p,1));C(!hat_idle() && !hat_send(&p,1));
    p.seq=99;proto_packet_t decoded;
    C(proto_raw_decode(flight,flight_length,&decoded)==PROTO_OK && decoded.seq==1);
    wifi_event(NULL,WIFI_EVENT,WIFI_EVENT_STA_DISCONNECTED,NULL);link=ap_sta_poll(2);
    C(!link.online && !hat_poll(link,2).ready && !hat_send(&p,2));
    completion(peer,ESP_NOW_SEND_SUCCESS);
    hat_status_t rf=hat_poll(link,3);C(!rf.ready && !rf.fault && rf.completed==1);
    (void)ap_sta_poll(1999);C(connects==1);(void)ap_sta_poll(2000);C(connects==2);
    uint8_t previous=channel;channel=previous==4?6:previous==6?7:previous==7?11:4;
    got_ip();link=ap_sta_poll(2001);C(link.online && link.channel!=previous);
    C(hat_poll(link,2001).ready && hat_idle() && sends==1 && now_inits==1);
    p=observation(2);C(hat_send(&p,2001));completion(peer,ESP_NOW_SEND_FAIL);
    rf=hat_poll(link,2002);C(rf.failed==1 && !rf.fault && hat_idle());
    uint32_t generation=link.generation;channel=previous;
    link=ap_sta_poll(2003);C(link.online && link.generation==generation+1 && link.channel==previous);
    C(hat_poll(link,2003).ready && sends==2); /* No cached submission on channel change. */
    ip_event(NULL,IP_EVENT,IP_EVENT_STA_LOST_IP,NULL);link=ap_sta_poll(2004);
    C(!hat_poll(link,2004).ready && !hat_send(&p,2004));
    got_ip();link=ap_sta_poll(2005);C(hat_poll(link,2005).ready && sends==2);
}
static void ownership(const char *scenario)
{
    ap_sta_status_t link=init();proto_packet_t p=observation(1);
    if(strcmp(scenario,"send_error")==0) {
        send_error=true;C(!hat_send(&p,1));C(hat_poll(link,2).fault && !hat_send(&p,2));return;
    }
    if(strcmp(scenario,"inline_wrap")==0) {
        inline_callback=true;C(hat_send(&p,UINT32_MAX-2u));
        C(!hat_poll(link,1).fault && hat_idle());return;
    }
    C(hat_send(&p,1));
    if(strcmp(scenario,"duplicate")==0) {
        completion(peer,ESP_NOW_SEND_SUCCESS);C(hat_poll(link,2).completed==1);
        completion(peer,ESP_NOW_SEND_SUCCESS);C(!hat_send(&p,3));C(hat_poll(link,3).fault);return;
    }
    if(strcmp(scenario,"bad_callback")==0) {
        uint8_t wrong[6];memcpy(wrong,peer,6);wrong[5]^=1;
        completion(wrong,ESP_NOW_SEND_SUCCESS);C(hat_poll(link,2).fault);return;
    }
    if(strcmp(scenario,"overflow")==0) {
        completion(peer,ESP_NOW_SEND_SUCCESS);completion(peer,ESP_NOW_SEND_SUCCESS);
        hat_status_t rf=hat_poll(link,2);C(rf.fault && rf.dropped==1);return;
    }
    C(strcmp(scenario,"timeout")==0);
    wifi_event(NULL,WIFI_EVENT,WIFI_EVENT_STA_DISCONNECTED,NULL);link=ap_sta_poll(2);
    C(!hat_poll(link,2).ready);C(hat_poll(link,51).fault);
    channel=11;got_ip();link=ap_sta_poll(2000);
    completion(peer,ESP_NOW_SEND_SUCCESS);hat_status_t rf=hat_poll(link,2000);
    C(rf.fault && rf.timeouts==1 && !rf.ready && !hat_send(&p,2000) && sends==1);
}
int main(int argc,char **argv)
{
    C(argc==3);unsigned value=(unsigned)strtoul(argv[2],NULL,10);
    C(value==4 || value==6 || value==7 || value==11);channel=(uint8_t)value;
    if(strcmp(argv[1],"normal")==0) normal();else ownership(argv[1]);
    C(locked==0);
    printf("PASS Hand AP/ownership: %s channel=%u %u checks (SDK mocked)\n",argv[1],value,checks);return 0;
}
