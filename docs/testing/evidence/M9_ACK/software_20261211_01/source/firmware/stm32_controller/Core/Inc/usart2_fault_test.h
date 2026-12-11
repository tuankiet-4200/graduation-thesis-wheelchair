#ifndef WHEELCHAIR_USART2_FAULT_TEST_H
#define WHEELCHAIR_USART2_FAULT_TEST_H
#include "usart2_loopback.h"

#define UFI_KEY_BASE UINT32_C(0x46490000)
#define UFI_CANCEL_KEY UINT32_C(0x4649ffff)
#define UFI_PHASE_TIMEOUT_MS UINT32_C(100)
#define UFI_REPEAT_CYCLES 8u
typedef enum {
    UFI_CRC=1, UFI_COBS, UFI_LENGTH, UFI_SCHEMA, UFI_TRUNCATED,
    UFI_MISSING_DELIMITER, UFI_RING_OVERFLOW, UFI_SYNTHETIC_ERROR,
    UFI_TX_START_FAIL, UFI_TX_TIMEOUT, UFI_ABORT_ACTIVE, UFI_REPEAT, UFI_ORE
} ufi_case_t;
typedef enum { UFI_IDLE, UFI_RUNNING, UFI_PASS, UFI_FAIL } ufi_state_t;
typedef enum { UFI_NONE, UFI_FAULT_WAIT, UFI_RECOVERY_WAIT, UFI_PROBE_WAIT, UFI_DONE } ufi_phase_t;
typedef enum { UFI_OK, UFI_ERROR_ARGUMENT, UFI_ERROR_QUEUE, UFI_ERROR_EXPECTED,
               UFI_ERROR_PACKET, UFI_ERROR_TIMEOUT, UFI_ERROR_OFFLINE,
               UFI_ERROR_CANCEL, UFI_ERROR_SAFE } ufi_error_t;
enum { UFI_DROP_TC=1u, UFI_PAUSE_RX=2u, UFI_HOLD_TX_IRQ=4u, UFI_LATE_TC=8u };
typedef struct {
    ufi_state_t state;
    ufi_case_t test;
    ufi_phase_t phase;
    ufi_error_t error;
    uint32_t run, cycles_verified, synthetic_stream_faults, synthetic_start_failures;
    uint32_t unexpected_packets, generation_before, generation_after;
    uint64_t fault_transfer_id, probe_transfer_id;
    proto_status_t last_rejection;
    ut_stats_t delta;
} ufi_status_t;
/* All this context is MAIN-only, including tx_view called by start_tx. Binding
 * mirrors actions into separate ISR-owned flags under its short IRQ lock. */
typedef struct {
    ufi_status_t status;
    ut_stats_t baseline, cycle_baseline;
    uint32_t phase_at_ms, actions;
    uint64_t action_revision;
    uint8_t wire[PROTO_UART_MAX];
    size_t wire_length;
    ut_ticket_t fault_ticket, probe_ticket;
    proto_packet_t expected;
    bool tc, rx;
} usart2_fault_test_t;
void ufi_init(usart2_fault_test_t *f);
ut_result_t ufi_start(usart2_fault_test_t *f, uart_transport_t *u, ufi_case_t test, uint32_t now);
void ufi_stop(usart2_fault_test_t *f, uart_transport_t *u, ufi_error_t reason);
void ufi_packet(usart2_fault_test_t *f, const proto_packet_t *packet);
void ufi_tx_event(usart2_fault_test_t *f, uart_transport_t *u, const ut_tx_event_t *e, uint32_t now);
void ufi_step(usart2_fault_test_t *f, uart_transport_t *u, uint32_t now);
size_t ufi_rx_budget(const usart2_fault_test_t *f);
/* Test-only wire substitution, prepared BEFORE the IRQ-masked TX start. Its
 * storage stays immutable until terminal TC/quiescence and the whole run ends. */
ut_port_result_t ufi_tx_view(usart2_fault_test_t *f, uint64_t id, const uint8_t **p, size_t *n);
#endif
