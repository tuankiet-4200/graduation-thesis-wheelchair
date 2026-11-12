#ifndef WHEELCHAIR_GRANT_ENGINE_H
#define WHEELCHAIR_GRANT_ENGINE_H

#include <stdbool.h>
#include "protocol.h"

#define GE_SLOTS 4u
#define GE_PERIOD_MS UINT32_C(20)
#define GE_TTL_MS UINT32_C(80)
#define GE_TX_DRAIN_MS UINT32_C(10)
#define GE_RESERVE_LIMIT UINT32_C(0x7fffffff)

typedef enum {
    GE_OK, GE_ARGUMENT, GE_BUSY, GE_FULL, GE_STALE, GE_NOT_READY,
    GE_EXPIRED_TOKEN, GE_EPOCH_LIMIT, GE_SEQUENCE_LIMIT, GE_TX_UNCERTAIN
} ge_result_t;
typedef enum {
    GE_EMPTY, GE_CREATED, GE_ISSUED, GE_CONSUMED, GE_EXPIRED,
    GE_CANCELLED, GE_SEND_FAILED
} ge_state_t;
typedef struct { uint64_t epoch, generation; uint32_t seq; } ge_token_t;
typedef struct {
    ge_token_t token;
    ge_state_t state;
    uint8_t phase;
    bool wire_done;
    uint32_t created_at, issued_at, wire_done_at;
} ge_record_t;
typedef enum { GE_START_ACCEPTED, GE_START_BUSY, GE_START_FAILED } ge_start_t;

/* Public storage for static allocation/inspection. Do not mutate fields in an
 * application. Tests may set counters near exhaustion without billions of steps. */
typedef struct {
    ge_record_t created, issued[GE_SLOTS], last_terminal;
    uint64_t epoch, next_generation, revision;
    uint32_t epochs_used, next_seq, reserved, last_create, last_start;
    bool have_create, have_start, tx_busy, transport_ok;
    uint8_t phase;
    ge_token_t in_flight;
    uint32_t tx_started_at, terminal_count;
} grant_engine_t;

bool ge_token_equal(ge_token_t a, ge_token_t b);
bool ge_sequence_newer(uint32_t candidate, uint32_t last);
ge_result_t ge_init(grant_engine_t *g, uint64_t seed, uint64_t generation_base);
ge_result_t ge_revoke(grant_engine_t *g);
void ge_invalidate(grant_engine_t *g);
ge_result_t ge_set_phase(grant_engine_t *g, uint8_t phase);
ge_result_t ge_tick(grant_engine_t *g, uint32_t now);
ge_result_t ge_offer(grant_engine_t *g, uint64_t bridge_id, uint32_t now,
                     ge_token_t *token, proto_packet_t *packet);
ge_result_t ge_tx_start(grant_engine_t *g, ge_token_t token, uint32_t now, ge_start_t outcome);
ge_result_t ge_tx_tc(grant_engine_t *g, ge_token_t token, uint32_t now);
ge_result_t ge_tx_fail(grant_engine_t *g, ge_token_t token);
/* Only after adapter recovery; never grants permission or clears an FSM latch. */
void ge_transport_recovered(grant_engine_t *g);
ge_result_t ge_check(const grant_engine_t *g, uint64_t epoch, uint32_t seq,
                    uint32_t now, ge_record_t *record);
ge_result_t ge_consume(grant_engine_t *g, uint64_t epoch, uint32_t seq,
                      uint32_t now, ge_record_t *record);

#endif
