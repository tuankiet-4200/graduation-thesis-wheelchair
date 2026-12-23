#include "hand_rf.h"
#include <string.h>
static uint64_t get(const uint8_t *p,unsigned n)
{uint64_t v=0;for(unsigned i=0;i<n;++i)v|=(uint64_t)p[i]<<(8u*i);return v;}
static void put(uint8_t *p,uint64_t v,unsigned n)
{for(unsigned i=0;i<n;++i)p[i]=(uint8_t)(v>>(8u*i));}
static bool schema(const hr_packet_t *p)
{
    if(!p || !p->session || !p->bridge || !p->challenge)return false;
    if(p->type==HR_CHALLENGE)return !p->hand && !p->seq && !p->flags && p->command<=ICR_FAULT && !p->after && !p->age;
#if HAND_MODE_TRIPLE_CLICK
    if(p->type==HR_MODE_REQUEST)return p->hand && p->seq && p->seq!=UINT32_MAX &&
        p->flags==(HR_SAMPLE|ICR_VALID) && p->command<=1u && p->intent && p->after && p->age<=ICR_SAMPLE_MS;
    if(p->type==HR_MODE_RESULT)return p->hand && p->seq && p->flags>=1u && p->flags<=5u &&
        (p->command==0 || p->command==ICR_HAND || p->command==ICR_VOICE) && !p->after && !p->age;
#endif
    if(p->type==HR_STOP)return p->hand && !p->flags && !p->command && !p->after && !p->age;
    return p->type==HR_REPORT && p->hand && p->seq && p->command<=4 && !(p->flags&~63u) && (!(p->flags&HR_INPUT_HELD) || (p->flags&HR_INPUT_VALID)) &&
        (!(p->flags&ICR_ENABLE) || ((p->flags&(ICR_VALID|ICR_PRESS))==(ICR_VALID|ICR_PRESS) && p->intent)) &&
        (!p->command || (p->flags&ICR_ENABLE));
}
bool hr_encode(const hr_packet_t *p,uint8_t out[HR_BYTES])
{
    if(!out || !schema(p))return false;
    memset(out,0,HR_BYTES);out[0]=HR_VERSION;out[1]=p->type;out[2]=p->flags;out[3]=p->command;
    put(out+4,p->session,8);put(out+12,p->bridge,8);put(out+20,p->hand,8);
    put(out+28,p->challenge,4);put(out+32,p->seq,4);put(out+36,p->intent,4);
    put(out+40,p->after,2);put(out+42,p->age,2);uint16_t crc;
    if(proto_crc16(out,44,&crc)!=PROTO_OK)return false;
    put(out+44,crc,2);return true;
}
int hr_decode(const uint8_t *raw,size_t n,hr_packet_t *p)
{
    if(!raw || !p || n!=HR_BYTES)return ICR_PARSE_LENGTH;
    uint16_t crc;if(proto_crc16(raw,44,&crc)!=PROTO_OK)return ICR_PARSE_INTERNAL;
    if(crc!=get(raw+44,2))return ICR_PARSE_CRC;
    if(raw[0]!=HR_VERSION)return ICR_PARSE_SCHEMA;
    *p=(hr_packet_t){.type=raw[1],.flags=raw[2],.command=raw[3],.session=get(raw+4,8),
        .bridge=get(raw+12,8),.hand=get(raw+20,8),.challenge=(uint32_t)get(raw+28,4),
        .seq=(uint32_t)get(raw+32,4),.intent=(uint32_t)get(raw+36,4),
        .after=(uint16_t)get(raw+40,2),.age=(uint16_t)get(raw+42,2)};
    return schema(p)?1:ICR_PARSE_SCHEMA;
}
void hr_bridge_init(hr_bridge_t *h,uint64_t boot){*h=(hr_bridge_t){.boot=boot};}
void hr_bridge_invalidate(hr_bridge_t *h)
{
    h->source_valid=false;h->released=false;h->last_challenge=0;
    memset(h->history,0,sizeof h->history);
    /* Preserve serial/watermark: old tickets cannot become new after recovery. */
}
void hr_bridge_context(hr_bridge_t *h,uint64_t session)
{
    if(session!=h->session){hr_bridge_invalidate(h);h->session=session;h->seq=0;h->input_seen=false;h->input_retired_count=0;}
}
bool hr_bridge_challenge(hr_bridge_t *h,const icr_packet_t *s,uint32_t now,hr_packet_t *out)
{
    if(!s || !out || !h->boot || h->exhausted || !s->session || s->type!=ICR_STATUS || s->intent || s->state==ICR_FAULT)return false;
    hr_bridge_context(h,s->session);
    if(h->serial==UINT32_MAX){h->exhausted=true;hr_bridge_invalidate(h);return false;}
    uint32_t id=++h->serial;h->history[id%HR_HISTORY]=(hr_challenge_t){.id=id,.at=now};
    *out=(hr_packet_t){.type=HR_CHALLENGE,.session=s->session,.bridge=h->boot,
        .challenge=id,.intent=s->beacon,.command=s->state};return true;
}
bool hr_bridge_expire(hr_bridge_t *h,uint32_t now)
{
    if(h->source_valid && (uint32_t)(now-h->source_at)>=HR_TTL_MS){hr_bridge_invalidate(h);return true;}
    return false;
}
unsigned hr_bridge_receive(hr_bridge_t *h,const hr_packet_t *p,uint32_t now,icr_packet_t *out)
{
    if(!schema(p) || !out || p->bridge!=h->boot || !p->hand || h->exhausted)return 0;
    if(p->type==HR_STOP){
        hr_bridge_invalidate(h);*out=(icr_packet_t){.type=ICR_STOP,.source=ICR_HAND};return HR_STOP;
    }
    if(hr_bridge_expire(h,now)){*out=(icr_packet_t){.type=ICR_STOP,.source=ICR_BRIDGE};return HR_STOP;}
    hr_challenge_t c=h->history[p->challenge%HR_HISTORY];
    if(p->type!=HR_REPORT || p->session!=h->session || c.id!=p->challenge ||
       (uint32_t)(now-c.at)>=HR_TTL_MS || p->seq<=h->seq || p->seq==UINT32_MAX ||
       p->challenge<h->last_challenge || !(p->flags&HR_SAMPLE) || !p->after ||
       p->after>=HR_TTL_MS || p->age>ICR_SAMPLE_MS || (uint32_t)p->after+p->age>=HR_TTL_MS)return 0;
    bool release=(p->flags&7u)==ICR_VALID && !p->command && !p->intent;
    if(h->hand && p->hand!=h->hand){hr_bridge_invalidate(h);h->hand=0;*out=(icr_packet_t){.type=ICR_STOP,.source=ICR_BRIDGE};return HR_STOP;}
    if(!h->released && !release)return 0;
    if(release)h->released=true;
    h->hand=p->hand;h->seq=p->seq;h->last_challenge=p->challenge;
    h->source_at=c.at;h->source_valid=true; /* Fixed issue time, never arrival. */
    *out=(icr_packet_t){.type=ICR_COMMAND,.source=ICR_HAND,.session=p->session,.bridge=h->boot,
        .hand=p->hand,.seq=p->seq,.intent=p->intent,.age=p->age,.flags=(uint8_t)(p->flags&7u),.command=p->command};
    return HR_REPORT;
}
bool hr_bridge_input(hr_bridge_t *h,const hr_packet_t *p,uint32_t now,icr_packet_t *out)
{
    if(!schema(p) || !out || h->exhausted || p->type!=HR_REPORT ||
       !(p->flags&HR_INPUT_VALID) || !(p->flags&HR_SAMPLE) || p->bridge!=h->boot ||
       p->session!=h->session)return false;
    for(unsigned i=0;i<h->input_retired_count;++i)if(h->input_retired[i]==p->hand)return false;
    bool changed=h->input_seen && h->input_hand!=p->hand;
    if(changed && h->input_retired_count==4u)return false;
    if(h->input_seen && !changed && p->seq<=h->input_seq)return false;
    hr_challenge_t c=h->history[p->challenge%HR_HISTORY];
    if(c.id!=p->challenge || (uint32_t)(now-c.at)>=HR_TTL_MS || !p->after ||
       p->after>=HR_TTL_MS || p->age>ICR_SAMPLE_MS || (uint32_t)p->after+p->age>=HR_TTL_MS)return false;
    if(changed)h->input_retired[h->input_retired_count++]=h->input_hand;
    h->input_seen=true;h->input_hand=p->hand;h->input_seq=p->seq;
    *out=(icr_packet_t){.type=ICR_COMMAND,.source=ICR_HAND,.session=p->session,.bridge=h->boot,
        .hand=p->hand,.seq=p->seq,.flags=(uint8_t)(ICR_INPUT_VALID|((p->flags&HR_INPUT_HELD)?ICR_INPUT_HELD:0u))};
    return true;
}
bool hr_bridge_pending(const hr_bridge_t *h,const icr_packet_t *p,uint32_t now)
{
    return h->source_valid && h->released && !h->exhausted && (uint32_t)(now-h->source_at)<HR_TTL_MS &&
        p->type==ICR_COMMAND && p->source==ICR_HAND && p->session==h->session && p->bridge==h->boot &&
        p->hand==h->hand && p->seq==h->seq;
}
bool hr_hand_fresh(const hr_hand_t *h,uint32_t now)
{return h->have && (uint32_t)(now-h->received_at)<HR_TTL_MS;}
bool hr_hand_sample(const hr_hand_t *h,uint32_t acquired,uint32_t now)
{
    uint32_t after=acquired-h->received_at;
    return hr_hand_fresh(h,now) && after>0 && after<HR_TTL_MS &&
        (uint32_t)(now-acquired)<=ICR_SAMPLE_MS && (uint32_t)(now-h->received_at)<HR_TTL_MS;
}
bool hr_hand_challenge(hr_hand_t *h,icr_hand_t *hand,const hr_packet_t *p,uint32_t now)
{
    if(!schema(p) || p->type!=HR_CHALLENGE || p->command==ICR_FAULT)return false;
    if(h->have && p->bridge==h->challenge.bridge && p->challenge<=h->challenge.challenge)return false;
    if(p->bridge==h->retired_bridge)return false;
    if(h->have && p->bridge!=h->challenge.bridge)h->retired_bridge=h->challenge.bridge;
    /* Actual central metadata, not fabricated central time. RF challenge ID
     * is separate and is never forwarded as UART proof. */
    icr_packet_t s={.type=ICR_STATUS,.source=ICR_STM32,.session=p->session,.bridge=p->bridge,
        .beacon=p->intent,.state=p->command};
    icr_hand_status(hand,&s,now);h->challenge=*p;h->received_at=now;h->have=true;return true;
}
bool hr_hand_report(const hr_hand_t *h,const icr_packet_t *p,uint32_t acquired,uint32_t now,bool sample_valid,hr_packet_t *out)
{
    if(!h->have || !p || !out || !p->hand || p->source!=ICR_HAND)return false;
    *out=(hr_packet_t){.type=p->type==ICR_STOP?HR_STOP:HR_REPORT,.session=h->challenge.session,
        .bridge=h->challenge.bridge,.hand=p->hand,.challenge=h->challenge.challenge};
    if(p->type==ICR_STOP)return true;
    if(p->type!=ICR_COMMAND || p->session!=h->challenge.session || p->bridge!=h->challenge.bridge ||
       !sample_valid || !hr_hand_sample(h,acquired,now))return false;
    out->seq=p->seq;out->intent=p->intent;out->flags=p->flags|HR_SAMPLE;out->command=p->command;
    out->after=(uint16_t)(acquired-h->received_at);out->age=(uint16_t)(now-acquired);return schema(out);
}
