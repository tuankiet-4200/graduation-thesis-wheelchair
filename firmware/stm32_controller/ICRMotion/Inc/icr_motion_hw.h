#ifndef ICR_MOTION_HW_H
#define ICR_MOTION_HW_H
#include "icr_stm32.h"
#define B2_SNAPSHOT_VERSION UINT32_C(0xB2000003)
#ifndef STM32_ICR_MOTION
#define STM32_ICR_MOTION 0
#endif
#ifndef B2_ALLOW_VM
#define B2_ALLOW_VM 0
#endif
#if (B2_ALLOW_VM != 0 && B2_ALLOW_VM != 1) || (B2_ALLOW_VM && !STM32_ICR_MOTION)
#error Invalid_B2_output_configuration
#endif
/* All fields are32-bit words, no padding or debugger-dependent struct offsets.
 * Snapshot ack is written LAST; request has diagnostic effects only. */
#define B2_STATUS_FIELDS(X) \
 X(uint32_t,version) X(uint32_t,profile) X(uint32_t,tick) X(uint32_t,initialized) \
 X(uint32_t,faults) X(uint32_t,icr_state) X(uint32_t,icr_fault) X(uint32_t,command) \
 X(uint32_t,authorized) X(uint32_t,output_inhibited) X(uint32_t,session_lo) X(uint32_t,session_hi) \
 X(uint32_t,intent) X(uint32_t,sequence) X(uint32_t,icr_starts) X(uint32_t,icr_stops) \
 X(uint32_t,rx_bytes) X(uint32_t,uart_errors) X(uint32_t,parse_errors) X(uint32_t,overflows) X(uint32_t,recoveries) \
 X(uint32_t,request) X(uint32_t,generation) X(uint32_t,motion_state) X(uint32_t,motion_reason) \
 X(uint32_t,start_ms) X(uint32_t,stop_ms) X(uint32_t,stationary_ms) X(uint32_t,drive_permit) \
 X(uint32_t,monitor_state) X(uint32_t,monitor_reason) X(uint32_t,monitor_start_ms) X(uint32_t,monitor_trip_ms) \
 X(uint32_t,pi_enabled_mask) X(uint32_t,pi_enables) X(uint32_t,starts) X(uint32_t,refreshes) X(uint32_t,changes) X(uint32_t,controls) \
 X(uint32_t,sample_id) X(uint32_t,sample_ms) X(uint32_t,raw_a) X(uint32_t,raw_b) X(uint32_t,feedback_valid) \
 X(int32_t,target_right_millirpm) X(int32_t,target_left_millirpm) \
 X(int32_t,speed_right_millirpm) X(int32_t,speed_left_millirpm) \
 X(int32_t,duty_right) X(int32_t,duty_left) X(int32_t,electrical_a) X(int32_t,electrical_b) \
 X(uint32_t,stby) X(uint32_t,ccr1) X(uint32_t,ccr2) \
 X(int32_t,integral_right_milli) X(int32_t,integral_left_milli) \
 X(uint32_t,first_valid) X(uint32_t,first_tick) X(uint32_t,first_origin) X(uint32_t,first_stage) \
 X(uint32_t,first_evaluation_ms) X(uint32_t,first_motion_reason) X(uint32_t,first_odom_reason) \
 X(uint32_t,first_motion_state) X(uint32_t,first_motion_last_ms) \
 X(uint32_t,first_sample_ms) X(uint32_t,first_sample_id) X(uint32_t,first_speed_age) X(uint32_t,first_computed_age) \
 X(uint32_t,first_monitor_state) X(uint32_t,first_monitor_reason) X(uint32_t,first_monitor_status) \
 X(uint32_t,first_monitor_start_ms) X(uint32_t,first_monitor_trip_ms) \
 X(uint32_t,first_pi_right_reason) X(uint32_t,first_pi_left_reason) \
 X(uint32_t,comm_hold) X(uint32_t,comm_saved_rx) X(uint32_t,comm_start_ms) \
 X(uint32_t,comm_rx_ms) X(uint32_t,comm_beacon_ms) X(uint32_t,comm_soft) \
 X(uint32_t,comm_resyncs) X(uint32_t,comm_hard) X(uint32_t,parse_reason) X(uint32_t,parse_ms) X(uint32_t,ack)
#define B2_DECLARE(type,name) type name;
typedef struct { B2_STATUS_FIELDS(B2_DECLARE) } b2_status_t;
_Static_assert(sizeof(b2_status_t)==88u*sizeof(uint32_t),"B2_snapshot_v3_words");
#undef B2_DECLARE
extern volatile b2_status_t g_b2_status,g_b2_snapshot;
extern volatile uint32_t g_b2_snapshot_request;
bool icr_motion_hw_stationary(void);
void icr_motion_hw_init(icr_runtime_t *r);
void icr_motion_hw_restrict(icr_runtime_t *r,uint32_t now);
void icr_motion_hw_step(icr_runtime_t *r,uint32_t now);
bool icr_motion_hw_recover(icr_runtime_t *r,bool pressed,bool transport_ok,uint32_t now);
void icr_motion_hw_fatal(icr_runtime_t *r);
void icr_motion_hw_publish(const icr_stm32_status_t *status);
/* Implemented by UART owner: IRQ-error flag and fresh ICR authority recheck. */
bool icr_stm32_motion_guard(uint32_t now);
#endif
