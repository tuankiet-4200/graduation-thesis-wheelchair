#include "idf_shim.h"
#include "espnow_link.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned checks,locked,count,head,tail,capacity,item_size,calls;
static uint8_t *storage;
static uint32_t tick;
static int send_result;
static bool wifi_started,now_started;
static esp_now_recv_cb_t rx_callback;
static esp_now_send_cb_t tx_callback;
static const uint8_t peer_mac[6]={2,1,2,3,4,5}, local_mac[6]={2,6,7,8,9,10};
#define C(x) do { ++checks; if (!(x)) { fprintf(stderr,"FAIL SDK mock %d %s\n",__LINE__,#x); exit(1); } } while(0)
void fake_lock(void) { C(!locked); locked=1; }
void fake_unlock(void) { C(locked==1); locked=0; }
QueueHandle_t xQueueCreateStatic(unsigned cap,unsigned size,uint8_t *s,StaticQueue_t *control)
{ C(control!=NULL && cap==8 && size==sizeof(rl_event_t)); capacity=cap; item_size=size; storage=s; return s; }
int xQueueSend(QueueHandle_t q,const void *p,unsigned timeout)
{ C(!locked && q==storage && timeout==0); if(count==capacity)return 0; memcpy(storage+head*item_size,p,item_size); head=(head+1)%capacity; ++count; return pdTRUE; }
int xQueueReceive(QueueHandle_t q,void *p,unsigned timeout)
{ C(!locked && q==storage && timeout==0); if(!count)return 0; memcpy(p,storage+tail*item_size,item_size); tail=(tail+1)%capacity; --count; return pdTRUE; }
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
esp_err_t esp_now_send(const uint8_t *p,const uint8_t *raw,size_t n) { C(!locked && memcmp(p,peer_mac,6)==0 && raw!=NULL && n==27); ++calls; return send_result; }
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
    for(unsigned i=0;i<8;++i)inject((uint8_t)i);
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
int main(int argc,char **argv)
{
    C(argc==2);
    if(strcmp(argv[1],"queue")==0)copy_and_overflow();
    else if(strcmp(argv[1],"timeout")==0)callback_timeout();
    else if(strcmp(argv[1],"duplicate")==0)duplicate_callback();
    else if(strcmp(argv[1],"send_error")==0)immediate_error();
    else C(false);
    printf("RESULT: actual ESP-NOW adapter %s PASS, %u checks (SDK mocked, no RF hardware)\n",argv[1],checks); return 0;
}
