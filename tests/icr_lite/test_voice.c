/* Production codec, UDP parser/adapter and Motion/Monitor/PI. Encoder/outputs
 * are the existing host fixture, not hardware or a new fake authority model. */
#define main retained_hand_regression_main
#include "../icr_motion/test_motion.c"
#undef main
#include "voice_b_lite.h"
static vbl_t gateway;
static vudp_peer_t peer={123,456};
static uint32_t rid;
static const char *sid="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
static icr_packet_t roundtrip(icr_packet_t p)
{
    uint8_t raw[ICR_RAW_SIZE];icr_packet_t decoded;
    CHECK(icr_encode(&p,raw));CHECK(icr_decode(raw,sizeof raw,&decoded));return decoded;
}
static icr_packet_t central(fixture_t *f,icr_packet_t p,bool stationary)
{
    p=roundtrip(p);
    icr_packet_t result=icr_voice_receive(&f->r,&p,stationary,f->now);
    b2_restrict(&f->b,&f->r,f->now);
    return roundtrip(result);
}
static void voice_init(fixture_t *f)
{
    init(f,true);vbl_init(&gateway,33);rid=0;
    vbl_status(&gateway,&(icr_packet_t){.type=ICR_STATUS,.session=f->r.session,.beacon=f->now},f->now);
    CHECK(vbl_mode(&gateway,ICR_VOICE,f->now));
    icr_packet_t p;CHECK(vbl_take(&gateway,f->now,&p) && p.type==ICR_MODE);
    icr_packet_t reply=central(f,p,true);CHECK(reply.flags==ICR_R_MODE);
    vbl_result(&gateway,&reply);CHECK(gateway.mode==ICR_VOICE && !gateway.awaiting);
    icr_packet_t status=icr_status(&f->r,f->now);vbl_status(&gateway,&status,f->now);
}
static size_t request(fixture_t *f,const char *kind,uint8_t command,char *out,size_t cap)
{
    char raw[513],extra[220]="";
    if(!strcmp(kind,"START")){
        const char *intents[]={"FORWARD","BACKWARD","TURN_LEFT","TURN_RIGHT"};
        (void)snprintf(extra,sizeof extra,",\"token\":\"%s\",\"command\":{\"intent\":\"%s\",%s}",
            gateway.token,intents[command-1],command<3?"\"continuous\":true":"\"angle_deg\":90");
    }else if(!strcmp(kind,"KEEP"))
        (void)snprintf(extra,sizeof extra,",\"token\":\"%s\",\"active\":%lu",gateway.token,(unsigned long)gateway.active);
    int n=snprintf(raw,sizeof raw,"{\"v\":1,\"type\":\"%s\",\"source\":\"VOICE\",\"session\":\"%s\",\"request\":%lu%s}",
        kind,sid,(unsigned long)++rid,extra);
    CHECK(n>0 && (size_t)n<sizeof raw);
    return vbl_receive(&gateway,raw,(size_t)n,peer,f->now,out,cap);
}
static icr_packet_t deliver(fixture_t *f)
{
    icr_packet_t p;CHECK(vbl_take(&gateway,f->now,&p));
    if(p.type==ICR_STOP){CHECK(icr_receive(&f->r,&p,f->now));CHECK(vbl_take(&gateway,f->now,&p));}
    icr_packet_t result=central(f,p,true);
    vbl_result(&gateway,&result);return result;
}
static void exchange(fixture_t *f,const char *kind,uint8_t command,const char *authority)
{
    char out[513];CHECK(request(f,kind,command,out,sizeof out)==0);
    CHECK(!vbl_reply(&gateway,&peer,out,sizeof out)); /* Never ACK before RESULT. */
    (void)deliver(f);CHECK(vbl_reply(&gateway,&peer,out,sizeof out)>0);
    char expected[64];(void)snprintf(expected,sizeof expected,"\"authority\":\"%s\"",authority);
    if(!strstr(out,expected))fprintf(stderr,"Expected %s got %s at %u\n",expected,out,f->now);
    CHECK(strstr(out,expected)!=NULL);
}
static void voice_start(fixture_t *f,uint8_t command)
{
    voice_init(f);exchange(f,"OPEN",0,"AUTHORIZED");exchange(f,"START",command,"ACCEPTED");
    sample(f,0,0);b2_step(&f->b,&f->r,&f->feedback,f->now);
    CHECK(f->b.active && f->b.starts==1 && f->r.authorized);
}
static void advance(fixture_t *f,unsigned steps,bool keep)
{
    for(unsigned i=0;i<steps;++i){
        f->now+=10;
        if(keep && f->now%50==20)exchange(f,"KEEP",0,f->r.authorized?"CONTINUING":
            f->r.voice_outcome==ICR_R_COMPLETED?"COMPLETED":"LIMIT");
        sample(f,f->r.authorized?f->directions[0]*7:0,f->r.authorized?f->directions[1]*7:0);
        b2_step(&f->b,&f->r,&f->feedback,f->now);
    }
}
int main(void)
{
    fixture_t f;char out[513];icr_packet_t p,q;
    CASE("Voice four directions reuse backend; KEEP never restarts PI or Monitor");
    for(uint8_t c=1;c<=4;++c){
        voice_start(&f,c);uint32_t begun=f.b.motion.start_ms,monitor=f.b.monitor.output.start_ms;
        advance(&f,20,true);CHECK(f.b.starts==1 && f.b.pi_enables==2);
        CHECK(f.b.motion.start_ms==begun && f.b.monitor.output.start_ms==monitor && !f.r.fault);
        exchange(&f,"STOP",0,"STOPPED");CHECK(!f.enabled && !f.r.authorized);
    }
    CASE("nonselected HAND cannot refresh or steer Voice; Hand STOP always inhibits");
    voice_start(&f,1);uint32_t rx_ms=f.r.last_rx,seq_before=f.r.seq;
    p=packet(&f,4,7);CHECK(!icr_receive(&f.r,&p,f.now));CHECK(f.r.command==1 && f.r.last_rx==rx_ms && f.r.seq==seq_before);
    advance(&f,16,false);CHECK(!f.r.authorized && f.r.comm_hold && !f.r.fault);
    exchange(&f,"KEEP",0,"REVOKED");CHECK(!f.b.active && !f.enabled);
    voice_start(&f,1);stop(&f);exchange(&f,"KEEP",0,"REVOKED");
    CASE("Voice STOP in HAND and OFF, with no OPEN, acknowledged only centrally");
    init(&f,true);vbl_init(&gateway,33);rid=0;exchange(&f,"STOP",0,"STOPPED");
    icr_mode(&f.r,0);rid=0;exchange(&f,"STOP",0,"STOPPED");
    CASE("mode request revokes first; physical settling rejects until stationary");
    voice_start(&f,1);p=(icr_packet_t){.type=ICR_MODE,.source=ICR_BRIDGE,.bridge=33,
        .session=f.r.session,.beacon=f.now,.seq=2,.command=ICR_HAND};
    q=central(&f,p,false);CHECK(q.flags==ICR_R_REJECTED && f.r.selected==ICR_VOICE && !f.enabled && !f.r.authorized);
    p.session=f.r.session;p.seq=3;q=central(&f,p,true);CHECK(q.flags==ICR_R_MODE && f.r.selected==ICR_HAND);
    exchange(&f,"KEEP",0,"REVOKED");
    p=packet(&f,1,7);CHECK(!icr_receive(&f.r,&p,f.now) && !f.r.authorized);
    send(&f,0,ICR_VALID);send(&f,1,7);CHECK(f.r.authorized); /* New Hand proof only. */
    CASE("stale KEEP beacon is never restamped, duplicate/changed command rejected");
    voice_start(&f,1);CHECK(request(&f,"KEEP",0,out,sizeof out)==0);CHECK(vbl_take(&gateway,f.now,&p));
    q=central(&f,p,true);CHECK(q.flags==ICR_R_CONTINUING);
    CHECK(central(&f,p,true).flags==ICR_R_REJECTED);
    p.seq++;p.command=4;CHECK(central(&f,p,true).flags==ICR_R_REJECTED && f.r.command==1);
    p.seq++;p.command=1;p.beacon=f.now-121;CHECK(central(&f,p,true).flags==ICR_R_REJECTED);
    CASE("queue20ms, missing result120ms, reconnect and no cached replay");
    voice_start(&f,1);CHECK(request(&f,"KEEP",0,out,sizeof out)==0);f.now+=21;
    CHECK(vbl_take(&gateway,f.now,&p) && p.type==ICR_STOP);CHECK(!vbl_take(&gateway,f.now,&p));
    CHECK(!gateway.protocol.bound && !gateway.active);
    voice_start(&f,1);CHECK(request(&f,"KEEP",0,out,sizeof out)==0);CHECK(vbl_take(&gateway,f.now,&p));
    f.now+=120;vbl_tick(&gateway,f.now);CHECK(!gateway.awaiting && gateway.stop_pending);
    CHECK(!vbl_reply(&gateway,&peer,out,sizeof out));
    CASE("matching request/connection required for result; no Bridge-only ACK");
    voice_init(&f);CHECK(request(&f,"OPEN",0,out,sizeof out)==0);CHECK(vbl_take(&gateway,f.now,&p));q=central(&f,p,true);
    ++q.seq;vbl_result(&gateway,&q);CHECK(gateway.awaiting && !gateway.ready_reply);--q.seq;
    ++q.hand;vbl_result(&gateway,&q);CHECK(gateway.awaiting);--q.hand;
    ++q.intent;vbl_result(&gateway,&q);CHECK(gateway.awaiting && !gateway.ready_reply);--q.intent;
    vbl_result(&gateway,&q);
    CHECK(vbl_reply(&gateway,&peer,out,sizeof out)>0);
    CASE("4s bound is terminal LIMIT; no second start on KEEP");
    voice_start(&f,1);
    for(unsigned i=0;i<405;++i){
        f.now+=10;
        if(f.now%50==20 && f.r.authorized)exchange(&f,"KEEP",0,"CONTINUING");
        sample(&f,f.r.authorized?7:0,f.r.authorized?7:0);b2_step(&f.b,&f.r,&f.feedback,f.now);
    }
    CHECK(f.r.voice_outcome==ICR_R_LIMIT && !f.r.authorized && f.b.starts==1);
    exchange(&f,"KEEP",0,"LIMIT");CHECK(!gateway.active && !gateway.protocol.bound);
    CASE("90-degree target completes once, reports COMPLETED");
    voice_start(&f,3);
    for(unsigned i=0;i<150 && f.r.authorized;++i){
        f.now+=10;if(f.now%50==20)exchange(&f,"KEEP",0,"CONTINUING");
        sample(&f,7,-7);b2_step(&f.b,&f.r,&f.feedback,f.now);
    }
    CHECK(!f.r.authorized && !f.r.fault && f.r.voice_outcome==ICR_R_COMPLETED && f.b.starts==1);
    exchange(&f,"KEEP",0,"COMPLETED");
    CASE("100ms echo cadence exceeds160ms; late START never gets restamped");
    voice_start(&f,1);f.now+=100;exchange(&f,"KEEP",0,"CONTINUING");
    f.now+=60;icr_tick(&f.r,f.now);b2_restrict(&f.b,&f.r,f.now);
    CHECK(!f.r.authorized && !f.enabled && f.r.comm_hold);
    voice_init(&f);exchange(&f,"OPEN",0,"AUTHORIZED");f.now+=121;
    exchange(&f,"START",1,"REJECTED");CHECK(!f.r.authorized && !f.b.active);
    CASE("central reboot refuses old START/KEEP until new operator mode/context");
    voice_start(&f,1);p=gateway.pending;icr_init(&f.r,900);b2_restrict(&f.b,&f.r,f.now);
    CHECK(central(&f,p,true).flags==ICR_R_REJECTED && !f.r.authorized && !f.enabled);
    p.flags=ICR_V_KEEP;p.seq++;CHECK(central(&f,p,true).flags==ICR_R_REJECTED);
    CASE("hard motor fault never clears on OPEN/KEEP/mode");
    voice_start(&f,1);b2_trip(&f.b,&f.r,B2_MONITOR);exchange(&f,"KEEP",0,"FAULT");
    p=(icr_packet_t){.type=ICR_MODE,.source=ICR_BRIDGE,.bridge=33,.session=f.r.session,.seq=2,.command=ICR_HAND,.beacon=f.now};
    CHECK(central(&f,p,true).flags==ICR_R_REJECTED && f.r.fault==ICR_MOTION && !f.r.authorized);
    printf("PASS M9.2 production Voice/Hand adapter: %u cases / %u checks; host only\n",cases,checks);
    return 0;
}
