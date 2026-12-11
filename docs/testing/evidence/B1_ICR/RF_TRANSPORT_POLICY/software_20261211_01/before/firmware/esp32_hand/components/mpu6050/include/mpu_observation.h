#ifndef MPU_OBSERVATION_H
#define MPU_OBSERVATION_H
#include "hand_gesture.h"
#include "gesture_observation.h"
/* Pure mapping; never mutates classifier/calibration or produces control input. */
go_snapshot_t mpu_observation_sample(const hand_gesture_t *g,bool have_sample,
                                     uint32_t acquired_ms,uint32_t published_ms);
/* Nonblocking copy from sampling-task-owned latest mailbox. */
bool mpu6050_observation_read(go_snapshot_t *out);
#endif
