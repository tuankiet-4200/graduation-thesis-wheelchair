#include "sdkconfig.h"
#include "icr.h"
#include "voice_path_diag.h"
#include "espnow_link.h"
#include "driver/uart.h"
#include "hal/uart_ll.h"
#include "esp_random.h"
#include "bootloader_random.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "bridge_trace.h"
#ifdef HAND_RF_TWO_STAGE
#include "hand_rf.h"
static hr_bridge_t hand_rf;
#endif
#ifdef CONFIG_B_LITE_VOICE
static bool trace_arm(uint32_t now);
#include "voice_b_lite.h"
#include "hand_mode_bridge.h"
#if HAND_MODE_TRIPLE_CLICK
static hmb_t hand_mode_control;
#endif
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
                if(strcmp(console_line,"trace arm")==0){
                    bool armed=trace_arm(now);
                    (void)armed; /* Host SDK shims can discard log arguments. */
                    ESP_LOGI("bridge_trace","BT_ARM result=%u at=%lu",armed?1u:0u,(unsigned long)now);
                }else{
                int mode=strcmp(console_line,"mode hand")==0?ICR_HAND:
                    strcmp(console_line,"mode voice")==0?ICR_VOICE:
                    strcmp(console_line,"mode off")==0?0:-1;
#if HAND_MODE_TRIPLE_CLICK
                if(mode>=0)hmb_cancel(&hand_mode_control,&voice);
#endif
                if(mode<0 || !vbl_mode(&voice,(uint8_t)mode,now))
                    ESP_LOGW("voice","MODE request not queued; need fresh context/exact command");
#ifdef HAND_RF_TWO_STAGE
                else hr_bridge_invalidate(&hand_rf);
#endif
                }
            }
            console_used=0;console_overflow=false;
        }else if(console_used+1<sizeof console_line)console_line[console_used++]=c;
        else console_overflow=true;
    }
}
#endif
#if HAND_MODE_TRIPLE_CLICK && (!defined(CONFIG_B_LITE_VOICE) || !defined(HAND_RF_TWO_STAGE))
#error Triple_Click_requires_existing_Voice_and_RF_owner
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
static bt_t trace;
static icr_packet_t trace_hand;
static bool trace_hand_seen;
static uint32_t trace_hand_at,trace_hand_admitted,trace_rf_at,trace_rf_age,trace_rf_length;
static int trace_rf_result;
static uint32_t trace_line_mask;
static uint32_t trace_parser_used,trace_parser_last,trace_uart_buffered,trace_uart_slice;
static struct {
    bool active,stop_sent,drained,have_status,proof;
    uint32_t beacon,incidents,resyncs;
} uart_recovery;
static uint32_t ms(void){return (uint32_t)((uint64_t)esp_timer_get_time()/1000u);}
#ifdef CONFIG_B_LITE_VOICE
static bool trace_arm(uint32_t now)
{
    /* Diagnostic arming grants no motion and changes no runtime state. */
    if(voice.mode!=ICR_HAND || voice.queued || voice.awaiting || voice.phase!=VBL_IDLE)return false;
    if(!bridge.have_status || bridge.have_stop || bridge.fault || !trace_hand_seen ||
       bridge.status.state!=ICR_READY || trace_hand.session!=bridge.status.session ||
       trace_hand.flags!=ICR_VALID || trace_hand.command || trace_hand.intent ||
       (uint32_t)(now-trace_hand_at)>=ICR_TIMEOUT_MS)return false;
    return bt_arm(&trace,now);
}
#endif
static void trace_capture(uint32_t reason,int detail)
{
    if(!trace.armed || trace.frozen)return;
    rl_status_t rf=g_rf_link_status;
    const rl_diag_t *d=&rf.diagnostic;const rl_timeout_diag_t *f=&d->first_timeout;
    const icr_packet_t *s=&bridge.status,*h=&trace_hand;
    bt_record_t r={.event_at=ms(),.reason=reason,.detail=(uint32_t)detail,
        .boot_lo=(uint32_t)bridge.id,.boot_hi=(uint32_t)(bridge.id>>32),
        .status_at=bridge.status_at,.have_status=bridge.have_status,
        .status_session_lo=(uint32_t)s->session,.status_session_hi=(uint32_t)(s->session>>32),
        .status_beacon=s->beacon,.status_state=s->state,.status_command=s->command,.status_fault=s->intent,
        .hand_at=trace_hand_at,.hand_seen=trace_hand_seen,
        .hand_session_lo=(uint32_t)h->session,.hand_session_hi=(uint32_t)(h->session>>32),
        .hand_bridge_lo=(uint32_t)h->bridge,.hand_bridge_hi=(uint32_t)(h->bridge>>32),
        .hand_id_lo=(uint32_t)h->hand,.hand_id_hi=(uint32_t)(h->hand>>32),
        .hand_seq=h->seq,.hand_intent=h->intent,.hand_beacon=h->beacon,.hand_age=h->age,
        .hand_flags=h->flags,.hand_command=h->command,.hand_admitted=trace_hand_admitted,
        .rf_event_at=trace_rf_at,.rf_event_age=trace_rf_age,.rf_event_length=trace_rf_length,.rf_decode_result=(uint32_t)trace_rf_result,
        .pending=bridge.have_pending,.pending_at=bridge.pending_at,.stop_pending=bridge.have_stop,
        .bridge_fault=bridge.fault,.bridge_rejected=bridge.rejected,
        .parser_used=(uint32_t)parser.used,.parser_last=parser.last_ms,.parser_packets=parser.packets,.parser_rejected=parser.rejected,
        .uart_line_mask=trace_line_mask,.parser_used_before=trace_parser_used,.parser_last_before=trace_parser_last,
        .uart_buffered=trace_uart_buffered,.uart_slice=trace_uart_slice,
        .recovery_active=uart_recovery.active,.recovery_stop_sent=uart_recovery.stop_sent,
        .recovery_drained=uart_recovery.drained,.recovery_proof=uart_recovery.proof,.recovery_beacon=uart_recovery.beacon,
        .recovery_incidents=uart_recovery.incidents,.recovery_resyncs=uart_recovery.resyncs,
        .rf_suspensions=rf.suspensions,.rf_send_errors=rf.send_errors,.rf_timeouts=rf.timeouts,
        .rf_suspended=rf.tx_suspended,.rf_recovered=rf.recovered,.rf_mac_ok=rf.mac_ok,.rf_mac_fail=rf.mac_fail,
        .rf_stale=rf.stale,.rf_fault=rf.fault,.rf_sends=rf.sends,
        .cb_count=d->callback.count,.cb_queued=d->callback.queued,.cb_dropped=d->callback.dropped,.cb_bad=d->callback.bad,
        .cb_at=d->callback.at_ms,.cb_ticket=d->callback.ticket,.cb_owner=(uint32_t)d->callback.owner,
        .cb_latency=d->callback.latency_ms,.cb_result=(uint32_t)d->callback.result,
        .cb_consumed=d->consumed,.event_lag_max=d->max_event_lag_ms,.poll_gap_max=d->max_poll_gap_ms,
        .submit_at=d->submit_ms,.return_at=d->return_ms,.submit_delay=d->submit_delay_ms,
        .send_call_ms=d->call_ms,.send_result=(uint32_t)d->send_result,
        .first_timeout_valid=f->valid,.first_timeout_at=f->at_ms,.first_timeout_observed=f->observed_ms,
        .first_timeout_ticket=f->ticket,.first_timeout_owner=(uint32_t)f->owner,.first_timeout_start=f->start_ms,
        .first_timeout_submit=f->submit_ms,.first_timeout_return=f->return_ms,.first_timeout_gap=f->poll_gap_ms,
        .first_timeout_queue=f->queue_depth,.first_timeout_waiting=f->callback_waiting,
        .first_timeout_cb_at=f->callback.at_ms,.first_timeout_cb_ticket=f->callback.ticket,
        .first_timeout_cb_latency=f->callback.latency_ms,.first_timeout_cb_result=(uint32_t)f->callback.result,
        .first_timeout_consumed=f->consumed};
#ifdef CONFIG_B_LITE_VOICE
    r.voice_mode=voice.mode;r.voice_phase=(uint32_t)voice.phase;r.voice_queued=voice.queued;
    r.voice_awaiting=voice.awaiting;r.voice_stop_pending=voice.stop_pending;r.voice_bound=voice.protocol.bound;
    r.voice_source_valid=voice.source_valid;r.voice_epoch_lo=(uint32_t)voice.epoch;r.voice_epoch_hi=(uint32_t)(voice.epoch>>32);
#endif
    (void)bt_freeze(&trace,&r);
}
static void safe_stop(uint32_t reason,int detail)
{
    VPD_DO(vpd_cause(VPD_EXTERNAL_STOP,ms(),(reason<<16)|(uint32_t)(detail&65535)));
#ifdef HAND_RF_TWO_STAGE
    hr_bridge_invalidate(&hand_rf);
#endif
    trace_capture(reason,detail); /* First event only: fixed RAM copy, no I/O. */
#ifdef CONFIG_B_LITE_VOICE
#if HAND_MODE_TRIPLE_CLICK
    hmb_cancel(&hand_mode_control,&voice);
#endif
    vbl_restrict(&voice,ms());
#endif
    bridge.have_pending=false;
    if(!bridge.fault){bridge.have_stop=true;bridge.stop=(icr_packet_t){.type=ICR_STOP,.source=ICR_BRIDGE,.bridge=bridge.id};}
}
static void fail(unsigned reason)
{
    VPD_DO(vpd_cause(VPD_HARD_FAULT,ms(),reason));
#ifdef HAND_RF_TWO_STAGE
    hr_bridge_invalidate(&hand_rf);
#endif
#if HAND_MODE_TRIPLE_CLICK
    hmb_cancel(&hand_mode_control,&voice);
#endif
    if(!bridge.fault){trace_capture(BT_HARD_FAULT,(int)reason);fault_reason=reason;fault_at=ms();icr_bridge_fault(&bridge);}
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
    ++bridge.rejected;VPD_DO(++g_vpd_bridge.line_error);
    if(bridge.fault)return; /* Never downgrade or clear an existing hard latch. */
    trace_capture(BT_UART_LINE,(int)trace_line_mask);
    bool first=!uart_recovery.active;
    if(first)++uart_recovery.incidents;
    uart_recovery.active=true;uart_recovery.stop_sent=false;uart_recovery.drained=false;
    uart_recovery.have_status=false;uart_recovery.proof=false;
    safe_stop(BT_UART_LINE,(int)trace_line_mask);discard_uart();
    if(first)ESP_LOGW("b_lite_bridge","UART_RECOVERY STOP/discard at=%lu",(unsigned long)ms());
}
static void status_report(const icr_packet_t *p,uint32_t now)
{
    VPD_DO(vpd_bridge_status(p,now));
#ifdef CONFIG_B_LITE_VOICE
    if(p->type==ICR_RESULT){
        vbl_tick(&voice,now); /* Late RESULT cannot beat source/session expiry. */
        bool console=p->hand==0 && voice.awaiting && p->seq==voice.pending.seq;
#if HAND_MODE_TRIPLE_CLICK
        hmb_result(&hand_mode_control,&voice,p,now);
#endif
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
#ifdef HAND_RF_TWO_STAGE
    hr_bridge_context(&hand_rf,p->session);
#endif
}
#ifdef HAND_RF_TWO_STAGE
static icr_packet_t input_pending;
static bool have_input_pending;
static uint32_t input_arrived,input_issued;
#endif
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
static void frame_error(int result,uint32_t origin)
{
    trace_capture(origin,result);
    ++bridge.rejected;VPD_DO(++g_vpd_bridge.parse_error);
    if(icr_parse_recoverable(result))safe_stop(origin,result);else fail(4);
}
void app_main(void)
{
    uint64_t id=0;bootloader_random_enable();
    for(unsigned i=0;i<4 && !id;++i)esp_fill_random(&id,sizeof id);
    bootloader_random_disable();if(!id)return;
    uint8_t peer[6];
#ifdef HAND_RF_TWO_STAGE
    if(!rl_use_latest())return;
#endif
    if(!rl_init(peer))return;
    const uart_config_t c={.baud_rate=115200,.data_bits=UART_DATA_8_BITS,.parity=UART_PARITY_DISABLE,
        .stop_bits=UART_STOP_BITS_1,.flow_ctrl=UART_HW_FLOWCTRL_DISABLE,.source_clk=UART_SCLK_DEFAULT};
    if(uart_param_config(UART_NUM_2,&c)!=ESP_OK || uart_set_pin(UART_NUM_2,17,16,UART_PIN_NO_CHANGE,UART_PIN_NO_CHANGE)!=ESP_OK ||
       uart_driver_install(UART_NUM_2,512,0,32,&events,0)!=ESP_OK)return;
    if(uart_set_rx_timeout(UART_NUM_2,2)!=ESP_OK || uart_enable_intr_mask(UART_NUM_2,UART_INTR_FRAM_ERR)!=ESP_OK)return;
    icr_bridge_init(&bridge,id);
#ifdef HAND_RF_TWO_STAGE
    hr_bridge_init(&hand_rf,id);
#endif
    /* Static one-slot diagnostic exporter. Failure only disables export, never
     * changes transport admission, fault handling or motion behavior. */
    bool trace_export_ok=bt_export_init();(void)trace_export_ok;
#ifdef CONFIG_B_LITE_VOICE
    vbl_init(&voice,id);vudp_listener_init(&listener);
    listener.context=&voice;listener.receive=vbl_receive;listener.reply=vbl_reply;listener.reset=vbl_reset;
    int flags=fcntl(STDIN_FILENO,F_GETFL,0);
    if(flags<0 || fcntl(STDIN_FILENO,F_SETFL,flags|O_NONBLOCK)<0)return;
    ESP_LOGI("voice","M9.2 SoftAP wheelchair-b-lite channel6 192.168.4.1 UDP8765; mode hand|off|voice");
#endif
    ESP_LOGI("b_lite_bridge","B_LITE_BRIDGE wire3 boot=%016llx",(unsigned long long)id);
    ESP_LOGI("bridge_trace","BT_READY export=%u version=%08lx words=%u",trace_export_ok?1u:0u,(unsigned long)BT_VERSION,(unsigned)BT_WORDS);
    uint32_t hello_at=ms()-100u,rf_at=ms()-ICR_STATUS_MS,last_service=ms(),notice_at=ms();
#ifndef HAND_RF_TWO_STAGE
    uint32_t send_errors=0;
#else
    bool previous_hand_mode=true;
#endif
    for(;;){
        uint32_t now=ms();
        if(uxQueueMessagesWaiting(events)>=32u)fail(1);
        uart_event_t e;
        bool line=false;trace_line_mask=0;
        for(unsigned i=0;i<32 && xQueueReceive(events,&e,0)==pdTRUE;++i){
            if(e.type==UART_FRAME_ERR || e.type==UART_PARITY_ERR || e.type==UART_BREAK || e.type==UART_DATA_BREAK){line=true;trace_line_mask|=1u<<(unsigned)e.type;}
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
        trace_uart_buffered=(uint32_t)pending;
        VPD_DO(vpd_bridge_loop(now,(uint32_t)pending,(uint32_t)uxQueueMessagesWaiting(events)));
        if(pending && (uint32_t)(now-last_service)>ICR_QUEUE_MS)fail(3);
        last_service=now;
        uint8_t bytes[ICR_UART_SLICE];int n=uart_read_bytes(UART_NUM_2,bytes,sizeof bytes,0);
        if(n<0)fail(3);
        trace_uart_slice=n>0?(uint32_t)n:0;VPD_DO(if(n>0)g_vpd_bridge.uart_bytes+=(uint32_t)n);
        if(uart_recovery.active && !uart_recovery.drained)n=0; /* Drain, never parse pre-STOP bytes. */
        for(int i=0;i<n;++i){
            trace_parser_used=(uint32_t)parser.used;trace_parser_last=parser.last_ms;
            icr_packet_t p;int result=icr_parse(&parser,bytes[i],now,&p);
            if(result>0)status_report(&p,now);else if(result<0)frame_error(result,BT_UART_PARSE);
        }
        trace_parser_used=(uint32_t)parser.used;trace_parser_last=parser.last_ms;
        int expired=icr_expire(&parser,ms());if(expired<0)frame_error(expired,BT_UART_EXPIRE);
        rl_poll(ms());rl_event_t event;
#ifdef HAND_RF_TWO_STAGE
        if(hr_bridge_expire(&hand_rf,ms()))safe_stop(BT_RF_SUSPEND,3);
#else
        /* The only outgoing RF transaction here is genuine STM32 STATUS,
         * not Hand permission. A callback timeout retains its original TX
         * owner/buffer and blocks further sends in rl_idle(), but does not
         * invalidate independent Hand RX. Never clear/reassign that ticket.
         * STM32 still checks the echoed proof at120/160ms and RX at200ms:
         * absent STATUS progress therefore fails closed without a synthetic
         * Bridge STOP/session retirement while valid proof is still arriving.
         * API submission errors and integrity failures keep their STOP path. */
        if(g_rf_link_status.send_errors!=send_errors){send_errors=g_rf_link_status.send_errors;
#ifdef CONFIG_B_LITE_VOICE
            if(voice.mode!=ICR_VOICE)
#endif
            safe_stop(BT_RF_SUSPEND,1);}
#endif
        for(unsigned i=0;i<RL_EVENTS && rl_event(&event,ms());++i){
            if(!event.tx){
                icr_packet_t p;
#ifdef HAND_RF_TWO_STAGE
                hr_packet_t report;int result=hr_decode(event.raw,event.length,&report);
                if(result>0){
                    /* Never accept a delayed FIFO report at its arrival time. */
                    if(report.type!=HR_STOP && (uint32_t)(ms()-event.at_ms)>ICR_QUEUE_MS){++bridge.rejected;continue;}
#if HAND_MODE_TRIPLE_CLICK
                    if(report.type==HR_MODE_REQUEST){
                        if(!bridge.fault && !uart_recovery.active){
                            bridge.have_pending=false;
                        }
                        /* Control freshness is checked before any invalidation. */
                        if(!bridge.fault && !uart_recovery.active){
                            hmb_receive(&hand_mode_control,&hand_rf,&voice,&report,ms());
                            if(hmb_busy(&hand_mode_control))hr_bridge_invalidate(&hand_rf);
                        }
                        else ++bridge.rejected;
                        continue;
                    }
                    icr_packet_t input;
                    if(!bridge.fault && !uart_recovery.active &&
                       hr_bridge_input(&hand_rf,&report,ms(),&input)){
                        /* No added UART traffic in ACTIVE/ARMED VOICE: this witness
                         * is needed only for idle mode admission, never motion health. */
                        have_input_pending=bridge.have_status && bridge.status.state!=ICR_RUNNING &&
                            !bridge.status.command && !bridge.status.intent &&
                            voice.phase==VBL_IDLE && !voice.protocol.bound;
                        if(have_input_pending){input_pending=input;input_arrived=event.at_ms;
                            input_issued=hand_rf.history[report.challenge%HR_HISTORY].at;}

                    }
                    if(hmb_busy(&hand_mode_control) && report.type!=HR_STOP){++bridge.rejected;continue;}
#endif
#ifdef CONFIG_B_LITE_VOICE
                    if(report.type!=HR_STOP && (voice.mode!=ICR_HAND || voice.queued || voice.awaiting)){++bridge.rejected;continue;}
#endif
                    unsigned accepted=hr_bridge_receive(&hand_rf,&report,ms(),&p);
                    if(accepted==HR_STOP){
                        safe_stop(p.source==ICR_HAND?BT_HAND_STOP:BT_RF_SUSPEND,3);
                        if(p.source==ICR_HAND && !bridge.fault)bridge.stop.source=ICR_HAND;
                        continue;
                    }
                    if(accepted!=HR_REPORT){++bridge.rejected;continue;}
                    /* Genuine cached STATUS only; never fabricate central time. */
                    if(!bridge.have_status || (uint32_t)(ms()-bridge.status_at)>=ICR_STATUS_MS){++bridge.rejected;continue;}
                    p.beacon=bridge.status.beacon;
                    if(have_input_pending && input_pending.seq==p.seq && input_pending.session==p.session){
                        p.flags|=input_pending.flags;have_input_pending=false;
                    }
                }
#else
                int result=icr_decode_result(event.raw,event.length,&p);
#endif
                trace_rf_at=event.at_ms;trace_rf_age=ms()-event.at_ms;
                trace_rf_length=(uint32_t)event.length;trace_rf_result=result;
                if(result>0){
                    if(p.source==ICR_HAND && p.type==ICR_COMMAND){trace_hand=p;trace_hand_seen=true;trace_hand_at=event.at_ms;trace_hand_admitted=0;}
#ifdef CONFIG_B_LITE_VOICE
                    if(p.source!=ICR_HAND || (voice.mode!=ICR_HAND && p.type!=ICR_STOP))continue;
#endif
                    if(uart_recovery.active && p.type!=ICR_STOP){
                        if(!released_report(&p,event.at_ms,ms())){++bridge.rejected;continue;}
                        trace_hand_admitted=icr_bridge_receive(&bridge,&p,event.at_ms,ms())?1u:0u;
                    }else {
                        if(p.type==ICR_STOP)trace_capture(BT_HAND_STOP,0);
                        bool admitted=icr_bridge_receive(&bridge,&p,event.at_ms,ms());
                        if(p.type==ICR_COMMAND && p.source==ICR_HAND)trace_hand_admitted=admitted?1u:0u;
                    }
                }else frame_error(result,BT_RF_DECODE);
            }
        }
#ifndef HAND_RF_TWO_STAGE
        if(g_rf_link_status.send_errors!=send_errors){send_errors=g_rf_link_status.send_errors;
#ifdef CONFIG_B_LITE_VOICE
            if(voice.mode!=ICR_VOICE)
#endif
            safe_stop(BT_RF_SUSPEND,2);}
#endif
        if(!rl_healthy())fail(5); /* Integrity remains sticky; availability RX/TX is separate. */
#ifdef CONFIG_B_LITE_VOICE
        vbl_tick(&voice,ms());
#if HAND_MODE_TRIPLE_CLICK
        hmb_tick(&hand_mode_control,&voice,ms());
#endif
        console_poll(ms());
        vbl_central_available(&voice,!bridge.fault && (!uart_recovery.active || uart_recovery.proof),ms());
        /* UART recovery revokes authority above; keep the already-owned UDP
         * socket for STOP/actual terminal delivery. Hard faults still close it. */
        vudp_listener_poll(&listener,!bridge.fault,
            1,ms(),8765);
#endif
        if(bridge.fault && (uint32_t)(ms()-notice_at)>=ICR_TIMEOUT_MS){icr_bridge_fault(&bridge);notice_at=ms();}
        if(uart_wait_tx_done(UART_NUM_2,0)==ESP_OK){
            icr_packet_t p;bool send=false;
            if(bridge.have_stop)send=icr_bridge_take(&bridge,ms(),&p);
#ifdef CONFIG_B_LITE_VOICE
            else if((voice.stop_pending || (voice.queued && voice.pending.type==ICR_VOICE_REQUEST && voice.pending.flags==ICR_V_STOP)) && vbl_take(&voice,ms(),&p)){send=true;if(p.type==ICR_STOP)trace_capture(BT_VOICE_STOP,0);}
#ifdef HAND_RF_TWO_STAGE
            else if(have_input_pending){
                p=input_pending;have_input_pending=false;
                send=!bridge.fault && !uart_recovery.active && bridge.have_status &&
                    voice.phase==VBL_IDLE && !voice.protocol.bound && bridge.status.state!=ICR_RUNNING &&
                    p.session==bridge.status.session && p.seq==hand_rf.input_seq &&
                    (uint32_t)(ms()-input_arrived)<=ICR_QUEUE_MS &&
                    (uint32_t)(ms()-input_issued)<HR_TTL_MS &&
                    (uint32_t)(ms()-bridge.status_at)<ICR_STATUS_MS;
            }
#endif
            else if(vbl_take(&voice,ms(),&p)){send=true;if(p.type==ICR_STOP)trace_capture(BT_VOICE_STOP,0);}
#endif
            else if((uint32_t)(ms()-hello_at)>=100u){
                p=(icr_packet_t){.type=ICR_HELLO,.source=ICR_BRIDGE,.bridge=id};hello_at=ms();send=true;
            }else send=icr_bridge_take(&bridge,ms(),&p);
            if(send){
#ifdef HAND_RF_TWO_STAGE
                if(p.type==ICR_COMMAND && p.source==ICR_HAND){
                    /* Freeze proof BEFORE the final current-time source check.
                     * No callback/queued packet may stamp it with a later proof.
                     * Queue/wire time consumes this proof's160ms lifetime. */
                    p.beacon=bridge.status.beacon;
                    if(!bridge.have_status || (uint32_t)(ms()-bridge.status_at)>=ICR_STATUS_MS ||
                       (!((p.flags&ICR_INPUT_VALID) && !(p.flags&(ICR_VALID|ICR_ENABLE|ICR_PRESS))) &&
                        !hr_bridge_pending(&hand_rf,&p,ms()))){++bridge.rejected;vTaskDelay(1);continue;}
                }
#endif
                uint8_t frame[ICR_FRAME_SIZE];size_t length=icr_frame(&p,frame);
                int written=length?uart_tx_chars(UART_NUM_2,(const char *)frame,(uint32_t)length):-1;
                if((p.type==ICR_STOP || p.type==ICR_LINK_FAULT) && bt_tx(&trace,ms(),p.type,p.source,written,length))
                    bt_export_submit(&trace.record); /* zero-wait; STOP submitted first */
                if(!length || written!=(int)length)fail(6);
                else if(p.type==ICR_LINK_FAULT)notice_sent=true;
                else if(p.type==ICR_STOP && uart_recovery.active)uart_recovery.stop_sent=true;
                else if(p.type==ICR_COMMAND && (p.flags&ICR_INPUT_VALID) &&
                        !(p.flags&(ICR_VALID|ICR_ENABLE|ICR_PRESS))){
                    hmb_input_forwarded(&hand_mode_control,&p,ms()); /* Mode-only, no UART recovery credit. */
                }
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
#ifdef HAND_RF_TWO_STAGE
        bool hand_mode=true;
#ifdef CONFIG_B_LITE_VOICE
        hand_mode=voice.mode==ICR_HAND && !(voice.pending.type==ICR_MODE && (voice.queued || voice.awaiting));
#endif
        if(hand_mode!=previous_hand_mode){hr_bridge_invalidate(&hand_rf);bridge.have_pending=false;previous_hand_mode=hand_mode;}
        /* Keep genuine session context reaching Hand in OFF/VOICE as before.
         * A new central epoch revokes its local gesture hold; mode filtering
         * above prevents any Hand command authority outside HAND. */
        if(!bridge.fault && (!uart_recovery.active || uart_recovery.proof) &&
           bridge.have_status && (uint32_t)(ms()-bridge.status_at)<ICR_STATUS_MS &&
           (uint32_t)(ms()-rf_at)>=HR_PERIOD_MS){
            hr_packet_t challenge;uint8_t raw[HR_BYTES];rf_at=ms();
            /* RF challenge projects binding/time metadata only, never central
             * motor permission. Keep source input available in central FAULT
             * so released-Neutral can satisfy the existing manual K0 gate.
             * UART STATUS/proof/fault and final central authority stay intact. */
            icr_packet_t binding=bridge.status;
            binding.state=bridge.status.state==ICR_RUNNING?ICR_RUNNING:HR_OUTPUT_OFF;
            binding.intent=0; /* FAULT still allows released proof, never motion. */
#if HAND_MODE_TRIPLE_CLICK
            if(hand_mode_control.ready){
                hand_mode_control.ready=false; /* One submission, no ACK retry loop. */
                if(!hr_encode(&hand_mode_control.reply,raw))fail(7);
                else{
                    bool submitted=rl_send_latest(raw,sizeof raw,ms());(void)submitted;
                    ESP_LOGI("hand_mode","RESULT gesture=%lu attempt=%lu outcome=%u actual=%u submitted=%u",
                        (unsigned long)hand_mode_control.reply.seq,(unsigned long)hand_mode_control.reply.intent,
                        hand_mode_control.reply.flags,hand_mode_control.reply.command,submitted?1u:0u);
                }
            }else
#endif
            if(hr_bridge_challenge(&hand_rf,&binding,rf_at,&challenge) && hr_encode(&challenge,raw))
                {
#if VPD_ENABLED
                    uint32_t rf_begin=ms();
#endif
                    (void)rl_send_latest(raw,sizeof raw,ms());
                    VPD_DO(if(ms()-rf_begin>g_vpd_bridge.rf_call_max)g_vpd_bridge.rf_call_max=ms()-rf_begin);
                }
            if(hand_rf.exhausted)fail(7);
        }
#else
        if(bridge.have_status && (uint32_t)(ms()-bridge.status_at)<ICR_TIMEOUT_MS &&
           (uint32_t)(ms()-rf_at)>=ICR_STATUS_MS && rl_idle()){
            uint8_t raw[ICR_RAW_SIZE];
            if(icr_encode(&bridge.status,raw))(void)rl_send_raw(raw,sizeof raw,ms());
            rf_at=ms();
        }
#endif
        if(bridge.fault && !fault_reported && ((notice_sent && uart_wait_tx_done(UART_NUM_2,0)==ESP_OK) || (uint32_t)(ms()-fault_at)>=ICR_TIMEOUT_MS)){
            fault_reported=true;ESP_LOGE("b_lite_bridge","FIRST_FAULT reason=%u at=%lu",fault_reason,(unsigned long)fault_at);
        }
        g_icr_bridge=bridge;
        VPD_DO(g_vpd_bridge.rf_send_errors=g_rf_link_status.send_errors;g_vpd_bridge.rf_callbacks=g_rf_link_status.diagnostic.callback.count;
            vpd_observer_poll(ms(),(uint32_t)voice.phase,voice.mode,voice.source_valid?1u:0u));
#if VPD_ENABLED && defined(ESP_PLATFORM)
        static uint32_t diag_stack_at;
        if((uint32_t)(ms()-diag_stack_at)>=1000u){uint32_t available=(uint32_t)uxTaskGetStackHighWaterMark(NULL);
            if(!g_vpd_bridge.stack_min || available<g_vpd_bridge.stack_min){g_vpd_bridge.stack_min=available;}
            diag_stack_at=ms();}
#endif
        vTaskDelay(1);
    }
}
