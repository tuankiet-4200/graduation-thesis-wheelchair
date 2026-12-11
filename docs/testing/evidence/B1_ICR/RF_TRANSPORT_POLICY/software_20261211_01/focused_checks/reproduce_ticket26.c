#define main legacy_rf_main
#define esp_now_send legacy_esp_now_send
#include "/home/kietnt/Projects/graduation-thesis-wheelchair/tests/hand/test_idf.c"
#undef esp_now_send
#undef main
esp_err_t esp_now_send(const uint8_t *p,const uint8_t *raw,size_t n)
{ C(memcmp(p,peer_mac,6)==0 && raw && n==46);++calls;return ESP_OK; }
int main(void)
{
    init();uint8_t raw[46]={2,4,3};tick=1311;C(rl_send_raw(raw,sizeof raw,tick));
    tick=1361;rl_poll(tick);
    printf("STATUS type4 API=ESP_OK at1311; no callback at1361: timeouts=%u fault=%u healthy=%u idle=%u sends=%u\n",
        g_rf_link_status.timeouts,g_rf_link_status.fault,rl_healthy(),rl_idle(),calls);
    C(g_rf_link_status.timeouts==1 && rl_healthy() && !rl_idle());return 0;
}
