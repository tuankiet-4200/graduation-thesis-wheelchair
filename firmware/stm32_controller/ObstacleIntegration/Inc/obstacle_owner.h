#ifndef OBSTACLE_OWNER_H
#define OBSTACLE_OWNER_H
#include "obstacle_monitor.h"
#include "icr_motion.h"
#ifndef STM32_OBSTACLE
#define STM32_OBSTACLE 0
#endif
typedef struct {
    om_t monitor;om_output_t output;
    uint32_t stops_consumed,rejections;
    bool initialized;
} obstacle_owner_t;
bool obstacle_owner_init(obstacle_owner_t *,const om_config_t *,uint32_t,uint64_t);
void obstacle_owner_update(obstacle_owner_t *,b2_motion_t *,icr_runtime_t *,const om_event_t *,uint32_t);
uint32_t obstacle_owner_mask(const obstacle_owner_t *,uint32_t);
bool obstacle_owner_permits(const obstacle_owner_t *,uint8_t,uint32_t);
/* Core admission runs on a private candidate. Never commit restricted authority
 * or transient ACCEPTED; retire its old epoch to require a fresh manual action. */
bool obstacle_owner_receive(obstacle_owner_t *,icr_runtime_t *,const icr_packet_t *,uint32_t);
#if ICR_LITE
icr_packet_t obstacle_owner_voice(obstacle_owner_t *,icr_runtime_t *,const icr_packet_t *,bool,uint32_t);
#endif
bool obstacle_owner_ack(obstacle_owner_t *,const b2_motion_t *,const icr_runtime_t *,bool,uint32_t);
#endif
