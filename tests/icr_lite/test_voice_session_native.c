#include "voice_session_fixture.c"
static char nonce[33],last_json[513];
static uint32_t pc_at,rid;
static void run_ms(unsigned count)
{
    for(unsigned i=0;i<count;++i){vs_tick(now+1u);char out[513];size_t n=vs_poll(out,sizeof out);if(n){memcpy(last_json,out,n);last_json[n]='\0';}}
}
static void send_request(const char *type,uint32_t elapsed)
{
    char raw[513],extra[200]="";
    if(!strcmp(type,"START"))
        (void)snprintf(extra,sizeof extra,",\"token\":\"%s\",\"elapsed\":%lu,\"command\":{\"intent\":\"FORWARD\",\"continuous\":true}",nonce,(unsigned long)elapsed);
    if(!strcmp(type,"KEEP"))
        (void)snprintf(extra,sizeof extra,",\"token\":\"%s\",\"elapsed\":%lu,\"active\":2",nonce,(unsigned long)elapsed);
    int n=snprintf(raw,sizeof raw,"{\"v\":2,\"type\":\"%s\",\"session\":\"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\",\"source\":\"VOICE\",\"request\":%lu%s}",type,(unsigned long)++rid,extra);
    CHECK(n>0 && (size_t)n<sizeof raw);size_t reply=vs_receive(raw,(size_t)n,last_json,sizeof last_json);
    if(reply)last_json[reply]='\0';
}
static void arm(void)
{
    send_request("ARM",0);run_ms(20);CHECK(strstr(last_json,"\"authority\":\"AUTHORIZED\"")!=NULL);
    char *p=strstr(last_json,"\"token\":\"");CHECK(p!=NULL);memcpy(nonce,p+9,32);nonce[32]='\0';pc_at=now;
    CHECK(!vs_authorized() && !vs_starts());
}
static void begin(void)
{arm();send_request("START",now-pc_at);run_ms(20);CHECK(vs_authorized() && vs_starts()==1);}
#ifndef SESSION_NATIVE_NO_MAIN
int main(int argc,char **argv)
{
    CHECK(argc==2);const char *c=argv[1];vs_init(!strcmp(c,"wrap")?UINT32_MAX-200u:2000000u);
    if(!strcmp(c,"arm")){
        arm();run_ms(501);CHECK(!vs_authorized() && !vs_starts() && gateway.phase==VBL_IDLE && !gateway.token[0]);
    }else if(!strcmp(c,"run") || !strcmp(c,"wrap") || !strcmp(c,"results")){
        begin();if(!strcmp(c,"results"))vs_drop_results(1);
        for(unsigned i=0;i<18;++i){run_ms(50);send_request("KEEP",now-pc_at);}
        run_ms(10);CHECK(vs_authorized() && vs_starts()==1 && !vs_fault());
        CHECK(B2_ALLOW_VM?vs_output():!vs_output());vs_drop_results(0);
        send_request("STOP",0);run_ms(20);CHECK(!vs_authorized() && !vs_output());
        run_ms(500);CHECK(!vs_authorized() && vs_starts()==1);
    }else if(!strcmp(c,"loss")){
        begin();send_request("KEEP",now-pc_at);uint32_t generated=now;vs_drop_stops(1);
        run_ms(480);CHECK(!vs_authorized() && !vs_output() && vs_starts()==1);
        CHECK((uint32_t)(vs_stop_time()-generated)<=460u);
        CHECK(gateway.phase==VBL_IDLE && !gateway.source_valid);
    }else if(!strcmp(c,"uart")){
        begin();uint32_t beacon=vs_beacon();vs_uart(0);run_ms(200);
        CHECK(!vs_authorized() && !vs_output() && (uint32_t)(vs_stop_time()-beacon)<=160u);
    }else if(!strcmp(c,"replay")){
        begin();send_request("KEEP",now-pc_at);run_ms(5);uint32_t source_at=gateway.source_at;
        --rid;send_request("KEEP",now-pc_at);CHECK(gateway.source_at==source_at);
        send_request("KEEP",0);run_ms(30);CHECK(!vs_authorized() && !gateway.source_valid);
        send_request("START",now-pc_at);run_ms(20);CHECK(!vs_authorized() && vs_starts()==1);
    }else if(!strcmp(c,"future")){
        begin();send_request("KEEP",4000);run_ms(20);CHECK(!vs_authorized() && !gateway.source_valid);
        vudp_request_t req={0};const char *bad="{\"v\":2,\"type\":\"KEEP\",\"source\":\"VOICE\",\"session\":\"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\",\"request\":5,\"token\":\"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb\",\"active\":2,\"elapsed\":4294967295}";
        CHECK(vudp_decode(bad,strlen(bad),&req)==1);
    }else CHECK(0);
    printf("PASS Voice session native profile=%u %s: %lu checks; production UART/Bridge, fake IO\n",B2_ALLOW_VM,c,(unsigned long)checks);return 0;
}
#endif
