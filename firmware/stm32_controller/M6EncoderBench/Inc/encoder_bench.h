#ifndef M6_ENCODER_BENCH_H
#define M6_ENCODER_BENCH_H
#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>

#if defined(M6_BENCH_ALLOW_VM) && M6_BENCH_ALLOW_VM != 0
#error Encoder_bench_requires_VM_OFF
#endif
#define ENCODER_POLL_MS UINT32_C(10)
/* Scheduling diagnostic guard, not an experimentally verified speed bound. */
#define ENCODER_MAX_GAP_MS UINT32_C(100)
enum { EB_BOOT, EB_READY, EB_INIT_FAILED };
enum { EB_HW_ERROR = 0x100, EB_SAMPLE_GAP = 0x200,
       EB_MOTOR_INIT = 0x300, EB_PLATFORM_ERROR = 0x400 };
typedef struct {
    uint32_t version;           /* 0 */
    uint32_t publish_seq;       /* 4: odd while writing, even after publish */
    uint32_t init_state;        /* 8 */
    uint32_t raw_count;         /* 12 */
    int32_t delta_count;        /* 16 */
    uint32_t tick_ms;           /* 20 */
    int64_t position_count;     /* 24: may tear in a live SWD block read */
    uint32_t sample_count;      /* 32: acquisition attempts, modulo 2^32 */
    uint32_t error;             /* 36: sticky until application reset */
    uint32_t sample_gap_ms;     /* 40 */
    uint32_t position_valid;    /* 44: arithmetic continuity, not calibration */
    uint32_t motor_disabled;    /* 48: commanded state, not physical feedback */
    uint32_t snapshot_id;       /* 52: 0 live, requested ID in frozen view */
} encoder_bench_status_t;
_Static_assert(sizeof(encoder_bench_status_t) == 56, "SWD_status_size");
_Static_assert(offsetof(encoder_bench_status_t, position_count) == 24, "SWD_position_offset");
_Static_assert(offsetof(encoder_bench_status_t, snapshot_id) == 52, "SWD_snapshot_offset");
extern volatile encoder_bench_status_t g_m6_encoder_status;
/* Pure diagnostic capture input: no reset, enable or motor commands. Write a
 * new nonzero ID, wait until snapshot_id matches and publish_seq is even;
 * frozen data then stays unchanged until the next distinct capture request. */
extern volatile uint32_t g_m6_encoder_snapshot_request;
extern volatile encoder_bench_status_t g_m6_encoder_snapshot;
bool encoder_bench_init(uint32_t now);
void encoder_bench_step(uint32_t now);
void encoder_bench_force_safe(void);
void encoder_bench_fatal(uint32_t now);
#endif
