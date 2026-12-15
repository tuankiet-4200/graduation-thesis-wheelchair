#define main retained_rf_main
#define esp_now_send legacy_esp_now_send
#include "../hand/test_idf.c"
#undef esp_now_send
#undef main
#include "icr.h"
static bool queue_model;
esp_err_t esp_now_send(const uint8_t *p,const uint8_t *raw,size_t n)
{C(!locked && memcmp(p,peer_mac,6)==0 && raw && n==ICR_RAW_SIZE);++calls;return queue_model && calls>32?ESP_ERR_ESPNOW_NO_MEM:send_result;}
int main(int argc,char **argv)
{
    C(argc==2);C(rl_use_latest());init();C(!rl_use_latest());
    uint8_t raw[ICR_RAW_SIZE]={4};rl_event_t e;
    C(!rl_send_raw(raw,sizeof raw,tick) && !calls);
    if(!strcmp(argv[1],"callbacks")){
        for(unsigned i=0;i<1000;++i){tick+=20;C(rl_send_latest(raw,sizeof raw,tick));C(rl_idle());}
        C(calls==1000 && !count && rl_healthy());
        for(unsigned i=0;i<2000;++i)tx_callback(peer_mac,i%2?ESP_NOW_SEND_SUCCESS:ESP_NOW_SEND_FAIL);
        rl_poll(tick);C(rl_healthy() && rl_idle() && !count && !rl_event(&e,tick));
        C(g_rf_link_status.diagnostic.callback.count==2000 && !g_rf_link_status.diagnostic.callback.ticket);
        C(!g_rf_link_status.timeouts && !g_rf_link_status.suspensions);
    }else if(!strcmp(argv[1],"pressure")){
        send_result=ESP_ERR_ESPNOW_NO_MEM;
        for(unsigned i=0;i<1000;++i){tick+=20;C(!rl_send_latest(raw,sizeof raw,tick));C(rl_idle());}
        C(calls==1000 && g_rf_link_status.send_errors==1000 && rl_healthy());
        send_result=ESP_OK;C(rl_send_latest(raw,sizeof raw,tick));C(calls==1001);
    }else if(!strcmp(argv[1],"queue")){
        queue_model=true;
        for(unsigned i=0;i<1000;++i){tick+=20;C(rl_send_latest(raw,sizeof raw,tick)==(i<32));}
        C(calls==1000 && g_rf_link_status.send_errors==968 && rl_healthy());
        queue_model=false;C(rl_send_latest(raw,sizeof raw,tick));
    }else if(!strcmp(argv[1],"failure")){
        send_result=ESP_ERR_INVALID_STATE;C(!rl_send_latest(raw,sizeof raw,tick));C(!rl_healthy());
    }else if(!strcmp(argv[1],"rx_stop")){
        tick=10;C(rl_send_latest(raw,sizeof raw,tick));
        memcpy(raw+1,"STOP",4);wifi_pkt_rx_ctrl_t ctrl={.channel=6};
        uint8_t src[6],dst[6];memcpy(src,peer_mac,6);memcpy(dst,local_mac,6);esp_now_recv_info_t info={src,dst,&ctrl};
        rx_callback(&info,raw,sizeof raw);C(rl_event(&e,tick) && !e.tx && e.length==sizeof raw);
    }else if(!strcmp(argv[1],"rx_full")){
        wifi_pkt_rx_ctrl_t ctrl={.channel=6};uint8_t src[6],dst[6];
        memcpy(src,peer_mac,6);memcpy(dst,local_mac,6);esp_now_recv_info_t info={src,dst,&ctrl};
        for(unsigned i=0;i<RL_EVENTS;++i)rx_callback(&info,raw,sizeof raw);
        for(unsigned i=0;i<100;++i)tx_callback(peer_mac,ESP_NOW_SEND_SUCCESS);
        rl_poll(tick);C(rl_healthy() && count==RL_EVENTS);
        rx_callback(&info,raw,sizeof raw);rl_poll(tick);C(!rl_healthy() && g_rf_link_status.overflow);
    }else if(!strcmp(argv[1],"bad_peer")){
        uint8_t wrong[6]={0};tx_callback(wrong,ESP_NOW_SEND_SUCCESS);rl_poll(tick);C(!rl_healthy());
    }else C(0);
    printf("PASS RF latest %s: %u checks no callback transaction ownership\n",argv[1],checks);return 0;
}
