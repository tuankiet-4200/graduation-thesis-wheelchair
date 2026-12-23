#include "hand_mode.h"
#if HAND_MODE_TRIPLE_CLICK
#include <stddef.h>
void hm_hand_gesture(hm_hand_t *h,uint64_t bridge,uint32_t now)
{
    if(!h||!bridge||h->exhausted||h->assembling||h->waiting)return;
    if(h->bridge&&h->bridge!=bridge){h->uncertain=h->serial!=0;h->known=false;}
    h->bridge=bridge;h->query=h->uncertain;
    if(h->query && !h->serial)h->serial=1;
    if(!h->query){if(h->serial==UINT32_MAX-1u){h->exhausted=true;return;}++h->serial;h->attempt=0;}
    if(h->attempt==UINT32_MAX){h->exhausted=true;return;}++h->attempt;
    h->gesture_at=now;h->assembling=true;h->known=false;
}
void hm_hand_tick(hm_hand_t *h,uint32_t now)
{
    if(h->assembling&&(uint32_t)(now-h->gesture_at)>HM_ASSEMBLY_MS){h->assembling=false;h->uncertain=true;h->outcome=HM_UNKNOWN;}
    if(h->waiting&&(uint32_t)(now-h->sent_at)>=HM_UI_MS){h->waiting=false;h->uncertain=true;h->known=false;h->outcome=HM_UNKNOWN;}
}
bool hm_hand_packet(hm_hand_t *h,const hr_hand_t *rf,uint64_t hand,uint32_t acquired,uint32_t now,bool eligible,hr_packet_t *p)
{
    hm_hand_tick(h,now);
    if(!p||!h->assembling||!eligible||!rf->have||rf->challenge.bridge!=h->bridge||
       (uint32_t)(rf->received_at-h->gesture_at)>=UINT32_C(0x80000000)||
       !hr_hand_sample(rf,acquired,now))return false;
    *p=(hr_packet_t){.type=HR_MODE_REQUEST,.session=rf->challenge.session,.bridge=h->bridge,.hand=hand,
        .challenge=rf->challenge.challenge,.seq=h->serial,.command=h->query?HM_QUERY:HM_TOGGLE,
        .intent=h->attempt,.flags=HR_SAMPLE|ICR_VALID,.after=(uint16_t)(acquired-rf->received_at),.age=(uint16_t)(now-acquired)};
    return true;
}
bool hm_hand_result(hm_hand_t *h,const hr_packet_t *p,uint64_t hand)
{
    if(!p||!h->waiting||p->type!=HR_MODE_RESULT||p->hand!=hand||p->bridge!=h->bridge||p->seq!=h->serial||p->intent!=h->attempt)return false;
    if(p->flags==HM_PENDING)return false;
    h->waiting=false;h->assembling=false;h->outcome=p->flags;
    h->known=p->flags==HM_CONFIRMED||p->flags==HM_REFUSED||p->flags==HM_STATUS;
    h->uncertain=!h->known;h->actual_mode=p->command;return true;
}
bool hm_request_fresh(const hr_bridge_t *h,const hr_packet_t *p,uint32_t now)
{
    if(!h||!p||h->exhausted||p->type!=HR_MODE_REQUEST||p->bridge!=h->boot||p->session!=h->session||
       !p->hand||!p->seq||p->seq==UINT32_MAX||p->command>HM_QUERY||!p->intent||
       p->flags!=(HR_SAMPLE|ICR_VALID)||!p->after||p->age>ICR_SAMPLE_MS)return false;
    hr_challenge_t c=h->history[p->challenge%HR_HISTORY];
    return c.id==p->challenge&&(uint32_t)(now-c.at)<HR_TTL_MS&&p->after<HR_TTL_MS&&
        (uint32_t)p->after+p->age<HR_TTL_MS;
}
#else
typedef int hand_mode_disabled_t;
#endif
