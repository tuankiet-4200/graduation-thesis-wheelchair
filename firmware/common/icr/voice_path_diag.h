#ifndef VOICE_PATH_DIAG_H
#define VOICE_PATH_DIAG_H
/* Observation only. Default-off; no field is consumed by motion/authority. */
#include <stdint.h>
#include "icr.h"
#ifndef VPD_ENABLED
#define VPD_ENABLED 0
#endif
#if VPD_ENABLED
#define VPD_DO(x) do { x; } while(0)
#else
#define VPD_DO(x) do { } while(0)
#endif
#define VPD_MAGIC UINT32_C(0x56504431)
typedef struct {
    uint32_t magic,words,tick,main_gap_max;
    uint32_t status_attempt,status_started,status_done,result_started,result_done;
    uint32_t hal_error,last_hal,tx_kind,tx_since,tx_done_at,tx_duration_max;
    uint32_t status_begin_at,status_begin_gap_max,status_done_at,status_done_gap_max;
    uint32_t status_beacon,session_lo,session_hi,busy_age;
    uint32_t mode,state,fault,starts,uart_errors;
} vpd_stm32_t;
typedef struct {
    uint32_t magic,words,tick,loop_at,loop_gap_max,uart_bytes,uart_pending_max,event_depth_max;
    uint32_t status_rx,result_rx,parse_error,line_error,status_at,status_gap_max,status_beacon;
    uint32_t session_lo,session_hi,eligible,feedback_selected,control_send,control_ok,control_error,last_errno;
    uint32_t control_at,control_gap_max,last_sent_beacon,reset_count,reset_at,reset_phase,reset_bound;
    uint32_t cause,cause_at,cause_detail,first_cause,first_cause_at,first_detail,phase,mode,source_valid;
    uint32_t rf_call_max,rf_send_errors,rf_callbacks,stack_min;
    uint32_t observer_started,observer_seq,observer_ok,observer_error,observer_errno,observer_expired;
} vpd_bridge_t;
enum { VPD_GENERIC=0,VPD_MODE,VPD_STOP,VPD_CLOSE,VPD_SOURCE,VPD_STATUS_CONTEXT,
       VPD_STATUS_STATE,VPD_QUEUE,VPD_RESULT_TIMEOUT,VPD_ARM_TIMEOUT,VPD_RESULT,
       VPD_EXTERNAL_STOP,VPD_HARD_FAULT };
extern volatile vpd_stm32_t g_vpd_stm32;
extern volatile vpd_bridge_t g_vpd_bridge;
void vpd_bridge_loop(uint32_t now,uint32_t pending,uint32_t depth);
void vpd_bridge_status(const icr_packet_t *p,uint32_t now);
void vpd_cause(uint32_t reason,uint32_t now,uint32_t detail);
void vpd_reset(uint32_t now,uint32_t phase,uint32_t bound);
void vpd_selected(uint32_t beacon,uint32_t now);
void vpd_send(int ok,int error,uint32_t now);
void vpd_observer_poll(uint32_t now,uint32_t phase,uint32_t mode,uint32_t source_valid);
#endif
