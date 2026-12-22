#include "voice_b_lite.h"
#include "voice_path_diag.h"
#include <stdio.h>
#include <string.h>
static bool same_peer(vudp_peer_t a,vudp_peer_t b){return a.ip==b.ip && a.port==b.port;}
static size_t control_response(const vudp_request_t *r,const icr_packet_t *p,const char *error,char *out,size_t cap)
{
    bool ok=p && (p->flags==ICR_R_STATUS || p->flags==ICR_R_MODE);
    unsigned bits=ok?(p->flags==ICR_R_MODE?3u:p->age):0u;
    int n=snprintf(out,cap,"{\"v\":2,\"kind\":\"B_LITE_CONTROL\",\"session\":\"%s\",\"request\":%lu,"
        "\"type\":\"%s\",\"status\":\"%s\",\"reason\":\"%s\",\"mode\":\"%s\",\"state\":\"%s\","
        "\"epoch\":\"%016llx\",\"report\":%lu,\"stationary\":%s,\"output_off\":%s,\"authority\":%s,\"fault\":%s,\"hand_released\":%s}",
        r->session,(unsigned long)r->request,r->type==VUDP_QUERY?"QUERY_STATUS":"MODE_REQUEST",
        ok?"ACK":"REJECT",ok?"OK":error,
        !ok?"UNKNOWN":p->command==ICR_HAND?"HAND":p->command==ICR_VOICE?"VOICE":"OFF",
        !ok?"UNKNOWN":p->state==ICR_FAULT?"FAULT":p->state==ICR_RUNNING?"ACTIVE":"IDLE",
        (unsigned long long)(ok?p->session:0),(unsigned long)(ok?p->beacon:0),
        bits&ICR_Q_STATIONARY?"true":"false",bits&ICR_Q_OUTPUT_OFF?"true":"false",
        bits&ICR_Q_AUTHORITY?"true":"false",bits&ICR_Q_FAULT?"true":"false",bits&ICR_Q_HAND_RELEASED?"true":"false");
    return n>0 && (size_t)n<cap && (size_t)n<=VUDP_MAX_PACKET?(size_t)n:0;
}
static size_t response(const vudp_request_t *r,uint8_t mode,const char *authority,const char *reason,
                       uint32_t active,const char *token,uint64_t epoch,uint32_t elapsed,uint32_t report,char *out,size_t cap)
{
    int n=snprintf(out,cap,
        "{\"v\":2,\"kind\":\"B_LITE_DEVICE\",\"bridge\":\"RECEIVED\",\"session\":\"%s\","
        "\"request\":%lu,\"source\":\"%s\",\"status\":\"%s\",\"authority\":\"%s\",\"reason\":\"%s\","
        "\"mode\":\"%s\",\"state\":\"%s\",\"active\":%lu,\"token\":\"%s\",\"epoch\":\"%016llx\",\"elapsed\":%lu,\"report\":%lu}",
        r->session,(unsigned long)r->request,r->voice?"VOICE":"HAND",!strcmp(authority,"REJECTED")?"REJECT":"ACK",
        authority,reason,mode==ICR_VOICE?"VOICE":mode==ICR_HAND?"HAND":"OFF",active?"ACTIVE":"IDLE",
        (unsigned long)active,token,(unsigned long long)epoch,(unsigned long)elapsed,(unsigned long)report);
    return n>0 && (size_t)n<cap && (size_t)n<=VUDP_MAX_PACKET?(size_t)n:0;
}
void vbl_init(vbl_t *v,uint64_t bridge)
{*v=(vbl_t){.bridge=bridge,.connection=bridge,.mode=ICR_HAND,.central_available=true};}
void vbl_reset(void *context)
{
    vbl_t *v=context;
    VPD_DO(vpd_reset(v->now,(uint32_t)v->phase,v->protocol.bound?1u:0u));
    if(v->protocol.bound || v->queued || v->awaiting || v->phase!=VBL_IDLE)v->stop_pending=true;
    vudp_reset(&v->protocol);v->queued=v->awaiting=v->ready_reply=v->feedback_ready=v->source_valid=false;
    v->app_control=false;
#if HAND_MODE_TRIPLE_CLICK
    v->internal_stop=false;
#endif
    v->active=v->wire_active=0;v->epoch=0;v->token[0]='\0';v->phase=VBL_IDLE;
}
static uint32_t next_wire(vbl_t *v)
{if(v->wire_seq==UINT32_MAX){vbl_reset(v);return 0;}return ++v->wire_seq;}
static void exclusive(vbl_t *v,const vudp_request_t *r,vudp_peer_t peer,uint8_t op)
{
    uint32_t serial=next_wire(v);if(!serial)return;
    v->request=*r;v->peer=peer;
    v->pending=(icr_packet_t){.type=ICR_VOICE_REQUEST,.source=ICR_VOICE,.bridge=v->bridge,
        .hand=v->connection,.seq=serial,.flags=op};
    if(op==ICR_V_OPEN || op==ICR_V_START){
        v->pending.session=v->status.session;v->pending.beacon=v->status.beacon;
        if(op==ICR_V_START){v->pending.intent=serial;v->pending.command=(uint8_t)r->command;v->wire_active=serial;}
    }
    v->queued=true;v->queued_at=v->now;
}
#if HAND_MODE_TRIPLE_CLICK
bool vbl_control_stop(vbl_t *v,uint32_t now)
{
    vbl_tick(v,now);
    /* Physical mode gesture takes precedence over a read-only app query.
     * Discard only its route; a late RESULT cannot match the next wire seq. */
    if(v->app_control && v->request.type==VUDP_QUERY){
        v->queued=v->awaiting=v->ready_reply=v->app_control=false;
    }
    if(v->queued||v->awaiting||v->protocol.bound||v->phase!=VBL_IDLE||v->wire_seq==UINT32_MAX)return false;
    v->pending=(icr_packet_t){.type=ICR_VOICE_REQUEST,.source=ICR_VOICE,.bridge=v->bridge,
        .hand=v->connection,.seq=next_wire(v),.flags=ICR_V_STOP};
    v->queued=true;v->queued_at=now;v->internal_stop=true;return true;
}
#endif
static void retire(vbl_t *v)
{
    /* One restrictive terminal query, never a renewal from expired source. */
    vudp_request_t r={.version=2,.voice=true,.type=VUDP_KEEP,.request=v->protocol.watermark};
    memcpy(r.session,v->protocol.session,33);vudp_peer_t peer=v->protocol.peer;
    uint32_t intent=v->wire_active;uint8_t command=v->command;
    vbl_reset(v);
    if(intent && r.request){
        /* Session zero can only read retained terminal outcome, never renew,
         * even if STOP is lost and the central clock happens to wrap at zero. */
        exclusive(v,&r,peer,ICR_V_KEEP);v->pending.session=0;v->pending.intent=intent;
        v->pending.command=command;v->phase=VBL_ENDING;
    }
}
void vbl_restrict(vbl_t *v,uint32_t now)
{
    v->now=now;
    /* Retain only one bounded terminal query, never an authority/health lease.
     * Repeated restrictive events must not erase the outstanding terminal route. */
    if(v->phase==VBL_ENDING && (v->queued || v->awaiting || v->ready_reply))return;
    if(v->ready_reply && (v->result.flags==ICR_R_REVOKED || v->result.flags==ICR_R_STOPPED ||
        v->result.flags==ICR_R_CLOSED || v->result.flags==ICR_R_COMPLETED ||
        v->result.flags==ICR_R_LIMIT || v->result.flags==ICR_R_FAULT))return;
    if(v->wire_active && v->protocol.bound)retire(v);
    else vbl_reset(v);
}
void vbl_central_available(vbl_t *v,bool available,uint32_t now)
{
    if(v->central_available && !available)vbl_restrict(v,now);
    v->central_available=available;
}
void vbl_tick(vbl_t *v,uint32_t now)
{
    v->now=now;
    if((v->queued && (uint32_t)(now-v->queued_at)>ICR_QUEUE_MS) ||
       (v->awaiting && (uint32_t)(now-v->sent_at)>=ICR_BEACON_MS)){
        if(v->app_control){
            /* A status read timeout cannot STOP HAND, renew proof or revoke. */
            v->queued=v->awaiting=v->app_control=false;
            v->reply_request=v->request;v->reply_peer=v->peer;v->result=(icr_packet_t){0};v->ready_reply=true;
            return;
        }
        VPD_DO(vpd_cause(v->queued?VPD_QUEUE:VPD_RESULT_TIMEOUT,now,0));vbl_reset(v);return;
    }
    if(v->source_valid && (uint32_t)(now-v->source_at)>=VBL_SOURCE_MS){VPD_DO(vpd_cause(VPD_SOURCE,now,0));retire(v);return;}
    if(v->phase==VBL_ARMED && (uint32_t)(now-v->arm_at)>=VBL_ARM_MS){VPD_DO(vpd_cause(VPD_ARM_TIMEOUT,now,0));vbl_reset(v);return;}
    if((v->phase==VBL_ACTIVE || v->phase==VBL_STARTING) && (uint32_t)(now-v->arm_at)>VBL_ELAPSED_MAX+VBL_ARM_MS)
        retire(v);
}
void vbl_status(vbl_t *v,const icr_packet_t *p,uint32_t now)
{
    vbl_tick(v,now);if(p->type!=ICR_STATUS || !p->session)return;
    v->status=*p;v->status_at=now;v->have_status=true;
    if(v->epoch && p->session!=v->epoch){VPD_DO(vpd_cause(VPD_STATUS_CONTEXT,now,0));retire(v);return;}
    if(v->phase==VBL_ACTIVE){
        if(p->state!=ICR_RUNNING || p->command!=v->command || p->intent){VPD_DO(vpd_cause(VPD_STATUS_STATE,now,p->state));retire(v);return;}
        v->feedback=*p;v->feedback_at=now;v->feedback_ready=true;VPD_DO(++g_vpd_bridge.eligible);
    }
}
bool vbl_mode(vbl_t *v,uint8_t source,uint32_t now)
{
    vbl_tick(v,now);
    if(!v->central_available || !v->have_status || (uint32_t)(now-v->status_at)>=ICR_TIMEOUT_MS || v->mode_seq==UINT32_MAX ||
       (source!=0 && source!=ICR_HAND && source!=ICR_VOICE))return false;
    VPD_DO(vpd_cause(VPD_MODE,now,source));vbl_reset(v);v->stop_pending=false;
    v->pending=(icr_packet_t){.type=ICR_MODE,.source=ICR_BRIDGE,.bridge=v->bridge,
        .session=v->status.session,.beacon=v->status.beacon,.seq=++v->mode_seq,.command=source};
    v->queued=true;v->queued_at=now;return true;
}
static bool source(vbl_t *v,const vudp_request_t *r)
{
    if(strcmp(r->token,v->token) || r->elapsed>VBL_ELAPSED_MAX || r->elapsed<v->last_elapsed)return false;
    /* floor(E/1.01)-2 cannot be later than real generation under clock contract. */
    uint32_t lower=v->arm_at+(r->elapsed*1000u)/1010u-VBL_CLOCK_MARGIN_MS;
    int32_t age=(int32_t)(v->now-lower);
    if(age<0 || (uint32_t)age>=VBL_SOURCE_MS)return false;
    v->last_elapsed=r->elapsed;v->source_at=lower;v->source_valid=true;return true;
}
size_t vbl_receive(void *context,const void *raw,size_t n,vudp_peer_t peer,uint32_t now,char *out,size_t cap)
{
    vbl_t *v=context;vudp_request_t r={0};const char *error="BAD_PACKET";
    unsigned decoded=vudp_decode(raw,n,&r);++v->protocol.received;
    if(!decoded)return 0;
    vbl_tick(v,now);
    if(decoded!=2){
        if(v->protocol.bound && same_peer(peer,v->protocol.peer) && !strcmp(r.session,v->protocol.session) &&
           r.request>v->protocol.watermark)retire(v);
        goto reject;
    }
    if(!r.voice){error="WRONG_SOURCE";goto reject;}
    if(r.type==VUDP_QUERY || r.type==VUDP_MODE){
        if(!v->central_available || !v->have_status || (uint32_t)(now-v->status_at)>=ICR_BEACON_MS)
            return control_response(&r,NULL,"CENTRAL_STALE",out,cap);
        if(r.type==VUDP_QUERY && v->phase==VBL_ACTIVE && v->status.session==v->epoch &&
           v->status.state==ICR_RUNNING && !v->status.intent){
            /* Current central epoch/STATUS plus actual START-confirmed VOICE
             * selection. Read-only, no UART contention or authority/health refresh. */
            icr_packet_t live={.flags=ICR_R_STATUS,.session=v->status.session,.beacon=v->status.beacon,
                .command=ICR_VOICE,.state=ICR_RUNNING,.age=ICR_Q_AUTHORITY};
            return control_response(&r,&live,"OK",out,cap);
        }
        if(v->phase!=VBL_IDLE || v->protocol.bound || v->queued || v->awaiting || v->ready_reply)
            return control_response(&r,NULL,"BUSY",out,cap);
#if HAND_MODE_TRIPLE_CLICK
        if(v->control_lock)return control_response(&r,NULL,"MODE_PENDING",out,cap);
#endif
        if(v->connection==UINT64_MAX || (r.type==VUDP_MODE && v->mode_seq==UINT32_MAX))
            return control_response(&r,NULL,"EXHAUSTED",out,cap);
        ++v->connection; /* Unique RPC correlation across query/wire and MODE sequence domains. */
        exclusive(v,&r,peer,r.type==VUDP_QUERY?ICR_V_QUERY:r.command==ICR_HAND?ICR_V_MODE_HAND:ICR_V_MODE_VOICE);
        v->pending.session=v->status.session;v->pending.beacon=v->status.beacon;
        if(r.type==VUDP_MODE)v->pending.seq=++v->mode_seq;
        v->app_control=true;return 0;
    }
    if(r.type==VUDP_STOP){
        VPD_DO(vpd_cause(VPD_STOP,now,0));vbl_reset(v);exclusive(v,&r,peer,ICR_V_STOP);return 0;
    }
    /* Receive STOP even while UART is recovering. Never grant/revive movement
     * from UDP merely because the socket remains open for terminal feedback. */
    if(!v->central_available && r.type!=VUDP_KEEP){error="CENTRAL_UNAVAILABLE";goto reject;}
#if HAND_MODE_TRIPLE_CLICK
    if(v->control_lock){error="MODE_PENDING";goto reject;}
#endif
    if(r.version!=2){error="VERSION";goto reject;}
    if(r.type==VUDP_OPEN){
        if(v->protocol.bound || v->queued || v->awaiting || v->ready_reply){error="BUSY";goto reject;}
        if(r.request!=1){error="ARM_REQUEST_MUST_BE_ONE";goto reject;}
        for(unsigned i=0;i<VUDP_HISTORY;++i)if(!strcmp(r.session,v->protocol.retired[i])){error="STALE_SESSION";goto reject;}
        if(v->mode!=ICR_VOICE){error="WRONG_MODE";goto reject;}
        if(!v->have_status || (uint32_t)(now-v->status_at)>=ICR_TIMEOUT_MS){error="NO_CONTEXT";goto reject;}
        if(v->connection==UINT64_MAX || v->wire_seq==UINT32_MAX){error="EXHAUSTED";goto reject;}
        ++v->connection;v->protocol.bound=true;v->protocol.peer=peer;memcpy(v->protocol.session,r.session,33);
        v->protocol.watermark=r.request;v->phase=VBL_ARMING;
        exclusive(v,&r,peer,ICR_V_OPEN);return 0;
    }
    if(r.type==VUDP_KEEP && !v->protocol.bound &&
       (v->queued || v->awaiting || v->ready_reply) && same_peer(peer,v->peer) &&
       !strcmp(r.session,v->request.session))return 0; /* Terminal in flight, never renew. */
    if(!v->protocol.bound || strcmp(v->protocol.session,r.session)){error="STALE_SESSION";goto reject;}
    if(!same_peer(peer,v->protocol.peer)){error="PEER_MISMATCH";goto reject;}
    if(r.request<=v->protocol.watermark){
        if(r.type==VUDP_KEEP)return 0; /* One-way duplicate/reorder: discard, no age renewal. */
        error="STALE_REQUEST";goto reject;
    }
    if(r.type==VUDP_CLOSE){VPD_DO(vpd_cause(VPD_CLOSE,now,0));vbl_reset(v);exclusive(v,&r,peer,ICR_V_CLOSE);return 0;}
    if(r.type==VUDP_START){
        if(v->phase!=VBL_ARMED || v->queued || v->awaiting || v->ready_reply){error="ARM_CONSUMED";goto reject;}
    }else if(r.type==VUDP_KEEP){
        if(v->phase!=VBL_ACTIVE || r.active!=v->active){error="STALE_ACTIVE";goto reject;}
    }else goto reject;
    if(!source(v,&r)){error="SOURCE_AGE";retire(v);goto reject;}
    v->protocol.watermark=r.request;
    if(r.type==VUDP_START){
        v->active=r.request;v->command=(uint8_t)r.command;v->phase=VBL_STARTING;
        exclusive(v,&r,peer,ICR_V_START);
    }
    return 0; /* Heartbeat updates only source cache; no per-heartbeat ACK/grant. */
reject:
    ++v->protocol.rejected;
    return response(&r,v->mode,"REJECTED",error,0,"",0,0,0,out,cap);
}
bool vbl_take(vbl_t *v,uint32_t now,icr_packet_t *out)
{
    vbl_tick(v,now); /* Recheck immediately before EVERY UART publication. */
    if(v->stop_pending){v->stop_pending=false;*out=(icr_packet_t){.type=ICR_STOP,.source=ICR_BRIDGE,.bridge=v->bridge};return true;}
    if(v->queued){
        v->queued=false;v->awaiting=true;v->sent_at=now;*out=v->pending;return true;
    }
    if(v->awaiting || (v->phase!=VBL_ARMED && v->phase!=VBL_ACTIVE) ||
       (uint32_t)(now-v->publisher_at)<VBL_PUBLISH_MS)return false;
    if(!v->have_status || v->status.session!=v->epoch || (uint32_t)(now-v->status_at)>=ICR_BEACON_MS){VPD_DO(vpd_cause(VPD_STATUS_CONTEXT,now,now-v->status_at));retire(v);return false;}
    uint32_t serial=next_wire(v);if(!serial)return false;
    *out=(icr_packet_t){.type=ICR_VOICE_REQUEST,.source=ICR_VOICE,.bridge=v->bridge,.hand=v->connection,
        .session=v->status.session,.beacon=v->status.beacon,.seq=serial,
        .flags=v->phase==VBL_ARMED?ICR_V_OPEN:ICR_V_KEEP,
        .intent=v->phase==VBL_ACTIVE?v->wire_active:0,.command=v->phase==VBL_ACTIVE?v->command:0};
    v->report_seq=serial;v->publisher_at=now;return true;
}
static void save_reply(vbl_t *v,const vudp_request_t *request,vudp_peer_t peer,const icr_packet_t *result)
{v->reply_request=*request;v->reply_peer=peer;v->result=*result;v->ready_reply=true;}
void vbl_result(vbl_t *v,const icr_packet_t *p)
{
    if(p->type!=ICR_RESULT || p->source!=ICR_STM32 || p->bridge!=v->bridge)return;
    if(v->awaiting && p->seq==v->pending.seq && p->hand==v->pending.hand &&
       (v->pending.type==ICR_MODE || p->intent==v->pending.intent)){
        if(v->app_control){
            v->awaiting=v->app_control=false;
            if(p->flags==ICR_R_STATUS || p->flags==ICR_R_MODE)v->mode=p->command;
            save_reply(v,&v->request,v->peer,p);return;
        }
        vudp_request_t request=v->request;vudp_peer_t peer=v->peer;v->awaiting=false;v->mode=p->command;
#if HAND_MODE_TRIPLE_CLICK
        if(v->internal_stop){v->internal_stop=false;return;}
#endif
        if(v->pending.type==ICR_MODE)return;
        if(v->phase==VBL_ARMING && p->flags==ICR_R_AUTHORIZED && p->command==ICR_VOICE && p->state==ICR_READY && p->session==v->pending.session){
            v->phase=VBL_ARMED;v->epoch=p->session;v->arm_at=v->now;v->last_elapsed=0;v->publisher_at=v->now;
            (void)snprintf(v->token,sizeof v->token,"%016llx%016llx",(unsigned long long)v->bridge,(unsigned long long)v->connection);
        }else if(v->phase==VBL_STARTING && p->flags==ICR_R_ACCEPTED && p->command==ICR_VOICE && p->state==ICR_RUNNING && p->session==v->epoch && v->source_valid){
            v->phase=VBL_ACTIVE;v->publisher_at=v->now-VBL_PUBLISH_MS;
        }else{
            /* No stale success can revive a canceled transaction/session. */
            if(p->flags==ICR_R_AUTHORIZED || p->flags==ICR_R_ACCEPTED || p->flags==ICR_R_CONTINUING){vbl_reset(v);return;}
            vbl_reset(v);
        }
        save_reply(v,&request,peer,p);return;
    }
    /* Reports never gate publishing. Only a current terminal report can retire. */
    if(v->protocol.bound && p->hand==v->connection && p->seq==v->report_seq &&
       (v->phase==VBL_ACTIVE || v->phase==VBL_ARMED) &&
       p->flags!=ICR_R_AUTHORIZED && p->flags!=ICR_R_CONTINUING){
        vudp_request_t request={.version=2,.voice=true,.type=VUDP_KEEP,.request=v->protocol.watermark};
        memcpy(request.session,v->protocol.session,33);vudp_peer_t peer=v->protocol.peer;
        vbl_reset(v);save_reply(v,&request,peer,p);
    }
}
size_t vbl_reply(void *context,vudp_peer_t *peer,char *out,size_t cap)
{
    vbl_t *v=context;const char *authority="REJECTED",*reason="CENTRAL_REJECTED";
    if(v->ready_reply){
        v->ready_reply=false;*peer=v->reply_peer;uint8_t code=v->result.flags;
        if(v->reply_request.type==VUDP_QUERY || v->reply_request.type==VUDP_MODE)
            return control_response(&v->reply_request,&v->result,"CENTRAL_REJECTED_OR_TIMEOUT",out,cap);
        switch(code){
        case ICR_R_AUTHORIZED:authority="AUTHORIZED";reason="OK";break;
        case ICR_R_ACCEPTED:authority="ACCEPTED";reason="OK";break;
        case ICR_R_STOPPED:authority="STOPPED";reason="OK";break;
        case ICR_R_CLOSED:authority="CLOSED";reason="OK";break;
        case ICR_R_COMPLETED:authority="COMPLETED";reason="TURN_COMPLETED";break;
        case ICR_R_LIMIT:authority="LIMIT";reason="RUN_LIMIT";break;
        case ICR_R_REVOKED:authority="REVOKED";reason="AUTHORITY_REVOKED";break;
        case ICR_R_FAULT:authority="FAULT";reason="CENTRAL_FAULT";break;
        default:break;
        }
        bool success=code==ICR_R_AUTHORIZED || code==ICR_R_ACCEPTED;
        size_t n=response(&v->reply_request,v->result.command,authority,reason,code==ICR_R_ACCEPTED?v->active:0,
            success?v->token:"",v->result.session,success?(uint32_t)(v->now-v->arm_at):0,v->result.beacon,out,cap);
        if(!n)vbl_reset(v);
        return n;
    }
    if(!v->feedback_ready || v->phase!=VBL_ACTIVE || !v->source_valid)return 0;
    v->feedback_ready=false;*peer=v->protocol.peer;VPD_DO(vpd_selected(v->feedback.beacon,v->now));
    vudp_request_t request={.version=2,.voice=true,.request=v->protocol.watermark};memcpy(request.session,v->protocol.session,33);
    return response(&request,v->mode,"CONTINUING","CENTRAL_STATUS",v->active,v->token,v->epoch,
        (uint32_t)(v->feedback_at-v->arm_at),v->feedback.beacon,out,cap);
}
