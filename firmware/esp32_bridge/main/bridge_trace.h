#ifndef BRIDGE_TRACE_H
#define BRIDGE_TRACE_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
/* Diagnostic-only reason IDs. No wire flags, state-machine inputs or deadlines. */
enum { BT_RF_SUSPEND=1,BT_UART_PARSE,BT_UART_EXPIRE,BT_RF_DECODE,
       BT_UART_LINE,BT_HAND_STOP,BT_VOICE_STOP,BT_HARD_FAULT };
#define BT_FIELDS(X) \
 X(version) X(armed_at) X(event_at) X(reason) X(detail) X(boot_lo) X(boot_hi) \
 X(status_at) X(status_session_lo) X(status_session_hi) X(status_beacon) X(status_state) X(status_command) X(status_fault) X(have_status) \
 X(hand_at) X(hand_seen) X(hand_session_lo) X(hand_session_hi) X(hand_bridge_lo) X(hand_bridge_hi) X(hand_id_lo) X(hand_id_hi) \
 X(hand_seq) X(hand_intent) X(hand_beacon) X(hand_age) X(hand_flags) X(hand_command) X(hand_admitted) \
 X(rf_event_at) X(rf_event_age) X(rf_event_length) X(rf_decode_result) \
 X(pending) X(pending_at) X(stop_pending) X(bridge_fault) X(bridge_rejected) \
 X(parser_used) X(parser_last) X(parser_packets) X(parser_rejected) X(uart_line_mask) X(parser_used_before) X(parser_last_before) X(uart_buffered) X(uart_slice) \
 X(recovery_active) X(recovery_stop_sent) X(recovery_drained) X(recovery_proof) X(recovery_beacon) X(recovery_incidents) X(recovery_resyncs) \
 X(rf_suspensions) X(rf_send_errors) X(rf_timeouts) X(rf_suspended) X(rf_recovered) X(rf_mac_ok) X(rf_mac_fail) X(rf_stale) X(rf_fault) X(rf_sends) \
 X(cb_count) X(cb_queued) X(cb_dropped) X(cb_bad) X(cb_at) X(cb_ticket) X(cb_owner) X(cb_latency) X(cb_result) \
 X(cb_consumed) X(event_lag_max) X(poll_gap_max) X(submit_at) X(return_at) X(submit_delay) X(send_call_ms) X(send_result) \
 X(first_timeout_valid) X(first_timeout_at) X(first_timeout_observed) X(first_timeout_ticket) X(first_timeout_owner) X(first_timeout_start) \
 X(first_timeout_submit) X(first_timeout_return) X(first_timeout_gap) X(first_timeout_queue) X(first_timeout_waiting) \
 X(first_timeout_cb_at) X(first_timeout_cb_ticket) X(first_timeout_cb_latency) X(first_timeout_cb_result) X(first_timeout_consumed) \
 X(voice_mode) X(voice_phase) X(voice_queued) X(voice_awaiting) X(voice_stop_pending) X(voice_bound) X(voice_source_valid) X(voice_epoch_lo) X(voice_epoch_hi) \
 X(tx_attempted) X(tx_at) X(tx_type) X(tx_source) X(tx_bytes) X(tx_expected) X(tx_ok)
#define BT_DECLARE(n) uint32_t n;
typedef struct { BT_FIELDS(BT_DECLARE) } bt_record_t;
#undef BT_DECLARE
#define BT_COUNT(n) +1
enum { BT_WORDS=0 BT_FIELDS(BT_COUNT), BT_VERSION=0x42540101, BT_LINE_WORDS=8 };
#undef BT_COUNT
_Static_assert(sizeof(bt_record_t)==BT_WORDS*sizeof(uint32_t),"trace_words_no_padding");
/* Single Bridge main-task owner. Frozen record is immutable after submission. */
typedef struct { bt_record_t record;bool used,armed,frozen,submitted; } bt_t;
bool bt_arm(bt_t *,uint32_t now);
bool bt_freeze(bt_t *,const bt_record_t *);
bool bt_tx(bt_t *,uint32_t at,uint32_t type,uint32_t source,int bytes,size_t expected);
uint32_t bt_checksum(const bt_record_t *);
size_t bt_line(const bt_record_t *,unsigned first,char *out,size_t capacity);
bool bt_export_init(void);
void bt_export_submit(const bt_record_t *);
#ifndef ESP_PLATFORM
extern bt_record_t bt_host_export;
extern unsigned bt_host_exports;
#endif
#endif
