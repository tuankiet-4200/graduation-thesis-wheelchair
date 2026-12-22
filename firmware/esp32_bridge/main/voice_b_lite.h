#ifndef VOICE_B_LITE_H
#define VOICE_B_LITE_H
#include "icr.h"
#include "voice_udp_protocol.h"
#define VBL_ARM_MS 500u
#define VBL_SOURCE_MS 300u
#define VBL_PUBLISH_MS 50u
#define VBL_ELAPSED_MAX 5000u
/* Cooperative monotonic clocks: relative rate <=1.01; two-ms quantization margin.
 * No cross-domain absolute timestamp or arrival-time source renewal. */
#define VBL_CLOCK_MARGIN_MS 2u
typedef enum {VBL_IDLE,VBL_ARMING,VBL_ARMED,VBL_STARTING,VBL_ACTIVE,VBL_ENDING} vbl_phase_t;
typedef struct {
    vudp_t protocol;
    icr_packet_t status,pending,result,feedback;
    vudp_request_t request,reply_request;
    vudp_peer_t peer,reply_peer;
    uint64_t bridge,connection,epoch;
    uint32_t now,status_at,queued_at,sent_at,active,wire_active,wire_seq,mode_seq;
    uint32_t arm_at,source_at,last_elapsed,publisher_at,report_seq,feedback_at;
    uint8_t command,mode;
    vbl_phase_t phase;
    char token[33];
#if HAND_MODE_TRIPLE_CLICK
    bool control_lock,internal_stop;
#endif
    bool have_status,queued,awaiting,ready_reply,stop_pending,feedback_ready,source_valid;
    bool central_available; /* Soft UART recovery blocks grants, not restrictive replies. */
    bool app_control;
} vbl_t;
void vbl_init(vbl_t *,uint64_t);
void vbl_reset(void *);
void vbl_restrict(vbl_t *,uint32_t);
void vbl_central_available(vbl_t *,bool,uint32_t);
void vbl_status(vbl_t *,const icr_packet_t *,uint32_t);
void vbl_result(vbl_t *,const icr_packet_t *);
bool vbl_mode(vbl_t *,uint8_t,uint32_t);
size_t vbl_receive(void *,const void *,size_t,vudp_peer_t,uint32_t,char *,size_t);
size_t vbl_reply(void *,vudp_peer_t *,char *,size_t);
bool vbl_take(vbl_t *,uint32_t,icr_packet_t *);
void vbl_tick(vbl_t *,uint32_t);
#if HAND_MODE_TRIPLE_CLICK
bool vbl_control_stop(vbl_t *,uint32_t);
#endif
#endif
