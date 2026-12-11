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
    ++calls;if(inline_callback) tx_callback(peer_mac,ESP_NOW_SEND_SUCCESS);return send_result;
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
        C(!rl_healthy() && g_rf_link_status.timeouts==1);
        icr_bridge_t bridge;icr_bridge_init(&bridge,20);icr_bridge_fault(&bridge);
        icr_packet_t fault;C(icr_bridge_take(&bridge,tick,&fault) && fault.type==ICR_LINK_FAULT);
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
        C(rl_send_raw(raw,sizeof raw,0));tick=RL_TX_MS;rl_poll(tick);C(!rl_healthy());
        tx_callback(peer_mac,ESP_NOW_SEND_SUCCESS);C(!rl_event(&e,tick));C(!rl_send_raw(raw,sizeof raw,tick));
    } else C(false);
    printf("ICR actual RF adapter %s: %u checks PASS (fake ESP-IDF)\n",argv[1],checks);return 0;
}
