#ifndef M7_CALIBRATION_BENCH_H
#define M7_CALIBRATION_BENCH_H
#include "dual_bench.h" /* Reuse types/constants only; old app is not linked. */
#ifndef M7_BENCH_ALLOW_VM
#define M7_BENCH_ALLOW_VM 0
#endif
#ifndef M7_PROFILE_ID
#define M7_PROFILE_ID 1
#endif
#if (M7_BENCH_ALLOW_VM != 0 && M7_BENCH_ALLOW_VM != 1) || \
    M7_PROFILE_ID != M7_BENCH_ALLOW_VM + 1
#error Invalid_calibration_profile_permission_pair
#endif
#define CAL_VERSION UINT32_C(0x00070101)
#define CAL_DEFAULT_MS UINT32_C(100)
#define CAL_MAX_MS UINT32_C(4000)
/* Keep the original 5000ms enable lease, INCLUDING the run. Never refresh it. */
#define CAL_ARM_MS M6_ENABLE_MS
#define CAL_MAX_DUTY UINT32_C(200)
/* At ARR799, 1permille truncates to CCR0. Require at least CCR1. */
#define CAL_MIN_DUTY UINT32_C(2)
enum { CAL_ACCEPTED, CAL_REJECTED, CAL_STALE, CAL_STOP_HELD, CAL_DEADLINE, CAL_FAULTED };
typedef struct {
    volatile uint32_t stop, request, duration_ms, duty_permille, binding;
} calibration_mailbox_t;
/* Single producer: binding0 -> params -> binding=request -> request LAST.
 * Main latches metadata only for a new, fresh request. STOP is independent. */
typedef struct {
    dual_status_t base; /* Same prefix layout, DIFFERENT version and full size. */
    uint32_t active_motor, requested_motor;
    int32_t requested_direction;
    uint32_t requested_duty, duration_ms, run_start_ms, run_end_ms, run_deadline_ms;
    uint32_t enable_deadline_ms, run_started, run_ended, run_sequence;
    uint32_t termination_reason, command_result;
} calibration_status_t;
_Static_assert(sizeof(calibration_mailbox_t) == 20, "calibration_mailbox_ABI");
_Static_assert(offsetof(calibration_status_t, active_motor) == 152, "calibration_suffix_ABI");
_Static_assert(offsetof(calibration_status_t, run_start_ms) == 172, "calibration_start_ABI");
_Static_assert(sizeof(calibration_status_t) == 208, "calibration_status_ABI");
typedef struct {
    dual_motor_t motor;
    stm32_encoder_t adapters[2];
    encoder_count_t counters[2];
    calibration_status_t status;
    uint32_t armed_ms, last_poll, last_snapshot, last_request;
} calibration_bench_t;
extern calibration_mailbox_t g_m71_input;
extern volatile calibration_status_t g_m71_status, g_m71_snapshot;
extern volatile uint32_t g_m71_snapshot_request;
bool calibration_init(calibration_bench_t *b, uint32_t now);
void calibration_step(calibration_bench_t *b, uint32_t now);
void calibration_fatal(calibration_bench_t *b, uint32_t now);
#endif
