#ifndef AP_STA_H
#define AP_STA_H
#include <stdbool.h>
#include <stdint.h>
typedef struct {
    bool online;
    uint8_t channel,bssid[6];
    uint32_t generation,ip;
} ap_sta_status_t;
/* One STA owner per firmware. Called once; credentials come from Kconfig.
 * Events only publish facts; poll connects with nonblocking 2s retry backoff.
 * No channel forcing, NVS erase, application networking or authorization. */
bool ap_sta_init(const char *ssid,const char *password);
ap_sta_status_t ap_sta_poll(uint32_t now);
#endif
