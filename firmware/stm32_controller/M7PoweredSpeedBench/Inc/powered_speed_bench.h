#ifndef M7_POWERED_SPEED_BENCH_H
#define M7_POWERED_SPEED_BENCH_H
#include "calibration_bench.h"
#include "wheel_speed.h"
#if !defined(STM32_M7_POWERED_SPEED_BENCH) || STM32_M7_POWERED_SPEED_BENCH != 1 || M7_BENCH_ALLOW_VM != 1 || M7_PROFILE_ID != 2
#error Requires_isolated_powered_speed_profile
#endif
#ifndef g_m71_input
#error Requires_isolated_execution_symbol_bindings
#endif
#define PS_VERSION UINT32_C(0x00070103)
#define PS_PROFILE UINT32_C(3)
#define PS_TRACE_CAPACITY 232u
#define PS_TRACE_PERIOD_MS 20u
#define PS_TRACE_POST_MS 500u
typedef struct {
    calibration_status_t motor; /* Existing 208-byte layout, NEW version/profile. */
    encoder_speed_result_t right_a, left_b;
    uint32_t init_state, trace_generation, trace_count, trace_complete;
    uint32_t trace_capacity, trace_period_ms, trace_dropped, reserved;
} powered_speed_status_t;
typedef struct {
    uint32_t tick_ms, state, active_motor, run_sequence;
    uint32_t termination_reason, faults, compare_a, compare_b;
    int64_t position_a, position_b; /* Electrical signs. */
    encoder_speed_result_t right_a, left_b;
} powered_speed_record_t;
typedef struct {
    uint32_t version, profile_id, allow_vm, publish_seq;
    uint32_t generation, run_sequence, count, complete;
    uint32_t capacity, period_ms, start_ms, end_ms;
    uint32_t termination_ms, termination_reason, dropped, reserved;
    powered_speed_record_t records[PS_TRACE_CAPACITY];
} powered_speed_trace_t;
_Static_assert(sizeof(powered_speed_status_t) == 336, "powered_speed_status_ABI");
_Static_assert(offsetof(powered_speed_status_t, right_a) == 208, "powered_speed_right_ABI");
_Static_assert(offsetof(powered_speed_status_t, init_state) == 304, "powered_speed_meta_ABI");
_Static_assert(sizeof(powered_speed_record_t) == 144, "powered_speed_record_ABI");
_Static_assert(offsetof(powered_speed_trace_t, records) == 64, "powered_speed_trace_ABI");
_Static_assert(sizeof(powered_speed_trace_t) == 33472, "powered_speed_trace_size");
typedef struct {
    calibration_bench_t execution;
    wheel_speed_t wheels;
    powered_speed_status_t status;
    uint32_t last_samples[2], last_snapshot, last_run, trace_last_ms, trace_state;
    bool tracing, terminated;
} powered_speed_bench_t;
extern volatile powered_speed_status_t g_m71c_status, g_m71c_snapshot;
extern volatile uint32_t g_m71c_snapshot_request;
extern volatile powered_speed_trace_t g_m71c_trace;
bool powered_speed_init(powered_speed_bench_t *b, uint32_t now);
void powered_speed_step(powered_speed_bench_t *b, uint32_t now);
void powered_speed_fatal(powered_speed_bench_t *b, uint32_t now);
#endif
