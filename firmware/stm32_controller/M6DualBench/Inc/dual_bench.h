#ifndef M6_DUAL_BENCH_H
#define M6_DUAL_BENCH_H
#include <stddef.h>
#include "m6_bench.h" /* Reuse state/reason enums and pulse/duty/lease constants. */
#include "dual_hw.h"
#include "encoder_count.h"
#ifndef M6_DUAL_ALLOW_VM
#define M6_DUAL_ALLOW_VM 0
#endif
#ifndef M6_DUAL_PROFILE
#define M6_DUAL_PROFILE 1
#endif
#if (M6_DUAL_ALLOW_VM != 0 && M6_DUAL_ALLOW_VM != 1) || \
    (M6_DUAL_PROFILE != 1 && M6_DUAL_PROFILE != 2) || M6_DUAL_PROFILE != M6_DUAL_ALLOW_VM + 1
#error Invalid_dual_profile_permission_pair
#endif
#define DUAL_VERSION UINT32_C(0x00060401)
#define DUAL_POLL_MS UINT32_C(10)
#define DUAL_MAX_GAP_MS UINT32_C(100)
enum { D_ENABLE = 1, D_STOP, D_DISABLE, D_A_FORWARD, D_A_REVERSE, D_B_FORWARD,
       D_B_REVERSE, D_BOTH_PP, D_BOTH_NN, D_BOTH_PN, D_BOTH_NP };
enum { DF_MOTOR = 1, DF_ENCODER_A = 2, DF_ENCODER_B = 4, DF_PLATFORM = 8 };
enum { DE_HW = 1, DE_GAP = 2, DE_ARITH = 4, DE_PLATFORM = 8 };
enum { D_HW_ERROR = 0x100, D_GAP_ERROR = 0x200, D_PLATFORM_ERROR = 0x400 };
typedef struct {
    uint32_t raw;
    int32_t delta;
    int64_t position;
    uint32_t samples, tick_ms, gap_ms, valid, error, faults;
} dual_encoder_status_t; /* 40bytes */
typedef struct {
    uint32_t version, profile_id, allow_vm, state, reason, acknowledged, last_sequence;
    uint32_t enabled, running;
    int32_t requested_a, requested_b; /* Last accepted pulse; retained after STOP. */
    uint32_t compare_a, compare_b, tick_ms;
    dual_encoder_status_t encoder[2]; /* A@56, B@96 */
    uint32_t faults, motor_faults, snapshot_id, publish_seq;
} dual_status_t;
_Static_assert(sizeof(dual_encoder_status_t) == 40, "dual_encoder_ABI");
_Static_assert(offsetof(dual_status_t, encoder) == 56, "dual_encoder_offset");
_Static_assert(offsetof(dual_status_t, faults) == 136, "dual_fault_offset");
_Static_assert(offsetof(dual_status_t, publish_seq) == 148, "dual_sequence_offset");
_Static_assert(sizeof(dual_status_t) == 152, "dual_status_ABI");
typedef struct {
    dual_motor_t motor;
    stm32_encoder_t adapters[2];
    encoder_count_t counters[2];
    dual_status_t status;
    uint32_t since_ms, last_poll, last_snapshot;
} dual_bench_t; /* One main owner; caller-owned context, no allocation/ISR owner. */
extern m6_mailbox_t g_m64_input;
extern volatile dual_status_t g_m64_status, g_m64_snapshot;
extern volatile uint32_t g_m64_snapshot_request;
bool dual_bench_init(dual_bench_t *b, uint32_t now);
void dual_bench_step(dual_bench_t *b, uint32_t now);
void dual_bench_fatal(dual_bench_t *b, uint32_t now);
#endif
