#ifndef HAND_MANUAL_H
#define HAND_MANUAL_H
#include "hand_gesture.h"
#include <stddef.h>
#define HM_REF_BYTES 24u
#define HM_REF_PROFILE UINT32_C(0x4d563201) /* final mountV2; roll-,pitch-, axis1 */
typedef struct {
    hand_gesture_t candidate;
    uint32_t started,last_sample,count;
    float low[3],high[3],sum[3];
    float integral[3],integral_low[3],integral_high[3],previous_gyro[3];
    bool active,failed;
} hm_cal_t;
bool hm_raw_valid(const hg_sample_t *);
bool hm_ref_encode(float pitch,float roll,uint8_t out[HM_REF_BYTES]);
bool hm_ref_decode(const uint8_t *,size_t,float *pitch,float *roll);
bool hm_ref_apply(hand_gesture_t *,float pitch,float roll);
typedef struct {
    void *context;
    bool (*read)(void *,const char *,uint8_t *,size_t *);
    bool (*write_commit)(void *,const char *,const uint8_t *,size_t);
} hm_store_t;
bool hm_store_load(const hm_store_t *,float *,float *);
bool hm_store_save(const hm_store_t *,float,float);
void hm_cal_begin(hm_cal_t *,hg_config_t,uint32_t);
void hm_cal_sample(hm_cal_t *,const hg_sample_t *,uint32_t,uint32_t);
bool hm_cal_finish(hm_cal_t *,uint32_t,float *pitch,float *roll);
#endif
