#ifndef HAND_RF_H
#define HAND_RF_H
#include "icr.h"
#include "protocol.h"
#ifndef HAND_MODE_TRIPLE_CLICK
#define HAND_MODE_TRIPLE_CLICK 0
#endif
#if HAND_MODE_TRIPLE_CLICK
#define HR_VERSION 5u
#else
#define HR_VERSION 4u
#endif
#define HR_BYTES 46u
#define HR_TTL_MS 120u
#define HR_PERIOD_MS 40u
#define HR_HISTORY 4u
#define HR_SAMPLE 8u
#define HR_INPUT_VALID 16u
#define HR_INPUT_HELD 32u
/* RF5 calibration capability: legacy binding projection was always IDLE(0).
 * READY(1) now witnesses fresh central output-inhibited state; RUNNING denies.
 * This metadata never grants motion or certifies encoder stationary. */
#define HR_OUTPUT_OFF ICR_READY
enum { HR_CHALLENGE=1,HR_REPORT,HR_STOP,HR_MODE_REQUEST,HR_MODE_RESULT };
typedef struct {
    uint64_t session,bridge,hand;
    uint32_t challenge,seq,intent;
    uint16_t after,age;
    uint8_t type,flags,command;
} hr_packet_t;
bool hr_encode(const hr_packet_t *,uint8_t out[HR_BYTES]);
int hr_decode(const uint8_t *,size_t,hr_packet_t *);
typedef struct { uint32_t id,at; } hr_challenge_t;
typedef struct {
    uint64_t boot,session,hand;
    uint32_t serial,seq,last_challenge,source_at;
    hr_challenge_t history[HR_HISTORY];
    bool released,source_valid,exhausted;
    uint64_t input_hand,input_retired[4];uint8_t input_retired_count;
    uint32_t input_seq;bool input_seen;
} hr_bridge_t;
void hr_bridge_init(hr_bridge_t *,uint64_t boot);
void hr_bridge_invalidate(hr_bridge_t *);
void hr_bridge_context(hr_bridge_t *,uint64_t session);
bool hr_bridge_challenge(hr_bridge_t *,const icr_packet_t *,uint32_t,hr_packet_t *);
/* Returns REPORT, STOP or0. STOP is restrictive even when its lease expired. */
unsigned hr_bridge_receive(hr_bridge_t *,const hr_packet_t *,uint32_t,icr_packet_t *);
bool hr_bridge_expire(hr_bridge_t *,uint32_t);
/* Validate independent input witness without starting/renewing the motion lease. */
bool hr_bridge_input(hr_bridge_t *,const hr_packet_t *,uint32_t,icr_packet_t *);
bool hr_bridge_pending(const hr_bridge_t *,const icr_packet_t *,uint32_t);
typedef struct {
    hr_packet_t challenge;
    uint32_t received_at;
    uint64_t retired_bridge;
    bool have;
} hr_hand_t;
/* Duplicate/reordered challenges never refresh received_at or Hand context. */
bool hr_hand_challenge(hr_hand_t *,icr_hand_t *,const hr_packet_t *,uint32_t);
bool hr_hand_fresh(const hr_hand_t *,uint32_t);
bool hr_hand_sample(const hr_hand_t *,uint32_t acquired,uint32_t now);
bool hr_hand_report(const hr_hand_t *,const icr_packet_t *,uint32_t acquired,
                    uint32_t now,bool sample_valid,hr_packet_t *);
#endif
