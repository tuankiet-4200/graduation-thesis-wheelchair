/* B-Lite uses the existing codec, UART owner and B2 backend. Legacy stays intact. */
#if !defined(ICR_LITE) || !ICR_LITE || (defined(STM32F407xx) && !STM32_ICR_RUNTIME)
typedef int icr_lite_not_selected_t;
#else
#include "icr.h"

/* Keep the original deadline through a revoke; a new epoch is not fresh input. */
static void save_proof(icr_runtime_t *r)
{
    if(r->have_rx && !r->comm_hold) {
        r->comm_hold=true;r->comm_saved_rx=true;
        r->comm_rx=r->last_rx;r->comm_beacon=r->beacon;
    }
}
static void revoke(icr_runtime_t *r)
{
    save_proof(r);
    if(r->voice_active && r->voice_outcome==ICR_R_CONTINUING)
        r->voice_outcome=r->fault?ICR_R_FAULT:ICR_R_REVOKED;
    r->authorized=false;r->command=0;r->released=false;r->have_seq=false;r->have_rx=false;
    r->intent=0;r->floor=0;r->output_inhibited=true;
    r->source_released=false;r->input_seen=r->input_released=false;
#if ICR_HAND_INTERACTIVE_V2
    r->hand_control=false;r->hand_neutral=false;
#endif
    if(!r->session || r->session==UINT64_MAX) {r->session=0;r->fault=ICR_EXHAUSTED;}
    else ++r->session;
    r->state=r->fault?ICR_FAULT:ICR_IDLE;
    if(r->fault)r->comm_hold=false;
}
void icr_init(icr_runtime_t *r,uint64_t seed)
{
    *r=(icr_runtime_t){.session=seed,.selected=ICR_HAND,.output_inhibited=true};
    if(!seed || seed==UINT64_MAX)icr_fault(r,ICR_EXHAUSTED);
}
void icr_fault(icr_runtime_t *r,uint8_t reason)
{
    if(!r->fault){
        r->fault=reason?reason:ICR_TRANSPORT;
        if(r->fault==ICR_TRANSPORT)++r->comm_hard;
        revoke(r);
    }
}
static void comm_interrupt(icr_runtime_t *r,uint32_t now,uint32_t cause)
{
    if(r->fault)return; /* No automatic clearing/downgrade of any hard latch. */
    if(!r->comm_incident){
#if ICR_HAND_INTERACTIVE_V2
        r->comm_cause=cause;r->comm_at=now;
        r->comm_rx_age=r->have_rx?now-r->last_rx:(r->comm_saved_rx?now-r->comm_rx:UINT32_MAX);
        r->comm_beacon_age=r->have_rx?now-r->beacon:(r->comm_saved_rx?now-r->comm_beacon:UINT32_MAX);
#else
        (void)cause;
#endif
        ++r->comm_soft;r->comm_incident=true;
        /* STOP/reboot/K0 may already have retired the authority/session. Do
         * not retire that unused session again just because its old proof expires. */
        bool retired=r->comm_hold && !r->have_rx && !r->authorized && !r->intent && !r->released;
        if(!retired)revoke(r);
        if(!r->comm_hold){r->comm_hold=true;r->comm_saved_rx=false;r->comm_since=now;}
    }
    r->authorized=false;r->command=0;r->intent=0;r->released=false;
    r->source_released=false;r->output_inhibited=true;
    r->state=r->fault?ICR_FAULT:ICR_IDLE;
}
void icr_comm_interrupt(icr_runtime_t *r,uint32_t now){comm_interrupt(r,now,0);}
#if ICR_HAND_INTERACTIVE_V2
void icr_comm_observe(icr_runtime_t *r,uint32_t now,uint32_t cause){comm_interrupt(r,now,cause);}
#endif
void icr_tick(icr_runtime_t *r,uint32_t now)
{
    r->output_inhibited=true;
    bool expired=r->have_rx && ((uint32_t)(now-r->last_rx)>=ICR_TIMEOUT_MS || (uint32_t)(now-r->beacon)>=ICR_DEADLINE_MS);
    if(r->comm_hold)expired=expired || (r->comm_saved_rx?
        ((uint32_t)(now-r->comm_rx)>=ICR_TIMEOUT_MS || (uint32_t)(now-r->comm_beacon)>=ICR_DEADLINE_MS):
        (uint32_t)(now-r->comm_since)>=ICR_TIMEOUT_MS);
    if(expired)comm_interrupt(r,now,1); /* Source proof expiry, not a physical diagnosis. */
    if(r->fault || r->state!=ICR_RUNNING || (r->selected!=ICR_HAND && r->selected!=ICR_VOICE)){r->authorized=false;r->command=0;}
}
bool icr_parse_recoverable(int result)
{return result==ICR_PARSE_COBS || result==ICR_PARSE_LENGTH || result==ICR_PARSE_CRC || result==ICR_PARSE_PARTIAL;}
void icr_frame_error(icr_runtime_t *r,int result,uint32_t now)
{
    icr_tick(r,now);if(r->fault)return;
    if(!icr_parse_recoverable(result)){icr_fault(r,ICR_TRANSPORT);return;}
    comm_interrupt(r,now,5); /* Validated recoverable parser classification. */
}
void icr_stop_local(icr_runtime_t *r)
{
    ++r->stops;
    if(r->authorized || r->intent || r->released || r->state==ICR_RUNNING)revoke(r);
}
void icr_mode(icr_runtime_t *r,uint8_t source)
{if((source==0 || source==ICR_HAND || source==ICR_VOICE) && source!=r->selected){revoke(r);r->selected=source;}}
void icr_voice_end(icr_runtime_t *r,uint8_t outcome)
{
    if(r->selected==ICR_VOICE && r->voice_active && r->voice_outcome==ICR_R_CONTINUING)
        r->voice_outcome=outcome;
}
#if ICR_HAND_INTERACTIVE_V2
static void hand_pause(icr_runtime_t *r)
{
    if(r->authorized)++r->stops;
    r->authorized=false;r->command=0;r->output_inhibited=true;r->state=ICR_READY;
    /* Keep session/sequence/freshness and the consumed intent watermark. */
}
bool icr_hand_complete(icr_runtime_t *r)
{
    if(r->selected!=ICR_HAND || !r->hand_control || !r->authorized || r->fault)return false;
    hand_pause(r);r->hand_neutral=false;return true;
}
#endif
static bool mode_released(const icr_runtime_t *r,uint64_t bridge,uint32_t now)
{
    return r->input_seen && r->input_released && r->input_bridge==bridge &&
        (uint32_t)(now-r->input_rx)<ICR_TIMEOUT_MS &&
        (uint32_t)(now-r->input_beacon)<ICR_BEACON_MS;
}
static icr_packet_t voice_receive(icr_runtime_t *r,const icr_packet_t *p,bool stationary,bool recovery_hand,uint32_t now)
{
    icr_tick(r,now);
    uint8_t outcome=ICR_R_REJECTED,raw[ICR_RAW_SIZE];
    if(!p || !icr_encode(p,raw))return (icr_packet_t){0};
    if(p->type==ICR_MODE){
        if(p->session==r->session && (uint32_t)(now-p->beacon)<=ICR_BEACON_MS &&
           (r->mode_bridge!=p->bridge || p->seq>r->mode_seq) &&
           ((p->command==0) || /* Existing restrictive OFF may revoke even held/active. */
            (stationary && r->output_inhibited && !r->authorized && !r->intent && !r->fault &&
             !(r->selected==ICR_VOICE && r->released && r->voice_outcome==ICR_R_AUTHORIZED) && mode_released(r,p->bridge,now)) ||
            (recovery_hand && r->fault && p->command==ICR_HAND))){
            r->mode_bridge=p->bridge;r->mode_seq=p->seq;r->bridge=p->bridge;
            /* Restrictive even when physical settling prevents selection. */
            revoke(r);
            if((stationary && !r->fault) ||
               (recovery_hand && r->fault && p->command==ICR_HAND)){
                r->selected=p->command;outcome=ICR_R_MODE;
            }
        }
    }else if(p->type==ICR_VOICE_REQUEST){
        bool query_context=p->session==r->session && (uint32_t)(now-p->beacon)<=ICR_BEACON_MS;
        bool arm_authority=r->selected==ICR_VOICE && r->released && r->have_rx &&
                           r->voice_outcome==ICR_R_AUTHORIZED;
        bool released_hand=mode_released(r,p->bridge,now);
        if(p->flags==ICR_V_QUERY && query_context){
            /* Read-only: no accepted/seq/proof/epoch/authority mutation. */
            uint16_t bits=(uint16_t)((stationary?ICR_Q_STATIONARY:0u)|
                (stationary && r->output_inhibited && !r->authorized && !r->intent?ICR_Q_OUTPUT_OFF:0u)|
                (r->authorized || arm_authority?ICR_Q_AUTHORITY:0u)|
                (r->fault?ICR_Q_FAULT:0u)|(released_hand?ICR_Q_HAND_RELEASED:0u));
            return (icr_packet_t){.type=ICR_RESULT,.source=ICR_STM32,.flags=ICR_R_STATUS,
                .session=r->session,.bridge=p->bridge,.hand=p->hand,.seq=p->seq,
                .beacon=now,.command=r->selected,.state=r->state,.age=bits};
        }else if((p->flags==ICR_V_MODE_HAND || p->flags==ICR_V_MODE_VOICE) && query_context &&
                  stationary && !r->authorized && !arm_authority && !r->intent && !r->fault &&
                  r->output_inhibited && released_hand){
            /* Same actual MODE gate/revocation/replay policy as physical control. */
            icr_packet_t mode={.type=ICR_MODE,.source=ICR_BRIDGE,.bridge=p->bridge,
                .session=p->session,.seq=p->seq,.beacon=p->beacon,
                .command=p->flags==ICR_V_MODE_HAND?ICR_HAND:ICR_VOICE};
            icr_packet_t reply=voice_receive(r,&mode,stationary,false,now);
            reply.hand=p->hand;return reply;
        }else if(p->flags==ICR_V_STOP || p->flags==ICR_V_CLOSE){
            icr_voice_end(r,p->flags==ICR_V_STOP?ICR_R_STOPPED:ICR_R_CLOSED);
            icr_stop_local(r);outcome=p->flags==ICR_V_STOP?ICR_R_STOPPED:ICR_R_CLOSED;
        }else if(p->flags==ICR_V_KEEP && p->hand==r->voice &&
                 p->intent==r->voice_active && p->seq>r->voice_seq &&
                 r->voice_outcome!=ICR_R_CONTINUING){
            /* Read terminal only: no source freshness/authority update. */
            r->voice_seq=p->seq;outcome=r->voice_outcome;
        }else if(r->selected==ICR_VOICE && !r->fault && p->session==r->session &&
                 (uint32_t)(now-p->beacon)<=ICR_BEACON_MS &&
                 (!r->bridge || p->bridge==r->bridge)){
            if(p->flags==ICR_V_OPEN && stationary && !r->authorized && !r->intent &&
               (p->hand!=r->voice || p->seq>r->voice_seq)){
                r->voice=p->hand;r->voice_active=0;r->voice_outcome=ICR_R_AUTHORIZED;
                r->released=true;r->source_released=true;r->state=ICR_READY;
                outcome=ICR_R_AUTHORIZED;
            }else if(p->hand==r->voice && p->seq>r->voice_seq){
                if(p->flags==ICR_V_START && stationary && r->released &&
                   r->state==ICR_READY && !r->voice_active && p->intent==p->seq){
                    r->voice_active=p->intent;r->voice_outcome=ICR_R_CONTINUING;
                    r->intent=r->floor=p->intent;r->command=p->command;
                    r->source_released=false;r->authorized=true;r->state=ICR_RUNNING;
                    ++r->starts;outcome=ICR_R_ACCEPTED;
                }else if(p->flags==ICR_V_KEEP && r->authorized && r->state==ICR_RUNNING &&
                         p->intent==r->voice_active && p->command==r->command){
                    outcome=ICR_R_CONTINUING;
                }
            }
            if(outcome==ICR_R_AUTHORIZED || outcome==ICR_R_ACCEPTED || outcome==ICR_R_CONTINUING){
                r->bridge=p->bridge;r->voice_seq=r->seq=p->seq;r->have_seq=true;
                r->last_rx=now;r->beacon=p->beacon;r->have_rx=true;++r->accepted;
                if(r->comm_hold){r->comm_hold=false;++r->comm_resyncs;}
                r->comm_incident=false;r->comm_saved_rx=false;
            }
        }
        if(outcome==ICR_R_REJECTED && r->fault)outcome=ICR_R_FAULT;
    }
    if(outcome==ICR_R_REJECTED)++r->rejected;
    return (icr_packet_t){.type=ICR_RESULT,.source=ICR_STM32,.flags=outcome,
        .session=r->session,.bridge=p->bridge,.hand=p->hand,.seq=p->seq,
        .intent=(p->flags==ICR_V_START)?p->seq:p->intent,.beacon=now,
        .command=r->selected,.state=r->state};
}
icr_packet_t icr_voice_receive(icr_runtime_t *r,const icr_packet_t *p,bool stationary,uint32_t now)
{return voice_receive(r,p,stationary,false,now);}
icr_packet_t icr_recovery_mode_hand(icr_runtime_t *r,const icr_packet_t *p,bool off_stationary,uint32_t now)
{
    /* No effect on normal mode/ARM gates; recovery proof only selects HAND in
     * an existing fault. All session/beacon/sequence/schema checks stay shared. */
    bool recovery=off_stationary && r->fault && p && p->type==ICR_MODE && p->command==ICR_HAND;
    return voice_receive(r,p,false,recovery,now);
}
bool icr_receive(icr_runtime_t *r,const icr_packet_t *p,uint32_t now)
{
    icr_tick(r,now);
    uint8_t raw[ICR_RAW_SIZE];
    if(!p || !icr_encode(p,raw)){++r->rejected;return false;}
    if(p->type==ICR_STOP){icr_stop_local(r);return true;}
    if(p->type==ICR_LINK_FAULT){icr_fault(r,ICR_TRANSPORT);return true;}
    /* HELLO is diagnostic/liveness, never a required binding or an authority. */
    if(p->type==ICR_HELLO)return true;
    if(p->type==ICR_COMMAND && p->source==ICR_HAND && (p->flags&ICR_INPUT_VALID)){
        if(!p->hand || !p->bridge || p->session!=r->session || !p->session ||
           (uint32_t)(now-p->beacon)>ICR_BEACON_MS){++r->rejected;return false;}
        if(r->input_seen && (r->input_hand!=p->hand || r->input_bridge!=p->bridge)){
            /* Input identity is separate from motion binding. An idle peer
             * reboot retires the epoch, never grants motion. Inactive HAND
             * cannot retire an owned VOICE session. */
            bool voice_owned=r->selected==ICR_VOICE && (r->authorized || r->intent ||
                (r->released && r->voice_outcome==ICR_R_AUTHORIZED));
            if(!voice_owned)revoke(r);
            ++r->rejected;return false;
        }
        if(r->input_seen && p->seq<=r->input_seq){++r->rejected;return false;}
        r->input_seen=true;r->input_hand=p->hand;r->input_bridge=p->bridge;r->input_seq=p->seq;
        r->input_rx=now;r->input_beacon=p->beacon;r->input_released=!(p->flags&ICR_INPUT_HELD);
        if(!(p->flags&(ICR_VALID|ICR_ENABLE|ICR_PRESS)) && !p->intent && !p->command)return true;
    }
    if(p->type!=ICR_COMMAND || p->source!=ICR_HAND || r->selected!=ICR_HAND || !p->hand || !p->bridge ||
       !p->session || p->session!=r->session || (uint32_t)(now-p->beacon)>ICR_BEACON_MS){++r->rejected;return false;}
    if((r->bridge && p->bridge!=r->bridge) || (r->hand && p->hand!=r->hand)){
        /* A peer reboot retires the old epoch before any new command. The
         * gateway and publisher continue throughout; no HELLO/ACK chain. */
        revoke(r);r->bridge=p->bridge;r->hand=p->hand;return false;
    }
    if(r->have_seq && p->seq<=r->seq){++r->rejected;return false;}
    r->bridge=p->bridge;r->hand=p->hand;r->seq=p->seq;r->have_seq=true;
    r->last_rx=now;r->beacon=p->beacon;r->have_rx=true;++r->accepted;
    r->source_released=(p->flags&ICR_VALID) && !(p->flags&ICR_PRESS) && !p->command;
    if(r->comm_hold){r->comm_hold=false;++r->comm_resyncs;}
    r->comm_incident=false;r->comm_saved_rx=false;
#if ICR_HAND_INTERACTIVE_V2
    /* A fresh publisher transition is restrictive, never a Neutral proof or
     * permission. A true input failure/release publishes global STOP instead.
     * Keep an already established Neutral only before its first direction. */
    /* Released-input metadata is orthogonal to the existing held restriction.
     * It cannot turn a real dwell/transitional PRESS into an invalid release. */
    if((p->flags&(ICR_VALID|ICR_ENABLE|ICR_PRESS))==ICR_PRESS &&
       p->intent && r->hand_control && p->intent==r->intent) {
        hand_pause(r);return true;
    }
#endif
    if(!(p->flags&ICR_VALID)){
        if(r->authorized || r->floor || (r->intent && p->intent!=r->intent))revoke(r);
        else if(!r->intent){r->released=false;if(!r->fault)r->state=ICR_IDLE;}
        return true;
    }
    if(!(p->flags&ICR_ENABLE)){
        if(r->authorized || r->intent){revoke(r);return true;}
        if(r->source_released){r->released=true;if(!r->fault)r->state=ICR_READY;}return true;
    }
    if(r->fault){r->released=false;return false;}
#if ICR_HAND_INTERACTIVE_V2
    if(!r->released || !p->intent)return false;
    if(p->intent<r->floor){hand_pause(r);r->hand_neutral=false;return false;}
    if(!p->command) {
        if(r->hand_control && p->intent==r->intent && r->hand_neutral)return true;
        /* Every valid Neutral after movement carries a new, single-use intent.
         * A delayed old Neutral cannot rearm a completed/consumed intent. */
        if(p->intent<=r->floor){hand_pause(r);return false;}
        hand_pause(r);r->intent=p->intent;r->floor=p->intent;
        r->hand_control=true;r->hand_neutral=true;return true;
    }
    if(!r->hand_control || p->intent!=r->intent){hand_pause(r);r->hand_neutral=false;return false;}
    if(r->authorized && p->command!=r->command){hand_pause(r);r->hand_neutral=false;return false;}
    if(!r->authorized) {
        if(!r->hand_neutral)return false;
        ++r->starts;r->hand_neutral=false;
    }
    r->command=p->command;r->authorized=true;r->state=ICR_RUNNING;return true;
#else
    if(!r->released || !p->intent || p->intent<r->floor)return false;
    if(r->intent && p->intent!=r->intent){revoke(r);return false;}
    if(!r->intent){if(p->intent<=r->floor)return false;r->intent=p->intent;}
    if(!p->command){if(r->authorized)revoke(r);return true;}
    if(!r->authorized)++r->starts;
    r->floor=p->intent;r->command=p->command;r->authorized=true;r->state=ICR_RUNNING;return true;
#endif
}
bool icr_recover(icr_runtime_t *r,bool press,bool transport_ok,uint32_t now)
{
    icr_tick(r,now);
    if(!press || !transport_ok || !r->fault || r->fault==ICR_EXHAUSTED || !r->released || !r->source_released || !r->have_rx ||
       (uint32_t)(now-r->last_rx)>ICR_SAMPLE_MS || (uint32_t)(now-r->beacon)>ICR_BEACON_MS)return false;
    r->fault=ICR_OK;revoke(r);return true;
}
icr_packet_t icr_status(const icr_runtime_t *r,uint32_t now)
{return (icr_packet_t){.type=ICR_STATUS,.source=ICR_STM32,.session=r->session,.bridge=r->bridge,.hand=r->hand,.beacon=now,.state=r->state,.intent=r->fault,.command=r->command};}

