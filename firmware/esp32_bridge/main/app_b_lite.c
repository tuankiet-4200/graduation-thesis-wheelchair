#include "sdkconfig.h"
#include "icr.h"
#include "espnow_link.h"
#include "driver/uart.h"
#include "hal/uart_ll.h"
#include "esp_random.h"
#include "bootloader_random.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#ifdef CONFIG_B_LITE_VOICE
#include "voice_b_lite.h"
#include "voice_udp_listener.h"
#include <stdio.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
static vbl_t voice;
static vudp_listener_t listener;
static char console_line[32];
static unsigned console_used;
static bool console_overflow;
static void console_poll(uint32_t now)
{
    for(unsigned i=0;i<32;++i){
        char c;if(read(STDIN_FILENO,&c,1)!=1)break;
        if(c=='\r' || c=='\n'){
            console_line[console_used]='\0';
            if(!console_overflow && console_used){
                int mode=strcmp(console_line,"mode hand")==0?ICR_HAND:
                    strcmp(console_line,"mode voice")==0?ICR_VOICE:
                    strcmp(console_line,"mode off")==0?0:-1;
                if(mode<0 || !vbl_mode(&voice,(uint8_t)mode,now))
                    ESP_LOGW("voice","MODE request not queued; need fresh context/exact command");
            }
            console_used=0;console_overflow=false;
        }else if(console_used+1<sizeof console_line)console_line[console_used++]=c;
        else console_overflow=true;
    }
}
#endif
#if !ICR_LITE || !CONFIG_ICR_ENABLED || !CONFIG_BRIDGE_BOARD_CONFIRMED || CONFIG_BRIDGE_UART_PORT != 2 || CONFIG_BRIDGE_UART_TX_GPIO != 17 || CONFIG_BRIDGE_UART_RX_GPIO != 16 || CONFIG_FREERTOS_HZ != 1000
#error B_Lite_requires_confirmed_existing_hardware
#endif
static icr_bridge_t bridge;
volatile icr_bridge_t g_icr_bridge;
static icr_parser_t parser;
static QueueHandle_t events;
static unsigned fault_reason;
static uint32_t fault_at;
static bool fault_reported,notice_sent;
static struct {
    bool active,stop_sent,drained,have_status,proof;
    uint32_t beacon,incidents,resyncs;
} uart_recovery;
static uint32_t ms(void){return (uint32_t)((uint64_t)esp_timer_get_time()/1000u);}
static void safe_stop(void)
{
#ifdef CONFIG_B_LITE_VOICE
    vbl_reset(&voice);
#endif
    bridge.have_pending=false;
    if(!bridge.fault){bridge.have_stop=true;bridge.stop=(icr_packet_t){.type=ICR_STOP,.source=ICR_BRIDGE,.bridge=bridge.id};}
}
static void fail(unsigned reason)
{
    if(!bridge.fault){fault_reason=reason;fault_at=ms();icr_bridge_fault(&bridge);}
}
static void discard_uart(void)
{
    bridge.have_pending=false;bridge.have_status=false;parser=(icr_parser_t){0};
    /* This task is the sole RX reader. The IDF driver flushes FIFO/ring under
     * its RX lock. Keep the event queue: never hide a queued capacity error. */
    if(uart_flush_input(UART_NUM_2)!=ESP_OK)fail(3);
}
static void line_error(void)
{
    ++bridge.rejected;
    if(bridge.fault)return; /* Never downgrade or clear an existing hard latch. */
    bool first=!uart_recovery.active;
    if(first)++uart_recovery.incidents;
    uart_recovery.active=true;uart_recovery.stop_sent=false;uart_recovery.drained=false;
    uart_recovery.have_status=false;uart_recovery.proof=false;
    safe_stop();discard_uart();
    if(first)ESP_LOGW("b_lite_bridge","UART_RECOVERY STOP/discard at=%lu",(unsigned long)ms());
}
static void status_report(const icr_packet_t *p,uint32_t now)
{
#ifdef CONFIG_B_LITE_VOICE
    if(p->type==ICR_RESULT){
        vbl_tick(&voice,now); /* Late RESULT cannot beat source/session expiry. */
        bool console=p->hand==0 && voice.awaiting && p->seq==voice.pending.seq;
        vbl_result(&voice,p);
        if(console)ESP_LOGI("voice","MODE_RESULT request=%lu outcome=%u selected=%u state=%u session=%016llx",
            (unsigned long)p->seq,p->flags,p->command,p->state,(unsigned long long)p->session);
        return;
    }
    if(!uart_recovery.active || uart_recovery.proof)vbl_status(&voice,p,now);
#endif
    if(p->type!=ICR_STATUS || !p->session)return;
    if(uart_recovery.active){
        if(!uart_recovery.drained)return;
        if(!uart_recovery.have_status || p->session!=bridge.status.session)uart_recovery.proof=false;
        else if(!uart_recovery.proof && p->beacon!=bridge.status.beacon &&
                (uint32_t)(p->beacon-bridge.status.beacon)<UINT32_C(0x80000000) &&
                p->state!=ICR_RUNNING && !p->command){
            /* Two advancing STATUS frames after STOP completion/discard rule
             * out a pre-STOP frame already on the wire at the discard boundary. */
            uart_recovery.proof=true;uart_recovery.beacon=p->beacon;
        }
        uart_recovery.have_status=true;
    }
    icr_bridge_status(&bridge,p,now);
}
static bool released_report(const icr_packet_t *p,uint32_t arrived,uint32_t now)
{
    return uart_recovery.proof && bridge.have_status &&
        (uint32_t)(now-bridge.status_at)<ICR_TIMEOUT_MS && bridge.status.state!=ICR_RUNNING && !bridge.status.command &&
        p->type==ICR_COMMAND && p->source==ICR_HAND && p->hand && p->bridge==bridge.id &&
        p->session==bridge.status.session && p->flags==ICR_VALID && !p->command && !p->intent &&
        (uint32_t)(now-arrived)<=ICR_QUEUE_MS &&
        (uint32_t)(p->beacon-uart_recovery.beacon)<UINT32_C(0x80000000) &&
        (uint32_t)(bridge.status.beacon-p->beacon)<=ICR_BEACON_MS;
}
static void frame_error(int result)
{
    ++bridge.rejected;
    if(icr_parse_recoverable(result))safe_stop();else fail(4);
}
void app_main(void)
{
    uint64_t id=0;bootloader_random_enable();
    for(unsigned i=0;i<4 && !id;++i)esp_fill_random(&id,sizeof id);
    bootloader_random_disable();if(!id)return;
    uint8_t peer[6];if(!rl_init(peer))return;
    const uart_config_t c={.baud_rate=115200,.data_bits=UART_DATA_8_BITS,.parity=UART_PARITY_DISABLE,
        .stop_bits=UART_STOP_BITS_1,.flow_ctrl=UART_HW_FLOWCTRL_DISABLE,.source_clk=UART_SCLK_DEFAULT};
    if(uart_param_config(UART_NUM_2,&c)!=ESP_OK || uart_set_pin(UART_NUM_2,17,16,UART_PIN_NO_CHANGE,UART_PIN_NO_CHANGE)!=ESP_OK ||
       uart_driver_install(UART_NUM_2,512,0,32,&events,0)!=ESP_OK)return;
    if(uart_set_rx_timeout(UART_NUM_2,2)!=ESP_OK || uart_enable_intr_mask(UART_NUM_2,UART_INTR_FRAM_ERR)!=ESP_OK)return;
    icr_bridge_init(&bridge,id);
#ifdef CONFIG_B_LITE_VOICE
    vbl_init(&voice,id);vudp_listener_init(&listener);
    listener.context=&voice;listener.receive=vbl_receive;listener.reply=vbl_reply;listener.reset=vbl_reset;
    int flags=fcntl(STDIN_FILENO,F_GETFL,0);
    if(flags<0 || fcntl(STDIN_FILENO,F_SETFL,flags|O_NONBLOCK)<0)return;
    ESP_LOGI("voice","M9.2 SoftAP wheelchair-b-lite channel6 192.168.4.1 UDP8765; mode hand|off|voice");
#endif
    ESP_LOGI("b_lite_bridge","B_LITE_BRIDGE wire3 boot=%016llx",(unsigned long long)id);
    uint32_t hello_at=ms()-100u,rf_at=ms()-ICR_STATUS_MS,last_service=ms(),suspensions=0,notice_at=ms();
    for(;;){
        uint32_t now=ms();
        if(uxQueueMessagesWaiting(events)>=32u)fail(1);
        uart_event_t e;
        bool line=false;
        for(unsigned i=0;i<32 && xQueueReceive(events,&e,0)==pdTRUE;++i){
            if(e.type==UART_FRAME_ERR || e.type==UART_PARITY_ERR || e.type==UART_BREAK || e.type==UART_DATA_BREAK)line=true;
            else if(e.type!=UART_DATA)fail(2);
        }
        if(line)line_error();
        if(uart_recovery.active && uart_recovery.stop_sent && !uart_recovery.drained &&
           uart_wait_tx_done(UART_NUM_2,0)==ESP_OK){
            discard_uart();uart_recovery.drained=true;
            uart_recovery.have_status=false;uart_recovery.proof=false;
        }
        size_t pending=0;
        if(uart_get_buffered_data_len(UART_NUM_2,&pending)!=ESP_OK)fail(3);
        if(pending && (uint32_t)(now-last_service)>ICR_QUEUE_MS)fail(3);
        last_service=now;
        uint8_t bytes[ICR_UART_SLICE];int n=uart_read_bytes(UART_NUM_2,bytes,sizeof bytes,0);
        if(n<0)fail(3);
        if(uart_recovery.active && !uart_recovery.drained)n=0; /* Drain, never parse pre-STOP bytes. */
        for(int i=0;i<n;++i){
            icr_packet_t p;int result=icr_parse(&parser,bytes[i],now,&p);
            if(result>0)status_report(&p,now);else if(result<0)frame_error(result);
        }
        int expired=icr_expire(&parser,ms());if(expired<0)frame_error(expired);
        rl_poll(ms());rl_event_t event;
        if(g_rf_link_status.suspensions!=suspensions){suspensions=g_rf_link_status.suspensions;
#ifdef CONFIG_B_LITE_VOICE
            if(voice.mode!=ICR_VOICE)
#endif
            safe_stop();}
        for(unsigned i=0;i<RL_EVENTS && rl_event(&event,ms());++i){
            if(!event.tx){
                icr_packet_t p;int result=icr_decode_result(event.raw,event.length,&p);
                if(result>0){
#ifdef CONFIG_B_LITE_VOICE
                    if(p.source!=ICR_HAND || (voice.mode!=ICR_HAND && p.type!=ICR_STOP))continue;
#endif
                    if(uart_recovery.active && p.type!=ICR_STOP){
                        if(!released_report(&p,event.at_ms,ms())){++bridge.rejected;continue;}
                        (void)icr_bridge_receive(&bridge,&p,event.at_ms,ms());
                    }else (void)icr_bridge_receive(&bridge,&p,event.at_ms,ms());
                }else frame_error(result);
            }
        }
        if(g_rf_link_status.suspensions!=suspensions){suspensions=g_rf_link_status.suspensions;
#ifdef CONFIG_B_LITE_VOICE
            if(voice.mode!=ICR_VOICE)
#endif
            safe_stop();}
        if(!rl_healthy())fail(5); /* Integrity remains sticky; availability RX/TX is separate. */
#ifdef CONFIG_B_LITE_VOICE
        vbl_tick(&voice,ms());console_poll(ms());
        vudp_listener_poll(&listener,!bridge.fault && (!uart_recovery.active || uart_recovery.proof),
            1,ms(),8765);
#endif
        if(bridge.fault && (uint32_t)(ms()-notice_at)>=ICR_TIMEOUT_MS){icr_bridge_fault(&bridge);notice_at=ms();}
        if(uart_wait_tx_done(UART_NUM_2,0)==ESP_OK){
            icr_packet_t p;bool send=false;
            if(bridge.have_stop)send=icr_bridge_take(&bridge,ms(),&p);
#ifdef CONFIG_B_LITE_VOICE
            else if(vbl_take(&voice,ms(),&p))send=true;
#endif
            else if((uint32_t)(ms()-hello_at)>=100u){
                p=(icr_packet_t){.type=ICR_HELLO,.source=ICR_BRIDGE,.bridge=id};hello_at=ms();send=true;
            }else send=icr_bridge_take(&bridge,ms(),&p);
            if(send){
                uint8_t frame[ICR_FRAME_SIZE];size_t length=icr_frame(&p,frame);
                if(!length || uart_tx_chars(UART_NUM_2,(const char *)frame,(uint32_t)length)!=(int)length)fail(6);
                else if(p.type==ICR_LINK_FAULT)notice_sent=true;
                else if(p.type==ICR_STOP && uart_recovery.active)uart_recovery.stop_sent=true;
                else if((p.type==ICR_COMMAND
#ifdef CONFIG_B_LITE_VOICE
                    || (p.type==ICR_VOICE_REQUEST && p.flags==ICR_V_OPEN)
#endif
                    ) && uart_recovery.active){
                    /* Do not let ENABLE replace a queued release report before
                     * that report has actually been submitted to the UART. */
                    uart_recovery.active=false;++uart_recovery.resyncs;
                    ESP_LOGI("b_lite_bridge","UART_RESYNC released Neutral at=%lu",(unsigned long)ms());
                }
            }
        }
        /* STATUS is a clock/reboot proof, not motor permission. No bridge-ID
         * binding, application RF hold, or fault-clear acknowledgement gate. */
        if(bridge.have_status && (uint32_t)(ms()-bridge.status_at)<ICR_TIMEOUT_MS &&
           (uint32_t)(ms()-rf_at)>=ICR_STATUS_MS && rl_idle()){
            uint8_t raw[ICR_RAW_SIZE];
            if(icr_encode(&bridge.status,raw))(void)rl_send_raw(raw,sizeof raw,ms());
            rf_at=ms();
        }
        if(bridge.fault && !fault_reported && ((notice_sent && uart_wait_tx_done(UART_NUM_2,0)==ESP_OK) || (uint32_t)(ms()-fault_at)>=ICR_TIMEOUT_MS)){
            fault_reported=true;ESP_LOGE("b_lite_bridge","FIRST_FAULT reason=%u at=%lu",fault_reason,(unsigned long)fault_at);
        }
        g_icr_bridge=bridge;vTaskDelay(1);
    }
}
