#include "voice_udp_protocol.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static unsigned checks;
#define CHECK(x) do { ++checks; if(!(x)) { fprintf(stderr,"line %d: %s\n",__LINE__,#x); assert(x); } } while(0)
static vudp_t s;
static const vudp_peer_t peer={0x0100007fu,12345},other={0x0100007fu,12346};
static const char *session="11111111111111111111111111111111";
static char raw[1024],response[513];
static void packet(const char *type,unsigned request,const char *extra)
{
    (void)snprintf(raw,sizeof raw,"{\"v\":1,\"type\":\"%s\",\"source\":\"VOICE\",\"session\":\"%s\",\"request\":%u%s}",type,session,request,extra);
}
static void expect(vudp_peer_t p,uint32_t now,const char *reason,const char *authority)
{
    size_t n=vudp_receive(&s,raw,strlen(raw),p,now,response,sizeof response);
    CHECK(n>0 && n<=512);
    char fragment[100];
    (void)snprintf(fragment,sizeof fragment,"\"reason\":\"%s\"",reason); CHECK(strstr(response,fragment));
    (void)snprintf(fragment,sizeof fragment,"\"authority\":\"%s\"",authority); CHECK(strstr(response,fragment));
    CHECK(strstr(response,"\"active\":0")); CHECK(strstr(response,"\"token\":\"\""));
    CHECK(strstr(response,"\"mode\":\"OFF\"")); CHECK(strstr(response,"\"state\":\"IDLE\""));
    CHECK(strstr(response,"\"kind\":\"MOCK_ONLY\""));
}
static void fresh(void) { memset(&s,0,sizeof s); session="11111111111111111111111111111111"; }
static void open_at(uint32_t now) { packet("OPEN",1,""); expect(peer,now,"INHIBITED","NOT_AUTHORIZED"); }
#define TOKEN ",\"token\":\"22222222222222222222222222222222\""
#define FORWARD TOKEN ",\"command\":{\"intent\":\"FORWARD\",\"continuous\":true}"
int main(void)
{
    fresh(); open_at(0);
    const char *commands[]={FORWARD,
        TOKEN ",\"command\":{\"intent\":\"BACKWARD\",\"continuous\":true}",
        TOKEN ",\"command\":{\"intent\":\"TURN_LEFT\",\"angle_deg\":90}",
        TOKEN ",\"command\":{\"intent\":\"TURN_RIGHT\",\"angle_deg\":90}"};
    for(unsigned i=0;i<4;++i) { packet("START",i+2,commands[i]); expect(peer,10,"INHIBITED","REJECTED"); }
    packet("KEEP",6,TOKEN ",\"active\":2"); expect(peer,20,"INHIBITED","REJECTED");
    expect(peer,21,"DUPLICATE","REJECTED");
    packet("KEEP",6,TOKEN ",\"active\":3"); expect(peer,22,"ID_REUSE","REJECTED");
    packet("START",7,FORWARD); expect(other,23,"PEER_MISMATCH","REJECTED");
    expect(peer,24,"INHIBITED","REJECTED");
    for(unsigned i=8;i<42;++i) { packet("KEEP",i,TOKEN ",\"active\":2"); expect(peer,25,"INHIBITED","REJECTED"); }
    packet("START",2,FORWARD); expect(peer,26,"STALE_REQUEST","REJECTED");
    packet("STOP",42,""); expect(other,27,"LOCAL_ONLY","STOPPED"); CHECK(s.local_stops==1 && !s.bound);
    packet("OPEN",1,""); expect(peer,28,"STALE_SESSION","REJECTED");
    session="33333333333333333333333333333333"; open_at(30);
    packet("CLOSE",2,""); expect(peer,31,"OK","CLOSED"); CHECK(!s.bound);

    fresh(); open_at(0);
    packet("START",2,FORWARD); expect(peer,5000,"STALE_SESSION","REJECTED");
    packet("OPEN",1,""); expect(peer,5001,"STALE_SESSION","REJECTED");
    fresh(); open_at(UINT32_MAX-1000u);
    packet("START",2,FORWARD); expect(peer,3999,"STALE_SESSION","REJECTED");
    fresh(); open_at(0); vudp_reset(&s);
    packet("START",2,FORWARD); expect(peer,2,"STALE_SESSION","REJECTED");
    session="44444444444444444444444444444444"; open_at(3);
    packet("OPEN",1,""); expect(peer,4,"DUPLICATE","REJECTED"); expect(other,5,"PEER_MISMATCH","REJECTED");
    packet("OPEN",2,""); expect(peer,6,"OPEN_REQUEST_MUST_BE_ONE","REJECTED");
    packet("START",2,TOKEN ",\"command\":{\"intent\":\"FORWARD\",\"continuous\":1}"); expect(peer,7,"BAD_PACKET","REJECTED");
    packet("START",2,TOKEN ",\"command\":{\"intent\":\"TURN_LEFT\",\"angle_deg\":45}"); expect(peer,8,"BAD_PACKET","REJECTED");
    packet("START",2,TOKEN ",\"command\":{\"intent\":\"STOP\"}"); expect(peer,9,"BAD_PACKET","REJECTED");
    packet("KEEP",2,TOKEN); expect(peer,10,"BAD_PACKET","REJECTED");
    packet("OPEN",1,",\"extra\":true"); expect(peer,11,"BAD_PACKET","REJECTED");
    packet("OPEN",1,""); raw[5]='2'; expect(peer,12,"BAD_PACKET","REJECTED");
    packet("OPEN",1,""); char *src=strstr(raw,"VOICE"); memcpy(src,"HAND ",5); /* unknown source */
    CHECK(vudp_receive(&s,raw,strlen(raw),peer,0,response,sizeof response)==0);
    (void)snprintf(raw,sizeof raw,"{\"v\":1,\"type\":\"OPEN\",\"source\":\"HAND\",\"session\":\"%s\",\"request\":1}",session);
    expect(peer,13,"WRONG_SOURCE","REJECTED");
    const char *bad[]={"", "{", "[]", "null", "{\"x\":1,\"x\":2}", "{\"a\":01}", "{\"x\":1.0}",
        "{\"a\":1e0}", "{\"a\":NaN}", "{\"a\":Infinity}", "{\"a\":\"\\u0000\"}", "{\"a\":\"raw\nline\"}",
        "{\"a\":\"\\q\"}", "{\"a\":1}trailing", "{\"a\":1,}", "{\"a\":\"\x80\"}", "\f{}", "\v{}"};
    for(unsigned i=0;i<sizeof bad/sizeof bad[0];++i)
        CHECK(vudp_receive(&s,bad[i],strlen(bad[i]),peer,0,response,sizeof response)==0);
    memset(raw,' ',513); CHECK(vudp_receive(&s,raw,513,peer,0,response,sizeof response)==0);
    packet("OPEN",1,""); CHECK(vudp_receive(&s,raw,strlen(raw)-1,peer,0,response,sizeof response)==0);
    /* Valid escaped ASCII strings are decoded just like Python's codec. */
    fresh(); (void)snprintf(raw,sizeof raw,"{\"v\":1,\"type\":\"O\\u0050EN\",\"source\":\"VOICE\",\"session\":\"%s\",\"request\":1}",session);
    expect(peer,0,"INHIBITED","NOT_AUTHORIZED");
    packet("STOP",UINT32_MAX,""); expect(peer,1,"LOCAL_ONLY","STOPPED");
    /* Bounded deterministic noise must never produce authorization. */
    uint32_t random=7;
    for(unsigned trial=0;trial<5000;++trial) {
        size_t length=trial%513;
        for(size_t j=0;j<length;++j) { random=random*1664525u+1013904223u; raw[j]=(char)(random>>24); }
        size_t n=vudp_receive(&s,raw,length,peer,0,response,sizeof response);
        CHECK(n==0 || (strstr(response,"\"active\":0") && !strstr(response,"\"authority\":\"AUTHORIZED\"")));
    }
    printf("PASS protocol: %u checks; real C handler, no hardware\n",checks); return 0;
}