static void hand_revoke(icr_hand_t *h)
{
    if(h->active)h->stop_pending=true;
    h->active=false;h->moved=false;h->qualified=false;h->command=0;mb_reset(&h->button);
#if ICR_HAND_INTERACTIVE_V2
    h->transitioning=false;h->restrict_pending=false;h->need_neutral=false;
#endif
}
void icr_hand_init(icr_hand_t *h,uint64_t id)
{*h=(icr_hand_t){.id=id};mb_reset(&h->button);}
void icr_hand_status(icr_hand_t *h,const icr_packet_t *p,uint32_t now)
{
    uint8_t raw[ICR_RAW_SIZE];
    if(!p || !icr_encode(p,raw) || p->type!=ICR_STATUS || !p->session || !p->bridge)return;
    if(p->session!=h->context.session || p->bridge!=h->context.bridge){
        hand_revoke(h);h->seq=0;h->intent=0;h->stop_pending=false;
    }
    /* Hand does not wait for its identity echo or for motor/fault permission. */
    h->context=*p;h->last_status=now;h->connected=true;
}
void icr_hand_input(icr_hand_t *h,bool high,bool valid,bool transition,uint8_t command,uint32_t acquired,uint32_t now)
{
    bool fresh=valid && command<=4 && (uint32_t)(now-acquired)<=ICR_SAMPLE_MS;
    h->raw_high=high;
    bool waiting=transition && !valid && (uint32_t)(now-acquired)<=ICR_SAMPLE_MS;
    if(!h->context.session || (uint32_t)(now-h->last_status)>=ICR_TIMEOUT_MS){hand_revoke(h);h->connected=false;}
    mb_event_t edge=mb_poll(&h->button,high,now);
    if(!h->connected){hand_revoke(h);h->reason=ICR_H_WAIT_LINK;return;}
    if(edge.released){hand_revoke(h);h->reason=ICR_H_NEED_RELEASE;return;}
    if(!fresh){
#if ICR_HAND_INTERACTIVE_V2
        if(waiting && h->active && !high) {
            if(!h->transitioning)h->restrict_pending=true;
            if(h->moved)h->need_neutral=true;
            h->transitioning=true;h->reason=ICR_H_WAIT_DIRECTION;return;
        }
#else
        if(waiting && h->active && !h->moved && !high){h->command=0;h->reason=ICR_H_WAIT_DIRECTION;return;}
#endif
        if(waiting && !h->active && !edge.pressed){h->qualified=false;h->reason=ICR_H_NEED_NEUTRAL;return;}
        hand_revoke(h);h->reason=ICR_H_INPUT_INVALID;return;
    }
    if(high && h->button.state==MB_RELEASED && !command)h->qualified=true;
    if(edge.pressed){
        if(!h->qualified || command || h->intent==UINT32_MAX){hand_revoke(h);h->reason=ICR_H_NEED_NEUTRAL;return;}
        ++h->intent;h->active=true;h->moved=false;h->qualified=false;
#if ICR_HAND_INTERACTIVE_V2
        h->restrict_pending=true; /* Publish the actual press-in-Neutral proof now. */
#endif
    }
#if ICR_HAND_INTERACTIVE_V2
    h->transitioning=false;
    if(h->active) {
        if(!command && h->moved) {
            if(h->intent==UINT32_MAX){hand_revoke(h);h->reason=ICR_H_NEED_RELEASE;return;}
            ++h->intent;h->moved=false;h->restrict_pending=true;h->need_neutral=false;
        } else if(command && h->moved && command!=h->command) {
            if(!h->need_neutral)h->restrict_pending=true;
            h->need_neutral=true;h->reason=ICR_H_NEED_NEUTRAL;return;
        }
        if(command && h->need_neutral){h->reason=ICR_H_NEED_NEUTRAL;return;}
        h->command=command;if(command)h->moved=true;
    }
#else
    if(h->active){if(!command && h->moved){hand_revoke(h);h->reason=ICR_H_NEED_RELEASE;return;}h->command=command;if(command)h->moved=true;}
#endif
    else h->command=0;
    h->reason=h->active?(h->moved?ICR_H_ACTIVE:ICR_H_WAIT_DIRECTION):
        (h->button.state!=MB_RELEASED?ICR_H_NEED_RELEASE:(command?ICR_H_NEED_NEUTRAL:ICR_H_WAIT_PRESS));
}
bool icr_hand_take(icr_hand_t *h,uint32_t now,uint32_t acquired,bool valid,icr_packet_t *out)
{
    if(!h || !out || !h->id)return false;
    if(h->sent && (uint32_t)(now-h->last_publish)<ICR_PERIOD_MS && !h->stop_pending
#if ICR_HAND_INTERACTIVE_V2
       && !h->restrict_pending
#endif
    )return false;
#if ICR_HAND_INTERACTIVE_V2
    h->restrict_pending=false;
#endif
    h->last_publish=now;h->sent=true;
    if(h->stop_pending || h->seq==UINT32_MAX){
        *out=(icr_packet_t){.type=ICR_STOP,.source=ICR_HAND};hand_revoke(h);h->stop_pending=false;return true;
    }
    bool fresh=valid && (uint32_t)(now-acquired)<=ICR_SAMPLE_MS;
#if ICR_HAND_INTERACTIVE_V2
    /* Restriction is not a fabricated Neutral or a cached directional permit. */
    if(h->need_neutral)fresh=false;
#endif
    *out=(icr_packet_t){.type=ICR_COMMAND,.source=ICR_HAND,.hand=h->id,.bridge=h->context.bridge,
        .session=h->context.session,.seq=++h->seq,.intent=h->active?h->intent:0,
        .beacon=h->context.beacon,.age=fresh?(uint16_t)(now-acquired):0,.flags=fresh?ICR_VALID:0};
    /* In wire3 flag value4 also denotes held/not-release-qualified without ENABLE.
     * Debounce and a new press still independently qualify movement intent. */
    if(!h->raw_high || h->button.state!=MB_RELEASED)out->flags|=ICR_PRESS;
    if(h->active && h->connected && fresh){out->flags|=ICR_ENABLE|ICR_PRESS;out->command=h->command;}
    return true;
}
void icr_bridge_init(icr_bridge_t *b,uint64_t id){*b=(icr_bridge_t){.id=id};}
void icr_bridge_status(icr_bridge_t *b,const icr_packet_t *p,uint32_t now)
{
    uint8_t raw[ICR_RAW_SIZE];if(!p || !icr_encode(p,raw) || p->type!=ICR_STATUS || !p->session)return;
    if(!b->have_status || p->session!=b->status.session)b->have_pending=false;
    b->status=*p;b->status.bridge=b->id;b->status_at=now;b->have_status=true;
}
void icr_bridge_fault(icr_bridge_t *b)
{
    b->fault=true;b->have_pending=false;b->have_stop=true;
    b->stop=(icr_packet_t){.type=ICR_LINK_FAULT,.source=ICR_BRIDGE,.bridge=b->id};
}
bool icr_bridge_receive(icr_bridge_t *b,const icr_packet_t *p,uint32_t arrived,uint32_t now)
{
    uint8_t raw[ICR_RAW_SIZE];
    if(!p || !icr_encode(p,raw) || p->source!=ICR_HAND){++b->rejected;return false;}
    if(p->type==ICR_STOP){
        if(b->fault)icr_bridge_fault(b);else{b->stop=*p;b->have_stop=true;b->have_pending=false;}
        return true;
    }
    if(p->type!=ICR_COMMAND || !p->hand || b->fault || b->have_stop || (uint32_t)(now-arrived)>ICR_QUEUE_MS){++b->rejected;return false;}
    b->pending=*p;b->pending.bridge=b->id;b->pending_at=arrived;b->have_pending=true;return true;
}
bool icr_bridge_take(icr_bridge_t *b,uint32_t now,icr_packet_t *out)
{
    if(b->have_stop){*out=b->stop;b->have_stop=false;++b->forwarded;return true;}
    if(!b->have_pending)return false;
    b->have_pending=false;
    if((uint32_t)(now-b->pending_at)>ICR_QUEUE_MS){++b->rejected;return false;}
    *out=b->pending;++b->forwarded;return true;
}
#endif
