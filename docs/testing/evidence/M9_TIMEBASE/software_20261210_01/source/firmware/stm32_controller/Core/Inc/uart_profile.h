#ifndef WHEELCHAIR_UART_PROFILE_H
#define WHEELCHAIR_UART_PROFILE_H
#include <stdint.h>

#ifndef STM32_UART_PROFILE
#define STM32_UART_PROFILE 0
#endif
#if STM32_UART_PROFILE != 0 && STM32_UART_PROFILE != 1
#error STM32_UART_PROFILE_must_be_0_or_1
#endif

typedef enum {
    UP_UT, UP_GL, UP_PUBLISH, UP_PREPARE, UP_COMMIT, UP_QUIESCE,
    UP_HAL_ABORT, UP_HAL_INIT, UP_SPANS
} up_span_t;
enum { UP_IDLE, UP_HW_INIT, UP_ADAPTER_INIT, UP_RUNTIME, UP_STEP,
       UP_RECOVERY, UP_SPAN_STAGE=16 };
typedef struct { uint32_t seen, ms, cycles, cycles_valid; } up_stamp_t;
typedef struct { up_stamp_t enter, exit; uint32_t status; } up_pair_t;
typedef struct {
    uint32_t valid, sequence, cycles_valid;
    up_stamp_t enter, exit;
    uint32_t step_cycles, usart_irq_cycles, usart_irq_count, irq_sample_valid;
    /* Subtracts bracketed USART2 ISR body ONLY, not all exceptions/overhead. */
    uint32_t step_minus_usart_irq_cycles;
    uint32_t span_cycles[UP_SPANS], span_irq_cycles[UP_SPANS], span_calls[UP_SPANS];
    uint32_t gl_outside_ut_cycles, uart_other_cycles, accounting_valid, ut_path;
    uint32_t outer_valid, outer_start_ms, outer_start_cycles, outer_ms, outer_cycles;
} up_uart_t;
typedef struct {
    uint32_t seq, count, cycles, max_cycles, invalid_cycles;
} up_irq_t;
typedef struct {
    up_stamp_t at;
    uint32_t sr, cr1, cr3, brr, recoveries, stage, service_sequence;
} up_fe_t;
typedef struct {
    up_stamp_t at;
    uint64_t bridge_id;
    uint32_t stage, service_sequence;
} up_hello_t;
typedef struct {
    up_pair_t event, rearm;
    uint32_t faults, recoveries_before, recoveries_after;
    up_stamp_t quiesce_first, quiesce_last_exit;
    uint32_t quiesce_calls, quiesce_cycles, abort_cycles, init_cycles;
    uint32_t last_quiesce_result;
} up_recovery_t;
typedef struct {
    uint32_t valid, previous_uart_valid;
    up_stamp_t deadline_entry, frozen_at;
    up_uart_t uart;
} up_deadline_t;
typedef struct {
    uint32_t version, publish_seq, stage, service_sequence, core_hz;
    uint32_t last_valid, last_index;
    up_uart_t bank[2];
    up_irq_t irq;
    up_pair_t hw_init, adapter_init, first_rx_arm;
    up_stamp_t runtime_ready, first_rx_ready;
    up_hello_t first_hello;
    up_fe_t first_fe;
    up_recovery_t first_recovery;
    up_deadline_t first_deadline;
} uart_profile_status_t;

#if STM32_UART_PROFILE
/* Observation only. Main owns banks/lifecycle/recovery; USART2 ISR owns IRQ/FE.
 * No reset/debug command, allocation, policy decision or interrupt masking.
 * Inspect frozen/seen records only after their publication completes. */
extern volatile uart_profile_status_t g_uart_profile;
void up_hw_init_begin(void);
void up_hw_init_end(void);
void up_adapter_begin(void);
void up_adapter_end(void);
void up_runtime_ready(void);
void up_stage(uint32_t stage);
void up_uart_begin(void);
void up_uart_end(void);
void up_outer_note(uint32_t ms, uint32_t cycles, uint32_t elapsed_ms, uint32_t elapsed_cycles);
void up_span_begin(up_span_t span);
uint32_t up_span_end(up_span_t span);
void up_ut_path(uint32_t path);
void up_irq_begin(uint32_t recoveries);
void up_irq_end(void);
void up_arm_begin(void);
void up_arm_end(uint32_t status);
void up_hello(uint64_t id);
void up_recovery_begin(uint32_t recoveries, uint32_t faults);
void up_recovery_end(uint32_t recoveries, uint32_t offline);
void up_quiesce_end(uint32_t result);
void up_freeze(uint32_t deadline_ms, uint32_t deadline_cycles);
#define UP_CALL(call) do { call; } while (0)
#else
/* Arguments are not evaluated; no link dependency or HAL include when off. */
#define UP_CALL(call) do { } while (0)
#endif
#endif
