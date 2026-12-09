#ifndef M74_MOTION_BENCH_H
#define M74_MOTION_BENCH_H
#include "m74_geometry_config.h"
#include "motion_controller.h"
#include "motion_monitor.h"
#include "wheel_speed.h"
#include "pi_speed.h"
#include "dual_hw.h"
#include "encoder_count.h"
#include <stddef.h>
#define M74_VERSION UINT32_C(0x00070401)
#define M74_CAPACITY 300u
#define M74_TRACE_PERIOD_MS 20u
#define M74_TAIL_MS 500u
enum { M74_ARM=1,M74_STOP,M74_REVOKE,M74_FORWARD=10,M74_BACKWARD,M74_LEFT,M74_RIGHT,M74_CLEAR=20 };
enum { M74_GEOM_MISSING,M74_GEOM_SYNTHETIC,M74_GEOM_PHYSICAL };
enum { M74_F_RAW=1,M74_F_NORMALIZE=2,M74_F_PI=4,M74_F_DRIVER=8,M74_F_CONFIG=16,
       M74_F_MAILBOX=32,M74_F_TIMING=64,M74_F_RECORDER=128,M74_F_INIT=256,M74_F_MOTION=512,M74_F_MONITOR=1024 };
enum { M74_R_NONE,M74_R_SEQUENCE,M74_R_GEOMETRY,M74_R_NOT_READY,M74_R_BINDING,
       M74_R_DURATION,M74_R_TRACE_BUSY,M74_R_FEASIBILITY,M74_R_STATE };
typedef struct {
    volatile uint32_t stop,request,duration_ms,binding,revoke,trace_ack,injection;
} m74_mailbox_t;
typedef struct {
    double diameter_right_m,diameter_left_m,track_m,turn_reserve_ms;
    uint32_t cpr_right,cpr_left,kind,confirmed,measured_mask,revision,reserved0,reserved1;
} m74_geometry_t;
typedef struct {
    int64_t raw_position,normalized_position;
    float target_rpm,measured_rpm,p_permille,integral_permille;
    int32_t logical_duty,electrical_duty;
    uint32_t compare,sample_count,flags,age_ms,raw_count,error;
    double contribution_m; /* Requested-direction travel since START,not a physical measurement. */
} m74_wheel_record_t;
typedef struct {
    uint32_t state,reason,status,wheel_mask,confirmed_mask,start_ms,trip_ms,off_ms;
    uint32_t cycles,cycles_max,injection,clear_count,clear_rejected,pi_enabled_mask,stationary_ms,reserved;
} m74_monitor_record_t;
typedef struct {
    uint32_t tick_ms,state,reason,pending_result,faults,request_word,run_generation,control_dt_ms;
    uint32_t permit_flags,stationary_ms,trace_generation,sample_gap_ms,step_gap_ms;
    uint32_t step_cycles,motion_cycles,pi_cycles,odom_reason,turn_crossed;
    double center_signed_m,heading_rad,turn_start_heading_rad,relative_heading_rad;
    double crossing_heading_rad,final_heading_rad,overshoot_rad;
    m74_wheel_record_t wheel[2]; /* RIGHT/A,LEFT/B */
    m74_monitor_record_t monitor;
} m74_record_t;
typedef struct {
    uint32_t version,profile_id,allow_vm,publish_seq,snapshot_id,init_state,geometry_valid,powered_geometry_allowed;
    uint32_t acknowledged,last_sequence,reject_reason,trace_generation,trace_count,trace_complete,trace_dropped,trace_acknowledged;
    uint32_t authorization_generation,authorization_deadline_ms,run_start_ms,run_deadline_ms,stop_start_ms,min_turn_ms,trace_ready;
    uint32_t geometry_revision,step_cycles_max,motion_cycles_max,pi_cycles_max,pi_enable_count_a,pi_enable_count_b,cycle_counter_available,last_pi_ms,publish_cycles_max;
    m74_geometry_t geometry;
    m74_record_t record;
} m74_status_t;
typedef struct {
    uint32_t version,profile_id,allow_vm,publish_seq,generation,count,complete,capacity;
    uint32_t period_ms,start_ms,termination_ms,end_ms,run_generation,request_word,authorization_generation,authorization_deadline_ms;
    uint32_t duration_ms,dropped,faults,reason,geometry_valid,powered_geometry_allowed,min_turn_ms,records_offset;
    uint32_t header_bytes,record_bytes,stop_state,final_state,target_rpm,control_ms,settle_ms,tail_ms;
    m74_geometry_t geometry;
    float kp_right,ki_right,kp_left,ki_left;
    m74_record_t records[M74_CAPACITY];
} m74_trace_t;
_Static_assert(sizeof(float)==4 && sizeof(double)==8,"M74_float_widths");
_Static_assert(sizeof(m74_geometry_t)==64 && sizeof(m74_mailbox_t)==28,"M74_geometry_mailbox_ABI");
_Static_assert(sizeof(m74_wheel_record_t)==72 && sizeof(m74_record_t)==336,"M74_record_ABI");
_Static_assert(offsetof(m74_record_t,wheel)==128,"M74_wheel_offset");
_Static_assert(sizeof(m74_status_t)==528 && offsetof(m74_status_t,geometry)==128 && offsetof(m74_status_t,record)==192,"M74_status_ABI");
_Static_assert(offsetof(m74_trace_t,records)==208 && sizeof(m74_trace_t)==101008,"M74_trace_ABI");
typedef struct {
    dual_motor_t motor;
    stm32_encoder_t adapters[2];encoder_count_t counters[2];
    wheel_speed_t speeds;pi_speed_t pi[2];motion_t motion;motion_inputs_t input;
    m74_status_t status;
    mm_t monitor;
    uint32_t monitor_last,monitor_off_ms,monitor_cycles,monitor_cycles_max;
    uint32_t injection,synthetic_raw[2],clear_count,clear_rejected;
    uint32_t last_poll,last_service,last_control,last_request,last_snapshot,pi_generation;
    uint32_t raw[2],raw_error[2],sample_id,acquisition_epoch,control_samples[2];
    uint32_t faults,trace_last_ms,trace_state,tail_since,start_request,duration;
    int32_t directions[2],logical_duty[2];
    bool motion_ready,geometry_gate,stby,tracing,tail_active,authorized,last_stop,last_revoke;
} m74_bench_t;
extern const m74_geometry_t g_m74_geometry;
extern m74_mailbox_t g_m74_input;
extern volatile m74_status_t g_m74_status,g_m74_snapshot;
extern volatile uint32_t g_m74_snapshot_request;
extern volatile m74_trace_t g_m74_trace;
bool m74_bench_init(m74_bench_t *b,uint32_t now);
void m74_bench_step(m74_bench_t *b,uint32_t now);
void m74_bench_fatal(m74_bench_t *b,uint32_t now);
void m74_output_off(m74_bench_t *b);
bool m74_output_arm(m74_bench_t *b);
bool m74_output_apply(m74_bench_t *b,int32_t right,int32_t left);
uint32_t m74_cycle_now(void);
uint32_t m74_now_ms(void);
bool m74_cycle_available(void);
#ifdef M74_HOST_TEST
void m74_before_apply_hook(void);
#endif
#endif
