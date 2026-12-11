#ifndef HAND_AP_TX_H
#define HAND_AP_TX_H
#include "ap_sta.h"
#include "espnow_link.h"
typedef struct {
    uint32_t sends,completed,failed,timeouts,bad_callback,dropped;
    bool ready,fault;
} hat_status_t;
/* New observation-only profile. No control submission or authority API. */
bool hat_init(const char *bridge_sta_mac);
hat_status_t hat_poll(ap_sta_status_t link,uint32_t now);
bool hat_idle(void);
bool hat_send(const proto_packet_t *observation,uint32_t now);
#endif
