#ifndef M73_MOTION_BENCH_H
#define M73_MOTION_BENCH_H
#include "m73_geometry_config.h"
#include "motion_controller.h"
#include "wheel_speed.h"
#include "pi_speed.h"
#include "dual_hw.h"
#include "encoder_count.h"
#include <stddef.h>
#define M73_VERSION UINT32_C(0x00070301)
#define M73_CAPACITY 300u
#define M73_TRACE_PERIOD_MS 20u
#define M73_TAIL_MS 500u
enum { M73_ARM=1,M73_STOP,M73_REVOKE,M73_FORWARD=10,M73_BACKWARD,M73_LEFT,M73_RIGHT };
enum { M73_GEOM_MISSING,M73_GEOM_SYNTHETIC,M73_GEOM_PHYSICAL };
enum { M73_F_RAW=1,M73_F_NORMALIZE=2,M73_F_PI=4,M73_F_DRIVER=8,M73_F_CONFIG=16,
       M73_F_MAILBOX=32,M73_F_TIMING=64,M73_F_RECORDER=128,M73_F_INIT=256,M73_F_MOTION=512 };
enum { M73_R_NONE,M73_R_SEQUENCE,M73_R_GEOMETRY,M73_R_NOT_READY,M73_R_BINDING,
       M73_R_DURATION,M73_R_TRACE_BUSY,M73_R_FEASIBILITY,M73_R_STATE };
typedef struct {
    volatile uint32_t stop,request,duration_ms,binding,revoke,trace_ack;
} m73_mailbox_t;
typedef struct {
    double diameter_right_m,diameter_left_m,track_m,turn_reserve_ms;
    uint32_t cpr_right,cpr_left,kind,confirmed,measured_mask,revision,reserved0,reserved1;
} m73_geometry_t;
typedef struct {
    int64_t raw_position,normalized_position;
    float target_rpm,measured_rpm,p_permille,integral_permille;
    int32_t logical_duty,electrical_duty;
    uint32_t compare,sample_count,flags,age_ms,raw_count,error;
    double contribution_m; /* Requested-direction travel since START,not a physical measurement. */
} m73_wheel_record_t;
typedef struct {
    uint32_t tick_ms,state,reason,pending_result,faults,request_word,run_generation,control_dt_ms;
    uint32_t permit_flags,stationary_ms,trace_generation,sample_gap_ms,step_gap_ms;
    uint32_t step_cycles,motion_cycles,pi_cycles,odom_reason,turn_crossed;
    double center_signed_m,heading_rad,turn_start_heading_rad,relative_heading_rad;
    double crossing_heading_rad,final_heading_rad,overshoot_rad;
    m73_wheel_record_t wheel[2]; /* RIGHT/A,LEFT/B */
} m73_record_t;
typedef struct {
    uint32_t version,profile_id,allow_vm,publish_seq,snapshot_id,init_state,geometry_valid,powered_geometry_allowed;
    uint32_t acknowledged,last_sequence,reject_reason,trace_generation,trace_count,trace_complete,trace_dropped,trace_acknowledged;
    uint32_t authorization_generation,authorization_deadline_ms,run_start_ms,run_deadline_ms,stop_start_ms,min_turn_ms,trace_ready;
    uint32_t geometry_revision,step_cycles_max,motion_cycles_max,pi_cycles_max,pi_enable_count_a,pi_enable_count_b,cycle_counter_available,last_pi_ms,publish_cycles_max;
    m73_geometry_t geometry;
    m73_record_t record;
} m73_status_t;
typedef struct {
    uint32_t version,profile_id,allow_vm,publish_seq,generation,count,complete,capacity;
    uint32_t period_ms,start_ms,termination_ms,end_ms,run_generation,request_word,authorization_generation,authorization_deadline_ms;
    uint32_t duration_ms,dropped,faults,reason,geometry_valid,powered_geometry_allowed,min_turn_ms,records_offset;
    uint32_t header_bytes,record_bytes,stop_state,final_state,target_rpm,control_ms,settle_ms,tail_ms;
    m73_geometry_t geometry;
    float kp_right,ki_right,kp_left,ki_left;
    m73_record_t records[M73_CAPACITY];
} m73_trace_t;
_Static_assert(sizeof(float)==4 && sizeof(double)==8,"M73_float_widths");
_Static_assert(sizeof(m73_geometry_t)==64 && sizeof(m73_mailbox_t)==24,"M73_geometry_mailbox_ABI");
_Static_assert(sizeof(m73_wheel_record_t)==72 && sizeof(m73_record_t)==272,"M73_record_ABI");
_Static_assert(offsetof(m73_record_t,wheel)==128,"M73_wheel_offset");
_Static_assert(sizeof(m73_status_t)==464 && offsetof(m73_status_t,geometry)==128 && offsetof(m73_status_t,record)==192,"M73_status_ABI");
_Static_assert(offsetof(m73_trace_t,records)==208 && sizeof(m73_trace_t)==81808,"M73_trace_ABI");
typedef struct {
    dual_motor_t motor;
    stm32_encoder_t adapters[2];encoder_count_t counters[2];
    wheel_speed_t speeds;pi_speed_t pi[2];motion_t motion;motion_inputs_t input;
    m73_status_t status;
    uint32_t last_poll,last_service,last_control,last_request,last_snapshot,pi_generation;
    uint32_t raw[2],raw_error[2],sample_id,acquisition_epoch,control_samples[2];
    uint32_t faults,trace_last_ms,trace_state,tail_since,start_request,duration;
    int32_t directions[2],logical_duty[2];
    bool motion_ready,geometry_gate,stby,tracing,tail_active,authorized,last_stop,last_revoke;
} m73_bench_t;
extern const m73_geometry_t g_m73_geometry;
extern m73_mailbox_t g_m73_input;
extern volatile m73_status_t g_m73_status,g_m73_snapshot;
extern volatile uint32_t g_m73_snapshot_request;
extern volatile m73_trace_t g_m73_trace;
bool m73_bench_init(m73_bench_t *b,uint32_t now);
void m73_bench_step(m73_bench_t *b,uint32_t now);
void m73_bench_fatal(m73_bench_t *b,uint32_t now);
void m73_output_off(m73_bench_t *b);
bool m73_output_arm(m73_bench_t *b);
bool m73_output_apply(m73_bench_t *b,int32_t right,int32_t left);
uint32_t m73_cycle_now(void);
uint32_t m73_now_ms(void);
bool m73_cycle_available(void);
#ifdef M73_HOST_TEST
void m73_before_apply_hook(void);
#endif
#endif
