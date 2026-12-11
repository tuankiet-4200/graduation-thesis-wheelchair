#ifndef ICR_H
#define ICR_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "momentary_button.h"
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
enum { ICR_HELLO=1, ICR_COMMAND, ICR_STOP, ICR_STATUS, ICR_LINK_FAULT };
enum { ICR_HAND=1, ICR_BRIDGE, ICR_STM32, ICR_VOICE };
enum { ICR_IDLE, ICR_READY, ICR_RUNNING, ICR_FAULT };
enum { ICR_OK, ICR_LINK_TIMEOUT, ICR_TRANSPORT, ICR_EXHAUSTED };
typedef struct {
    uint64_t session, bridge, hand;
    uint32_t seq, intent, beacon;
    uint16_t age;
    uint8_t type, source, flags, command, state;
} icr_packet_t;
bool icr_encode(const icr_packet_t *p,uint8_t raw[ICR_RAW_SIZE]);
bool icr_decode(const uint8_t *raw,size_t n,icr_packet_t *p);
size_t icr_frame(const icr_packet_t *p,uint8_t out[ICR_FRAME_SIZE]);
typedef struct {
    uint8_t encoded[ICR_RAW_SIZE+1]; size_t used;
    uint32_t last_ms, rejected, packets; bool collecting;
} icr_parser_t;
/* -1 malformed/lost partial, 0 no complete frame, 1 validated frame. */
int icr_parse(icr_parser_t *p,uint8_t byte,uint32_t at,icr_packet_t *out);
int icr_expire(icr_parser_t *p,uint32_t now);
typedef struct {
    uint64_t session, bridge, hand;
    uint32_t seq, intent, floor, last_rx, beacon;
    uint32_t accepted, rejected, stops, starts;
    uint8_t state, fault, selected, command;
    bool have_seq, have_rx, released, authorized, output_inhibited;
} icr_runtime_t;
void icr_init(icr_runtime_t *r,uint64_t seed);
void icr_tick(icr_runtime_t *r,uint32_t now);
void icr_fault(icr_runtime_t *r,uint8_t reason);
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
} icr_hand_t;
enum { ICR_H_WAIT_LINK, ICR_H_FAULT, ICR_H_INPUT_INVALID, ICR_H_NEED_RELEASE,
       ICR_H_NEED_NEUTRAL, ICR_H_WAIT_PRESS, ICR_H_WAIT_DIRECTION, ICR_H_ACTIVE,
       ICR_H_RF_HOLD };
void icr_hand_init(icr_hand_t *h,uint64_t id);
void icr_hand_status(icr_hand_t *h,const icr_packet_t *p,uint32_t now);
/* transition is a fresh calibrated AMBIGUOUS/dwell sample, never sensor loss.
 * Only a never-moved Neutral press may wait through it; RUNNING revokes. */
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
