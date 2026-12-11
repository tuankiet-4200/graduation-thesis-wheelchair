#include "idf_shim.h"
#include "espnow_link.h"
#include "gesture_observation.h"
#ifdef TEST_PRODUCTION
#include "bridge_uart_idf.h"
#endif
#include <setjmp.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned checks,locked,qcount,tx_calls,resets,uart_calls,log_writes,log_lines;
static uint32_t tick,limit;
static bool overflow_test,production_error;
static jmp_buf done,log_done;
static void (*log_fn)(void *);
typedef struct { uint8_t *data;unsigned cap,size,head,tail,count; } queue_t;
static queue_t queues[3];
static esp_now_recv_cb_t rx_cb;
static const uint8_t peer[6]={2,1,2,3,4,5},local[6]={2,6,7,8,9,10};
extern void app_main(void);
extern volatile go_rx_status_t g_bridge_observation_status;
#ifndef TEST_PRODUCTION
extern volatile uint32_t g_bridge_isolation_uptime_ms,g_bridge_isolation_control_dropped;
#else
extern volatile br_status_t g_bridge_status;
#endif
#define C(x) do { ++checks;if(!(x)) {fprintf(stderr,"FAIL %d %s\n",__LINE__,#x);exit(1);} } while(0)
void fake_lock(void) { C(!locked);locked=1; }
void fake_unlock(void) { C(locked==1);locked=0; }
void mock_log(const char *tag,const char *format,...) { C(tag && format);++log_lines; }
const char *esp_err_to_name(esp_err_t error) {(void)error;return "mock error";}
QueueHandle_t xQueueCreateStatic(unsigned cap,unsigned size,uint8_t *data,StaticQueue_t *control)
{
    C(qcount<3 && data && control && size && (cap==1 || cap==RL_EVENTS));
    queue_t *q=&queues[qcount++];*q=(queue_t){.data=data,.cap=cap,.size=size};return q;
}
int xQueueSend(QueueHandle_t handle,const void *p,unsigned timeout)
{
    queue_t *q=handle;C(!locked && q && !timeout);
    if(q->count==q->cap)return 0;
    memcpy(q->data+q->head*q->size,p,q->size);q->head=(q->head+1)%q->cap;++q->count;return pdTRUE;
}
int xQueueReceive(QueueHandle_t handle,void *p,unsigned timeout)
{
    queue_t *q=handle;C(!locked && q && (timeout==0 || timeout==portMAX_DELAY));
    if(!q->count) { if(timeout==portMAX_DELAY)longjmp(log_done,1);return 0; }
    memcpy(p,q->data+q->tail*q->size,q->size);q->tail=(q->tail+1)%q->cap;--q->count;return pdTRUE;
}
int xQueueOverwrite(QueueHandle_t handle,const void *p)
{ queue_t *q=handle;C(!locked && q && q->cap==1);memcpy(q->data,p,q->size);q->count=1;if(q==&queues[2])++log_writes;return pdTRUE; }
unsigned uxQueueMessagesWaiting(QueueHandle_t handle) { queue_t *q=handle;C(!locked && q);return q->count; }
int64_t esp_timer_get_time(void) {return (int64_t)tick*1000;}
void *xTaskCreateStatic(void (*fn)(void *),const char *name,unsigned n,void *arg,unsigned priority,StackType_t *stack,StaticTask_t *control)
{ C(fn && name && n==4096 && !arg && priority==1 && stack && control);log_fn=fn;return control; }
void vTaskPrioritySet(void *task,unsigned priority) {C(!task && priority==5);}
esp_err_t esp_read_mac(uint8_t *mac,int kind) {C(kind==ESP_MAC_WIFI_STA);memcpy(mac,local,6);return ESP_OK;}
esp_err_t nvs_flash_init(void) {return ESP_OK;}
esp_err_t esp_netif_init(void) {return ESP_OK;}
esp_err_t esp_event_loop_create_default(void) {return ESP_OK;}
esp_err_t esp_wifi_init(const wifi_init_config_t *config) {C(config);return ESP_OK;}
esp_err_t esp_wifi_set_storage(int v) {C(v==WIFI_STORAGE_RAM);return ESP_OK;}
esp_err_t esp_wifi_set_mode(int v) {C(v==WIFI_MODE_STA);return ESP_OK;}
esp_err_t esp_wifi_start(void) {return ESP_OK;}
esp_err_t esp_wifi_set_channel(uint8_t ch,wifi_second_chan_t s) {C(ch==6 && s==WIFI_SECOND_CHAN_NONE);return ESP_OK;}
esp_err_t esp_wifi_set_ps(int p) {C(p==WIFI_PS_NONE);return ESP_OK;}
esp_err_t esp_wifi_get_channel(uint8_t *ch,wifi_second_chan_t *s) {*ch=6;*s=WIFI_SECOND_CHAN_NONE;return ESP_OK;}
esp_err_t esp_wifi_get_mac(int iface,uint8_t *mac) {C(iface==WIFI_IF_STA);memcpy(mac,local,6);return ESP_OK;}
esp_err_t esp_now_init(void) {return ESP_OK;}
esp_err_t esp_now_add_peer(const esp_now_peer_info_t *p) {C(p && !p->encrypt && p->channel==6 && memcmp(p->peer_addr,peer,6)==0);return ESP_OK;}
esp_err_t esp_now_register_recv_cb(esp_now_recv_cb_t fn) {rx_cb=fn;return ESP_OK;}
esp_err_t esp_now_register_send_cb(esp_now_send_cb_t fn) {C(fn);return ESP_OK;}
esp_err_t esp_now_send(const uint8_t *mac,const uint8_t *raw,size_t n)
{(void)mac;(void)raw;(void)n;++tx_calls;C(false);return ESP_OK;} /* No RF TX in either fixture. */
void esp_restart(void) {++resets;longjmp(done,1);}
#ifndef TEST_PRODUCTION
static void inject(proto_packet_t p,bool corrupt)
{
    uint8_t raw[PROTO_RAW_MAX],src[6],dst[6];size_t n;
    C(proto_raw_encode(&p,raw,sizeof raw,&n)==PROTO_OK);
    if(corrupt)raw[n-1]^=1;
    memcpy(src,peer,6);memcpy(dst,local,6);
    wifi_pkt_rx_ctrl_t ctrl={.channel=6};esp_now_recv_info_t info={src,dst,&ctrl};
    C(rx_cb);rx_cb(&info,raw,(int)n);
}
static proto_packet_t observation(uint64_t boot,uint32_t seq)
{
    proto_packet_t p={.version=1,.type=PROTO_GESTURE_OBSERVATION,.source=PROTO_GESTURE,.seq=seq};
    p.body.observation.hand_boot_id=boot;p.body.observation.sample_ms=tick;
    p.body.observation.state=PROTO_OBS_NEUTRAL;
    p.body.observation.status=PROTO_OBS_CALIBRATED|PROTO_OBS_READY;return p;
}
#endif
void vTaskDelay(unsigned ticks)
{
    C(!locked && ticks);tick+=ticks;
    if(tick>=limit)longjmp(done,1);
#ifndef TEST_PRODUCTION
    if(overflow_test) {
        if(tick==1)for(unsigned i=0;i<9;++i) {
            proto_packet_t p={.version=1,.type=PROTO_GRANT,.source=PROTO_STM32,.epoch=123};
            p.body.grant.bridge_boot_id=99;inject(p,false);
        }
        return;
    }
    if(tick==1 || tick==2) {proto_packet_t p=observation(55,0);p.body.observation.sample_ms=1;inject(p,false);}
    if(tick==3)inject(observation(55,UINT32_MAX),false);
    if(tick==4)inject(observation(55,1),true);
    if(tick==5 || tick==6) {
        proto_packet_t p={.version=1,.type=PROTO_GRANT,.source=PROTO_STM32,.epoch=123};
        p.body.grant.bridge_boot_id=99;inject(p,false);
    }
    if(tick==7)inject(observation(55,1),false);
    if(tick==8)inject(observation(66,0),false);
    if(tick==9)inject(observation(55,2),false);
    if(tick==11) {
        proto_packet_t p={.version=1,.type=PROTO_STOP_REQUEST,.source=PROTO_GESTURE};
        inject(p,false);
    }
    if(tick==12 || tick==13) {
        proto_packet_t p={.version=1,.type=PROTO_REPORT,.source=PROTO_GESTURE,.epoch=123,.seq=tick};
        p.body.report.tx_boot_id=66;
        p.body.report.command_id=tick==12?PROTO_FORWARD:PROTO_STOP;
        p.body.report.flags=tick==12?PROTO_ENABLE_HELD:PROTO_ARM_EDGE;inject(p,false);
    }
    if(tick==310)C(!g_bridge_observation_status.available); /* Silence >=300ms. */
    if(tick>=1000 && tick%200==0) {
        proto_packet_t p=observation(66,tick/200);
        uint8_t state=(uint8_t)((tick/200)%7);
        p.body.observation.state=state;
        if(state==PROTO_OBS_INVALID || state==PROTO_OBS_AMBIGUOUS)p.body.observation.status=PROTO_OBS_CALIBRATED;
        inject(p,false);
    }
#endif
}
#ifdef TEST_PRODUCTION
esp_err_t bridge_uart_init(bridge_uart_idf_t *u) {++uart_calls;u->installed=true;return ESP_OK;}
bool bridge_boot_id(uint64_t *id) {*id=99;return true;}
static int uart_push(void *ctx,const uint8_t *raw,size_t n) {(void)ctx;C(raw && n<=PROTO_UART_MAX);return (int)n;}
static br_tx_result_t uart_done(void *ctx) {(void)ctx;return BR_TX_DONE;}
br_port_t bridge_uart_port(bridge_uart_idf_t *u) {return (br_port_t){u,uart_push,uart_done};}
void bridge_uart_rx_service(bridge_uart_idf_t *u,bridge_core_t *b,uint32_t now)
{
    C(u->installed);
    if(production_error && now>=5) {++b->status.uart_errors;br_fault(b,BR_FAULT_UART_ERROR);}
}
void bridge_uart_close(bridge_uart_idf_t *u) {C(u->installed);u->installed=false;}
#endif
int main(int argc,char **argv)
{
    C(argc==2);overflow_test=strcmp(argv[1],"overflow")==0;
    production_error=strcmp(argv[1],"uart_error")==0;limit=30002;
    if(setjmp(done)==0)app_main();
    C(tx_calls==0 && log_fn && log_writes>0);
#ifdef TEST_PRODUCTION
    C(uart_calls==1);
    if(production_error) {
        C(resets==1 && tick==1005 && g_bridge_status.fault==BR_FAULT_UART_ERROR);
        C(g_bridge_status.online==0 && g_bridge_status.uart_errors==1 && g_bridge_status.recovery_requested==1);
    } else C(resets==0 && g_bridge_status.online==1 && g_bridge_status.hello_completed>100);
#else
    C(resets==0 && uart_calls==0 && tick==30002 && g_bridge_isolation_uptime_ms>=30000);
    if(overflow_test)C(!rl_healthy() && g_rf_link_status.overflow==1);
    else {
        C(rl_healthy() && g_bridge_isolation_control_dropped==5);
        C(g_bridge_observation_status.accepted==149 && g_bridge_observation_status.sessions==2);
        C(g_bridge_observation_status.duplicate==1 && g_bridge_observation_status.reordered==1);
        C(g_bridge_observation_status.malformed==1 && g_bridge_observation_status.retired==1);
        C(g_bridge_observation_status.available && log_writes>=30);
    }
#endif
    if(setjmp(log_done)==0)log_fn(NULL); /* Exercise the real logger with its last value-copy. */
    C(log_lines>=3);
    printf("RESULT: Bridge isolation=%s scenario=%s PASS, %u checks (SDK/time mocked, no hardware)\n",
#ifdef TEST_PRODUCTION
           "OFF",
#else
           "ON",
#endif
           argv[1],checks);
    return 0;
}
