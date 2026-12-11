#ifndef BRIDGE_WIFI_STA_H
#define BRIDGE_WIFI_STA_H
#include <stdbool.h>
#include <stdint.h>
typedef struct { bool online; uint8_t channel; uint32_t generation, ip; } bridge_sta_status_t;
bool bridge_sta_init(void);
/* Main-task owner; callbacks only publish link facts under a short mux. */
bridge_sta_status_t bridge_sta_poll(uint32_t now);
#endif
