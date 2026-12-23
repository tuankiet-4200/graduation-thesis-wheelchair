#ifndef HAND_MODE_BRIDGE_H
#define HAND_MODE_BRIDGE_H
#include "hand_mode.h"
#include "voice_b_lite.h"
#if HAND_MODE_TRIPLE_CLICK
enum {HMB_IDLE,HMB_STOP,HMB_STATUS,HMB_MODE};
typedef struct {
    hr_packet_t request,reply;
    uint64_t hand,retired[4];
    uint32_t serial,attempt,wire,started,epoch_beacon,rejected;
    uint64_t stopped_epoch,release_epoch;
    uint32_t release_at;bool released;
    uint8_t state,target,operation,retired_count,wire_type;
    bool ready,exhausted;
} hmb_t;
/* Called ONLY after the fresh input packet was submitted to the UART owner. */
void hmb_input_forwarded(hmb_t *,const icr_packet_t *,uint32_t);
bool hmb_busy(const hmb_t *);
void hmb_receive(hmb_t *,hr_bridge_t *,vbl_t *,const hr_packet_t *,uint32_t);
void hmb_result(hmb_t *,vbl_t *,const icr_packet_t *,uint32_t);
void hmb_tick(hmb_t *,vbl_t *,uint32_t);
void hmb_cancel(hmb_t *,vbl_t *);
#endif
#endif
