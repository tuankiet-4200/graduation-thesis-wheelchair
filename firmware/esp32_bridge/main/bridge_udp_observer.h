#ifndef BRIDGE_UDP_OBSERVER_H
#define BRIDGE_UDP_OBSERVER_H
#include "gesture_observation.h"
typedef struct { uint32_t control_dropped, bad_peer, bad_length, channel_dropped; bool ready; } bridge_udp_rf_status_t;
extern volatile go_rx_status_t g_bridge_udp_observation_status;
bool bridge_udp_observer_init(void);
/* Main owner, opt-in V5.3.1 link generation reset; no ESP-NOW deinit/reinit. */
void bridge_udp_observer_invalidate(void);
/* Dedicated V5.2 RX-only adapter; never calls the fixed-channel rl_init(). */
bridge_udp_rf_status_t bridge_udp_observer_poll(bool online,uint8_t channel,uint32_t now);
#endif
