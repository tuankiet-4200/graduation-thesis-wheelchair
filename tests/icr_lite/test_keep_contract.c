/* Corrected production adapter/codec/runtime, deterministic host clocks.
 * No radio, HAL or motor access. */
#include "voice_b_lite.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned checks,cases;
#define CHECK(x) do{++checks;if(!(x)){fprintf(stderr,"FAIL line%d: %s\n",__LINE__,#x);exit(1);}}while(0)
#define CASE(s) do{++cases;puts(s);}while(0)
typedef struct { vbl_t v;icr_runtime_t r;uint32_t now;char token[33]; } fixture_t;
static const vudp_peer_t peer={123,456};
static icr_packet_t wire(icr_packet_t p,uint32_t now)
{
    icr_parser_t parser={0};icr_packet_t out={0};uint8_t bytes[ICR_FRAME_SIZE];
    size_t n=icr_frame(&p,bytes);CHECK(n==ICR_FRAME_SIZE);
    for(size_t i=0;i<n;++i){int result=icr_parse(&parser,bytes[i],now,&out);if(i+1==n)CHECK(result==1);}
    return out;
}
static size_t receive(fixture_t *f,const char *kind,uint32_t rid,const char *token,char out[513])
{
    char raw[513],extra[220]="";
    if(!strcmp(kind,"START"))
        (void)snprintf(extra,sizeof extra,",\"token\":\"%s\",\"command\":{\"intent\":\"FORWARD\",\"continuous\":true}",token);
    if(!strcmp(kind,"KEEP"))
        (void)snprintf(extra,sizeof extra,",\"token\":\"%s\",\"active\":2",token);
    int n=snprintf(raw,sizeof raw,"{\"v\":1,\"type\":\"%s\",\"source\":\"VOICE\",\"session\":\"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\",\"request\":%lu%s}",kind,(unsigned long)rid,extra);
    CHECK(n>0 && (size_t)n<sizeof raw);
    return vbl_receive(&f->v,raw,(size_t)n,peer,f->now,out,513);
}
static icr_packet_t admit(fixture_t *f)
{
    icr_packet_t p;CHECK(vbl_take(&f->v,f->now,&p));p=wire(p,f->now);
    if(p.type==ICR_STOP){CHECK(icr_receive(&f->r,&p,f->now));CHECK(vbl_take(&f->v,f->now,&p));}
    CHECK(p.type==ICR_MODE || p.type==ICR_VOICE_REQUEST);
    return wire(icr_voice_receive(&f->r,&p,!f->r.authorized,f->now),f->now);
}
static void reply(fixture_t *f,const char *expected)
{
    char out[513],needle[80];vudp_peer_t dest={0};
    CHECK(vbl_reply(&f->v,&dest,out,sizeof out)>0 && dest.ip==peer.ip && dest.port==peer.port);
    (void)snprintf(needle,sizeof needle,"\"authority\":\"%s\"",expected);CHECK(strstr(out,needle)!=NULL);
    memcpy(f->token,f->v.token,sizeof f->token);
}
static void exchange(fixture_t *f,const char *kind,uint32_t id,const char *expected)
{
    char out[513];CHECK(receive(f,kind,id,f->token,out)==0);
    icr_packet_t result=admit(f);vbl_result(&f->v,&result);reply(f,expected);
}
static void start(fixture_t *f)
{
    *f=(fixture_t){.now=2039415};icr_init(&f->r,100);vbl_init(&f->v,33);
    icr_packet_t status=icr_status(&f->r,f->now);vbl_status(&f->v,&status,f->now);
    CHECK(vbl_mode(&f->v,ICR_VOICE,f->now));icr_packet_t result=admit(f);vbl_result(&f->v,&result);
    CHECK(f->v.mode==ICR_VOICE);status=icr_status(&f->r,f->now);vbl_status(&f->v,&status,f->now);
    exchange(f,"OPEN",1,"AUTHORIZED");f->now=2039516;exchange(f,"START",2,"ACCEPTED");
    CHECK(f->r.authorized && f->r.starts==1);
}
int main(void)
{
    fixture_t f;char out[513],old[33];icr_packet_t p,result,late;
    CASE("issued proof history allows KEEP while previous UDP ACK is in flight");
    start(&f);memcpy(old,f.token,sizeof old);
    f.now=2039557;exchange(&f,"KEEP",3,"CONTINUING");
    f.now=2039566;CHECK(receive(&f,"KEEP",4,old,out)==0);result=admit(&f);
    CHECK(f.r.beacon==2039516 && result.flags==ICR_R_CONTINUING);
    vbl_result(&f.v,&result);reply(&f,"CONTINUING");CHECK(f.r.starts==1);
    CASE("one UART in flight plus one queued KEEP preserve each request/token");
    start(&f);f.now=2039557;CHECK(receive(&f,"KEEP",3,f.token,out)==0);
    CHECK(vbl_take(&f.v,f.now,&p));late=icr_voice_receive(&f.r,&p,false,f.now);
    f.now+=5;CHECK(receive(&f,"KEEP",4,f.token,out)==0);CHECK(!vbl_take(&f.v,f.now,&p));
    CHECK(f.v.awaiting && f.v.queued);vbl_result(&f.v,&late);
    result=admit(&f);CHECK(result.seq==4 && result.flags==ICR_R_CONTINUING);vbl_result(&f.v,&result);
    CHECK(f.v.reply_count==2);reply(&f,"CONTINUING");CHECK(strstr(f.token,"00000003"));
    reply(&f,"CONTINUING");CHECK(strstr(f.token,"00000004") && f.v.reply_count==0);
    CASE("queued KEEP overflow revokes instead of unbounded backlog");
    start(&f);f.now=2039557;CHECK(receive(&f,"KEEP",3,f.token,out)==0);CHECK(vbl_take(&f.v,f.now,&p));
    CHECK(receive(&f,"KEEP",4,f.token,out)==0);
    CHECK(receive(&f,"KEEP",5,f.token,out)>0 && strstr(out,"BUSY"));
    CHECK(!f.v.awaiting && !f.v.queued && !f.v.protocol.bound && f.v.stop_pending);
    CHECK(vbl_take(&f.v,f.now,&p) && p.type==ICR_STOP);CHECK(icr_receive(&f.r,&p,f.now) && !f.r.authorized);
    CASE("queue20ms and result120ms deadlines unchanged");
    start(&f);f.now=2039557;CHECK(receive(&f,"KEEP",3,f.token,out)==0);
    f.now+=20;vbl_tick(&f.v,f.now);CHECK(f.v.queued);++f.now;vbl_tick(&f.v,f.now);CHECK(f.v.stop_pending && !f.v.queued);
    start(&f);f.now=2039557;CHECK(receive(&f,"KEEP",3,f.token,out)==0);CHECK(vbl_take(&f.v,f.now,&p));
    f.now+=119;vbl_tick(&f.v,f.now);CHECK(f.v.awaiting);++f.now;vbl_tick(&f.v,f.now);CHECK(!f.v.awaiting && f.v.stop_pending);
    CASE("tampered/unissued proof, wrong active and duplicate request never refresh");
    start(&f);memcpy(old,f.token,33);old[20]=old[20]=='a'?'b':'a';
    f.now=2039557;uint32_t rx=f.r.last_rx;
    CHECK(receive(&f,"KEEP",3,old,out)>0 && strstr(out,"STALE_TOKEN"));CHECK(f.r.last_rx==rx);
    exchange(&f,"KEEP",3,"CONTINUING");rx=f.r.last_rx;
    CHECK(receive(&f,"KEEP",3,f.token,out)>0 && strstr(out,"STALE_REQUEST"));CHECK(f.r.last_rx==rx);
    CASE("proof is recorded only when RESULT reply is emitted");
    start(&f);f.now=2039557;CHECK(receive(&f,"KEEP",3,f.token,out)==0);result=admit(&f);vbl_result(&f.v,&result);
    (void)snprintf(old,sizeof old,"%016llx%08lx%08lx",(unsigned long long)result.session,(unsigned long)result.beacon,(unsigned long)result.seq);
    CHECK(receive(&f,"KEEP",4,old,out)>0 && strstr(out,"STALE_TOKEN"));reply(&f,"CONTINUING");
    CHECK(receive(&f,"KEEP",4,old,out)==0);
    CASE("expired issued proof is terminal-query-only after restrictive STOP");
    start(&f);f.now=2039637;CHECK(receive(&f,"KEEP",3,f.token,out)==0);
    CHECK(vbl_take(&f.v,f.now,&p) && p.type==ICR_STOP);CHECK(icr_receive(&f.r,&p,f.now) && !f.r.authorized);
    result=admit(&f);CHECK(result.flags==ICR_R_REVOKED);vbl_result(&f.v,&result);reply(&f,"REVOKED");
    CHECK(!f.r.authorized && f.r.starts==1 && !f.v.token[0]);
    CASE("proof age remains original UART-send time, never delayed emission time");
    start(&f);f.now=2039557;CHECK(receive(&f,"KEEP",3,f.token,out)==0);CHECK(vbl_take(&f.v,f.now,&p));
    result=icr_voice_receive(&f.r,&p,false,f.now);vbl_result(&f.v,&result);f.now+=100;reply(&f,"CONTINUING");
    f.now+=21;CHECK(receive(&f,"KEEP",4,f.token,out)==0);CHECK(vbl_take(&f.v,f.now,&p) && p.type==ICR_STOP);
    CASE("late/duplicate RESULT cannot overwrite current pending reply");
    start(&f);f.now=2039557;CHECK(receive(&f,"KEEP",3,f.token,out)==0);late=admit(&f);vbl_result(&f.v,&late);reply(&f,"CONTINUING");
    f.now+=10;CHECK(receive(&f,"KEEP",4,f.token,out)==0);CHECK(vbl_take(&f.v,f.now,&p));
    vbl_result(&f.v,&late);CHECK(f.v.awaiting && !f.v.ready_reply);
    result=icr_voice_receive(&f.r,&p,false,f.now);vbl_result(&f.v,&result);reply(&f,"CONTINUING");
    vbl_result(&f.v,&result);CHECK(!f.v.ready_reply);
    CASE("STOP supersedes awaiting, queued and un-emitted authority replies");
    start(&f);f.now=2039557;CHECK(receive(&f,"KEEP",3,f.token,out)==0);late=admit(&f);vbl_result(&f.v,&late);
    CHECK(receive(&f,"KEEP",4,f.token,out)==0);CHECK(vbl_take(&f.v,f.now,&p));result=icr_voice_receive(&f.r,&p,false,f.now);
    CHECK(receive(&f,"KEEP",5,f.token,out)==0);CHECK(f.v.reply_count==1 && f.v.awaiting && f.v.queued);
    CHECK(receive(&f,"STOP",6,"",out)==0);CHECK(!f.v.reply_count && !f.v.awaiting && f.v.queued && !f.v.active);
    vbl_result(&f.v,&result);CHECK(!f.v.ready_reply);result=admit(&f);vbl_result(&f.v,&result);reply(&f,"STOPPED");
    vbl_result(&f.v,&late);CHECK(!f.v.ready_reply && !f.r.authorized);
    CASE("terminal result cancels newer queued KEEP and older ACTIVE reply");
    start(&f);f.now=2039557;CHECK(receive(&f,"KEEP",3,f.token,out)==0);late=admit(&f);vbl_result(&f.v,&late);
    CHECK(receive(&f,"KEEP",4,f.token,out)==0);CHECK(vbl_take(&f.v,f.now,&p));
    icr_packet_t stop={.type=ICR_STOP,.source=ICR_HAND};CHECK(icr_receive(&f.r,&stop,f.now));
    result=icr_voice_receive(&f.r,&p,false,f.now);CHECK(result.flags==ICR_R_REVOKED);
    CHECK(receive(&f,"KEEP",5,f.token,out)==0);vbl_result(&f.v,&result);
    CHECK(!f.v.queued && !f.v.awaiting && !f.v.active && f.v.reply_count==1);reply(&f,"REVOKED");
    vbl_result(&f.v,&late);CHECK(!f.v.ready_reply);
    CASE("central epoch change retires proof, pending requests and ACKs");
    start(&f);f.now=2039557;CHECK(receive(&f,"KEEP",3,f.token,out)==0);late=admit(&f);
    icr_stop_local(&f.r);icr_packet_t status=icr_status(&f.r,f.now);vbl_status(&f.v,&status,f.now);
    CHECK(f.v.retired && f.v.awaiting && !f.v.queued && f.v.stop_pending);
    vbl_result(&f.v,&late);CHECK(!f.v.ready_reply && !f.v.token[0]);
    CASE("reply capacity4 overflow is restrictive and bounded");
    start(&f);f.now=2039557;
    for(uint32_t id=3;id<7;++id){CHECK(receive(&f,"KEEP",id,f.token,out)==0);result=admit(&f);vbl_result(&f.v,&result);}
    CHECK(f.v.reply_count==VBL_CAPACITY);
    CHECK(receive(&f,"KEEP",7,f.token,out)>0 && strstr(out,"BUSY"));CHECK(!f.v.reply_count && f.v.stop_pending);
    CASE("proof history capacity4 evicts old issued token without making new proof");
    start(&f);memcpy(old,f.token,33);
    for(uint32_t id=3;id<7;++id){f.now+=5;exchange(&f,"KEEP",id,"CONTINUING");}
    CHECK(receive(&f,"KEEP",7,old,out)>0 && strstr(out,"STALE_TOKEN"));CHECK(f.r.starts==1);
    CASE("peer, session and active ID remain binding even with a real issued token");
    start(&f);char raw[513];
    int n=snprintf(raw,sizeof raw,"{\"v\":1,\"type\":\"KEEP\",\"source\":\"VOICE\",\"session\":\"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\",\"request\":3,\"active\":9,\"token\":\"%s\"}",f.token);
    CHECK(n>0 && (size_t)n<sizeof raw);
    CHECK(vbl_receive(&f.v,raw,(size_t)n,peer,f.now,out,513)>0 && strstr(out,"STALE_ACTIVE"));
    CHECK(vbl_receive(&f.v,raw,(size_t)n,(vudp_peer_t){999,456},f.now,out,513)>0 && strstr(out,"PEER_MISMATCH"));
    char *session=strstr(raw,"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa");CHECK(session!=NULL);session[0]='b';
    uint32_t held=f.r.last_rx;
    CHECK(vbl_receive(&f.v,raw,(size_t)n,peer,f.now,out,513)>0 && strstr(out,"STALE_SESSION"));
    CHECK(f.r.last_rx==held);
    CASE("epoch retirement racing expired terminal query fails closed without ACK fabrication");
    start(&f);f.now=2039637;CHECK(receive(&f,"KEEP",3,f.token,out)==0);
    CHECK(vbl_take(&f.v,f.now,&p) && p.type==ICR_STOP);CHECK(icr_receive(&f.r,&p,f.now));
    status=icr_status(&f.r,f.now);vbl_status(&f.v,&status,f.now);
    CHECK(!f.v.queued && !f.v.awaiting && !f.v.ready_reply && !f.v.protocol.bound && !f.r.authorized);
    CHECK(!vbl_reply(&f.v,&(vudp_peer_t){0},out,sizeof out));
    CASE("central120ms proof and160ms source deadlines remain unchanged");
    start(&f);f.now=2039557;exchange(&f,"KEEP",3,"CONTINUING");f.now=2039615;exchange(&f,"KEEP",4,"CONTINUING");
    f.now=2039716;icr_tick(&f.r,f.now);CHECK(f.r.authorized);
    f.now=2039717;icr_tick(&f.r,f.now);CHECK(!f.r.authorized && f.r.comm_soft==1 && !f.r.fault);
    printf("PASS corrected KEEP contract: %u cases/%u checks; production C, host only\n",cases,checks);
    return 0;
}
