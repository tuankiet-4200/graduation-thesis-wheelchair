#ifndef ESPNOW_LINK_H
#define ESPNOW_LINK_H
#include <stdbool.h>
#include "protocol.h"
#define RL_EVENTS 8u
#define RL_TX_MS 50u
typedef struct {
    uint8_t raw[PROTO_RAW_MAX]; size_t length;
    uint32_t ticket, at_ms, completed, mac_fail, stale, timeouts;
    bool active, fault;
} rl_tx_t;
bool rl_tx_start(rl_tx_t *t, const uint8_t *raw, size_t length, uint32_t now);
void rl_tx_poll(rl_tx_t *t, uint32_t now);
bool rl_tx_complete(rl_tx_t *t, uint32_t ticket, bool success);
typedef struct {
    uint8_t raw[PROTO_RAW_MAX], peer[6]; size_t length;
    uint32_t at_ms, ticket;
    bool tx, success;
} rl_event_t;
typedef struct { uint32_t rx, bad_peer, bad_length, overflow, sends, send_errors;
    uint32_t mac_ok, mac_fail, timeouts, stale; bool ready, fault; } rl_status_t;
extern volatile rl_status_t g_rf_link_status;
/* Single owner, called after boot entropy is finished; blank peer discovers
 * local STA MAC but does not activate Wi-Fi or send packets. No in-place reset. */
bool rl_init(uint8_t peer_out[6]);
bool rl_idle(void);
bool rl_send(const proto_packet_t *p, uint32_t now);
void rl_poll(uint32_t now);
bool rl_event(rl_event_t *event, uint32_t now);
bool rl_healthy(void);
#endif
