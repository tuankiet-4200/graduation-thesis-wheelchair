#ifndef OBSTACLE_HW_H
#define OBSTACLE_HW_H
#include "obstacle_owner.h"
#if STM32_OBSTACLE
#include "obstacle_acquisition.h"
/* Native separate diagnostic report; never changes the motor/UART wire ABI. */
typedef struct {
    uint32_t publication,version,tick,policy,warning_mask,warning_transitions,inhibit_mask;
    uint32_t state[2],reasons[2],distance_mm[2],age_ms[2],sample_id[2],errors[2],last_error[2];
    uint32_t raw_status[2],model[2],revision[2],initialized[2],valid[2],stops,rejections;
    uint32_t last_step_us,max_step_us; /* Reserved0: no physical timing invented. */
} obstacle_hw_status_t;
extern volatile obstacle_hw_status_t g_obstacle_status;
void obstacle_hw_init(uint32_t);
bool obstacle_hw_reinitialize(b2_motion_t *,icr_runtime_t *,bool,uint32_t);
void obstacle_hw_service(b2_motion_t *,icr_runtime_t *,uint32_t);
void obstacle_hw_restrict(b2_motion_t *,icr_runtime_t *,uint32_t);
bool obstacle_hw_guard(icr_runtime_t *,uint32_t);
void obstacle_hw_ack(const b2_motion_t *,const icr_runtime_t *,bool,uint32_t);
bool obstacle_hw_receive(icr_runtime_t *,const icr_packet_t *,uint32_t);
#if ICR_LITE
icr_packet_t obstacle_hw_voice(icr_runtime_t *,const icr_packet_t *,bool,uint32_t);
#endif
#endif
#endif
