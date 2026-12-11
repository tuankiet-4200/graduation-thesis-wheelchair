/* Reuse existing fake ESP-IDF platform; exercise actual raw ESP-NOW adapter.
 * Legacy policy scenarios are compiled but never invoked by this test. */
#define main legacy_rf_main
#define esp_now_send legacy_esp_now_send
#include "../hand/test_idf.c"
#undef esp_now_send
#undef main
#include "icr.h"
esp_err_t esp_now_send(const uint8_t *p,const uint8_t *raw,size_t n)
{
    C(!locked && memcmp(p,peer_mac,6)==0 && raw && n==ICR_RAW_SIZE);
    ++calls;tick+=send_delay_ms;if(inline_callback) tx_callback(peer_mac,ESP_NOW_SEND_SUCCESS);return send_result;
}
int main(int argc,char **argv)
{
    C(argc==2);init();
    icr_packet_t stop={.type=ICR_STOP,.source=ICR_HAND};uint8_t raw[ICR_RAW_SIZE];C(icr_encode(&stop,raw));
    wifi_pkt_rx_ctrl_t ctrl={.channel=6};uint8_t src[6],dst[6];memcpy(src,peer_mac,6);memcpy(dst,local_mac,6);
    esp_now_recv_info_t info={src,dst,&ctrl};rl_event_t e;
    if(strcmp(argv[1],"copy_stop")==0) {
        tick=10;rx_callback(&info,raw,sizeof raw);memset(raw,0,sizeof raw);tick=12;
        C(rl_event(&e,tick) && !e.tx && e.at_ms==10 && e.length==ICR_RAW_SIZE);
        icr_packet_t p;C(icr_decode(e.raw,e.length,&p) && p.type==ICR_STOP);
        C(icr_encode(&stop,raw));inline_callback=true;C(rl_send_raw(raw,sizeof raw,tick));
        C(!rl_idle());C(rl_event(&e,tick) && e.tx && e.success);C(rl_idle() && calls==1);
    } else if(strcmp(argv[1],"timely_completion_boundary")==0 ||
              strcmp(argv[1],"timely_completion_wrap")==0) {
        /* Actual callback meets the unchanged50ms deadline. The1ms owner
         * scheduling delay must not turn an already completed RF TX into a
         * LINK_FAULT when main polls before draining its bounded FIFO. */
        uint32_t start=strcmp(argv[1],"timely_completion_wrap")==0?UINT32_MAX-20u:0u;
        tick=start;C(rl_send_raw(raw,sizeof raw,tick));
        tick=start+49u;tx_callback(peer_mac,ESP_NOW_SEND_SUCCESS);
        tick=start+50u;rl_poll(tick);
        icr_bridge_t bridge;icr_bridge_init(&bridge,20);
        if(!rl_healthy()) icr_bridge_fault(&bridge);
        printf("callback_at=%lu owner_at=%lu limit=%u healthy=%u bridge_fault=%u\n",
            (unsigned long)(start+49u),(unsigned long)tick,(unsigned)RL_TX_MS,rl_healthy(),bridge.fault);
        C(!bridge.fault && rl_healthy() && !rl_idle());
        C(rl_event(&e,tick) && e.tx && e.success);C(rl_idle());
        C(g_rf_link_status.timeouts==0);
    } else if(strcmp(argv[1],"late_completion_boundary")==0) {
        C(rl_send_raw(raw,sizeof raw,0));tick=RL_TX_MS;
        tx_callback(peer_mac,ESP_NOW_SEND_SUCCESS);rl_poll(tick);
        C(rl_healthy() && !rl_idle() && g_rf_link_status.timeouts==1);
        C(g_rf_link_status.tx_suspended && g_rf_link_status.suspensions==1);
        C(rl_event(&e,tick) && e.tx && e.ticket==1 && rl_idle());
        C(!g_rf_link_status.tx_suspended && g_rf_link_status.recovered==1);
        C(g_rf_link_status.suspensions==1); /* Application must still revoke. */
    } else if(strcmp(argv[1],"completion_queue_loss")==0) {
        C(rl_send_raw(raw,sizeof raw,0));
        for(unsigned i=0;i<RL_EVENTS;++i) rx_callback(&info,raw,sizeof raw);
        tick=49;tx_callback(peer_mac,ESP_NOW_SEND_SUCCESS);tick=50;rl_poll(tick);
        C(!rl_healthy() && g_rf_link_status.overflow && g_rf_link_status.diagnostic.callback.dropped==1);
    } else if(strcmp(argv[1],"duplicate_completion")==0) {
        C(rl_send_raw(raw,sizeof raw,0));tick=1;tx_callback(peer_mac,ESP_NOW_SEND_SUCCESS);
        tx_callback(peer_mac,ESP_NOW_SEND_SUCCESS);rl_poll(tick);C(!rl_healthy());
    } else if(strcmp(argv[1],"wrong_ticket")==0) {
        C(rl_send_raw(raw,sizeof raw,0));tick=1;tx_callback(peer_mac,ESP_NOW_SEND_SUCCESS);
        /* Transport must still match the queued event, not only callback metadata. */
        rl_event_t wrong;C(xQueueReceive(storage,&wrong,0)==pdTRUE);++wrong.ticket;C(xQueueSend(storage,&wrong,0)==pdTRUE);
        C(!rl_event(&e,tick) && !rl_healthy());
    } else if(strcmp(argv[1],"stable_beacons")==0) {
        for(unsigned i=0;i<1000;++i) {
            tick=i*ICR_STATUS_MS;C(rl_send_raw(raw,sizeof raw,tick));
            ++tick;tx_callback(peer_mac,ESP_NOW_SEND_SUCCESS);C(rl_event(&e,tick) && e.success && rl_idle());
        }
        C(rl_healthy() && g_rf_link_status.timeouts==0 && g_rf_link_status.mac_ok==1000);
    } else if(strcmp(argv[1],"overflow")==0) {
        for(unsigned i=0;i<RL_EVENTS+1;++i) rx_callback(&info,raw,sizeof raw);
        rl_poll(tick);C(!rl_healthy() && g_rf_link_status.overflow);C(!rl_event(&e,tick));
    } else if(strcmp(argv[1],"length")==0) {
        rx_callback(&info,raw,47);rl_poll(tick);C(!rl_healthy() && g_rf_link_status.bad_length==1);
    } else if(strcmp(argv[1],"timeout")==0) {
        C(rl_send_raw(raw,sizeof raw,0));tick=RL_TX_MS;rl_poll(tick);
        C(rl_healthy() && !rl_idle() && g_rf_link_status.tx_suspended);
        for(unsigned i=0;i<1000;++i) {
            ++tick;rl_poll(tick);C(!rl_send_raw(raw,sizeof raw,tick));
        }
        C(calls==1 && g_rf_link_status.timeouts==1 && g_rf_link_status.suspensions==1);
        rx_callback(&info,raw,sizeof raw);C(rl_event(&e,tick) && !e.tx);
        C(!rl_idle() && rl_healthy()); /* RX/STOP service survives missing TX callback. */
    } else if(strcmp(argv[1],"late_recovery")==0 || strcmp(argv[1],"late_recovery_wrap")==0) {
        uint32_t start=strcmp(argv[1],"late_recovery_wrap")==0?UINT32_MAX-20u:0u;
        tick=start;C(rl_send_raw(raw,sizeof raw,tick));tick=start+RL_TX_MS;rl_poll(tick);
        C(!rl_send_raw(raw,sizeof raw,tick) && calls==1);
        tick=start+137u;tx_callback(peer_mac,ESP_NOW_SEND_SUCCESS);
        C(!rl_send_raw(raw,sizeof raw,tick) && calls==1); /* FIFO consumption is required. */
        C(rl_event(&e,tick) && e.ticket==1 && rl_idle());rl_event_t old=e;
        C(g_rf_link_status.recovered==1 && g_rf_link_status.timeouts==1);
        C(rl_send_raw(raw,sizeof raw,tick) && calls==2);
        C(xQueueSend(storage,&old,0)==pdTRUE);C(!rl_event(&e,tick) && !rl_healthy());
        C(!rl_send_raw(raw,sizeof raw,tick)); /* Wrong old ticket cannot release new owner. */
    } else if(strcmp(argv[1],"api_failure")==0 || strcmp(argv[1],"api_failure_callback")==0) {
        send_result=ESP_ERR_INVALID_STATE;C(!rl_send_raw(raw,sizeof raw,tick));
        C(rl_healthy() && !rl_idle() && g_rf_link_status.send_errors==1);
        C(g_rf_link_status.tx_suspended && g_rf_link_status.suspensions==1);
        tick=500;rl_poll(tick);C(!rl_send_raw(raw,sizeof raw,tick) && calls==1);
        C(g_rf_link_status.timeouts==0); /* API rejection is classified separately. */
        if(strcmp(argv[1],"api_failure_callback")==0) {
            tx_callback(peer_mac,ESP_NOW_SEND_FAIL);
            C(rl_event(&e,tick) && e.ticket==1 && !e.success && rl_idle());
            C(g_rf_link_status.recovered==1 && g_rf_link_status.mac_fail==1);
            send_result=ESP_OK;C(rl_send_raw(raw,sizeof raw,tick) && calls==2);
        }
    } else if(strcmp(argv[1],"mac_failure")==0) {
        C(rl_send_raw(raw,sizeof raw,0));tick=2;tx_callback(peer_mac,ESP_NOW_SEND_FAIL);
        C(rl_event(&e,tick) && !e.success && rl_idle());
        C(g_rf_link_status.mac_fail==1 && !g_rf_link_status.suspensions && !g_rf_link_status.fault);
        tick=20;C(rl_send_raw(raw,sizeof raw,tick) && calls==2);
        ++tick;tx_callback(peer_mac,ESP_NOW_SEND_SUCCESS);C(rl_event(&e,tick) && rl_idle());
    } else if(strcmp(argv[1],"sustained_mac_loss")==0) {
        icr_runtime_t r;icr_init(&r,10);
        icr_packet_t p={.type=ICR_HELLO,.source=ICR_BRIDGE,.bridge=20};C(icr_receive(&r,&p,0));
        p=(icr_packet_t){.type=ICR_HELLO,.source=ICR_HAND,.bridge=20,.hand=30,.session=r.session};
        C(icr_receive(&r,&p,0));
        p=(icr_packet_t){.type=ICR_COMMAND,.source=ICR_HAND,.bridge=20,.hand=30,.session=r.session,
            .flags=ICR_VALID,.seq=1};C(icr_receive(&r,&p,0));
        p.flags|=ICR_ENABLE|ICR_PRESS;p.seq=2;p.intent=1;p.command=1;
        C(icr_receive(&r,&p,0) && r.authorized);C(icr_encode(&p,raw));
        for(unsigned i=1;i<=20;++i) {
            tick=i*ICR_PERIOD_MS;C(rl_send_raw(raw,sizeof raw,tick));
            ++tick;tx_callback(peer_mac,ESP_NOW_SEND_FAIL);C(rl_event(&e,tick) && !e.success);
            /* TX completion, even success, never calls icr_receive. A duplicate
             * replay likewise cannot keep the source alive. */
            C(!icr_receive(&r,&p,tick));icr_tick(&r,tick);C(r.output_inhibited);
            if(tick>=ICR_DEADLINE_MS) C(!r.authorized && r.fault==ICR_LINK_TIMEOUT);
        }
        C(rl_healthy() && rl_idle() && g_rf_link_status.mac_fail==20);
        C(!g_rf_link_status.suspensions && r.starts==1 && !r.authorized);
    } else if(strcmp(argv[1],"wrong_owner")==0) {
        C(rl_send_raw(raw,sizeof raw,0));tick=1;tx_callback(peer_mac,ESP_NOW_SEND_SUCCESS);
        rl_event_t wrong;C(xQueueReceive(storage,&wrong,0)==pdTRUE);wrong.owner=RL_OBSERVATION;
        C(xQueueSend(storage,&wrong,0)==pdTRUE);C(!rl_event(&e,tick) && !rl_healthy());
    } else if(strcmp(argv[1],"wrong_peer_callback")==0) {
        C(rl_send_raw(raw,sizeof raw,0));tick=51;rl_poll(tick);
        uint8_t other[6]={4};tx_callback(other,ESP_NOW_SEND_SUCCESS);
        C(!rl_event(&e,tick) && !rl_healthy() && !rl_idle());
        C(g_rf_link_status.diagnostic.callback.bad==1 && g_rf_link_status.recovered==0);
    } else C(false);
    printf("ICR actual RF adapter %s: %u checks PASS (fake ESP-IDF)\n",argv[1],checks);return 0;
}
