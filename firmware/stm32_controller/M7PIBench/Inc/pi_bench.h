#ifndef M72_PI_BENCH_H
#define M72_PI_BENCH_H
#include "dual_bench.h"
#include "wheel_speed.h"
#include "pi_speed.h"
#ifndef M72_ALLOW_VM
#define M72_ALLOW_VM 0
#endif
#ifndef M72_PROFILE
#define M72_PROFILE 1
#endif
#if (M72_ALLOW_VM != 0 && M72_ALLOW_VM != 1) || M72_PROFILE != M72_ALLOW_VM + 1
#error Invalid_M72_profile_permission_pair
#endif
#define M72_VERSION UINT32_C(0x00070202)
#define M72_CONTROL_MS 20u
#define M72_CONTROL_GAP_MS 50u
#define M72_FEEDBACK_AGE_MS 20u
#define M72_STATIONARY_MS 200u
#define M72_LEASE_MS 5000u
#define M72_MAX_RUN_MS 4000u
#define M72_POST_MS 500u
#define M72_TRACE_CAPACITY 232u
/* Rebuild-only, independent provisional gains; no writable gain mailbox. */
#define M72_RIGHT_KP 4.0f
#define M72_RIGHT_KI 10.0f
#define M72_LEFT_KP 4.0f
#define M72_LEFT_KI 10.0f
enum { MB_DISABLED, MB_ARMED, MB_RUNNING, MB_FAULT };
enum { MC_ENABLE=1, MC_STOP, MC_DISABLE, MC_RIGHT_FORWARD=10, MC_RIGHT_BACKWARD,
       MC_LEFT_FORWARD, MC_LEFT_BACKWARD, MC_BOTH_FORWARD, MC_BOTH_BACKWARD };
enum { MR_BOOT, MR_ARMED, MR_STARTED, MR_STOP, MR_DEADLINE, MR_LEASE, MR_REJECTED, MR_FAULT };
enum { MF_RAW_A=1, MF_RAW_B=2, MF_SPEED_A=4, MF_SPEED_B=8, MF_PI_A=16, MF_PI_B=32,
       MF_TIMING=64, MF_DRIVER=128, MF_PLATFORM=256, MF_STATE=512 };
typedef struct { volatile uint32_t stop, request, duration_ms, target_rpm, binding; } pi_bench_mailbox_t;
/* Wire representation: native enum width differs between ARM and host. */
typedef struct {
    float target_rpm, measured_rpm, error_rpm, p_permille, integral_permille, unsaturated_permille;
    int32_t signed_duty_permille, permitted_direction;
    uint32_t enabled, target_valid, feedback_usable, elapsed_ms, integration_blocked, integral_limited;
    uint32_t saturation, reason, fault;
} pi_bench_pi_t;
typedef struct {
    uint32_t version, profile_id, allow_vm, publish_seq, snapshot_id, init_state, tick_ms, state;
    uint32_t reason, faults, acknowledged, last_sequence, duration_ms, target_magnitude, command, active_mask;
    uint32_t run_sequence, run_start_ms, run_end_ms, run_deadline_ms, lease_deadline_ms, run_started, run_ended, control_dt_ms;
    uint32_t stationary, stationary_ms, trace_generation, trace_count, trace_complete, trace_dropped, driver_enabled, stby_commanded;
    dual_encoder_status_t raw[2]; /* A RIGHT, B LEFT; electrical positions. */
    encoder_speed_result_t speed[2]; /* Already normalized. */
    pi_bench_pi_t pi[2];
    int32_t logical_duty[2], electrical_duty[2];
    float applied_permille[2]; /* Normalized signed CCR-equivalent; no physical feedback. */
    uint32_t compare[2];
    pi_speed_config_t config[2];
    float target[2];
    uint32_t control_samples[2], pi_failure[2];
    uint32_t run_reason, reserved;
} pi_bench_status_t;
typedef struct {
    int64_t position;
    float target, measured, error, proportional, integral, unsaturated;
    int32_t requested_duty, logical_duty, electrical_duty;
    float applied_permille;
    uint32_t compare, feedback_flags, age_ms, sample_count, pi_flags, pi_reason;
} pi_bench_wheel_record_t;
typedef struct {
    uint32_t tick_ms, run_sequence, generation, state, reason, faults, authorization, control_dt_ms;
    pi_bench_wheel_record_t wheel[2];
} pi_bench_record_t;
typedef struct {
    uint32_t version, profile_id, allow_vm, publish_seq, generation, run_sequence, count, complete;
    uint32_t capacity, period_ms, start_ms, end_ms, termination_ms, reason, dropped, duration_ms;
    uint32_t lease_deadline_ms, run_deadline_ms;
    float target[2], kp_right, ki_right, kp_left, ki_left;
    pi_bench_record_t records[M72_TRACE_CAPACITY];
} pi_bench_trace_t;
_Static_assert(sizeof(pi_bench_pi_t)==68, "M72_PI_result_ABI");
_Static_assert(sizeof(pi_bench_status_t)==536, "M72_status_ABI");
_Static_assert(offsetof(pi_bench_status_t,raw)==128 && offsetof(pi_bench_status_t,pi)==304, "M72_offsets");
_Static_assert(sizeof(pi_bench_wheel_record_t)==72 && sizeof(pi_bench_record_t)==176, "M72_record_ABI");
_Static_assert(offsetof(pi_bench_trace_t,records)==96 && sizeof(pi_bench_trace_t)==40928, "M72_trace_ABI");
typedef struct {
    dual_motor_t motor;
    stm32_encoder_t adapters[2]; encoder_count_t counters[2];
    wheel_speed_t speeds; pi_speed_t controllers[2];
    pi_bench_status_t status;
    uint32_t last_poll, last_control, armed_ms, last_request, last_snapshot;
    uint32_t stationary_since, trace_last_ms, trace_state;
    int32_t direction[2];
    bool stationary_candidate, tracing, trace_terminated, stby;
} pi_bench_t;
extern pi_bench_mailbox_t g_m72_input;
extern volatile pi_bench_status_t g_m72_status, g_m72_snapshot;
extern volatile uint32_t g_m72_snapshot_request;
extern volatile pi_bench_trace_t g_m72_trace;
bool pi_bench_init(pi_bench_t *b,uint32_t now);
void pi_bench_step(pi_bench_t *b,uint32_t now);
void pi_bench_fatal(pi_bench_t *b,uint32_t now);
/* Isolated driver boundary; existing open-loop driver is unchanged. */
bool pi_driver_arm(pi_bench_t *b);
bool pi_driver_apply(pi_bench_t *b,int32_t right,int32_t left);
void pi_driver_off(pi_bench_t *b);
#endif
