#ifndef ICR_H
#define ICR_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "momentary_button.h"
#ifndef ICR_LITE
#define ICR_LITE 0
#endif
#ifndef ICR_HAND_INTERACTIVE_V2
#define ICR_HAND_INTERACTIVE_V2 0
#endif
#if ICR_HAND_INTERACTIVE_V2 && !ICR_LITE
#error HAND_interactive_V2_requires_B_Lite
#endif
#if ICR_LITE
#define ICR_WIRE_VERSION 3u
#else
#define ICR_WIRE_VERSION 2u
#endif
#define ICR_RAW_SIZE 46u
#define ICR_FRAME_SIZE 49u
#define ICR_PERIOD_MS 20u
#define ICR_STATUS_MS 40u
#define ICR_TIMEOUT_MS 200u
#define ICR_BEACON_MS 120u
#define ICR_DEADLINE_MS 160u
#define ICR_SAMPLE_MS 40u
#define ICR_QUEUE_MS 20u
#define ICR_UART_SLICE 64u
#define ICR_VALID 1u
#define ICR_ENABLE 2u
#define ICR_PRESS 4u
/* RF5 mode-only raw input witness; NEVER Neutral or motion authority. */
#define ICR_INPUT_VALID 8u
#define ICR_INPUT_HELD 16u
enum { ICR_HELLO=1, ICR_COMMAND, ICR_STOP, ICR_STATUS, ICR_LINK_FAULT, ICR_MODE, ICR_VOICE_REQUEST, ICR_RESULT };
enum { ICR_HAND=1, ICR_BRIDGE, ICR_STM32, ICR_VOICE };
enum { ICR_IDLE, ICR_READY, ICR_RUNNING, ICR_FAULT };
enum { ICR_OK, ICR_LINK_TIMEOUT, ICR_TRANSPORT, ICR_EXHAUSTED, ICR_MOTION };
typedef struct {
    uint64_t session, bridge, hand;
    uint32_t seq, intent, beacon;
    uint16_t age;
    uint8_t type, source, flags, command, state;
} icr_packet_t;
bool icr_encode(const icr_packet_t *p,uint8_t raw[ICR_RAW_SIZE]);
bool icr_decode(const uint8_t *raw,size_t n,icr_packet_t *p);
int icr_decode_result(const uint8_t *raw,size_t n,icr_packet_t *p);
size_t icr_frame(const icr_packet_t *p,uint8_t out[ICR_FRAME_SIZE]);
typedef struct {
    uint8_t encoded[ICR_RAW_SIZE+1]; size_t used;
    uint32_t last_ms, rejected, packets; bool collecting;
} icr_parser_t;
/* Negative results classify discarded frames; none admits packet contents.
 * Capacity/internal and valid-CRC schema failures are always hard faults. */
enum { ICR_PARSE_COBS=-1, ICR_PARSE_LENGTH=-2, ICR_PARSE_CRC=-3,
       ICR_PARSE_PARTIAL=-4, ICR_PARSE_CAPACITY=-5, ICR_PARSE_SCHEMA=-6,
       ICR_PARSE_INTERNAL=-7 };
int icr_parse(icr_parser_t *p,uint8_t byte,uint32_t at,icr_packet_t *out);
int icr_expire(icr_parser_t *p,uint32_t now);
bool icr_parse_recoverable(int result);
typedef struct {
    uint64_t session, bridge, hand;
    uint32_t seq, intent, floor, last_rx, beacon;
    uint32_t accepted, rejected, stops, starts;
    uint8_t state, fault, selected, command;
    bool have_seq, have_rx, released, authorized, output_inhibited;
    /* A frame incident revokes authority but retains its original source proof.
     * STOP/HELLO/session changes must not erase this deadline. */
    bool comm_hold, comm_saved_rx;
    uint32_t comm_since, comm_rx, comm_beacon;
    uint32_t comm_soft, comm_resyncs, comm_hard;
#if ICR_LITE
    uint64_t voice;
    uint32_t voice_seq, voice_active, mode_seq;
    uint64_t mode_bridge;
    uint8_t voice_outcome;
    bool source_released; /* Existing motion/recovery release semantics unchanged. */
    uint64_t input_hand,input_bridge;
    uint32_t input_seq,input_rx,input_beacon;
    bool input_seen,input_released; /* Mode-only, independent from Neutral and motion RX. */
    bool comm_incident; /* Count/revoke once until genuine fresh-source resync. */
#if ICR_HAND_INTERACTIVE_V2
    bool hand_control, hand_neutral; /* Control hold is not motor permission. */
    uint32_t comm_cause, comm_at, comm_rx_age, comm_beacon_age; /* Diagnostic only. */
#endif
#endif
} icr_runtime_t;
void icr_init(icr_runtime_t *r,uint64_t seed);
void icr_tick(icr_runtime_t *r,uint32_t now);
void icr_fault(icr_runtime_t *r,uint8_t reason);
#if ICR_LITE
/* Recoverable loss rejects/revokes, never clears a hard latch or authorizes. */
void icr_comm_interrupt(icr_runtime_t *r,uint32_t now);
enum { ICR_V_OPEN, ICR_V_START, ICR_V_KEEP, ICR_V_STOP, ICR_V_CLOSE,
       ICR_V_QUERY, ICR_V_MODE_HAND, ICR_V_MODE_VOICE };
