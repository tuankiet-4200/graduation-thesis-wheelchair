#include "hand_ap_tx.h"
#include "esp_now.h"
#include "esp_wifi.h"
#include "esp_mac.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include <string.h>

static rl_tx_t tx;
static uint8_t peer[6],local[6];
static hat_status_t status;
static portMUX_TYPE mux=portMUX_INITIALIZER_UNLOCKED;
static bool waiting,callback_fault,initialized;
static uint32_t ticket,callback_bad,callback_drop;
typedef struct { uint32_t ticket; bool success; } completion_t;
static StaticQueue_t queue_control;
static uint8_t queue_storage[sizeof(completion_t)];
static QueueHandle_t queue;
static bool parse_peer(const char *s)
{
    const char *digits="0123456789abcdef";
    if(!s || strlen(s)!=17) return false;
    uint8_t any=0;
    for(unsigned i=0;i<6;++i) {
        unsigned value=0;
        for(unsigned j=0;j<2;++j) {
            char c=s[3*i+j]; if(c>='A'&&c<='F') c=(char)(c-'A'+'a');
            const char *d=strchr(digits,c);
            if(c=='\0'||!d) return false;
            value=value*16u+(unsigned)(d-digits);
        }
        if(i<5 && s[3*i+2]!=':') return false;
        peer[i]=(uint8_t)value; any|=peer[i];
    }
    return any && !(peer[0]&1u) && memcmp(peer,local,6)!=0;
}
static void sent(const uint8_t *mac,esp_now_send_status_t result)
{
    completion_t event;
    portENTER_CRITICAL(&mux);
    if(!waiting || !mac || memcmp(mac,peer,6)!=0) { callback_fault=true; ++callback_bad; }
    event.ticket=ticket; event.success=result==ESP_NOW_SEND_SUCCESS; waiting=false;
    portEXIT_CRITICAL(&mux);
    /* One physical owner until its tagged terminal event has been consumed. */
    if(xQueueSend(queue,&event,0)!=pdTRUE) {
        portENTER_CRITICAL(&mux); callback_fault=true; ++callback_drop; portEXIT_CRITICAL(&mux);
    }
}
bool hat_init(const char *bridge_sta_mac)
{
    if(initialized || queue || esp_wifi_get_mac(WIFI_IF_STA,local)!=ESP_OK || !parse_peer(bridge_sta_mac)) return false;
    queue=xQueueCreateStatic(1,sizeof(completion_t),queue_storage,&queue_control);
    if(!queue) return false;
    esp_err_t e=esp_now_init();
    esp_now_peer_info_t p={.ifidx=WIFI_IF_STA,.channel=0,.encrypt=false};
    memcpy(p.peer_addr,peer,6);
    if(e==ESP_OK) e=esp_now_add_peer(&p);
    if(e==ESP_OK) e=esp_now_register_send_cb(sent);
    if(e!=ESP_OK) { status.fault=true; ESP_LOGE("hand_ap","ESP-NOW HOLD: %s",esp_err_to_name(e)); return false; }
    initialized=true;
    ESP_LOGI("hand_ap","STA=" MACSTR " peer=" MACSTR " peer_channel=0 OBS_ONLY NO-MOTOR",MAC2STR(local),MAC2STR(peer));
    return true;
}
hat_status_t hat_poll(ap_sta_status_t link,uint32_t now)
{
    status.ready=initialized && link.online && link.channel!=0;
    /* Same fail-closed 50ms owner timeout as R3. Never reset an uncertain slot
     * on reconnect or relabel an old callback as a new submission. */
    rl_tx_poll(&tx,now);
    portENTER_CRITICAL(&mux);
    bool lost=callback_fault; status.bad_callback=callback_bad; status.dropped=callback_drop;
    portEXIT_CRITICAL(&mux);
    if(lost || tx.fault) status.fault=true;
    completion_t event;
    if(queue && !status.fault && xQueueReceive(queue,&event,0)==pdTRUE)
        if(!rl_tx_complete(&tx,event.ticket,event.success)) status.fault=true;
    status.completed=tx.completed; status.failed=tx.mac_fail; status.timeouts=tx.timeouts;
    if(status.fault) status.ready=false;
    return status;
}
bool hat_idle(void) { return status.ready && !status.fault && !tx.active; }
bool hat_send(const proto_packet_t *p,uint32_t now)
{
    uint8_t raw[PROTO_RAW_MAX]; size_t length;
    portENTER_CRITICAL(&mux); bool lost=callback_fault; portEXIT_CRITICAL(&mux);
    if(lost) { status.fault=true; status.ready=false; return false; }
    if(!p || p->type!=PROTO_GESTURE_OBSERVATION || !status.ready || status.fault ||
       proto_raw_encode(p,raw,sizeof raw,&length)!=PROTO_OK || !rl_tx_start(&tx,raw,length,now)) return false;
    tx.owner=RL_OBSERVATION;
    portENTER_CRITICAL(&mux); ticket=tx.ticket; waiting=true; portEXIT_CRITICAL(&mux);
    ++status.sends;
    esp_err_t e=esp_now_send(peer,tx.raw,tx.length);
    if(e!=ESP_OK) { status.fault=true; tx.fault=true; ESP_LOGE("hand_ap","send HOLD: %s",esp_err_to_name(e)); }
    return e==ESP_OK;
}
