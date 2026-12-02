#ifndef M6_BENCH_H
#define M6_BENCH_H
#include "tb6612_motor.h"

/* Header fallback is SIGNAL ONLY; the user-confirmed M6.1 bench C profile
 * explicitly defines VM=1. This flag is not proof of power protection. */
#ifndef M6_BENCH_ALLOW_VM
#define M6_BENCH_ALLOW_VM 0
#endif
#if M6_BENCH_ALLOW_VM != 0 && M6_BENCH_ALLOW_VM != 1
#error M6_BENCH_ALLOW_VM_must_be_0_or_1
#endif
#define M6_PULSE_MS UINT32_C(100)
/* Logical arm window only: STBY LOW / CCR=0 throughout. Allows manual local
 * live-memory writes; actual drive never gets more than M6_PULSE_MS. */
#define M6_ENABLE_MS UINT32_C(5000)
#define M6_DUTY_PERMILLE UINT16_C(200)
typedef enum { M6_DISABLED, M6_ENABLED, M6_PULSE, M6_FAULT } m6_state_t;
typedef enum { M6_ENABLE = 1, M6_FORWARD, M6_REVERSE, M6_STOP, M6_DISABLE } m6_command_t;
typedef enum { M6_OK, M6_BOOT, M6_STOPPED, M6_EXPIRED, M6_INVALID,
               M6_NOT_ENABLED, M6_HW_ERROR } m6_reason_t;
typedef struct {
    tb_motor_t motor;
    m6_state_t state;
    m6_reason_t reason;
    uint32_t last_sequence, since_ms, acknowledged;
} m6_bench_t;
/* Dedicated SWD input. Aligned single-word command = sequence<<8 | command.
 * One debugger producer, main consumer; never clear/overwrite request in main.
 * stop is level-sensitive; hold 1 until disabled observed. No ISR caller. */
typedef struct { volatile uint32_t stop, request; } m6_mailbox_t;
typedef struct {
    uint32_t version, state, reason, acknowledged, last_sequence;
    uint32_t enabled, running, allow_vm, compare, tick_ms;
} m6_status_t;
extern m6_mailbox_t g_m6_bench_input;
extern volatile m6_status_t g_m6_bench_status;
bool m6_bench_init(m6_bench_t *b, bool allow_vm, uint32_t now);
/* Call each superloop turn. Expiry/STOP wins; no blocking sequence or retry. */
void m6_bench_step(m6_bench_t *b, uint32_t now, uint32_t stop, uint32_t request);
#endif
