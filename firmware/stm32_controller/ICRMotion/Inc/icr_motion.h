#ifndef ICR_MOTION_H
#define ICR_MOTION_H
#include "icr.h"
#include "motion_controller.h"
#include "motion_monitor.h"
#include "pi_speed.h"
#ifndef B2_HAND_DEMO_MS
#define B2_HAND_DEMO_MS 4000u
#endif
#if B2_HAND_DEMO_MS < 4000u || B2_HAND_DEMO_MS > 30000u || B2_HAND_DEMO_MS % 1000u != 0u
#error B2_HAND_DEMO_MS_must_be_4000_to_30000_in_whole_seconds
#endif
/* Single main owner. No HAL, packet cache, synthetic feedback or authority API.
 * Voice<=4s; explicit unloaded HAND demo build4..30s, pivots stop at90 degrees. */
enum { B2_CONFIG=1u, B2_FEEDBACK=2u, B2_MOTION=4u, B2_MONITOR=8u,
       B2_PI=16u, B2_DRIVER=32u, B2_SEQUENCE=64u, B2_TIMING=128u };
enum { B2_AT_INIT=1, B2_AT_ACQUIRE, B2_AT_STEP, B2_AT_MONITOR,
       B2_AT_START, B2_AT_PI, B2_AT_COMMIT_STEP, B2_AT_APPLY, B2_AT_FATAL };
/* First DOWNSTREAM fault since init; survives cleanup, further trips and K0.
 * Existing ICR transport faults do not consume this record. Diagnostic only. */
typedef struct {
    uint32_t valid,tick,origin,stage,evaluation_ms,motion_reason,odom_reason;
    uint32_t motion_state,motion_last_ms,sample_ms,sample_id,speed_age,computed_age;
    uint32_t monitor_state,monitor_reason,monitor_status,monitor_start_ms,monitor_trip_ms;
    uint32_t pi_right_reason,pi_left_reason;
} b2_first_fault_t;
typedef struct {
    void *context;
    void (*off)(void *context);
    bool (*begin)(void *context,int32_t right,int32_t left);
    bool (*apply)(void *context,int32_t right,int32_t left);
    uint32_t (*now)(void *context);
} b2_io_t;
typedef struct {
    motion_t motion;
    mm_t monitor;
    pi_speed_t pi[2];
    motion_inputs_t input;
    b2_io_t io;
    uint64_t session;
    uint32_t intent, command, generation, request, last_seq, last_control, last_control_a;
    uint32_t budget_deadline;
    uint8_t budget_source;
    uint32_t faults, starts, refreshes, changes, controls, pi_enables;
    int32_t duty[2];
    b2_first_fault_t first;
    uint32_t stage;
    bool configured, active;
    /* Armed only by a new VOICE FORWARD generation, consumed on confirmation/
     * target-speed/off. Never rearmed by refresh or later speed loss. */
    bool startup_assist_a;
    bool have_budget;
} b2_motion_t;
bool b2_init(b2_motion_t *b,const dd_geometry_t *geometry,const b2_io_t *io);
/* Synchronous restriction point: call after every decoded packet/fault/tick,
 * before any output decision. Freshness remains owned by icr_tick. */
void b2_restrict(b2_motion_t *b,icr_runtime_t *r,uint32_t now);
/* feedback contributes ONLY encoder/speed fields; no caller-supplied authority. */
void b2_step(b2_motion_t *b,icr_runtime_t *r,const motion_inputs_t *feedback,uint32_t now);
bool b2_recover(b2_motion_t *b,icr_runtime_t *r,bool pressed,bool transport_ok,uint32_t now);
void b2_trip(b2_motion_t *b,icr_runtime_t *r,uint32_t fault);
/* Read-only motor-side recovery stationary qualification; no authority/fault
 * clear, IO or movement permit. Hardware off proof remains the caller's job. */
bool b2_recovery_stationary(const b2_motion_t *b,uint32_t now);
#endif
