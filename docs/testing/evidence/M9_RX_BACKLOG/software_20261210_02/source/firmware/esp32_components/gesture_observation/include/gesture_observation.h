#ifndef GESTURE_OBSERVATION_H
#define GESTURE_OBSERVATION_H
#include <stdbool.h>
#include "protocol.h"
#define GO_PERIOD_MS 200u
#define GO_QUEUE_MS 20u
#define GO_STALE_MS 300u
/* Latest snapshot only; publication is separate from acquisition time. */
typedef struct {
    uint32_t sample_ms, published_ms;
    uint8_t state, status;
    bool have_sample;
} go_snapshot_t;
typedef struct {
    uint64_t boot_id;
    uint32_t next_seq, last_attempt_ms, prepared, stale, invalid, completed, failed;
    bool attempted;
    proto_packet_t last;
} go_sender_t;
bool go_prepare(go_sender_t *s,const go_snapshot_t *in,uint32_t now,proto_packet_t *out);
/* Call immediately after the nonblocking driver submission returns, not from
 * the RF completion callback. Preparation-to-submit latency cannot compress cadence. */
void go_attempt_end(go_sender_t *s,uint32_t now);
typedef struct {
    proto_packet_t packet;
    uint32_t accepted, malformed, bad_peer, duplicate, reordered, stale, retired, sessions;
    uint32_t received_ms, known_age_ms;
    bool available;
} go_rx_status_t;
typedef struct {
    go_rx_status_t status;
    uint8_t peer[6];
    uint64_t retired[4];
    unsigned retired_next;
    uint32_t last_sample_ms;
    bool bound, have_sample_time;
} go_receiver_t;
bool go_receive(go_receiver_t *r,const uint8_t peer[6],const uint8_t *raw,size_t n,
                uint32_t ingress_ms,uint32_t now);
void go_poll(go_receiver_t *r,uint32_t now);
const char *go_state_name(uint8_t state);
#endif
