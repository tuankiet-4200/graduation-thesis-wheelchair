#include "hand_mode_bridge.h"
#if HAND_MODE_TRIPLE_CLICK
#include <string.h>
void hmb_input_forwarded(hmb_t *h,const icr_packet_t *p,uint32_t now)
{
    if(p->type!=ICR_COMMAND || !(p->flags&ICR_INPUT_VALID))return;
    h->release_epoch=p->session;h->release_at=now;h->released=!(p->flags&ICR_INPUT_HELD);
}
bool hmb_busy(const hmb_t *h){return h->state!=HMB_IDLE;}
static void finish(hmb_t *h,vbl_t *v,uint8_t outcome,const icr_packet_t *p)
{
    h->reply=h->request;h->reply.type=HR_MODE_RESULT;h->reply.flags=outcome;
    h->reply.command=p?p->command:0;h->reply.session=p&&p->session?p->session:h->request.session;
    h->reply.after=h->reply.age=0;h->ready=true;h->state=HMB_IDLE;v->control_lock=false;
}
void hmb_cancel(hmb_t *h,vbl_t *v)
{
    if(hmb_busy(h)){
        bool owned=(v->queued||v->awaiting)&&v->pending.seq==h->wire&&v->pending.type==h->wire_type;
        finish(h,v,HM_UNKNOWN,NULL);
        if(owned)vbl_reset(v); /* Existing restrictive STOP, no retry. */
    }else if(h->serial)h->reply.flags=HM_UNKNOWN; /* External mode may supersede cached ACK. */
}
void hmb_receive(hmb_t *h,hr_bridge_t *rf,vbl_t *v,const hr_packet_t *p,uint32_t now)
{
    if(h->exhausted||!hm_request_fresh(rf,p,now)){++h->rejected;return;}
    if(h->hand!=p->hand){
        for(unsigned i=0;i<h->retired_count;++i)if(h->retired[i]==p->hand){++h->rejected;return;}
        if(hmb_busy(h)||(p->seq!=1u && p->command!=HM_QUERY)){++h->rejected;return;}
        if(h->hand){
            if(h->retired_count==4u){h->exhausted=true;return;}
            h->retired[h->retired_count++]=h->hand;
        }
        h->hand=p->hand;h->serial=h->attempt=0;
    }
    if(p->seq<h->serial || (p->seq==h->serial&&p->intent<h->attempt)){++h->rejected;return;}
    if(p->seq==h->serial&&p->intent==h->attempt){
        if(p->command!=h->operation){++h->rejected;return;}
        if(!hmb_busy(h))h->ready=true; /* Cached identical reply, never another MODE. */
        return;
    }
    if(hmb_busy(h)||(p->seq==h->serial&&p->command!=HM_QUERY)||
       (p->command==HM_TOGGLE&&p->intent!=1u)){++h->rejected;return;}
    /* Consume BEFORE attempting any side effect; QUERY can only read actual
     * mode via STOP, including reconciliation of an original packet lost in RF. */
    h->serial=p->seq;h->attempt=p->intent;h->operation=p->command;h->request=*p;h->ready=false;
    h->started=now;
    if(!v->have_status || (uint32_t)(now-v->status_at)>=ICR_STATUS_MS ||
       v->status.state==ICR_RUNNING || v->status.state==ICR_FAULT || v->status.command || v->status.intent){
        finish(h,v,HM_UNKNOWN,NULL);return;
    }
    v->control_lock=true;
    if(!vbl_control_stop(v,now)){finish(h,v,HM_UNKNOWN,NULL);return;}
    h->wire=v->pending.seq;h->wire_type=v->pending.type;h->state=HMB_STOP;
}
void hmb_result(hmb_t *h,vbl_t *v,const icr_packet_t *p,uint32_t now)
{
    if(!hmb_busy(h)||p->type!=ICR_RESULT||p->source!=ICR_STM32||p->bridge!=v->bridge||
       !v->awaiting||p->seq!=h->wire||p->seq!=v->pending.seq||p->hand!=v->pending.hand||v->pending.type!=h->wire_type||p->intent!=v->pending.intent)return;
    if((uint32_t)(now-h->started)>=HM_UI_MS){hmb_cancel(h,v);return;}
    if(h->state==HMB_STOP){
        if(p->flags!=ICR_R_STOPPED||p->state==ICR_FAULT||p->state==ICR_RUNNING){finish(h,v,HM_REFUSED,p);return;}
        if(h->operation==HM_QUERY){finish(h,v,HM_STATUS,p);return;}
        if(p->command!=ICR_HAND&&p->command!=ICR_VOICE){finish(h,v,HM_REFUSED,p);return;}
        h->target=p->command==ICR_HAND?ICR_VOICE:ICR_HAND;h->stopped_epoch=p->session;
        h->epoch_beacon=p->beacon;h->state=HMB_STATUS;
    }else if(h->state==HMB_MODE){
        finish(h,v,p->flags==ICR_R_MODE&&p->command==h->target&&p->state!=ICR_FAULT?HM_CONFIRMED:HM_REFUSED,p);
    }
}
void hmb_tick(hmb_t *h,vbl_t *v,uint32_t now)
{
    if(!hmb_busy(h))return;
    if((uint32_t)(now-h->started)>=HM_UI_MS){hmb_cancel(h,v);return;}
    if(h->state==HMB_STATUS){
        if(!v->have_status||(uint32_t)(now-v->status_at)>=ICR_STATUS_MS)return;
        if((uint32_t)(v->status.beacon-h->epoch_beacon)>=UINT32_C(0x80000000))return;
        if(v->status.session!=h->stopped_epoch || v->status.state==ICR_FAULT ||
           v->status.command || v->status.intent){hmb_cancel(h,v);return;}
        /* STOP may retire the epoch. Wait for real released input from the NEW
         * challenge/session, already submitted before MODE on this UART. */
        if(!h->released || h->release_epoch!=h->stopped_epoch ||
           (uint32_t)(now-h->release_at)>=HR_TTL_MS)return;
        if(!vbl_mode(v,h->target,now)){hmb_cancel(h,v);return;}
        h->wire=v->pending.seq;h->wire_type=v->pending.type;h->state=HMB_MODE;
    }else if(!(v->queued||v->awaiting)||v->pending.seq!=h->wire||v->pending.type!=h->wire_type)hmb_cancel(h,v);
}
#else
typedef int hand_mode_bridge_disabled_t;
#endif