enum { ICR_R_REJECTED, ICR_R_AUTHORIZED, ICR_R_ACCEPTED, ICR_R_CONTINUING,
       ICR_R_STOPPED, ICR_R_CLOSED, ICR_R_COMPLETED, ICR_R_LIMIT,
       ICR_R_REVOKED, ICR_R_FAULT, ICR_R_MODE, ICR_R_STATUS };
/* Only ICR_R_STATUS uses age as a small status bitset. No timestamp renewal. */
#define ICR_Q_STATIONARY 1u
#define ICR_Q_OUTPUT_OFF 2u
#define ICR_Q_AUTHORITY 4u
#define ICR_Q_FAULT 8u
#define ICR_Q_HAND_RELEASED 16u
icr_packet_t icr_voice_receive(icr_runtime_t *r,const icr_packet_t *p,bool stationary,uint32_t now);
void icr_voice_end(icr_runtime_t *r,uint8_t outcome);
/* STM32 recovery-only MODE HAND. Trusted owner supplies fresh physical off +
 * stationary proof. Fault remains latched; never a movement/ARM admission API. */
icr_packet_t icr_recovery_mode_hand(icr_runtime_t *r,const icr_packet_t *p,bool off_stationary,uint32_t now);
#if ICR_HAND_INTERACTIVE_V2
bool icr_hand_complete(icr_runtime_t *r); /* Genuine turn completion only. */
enum { ICR_C_UNKNOWN, ICR_C_PROOF, ICR_C_UART, ICR_C_SERVICE, ICR_C_RESIDENCE, ICR_C_FRAME };
void icr_comm_observe(icr_runtime_t *r,uint32_t now,uint32_t cause);
#endif
#endif
/* STM32 UART policy only. Bridge keeps its existing hard-error handler. */
void icr_frame_error(icr_runtime_t *r,int result,uint32_t now);
/* Local downstream completion/stop: renew session, revoke intent, never resume.
 * Does not fabricate a received Hand/Bridge packet. B1/ESP behavior unchanged. */
void icr_stop_local(icr_runtime_t *r);
void icr_mode(icr_runtime_t *r,uint8_t source);
bool icr_receive(icr_runtime_t *r,const icr_packet_t *p,uint32_t now);
bool icr_recover(icr_runtime_t *r,bool new_press,bool transport_ok,uint32_t now);
icr_packet_t icr_status(const icr_runtime_t *r,uint32_t now);
typedef struct {
    momentary_button_t button;
    icr_packet_t context;
    uint64_t id;
    uint32_t seq, intent, last_status, last_publish;
    uint8_t command;
    bool connected, qualified, active, moved, stop_pending, sent;
    uint8_t reason; /* Diagnostic only: ICR_H_* below. */
#if ICR_LITE
    bool raw_high;
#if ICR_HAND_INTERACTIVE_V2
    bool transitioning, restrict_pending, need_neutral;
#endif
#endif
} icr_hand_t;
enum { ICR_H_WAIT_LINK, ICR_H_FAULT, ICR_H_INPUT_INVALID, ICR_H_NEED_RELEASE,
       ICR_H_NEED_NEUTRAL, ICR_H_WAIT_PRESS, ICR_H_WAIT_DIRECTION, ICR_H_ACTIVE,
       ICR_H_RF_HOLD };
void icr_hand_init(icr_hand_t *h,uint64_t id);
void icr_hand_status(icr_hand_t *h,const icr_packet_t *p,uint32_t now);
/* transition is fresh calibrated ambiguity/dwell, never sensor loss. V2 stops
 * ordinary transitions and requires fresh Neutral without restoring a revoke. */
void icr_hand_input(icr_hand_t *h,bool high,bool valid,bool transition,uint8_t command,uint32_t acquired,uint32_t now);
bool icr_hand_take(icr_hand_t *h,uint32_t now,uint32_t acquired,bool valid,icr_packet_t *out);
typedef struct {
    uint64_t id;
    icr_packet_t status, pending, stop;
    uint32_t pending_at, status_at, seq, rejected, forwarded;
    bool have_status, have_pending, have_stop, have_seq, fault;
} icr_bridge_t;
void icr_bridge_init(icr_bridge_t *b,uint64_t id);
void icr_bridge_status(icr_bridge_t *b,const icr_packet_t *p,uint32_t now);
bool icr_bridge_receive(icr_bridge_t *b,const icr_packet_t *p,uint32_t arrived,uint32_t now);
void icr_bridge_fault(icr_bridge_t *b);
bool icr_bridge_take(icr_bridge_t *b,uint32_t now,icr_packet_t *out);
#endif
