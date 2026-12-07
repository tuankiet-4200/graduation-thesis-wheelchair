#ifndef M7_SPEED_BENCH_H
#define M7_SPEED_BENCH_H
#include "dual_bench.h" /* Existing raw diagnostics and HAL adapter types only. */
#include "wheel_speed.h"
#ifndef M7_SPEED_ALLOW_VM
#define M7_SPEED_ALLOW_VM 0
#endif
#if M7_SPEED_ALLOW_VM != 0 || M6_DUAL_ALLOW_VM != 0
#error Speed_observation_requires_VM_OFF
#endif
#define SPEED_VERSION UINT32_C(0x00070102)
typedef struct {
    uint32_t version, profile_id, allow_vm, init_state;
    uint32_t publish_seq, snapshot_id, tick_ms, motor_disabled;
    uint32_t compare_a, compare_b, faults, poll_ms;
    uint32_t window_ms, cpr_a, cpr_b, reserved;
    dual_encoder_status_t raw[2]; /* [0] A RIGHT, [1] B LEFT, electrical signs. */
    encoder_speed_result_t right_a, left_b;
} speed_bench_status_t;
_Static_assert(sizeof(float) == 4 && sizeof(encoder_speed_result_t) == 48, "speed_result_ABI");
_Static_assert(offsetof(speed_bench_status_t, raw) == 64, "speed_raw_ABI");
_Static_assert(offsetof(speed_bench_status_t, right_a) == 144, "speed_right_ABI");
_Static_assert(offsetof(speed_bench_status_t, left_b) == 192, "speed_left_ABI");
_Static_assert(sizeof(speed_bench_status_t) == 240, "speed_frame_ABI");
typedef struct {
    dual_motor_t motor;
    stm32_encoder_t adapters[2];
    encoder_count_t counters[2];
    wheel_speed_t wheels;
    speed_bench_status_t status;
    uint32_t last_poll, last_snapshot;
} speed_bench_t;
/* No motor command mailbox. Only a nonzero changed snapshot ID is writable. */
extern volatile speed_bench_status_t g_m71b_status, g_m71b_snapshot;
extern volatile uint32_t g_m71b_snapshot_request;
bool speed_bench_init(speed_bench_t *b, uint32_t now);
void speed_bench_step(speed_bench_t *b, uint32_t now);
void speed_bench_fatal(speed_bench_t *b, uint32_t now);
#endif
