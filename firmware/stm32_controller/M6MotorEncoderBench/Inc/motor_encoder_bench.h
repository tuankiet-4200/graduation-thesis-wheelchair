#ifndef M6_MOTOR_ENCODER_BENCH_H
#define M6_MOTOR_ENCODER_BENCH_H
#include <stddef.h>
#include "m6_bench.h"

#define ME_POLL_MS UINT32_C(10)
#define ME_MAX_GAP_MS UINT32_C(100)
enum { ME_ENCODER_IO = 0x100, ME_SAMPLE_GAP = 0x200, ME_PLATFORM = 0x400 };
enum { ME_MOTOR_FAULT = 1, ME_ENCODER_FAULT = 2, ME_PLATFORM_FAULT = 4 };
typedef struct {
    m6_status_t motor;             /* 0..39: same field layout as M6.1 */
    uint32_t raw_count;            /* 40 */
    int32_t delta_count;           /* 44 */
    int64_t position_count;        /* 48: live multiword read may tear */
    uint32_t sample_count;         /* 56 */
    uint32_t sample_gap_ms;        /* 60 */
    uint32_t encoder_error;        /* 64: sticky until reset */
    uint32_t position_valid;       /* 68: continuity, not calibration */
    uint32_t faults;               /* 72: sticky bitmask */
    uint32_t snapshot_id;          /* 76: 0 for live */
    uint32_t publish_seq;          /* 80: odd during writes */
    uint32_t sample_tick_ms;       /* 84 */
} motor_encoder_status_t;
_Static_assert(sizeof(m6_status_t) == 40, "M6_motor_ABI");
_Static_assert(offsetof(motor_encoder_status_t, raw_count) == 40, "ME_raw_offset");
_Static_assert(offsetof(motor_encoder_status_t, position_count) == 48, "ME_position_offset");
_Static_assert(offsetof(motor_encoder_status_t, publish_seq) == 80, "ME_sequence_offset");
_Static_assert(sizeof(motor_encoder_status_t) == 88, "ME_status_size");
/* Local single SWD producer, main-loop consumer; never write status/CNT. */
extern m6_mailbox_t g_m6_me_input;
extern volatile motor_encoder_status_t g_m6_me_status, g_m6_me_snapshot;
/* Diagnostic-only ID; independent of motion request sequence. */
extern volatile uint32_t g_m6_me_snapshot_request;
bool motor_encoder_bench_init(uint32_t now);
void motor_encoder_bench_step(uint32_t now);
void motor_encoder_force_safe(void);
void motor_encoder_bench_fatal(uint32_t now);
#endif
