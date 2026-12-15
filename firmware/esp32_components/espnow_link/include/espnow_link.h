#ifndef ESPNOW_LINK_H
#define ESPNOW_LINK_H
#include <stdbool.h>
#include "protocol.h"
#ifdef ESP_PLATFORM
#include "sdkconfig.h"
#endif
#ifdef CONFIG_ICR_ENABLED
#define RL_RAW_MAX 46u
bool rl_send_raw(const uint8_t *raw,size_t length,uint32_t now);
/* Select once BEFORE rl_init. Fixed-rate latest-state applications only:
 * callbacks are aggregate diagnostics, never transaction completions. */
bool rl_use_latest(void);
bool rl_send_latest(const uint8_t *raw,size_t length,uint32_t now);
#else
#define RL_RAW_MAX PROTO_RAW_MAX
#endif
#define RL_EVENTS 8u
#define RL_TX_MS 50u
typedef enum { RL_CONTROL, RL_OBSERVATION } rl_owner_t;
typedef struct {
    uint8_t raw[RL_RAW_MAX]; size_t length;
    uint32_t ticket, at_ms, completed, mac_fail, stale, timeouts;
    bool active, fault;
#ifdef CONFIG_ICR_ENABLED
    bool suspended; /* Keep the original active ticket until its callback. */
    uint32_t recovered;
#endif
    rl_owner_t owner;
} rl_tx_t;
bool rl_tx_start(rl_tx_t *t, const uint8_t *raw, size_t length, uint32_t now);
void rl_tx_poll(rl_tx_t *t, uint32_t now);
bool rl_tx_complete(rl_tx_t *t, uint32_t ticket, bool success);
typedef struct {
    uint8_t raw[RL_RAW_MAX], peer[6]; size_t length;
    uint32_t at_ms, ticket;
    bool tx, success;
    rl_owner_t owner;
} rl_event_t;
/* Diagnostic observations only; none of these fields participate in admission
 * or owner release. Times are uint32 esp_timer milliseconds, modulo wrap. */
typedef struct {
    uint32_t count, queued, dropped, bad, at_ms, ticket, latency_ms;
    int32_t result;
    rl_owner_t owner;
} rl_callback_diag_t;
typedef struct {
    uint32_t at_ms, observed_ms, ticket, start_ms, submit_ms, return_ms, poll_gap_ms;
    uint32_t queue_depth, consumed, max_event_lag_ms;
    uint32_t message_type, sequence;
    rl_owner_t owner;
    rl_callback_diag_t callback;
    bool valid, callback_waiting;
} rl_timeout_diag_t;
typedef struct {
    rl_callback_diag_t callback;
    uint32_t consumed, max_event_lag_ms, max_poll_gap_ms;
    uint32_t submit_ms, return_ms, submit_delay_ms, call_ms;
    uint32_t message_type, sequence;
    int32_t send_result;
    rl_timeout_diag_t first_timeout;
} rl_diag_t;
typedef struct { uint32_t rx, bad_peer, bad_length, overflow, sends, send_errors;
    uint32_t mac_ok, mac_fail, timeouts, stale, observation_rx; bool ready, fault;
#ifdef CONFIG_ICR_ENABLED
    /* A suspension is not an integrity fault. RX remains serviceable, but no
     * new TX is admitted until the retained ticket is actually completed.
     * Applications observe the counter too: late completion may be consumed
     * in the same loop that detects the interruption. */
    uint32_t suspensions, recovered;
    bool tx_suspended;
#endif
    rl_diag_t diagnostic; } rl_status_t;
extern volatile rl_status_t g_rf_link_status;
/* Single owner, called after boot entropy is finished; blank peer discovers
 * local STA MAC but does not activate Wi-Fi or send packets. No in-place reset. */
bool rl_init(uint8_t peer_out[6]);
bool rl_idle(void);
bool rl_send(const proto_packet_t *p, uint32_t now);
/* Optional, same physical TX slot; never consumes a Hand control token. */
bool rl_send_observation(const proto_packet_t *p,uint32_t now);
/* Separate one-entry latest RX mailbox; never takes a control FIFO slot. */
bool rl_observation_event(rl_event_t *event,uint32_t now);
void rl_poll(uint32_t now);
bool rl_event(rl_event_t *event, uint32_t now);
bool rl_healthy(void);
/* Logger task only, using the existing synchronized application log snapshot.
 * No callback logging. once must be caller-owned (one per logger). */
void rl_log_diagnostics(const char *label,const rl_status_t *snapshot,bool *once);
#endif
