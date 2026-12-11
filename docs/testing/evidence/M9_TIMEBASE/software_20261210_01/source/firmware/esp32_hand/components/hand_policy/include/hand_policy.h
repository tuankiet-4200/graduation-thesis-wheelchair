#ifndef HAND_POLICY_H
#define HAND_POLICY_H
#include <stdbool.h>
#include "protocol.h"
#define HP_QUEUE_MS 20u
/* Local loss-of-grants watchdog, NOT STM32's issued_at TTL. */
#define HP_SILENCE_MS 80u
typedef struct { uint32_t generation, serial; } hp_token_t;
typedef struct { bool valid, enable, arm, stop; uint8_t command; } hp_input_t;
typedef struct {
    uint32_t grants, reports, stops, rejected, duplicate, stale, phase_errors;
    uint32_t expired, timeouts, late_events, generation;
    uint64_t epoch, bridge_id;
    uint32_t seq;
    uint8_t phase;
    bool bound, locked, blocked, fault;
} hp_status_t;
typedef struct {
    hp_status_t status;
    uint8_t peer[6];
    uint64_t boot_id;
    proto_packet_t report;
    hp_token_t report_token;
    uint32_t last_grant_ms, report_ms, serial, arm_serial;
    bool initialized, grant_unused, report_pending, stop_pending;
    bool arm_released, arm_down, stop_down, arm_sent, direction_created;
} hand_policy_t;
bool hp_init(hand_policy_t *h, uint64_t boot_id, const uint8_t peer[6]);
bool hp_grant(hand_policy_t *h, const uint8_t peer[6], const uint8_t *raw,
              size_t length, uint32_t ingress_ms, uint32_t now);
/* Acquire a NEW input sample at this call, after hp_grant. Never replay a cached
 * sample. Same-ms acquisition is allowed by this serialized owner ordering. */
void hp_sample(hand_policy_t *h, hp_input_t input, uint32_t now);
void hp_stop(hand_policy_t *h);
void hp_poll(hand_policy_t *h, uint32_t now);
void hp_fault(hand_policy_t *h);
/* Caller must have a free physical RF TX slot BEFORE taking an output. STOP
 * wins; output is consumed once, never retried. No physical buffer ownership here. */
bool hp_take(hand_policy_t *h, uint32_t now, proto_packet_t *packet, hp_token_t *token);
void hp_sent(hand_policy_t *h, hp_token_t token, bool accepted);
void hp_complete(hand_policy_t *h, hp_token_t token, bool success);
#endif
