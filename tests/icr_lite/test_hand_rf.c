#include "hand_rf.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static unsigned checks;
#define C(x) do{++checks;assert(x);}while(0)
static icr_packet_t status(uint64_t session,uint32_t now)
{return (icr_packet_t){.type=ICR_STATUS,.source=ICR_STM32,.session=session,.beacon=now,.state=ICR_READY};}
static hr_packet_t report(hr_packet_t c,uint32_t seq,uint8_t flags)
{c.type=HR_REPORT;c.hand=30;c.seq=seq;c.intent=(flags&ICR_ENABLE)?1u:0u;c.flags=flags|HR_SAMPLE;c.command=0;c.after=1;c.age=1;return c;}
static void codec(void)
{
    hr_bridge_t b;hr_bridge_init(&b,20);hr_packet_t c,p;icr_packet_t s=status(10,1);uint8_t raw[HR_BYTES];
    C(hr_bridge_challenge(&b,&s,1,&c));C(hr_encode(&c,raw));C(hr_decode(raw,sizeof raw,&p)==1);C(p.intent==1 && p.challenge==1);
    for(unsigned i=0;i<HR_BYTES;++i){raw[i]^=1;C(hr_decode(raw,sizeof raw,&p)<0);raw[i]^=1;}
    C(hr_decode(raw,HR_BYTES-1,&p)==ICR_PARSE_LENGTH);
    raw[0]=3;uint16_t crc;C(proto_crc16(raw,44,&crc)==PROTO_OK);raw[44]=(uint8_t)crc;raw[45]=(uint8_t)(crc>>8);C(hr_decode(raw,HR_BYTES,&p)==ICR_PARSE_SCHEMA);
}
static void freshness(void)
{
    for(unsigned wrap=0;wrap<2;++wrap){
        uint32_t t=wrap?UINT32_MAX-50u:100u;hr_bridge_t b;hr_bridge_init(&b,20);
        icr_packet_t s=status(10,t),out;hr_packet_t c;C(hr_bridge_challenge(&b,&s,t,&c));
        hr_packet_t p=report(c,1,ICR_VALID);C(hr_bridge_receive(&b,&p,t+2,&out)==HR_REPORT);
        C(b.source_at==t && hr_bridge_pending(&b,&out,t+119));
        C(!hr_bridge_receive(&b,&p,t+3,&out));p.seq=2;
        C(hr_bridge_receive(&b,&p,t+100,&out)==HR_REPORT && b.source_at==t);
        C(!hr_bridge_pending(&b,&out,t+120));C(hr_bridge_expire(&b,t+120));
        C(!hr_bridge_receive(&b,&p,t+121,&out) && !b.released);
        C(hr_bridge_challenge(&b,&s,t+122,&c));p=report(c,3,ICR_VALID|ICR_ENABLE|ICR_PRESS);p.command=1;
        C(!hr_bridge_receive(&b,&p,t+124,&out)); /* Held input cannot rearm. */
        p=report(c,4,ICR_VALID);C(hr_bridge_receive(&b,&p,t+125,&out)==HR_REPORT);
        p=report(c,5,ICR_VALID|ICR_ENABLE|ICR_PRESS);C(hr_bridge_receive(&b,&p,t+126,&out)==HR_REPORT);
        C(hr_bridge_challenge(&b,&s,t+127,&c));p=report(c,6,ICR_VALID|ICR_ENABLE|ICR_PRESS);
        C(hr_bridge_receive(&b,&p,t+129,&out)==HR_REPORT);
        --p.challenge;++p.seq;C(!hr_bridge_receive(&b,&p,t+130,&out));
        p=report(c,7,ICR_VALID);p.session=9;C(!hr_bridge_receive(&b,&p,t+131,&out));
        p.session=10;p.after=0;C(!hr_bridge_receive(&b,&p,t+131,&out));
        p.after=1;p.age=41;C(!hr_bridge_receive(&b,&p,t+131,&out));
        p.age=1;p.seq=UINT32_MAX;C(!hr_bridge_receive(&b,&p,t+131,&out));
        p.seq=0;C(!hr_bridge_receive(&b,&p,t+131,&out));
        hr_bridge_context(&b,11);C(!b.source_valid && !b.released);
        p.seq=10;C(!hr_bridge_receive(&b,&p,t+132,&out));
        p.type=HR_STOP;p.flags=0;p.command=0;p.after=p.age=0;
        C(hr_bridge_receive(&b,&p,t+1000,&out)==HR_STOP); /* Restrictive old STOP. */
        b.serial=UINT32_MAX;s.session=11;C(!hr_bridge_challenge(&b,&s,t+1001,&c) && b.exhausted);
    }
}
static void sample(void)
{
    icr_hand_t hand;icr_hand_init(&hand,30);hr_hand_t h={0};hr_bridge_t b;hr_bridge_init(&b,20);
    hr_packet_t c,out;icr_packet_t s=status(10,99),p={.type=ICR_COMMAND,.source=ICR_HAND,.session=10,.bridge=20,.hand=30,.seq=1,.flags=ICR_VALID};
    C(hr_bridge_challenge(&b,&s,100,&c));C(hr_hand_challenge(&h,&hand,&c,200));
    C(!hr_hand_sample(&h,199,201) && !hr_hand_sample(&h,200,201));
    C(!hr_hand_report(&h,&p,199,201,true,&out));C(hr_hand_report(&h,&p,201,202,true,&out));
    C(!hr_hand_challenge(&h,&hand,&c,250) && h.received_at==200);
    C(!hr_hand_fresh(&h,320));
    C(hr_bridge_challenge(&b,&s,140,&c));C(hr_hand_challenge(&h,&hand,&c,321));
    hr_packet_t old=c;--old.challenge;C(!hr_hand_challenge(&h,&hand,&old,322));
    s.session=11;C(hr_bridge_challenge(&b,&s,180,&c));C(hr_hand_challenge(&h,&hand,&c,330));C(hand.context.session==11);
    c.bridge=21;c.challenge=1;C(hr_hand_challenge(&h,&hand,&c,340));
    old.bridge=20;old.challenge=999;C(!hr_hand_challenge(&h,&hand,&old,341));
    p.type=ICR_STOP;C(hr_hand_report(&h,&p,0,999,false,&out) && out.type==HR_STOP);
}
static void bound(void)
{
    /* Physical-ms model: both timer rates in[.99,1.01], source-loss t=0;
     * two-ms timestamp margin each, current-time RF gate, frozen proof.
     * Arbitrary app queue/wire delays cannot move that proof's origin. */
    unsigned cases=0,max_off=0;
    for(unsigned rb=99;rb<=101;++rb)for(unsigned rc=99;rc<=101;++rc)
    for(unsigned q=0;q<=140;q+=20)for(unsigned phase=0;phase<=21;++phase){
        unsigned verify=0;while(((verify+1)*rb)/100u<HR_TTL_MS+2u)++verify;
        uint32_t proof=(verify*rc)/100u;
        uint32_t receive=((verify+q+5u)*rc)/100u;
        if(receive-proof>ICR_BEACON_MS)continue; /* Delayed packet cannot START. */
        unsigned expiry=verify;while((expiry*rc)/100u-proof<ICR_DEADLINE_MS+2u)++expiry;
        unsigned off=expiry+phase;C(off<=308);if(off>max_off)max_off=off;++cases;
    }
    C(cases>1000 && max_off<=308);printf("bound model cases=%u max=%ums conservative=308ms; NOT physical latency\n",cases,max_off);
}
int main(void){codec();freshness();sample();bound();printf("PASS HAND RF4 codec/lease/sample/bound: %u checks\n",checks);return 0;}
