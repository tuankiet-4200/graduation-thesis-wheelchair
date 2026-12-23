#ifndef HAND_MODE_H
#define HAND_MODE_H
#include "hand_rf.h"
#if HAND_MODE_TRIPLE_CLICK
#define HM_UI_MS 500u
#define HM_ASSEMBLY_MS 200u
enum {HM_CONFIRMED=1,HM_REFUSED,HM_UNKNOWN,HM_PENDING,HM_STATUS};
enum {HM_TOGGLE=0,HM_QUERY=1};
typedef struct {
    uint32_t serial,attempt,gesture_at,sent_at;
    uint64_t bridge;
    uint8_t actual_mode,outcome;
    bool assembling,waiting,uncertain,known,query,exhausted;
} hm_hand_t;
void hm_hand_gesture(hm_hand_t *,uint64_t bridge,uint32_t now);
void hm_hand_tick(hm_hand_t *,uint32_t now);
bool hm_hand_packet(hm_hand_t *,const hr_hand_t *,uint64_t hand,uint32_t acquired,uint32_t now,bool eligible_released,hr_packet_t *);
bool hm_hand_result(hm_hand_t *,const hr_packet_t *,uint64_t hand);
/* Control freshness only; never touches the RF motion lease or release gate. */
bool hm_request_fresh(const hr_bridge_t *,const hr_packet_t *,uint32_t now);
#endif
#endif
