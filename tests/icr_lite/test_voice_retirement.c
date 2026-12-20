/* Actual STM32 UART/Motion/PI + Bridge terminal-query contract, fake IO only. */
#define SESSION_NATIVE_NO_MAIN
#include "test_voice_session_native.c"

static void restrict_now(void)
{
#ifdef RETIREMENT_LEGACY_REPRO
    vbl_reset(&gateway); /* Exact previously deployed safe_stop action. */
#else
    vbl_restrict(&gateway,now);
#endif
}
static void clear_last(void){memset(last_json,0,sizeof last_json);}
int main(int argc,char **argv)
{
    CHECK(argc==2);const char *c=argv[1];vs_init(!strcmp(c,"wrap")?UINT32_MAX-400u:2000000u);
    begin();run_ms(50);send_request("KEEP",now-pc_at);run_ms(10);clear_last();
    uint32_t old_starts=vs_starts(),at=now;uint64_t old_epoch=g_icr_stm32.runtime.session;
    restrict_now();
    CHECK(!gateway.protocol.bound && !gateway.source_valid && !gateway.token[0] && gateway.active==0);
    CHECK(gateway.phase==VBL_ENDING && gateway.queued && gateway.pending.session==0);
    CHECK(gateway.pending.flags==ICR_V_KEEP && gateway.pending.intent!=0);
    if(!strcmp(c,"unavailable") || !strcmp(c,"STOP"))vbl_central_available(&gateway,false,now);
    if(!strcmp(c,"repeated")){
        vbl_restrict(&gateway,now);vbl_central_available(&gateway,false,now);
        CHECK(gateway.phase==VBL_ENDING && gateway.queued);
    }
    if(!strcmp(c,"loss")){
        vs_uart(0);run_ms(180);
        CHECK(!vs_authorized() && !vs_output() && !gateway.source_valid);
        CHECK(!strstr(last_json,"REVOKED") && !strstr(last_json,"STOPPED"));
        CHECK((uint32_t)(vs_stop_time()-at)<=160u);
    }else if(!strcmp(c,"STOP")){
        send_request("STOP",0);run_ms(25);CHECK(strstr(last_json,"STOPPED") && !vs_output());
    }else{
        run_ms(4);send_request("KEEP",now-pc_at); /* No STALE_SESSION overtakes terminal query. */
        CHECK(!strstr(last_json,"STALE_SESSION"));run_ms(30);
        CHECK(strstr(last_json,"\"authority\":\"REVOKED\"") && !strstr(last_json,"CONTINUING"));
        CHECK(!vs_authorized() && !vs_output() && g_icr_stm32.runtime.session>old_epoch);
        CHECK((uint32_t)(vs_stop_time()-at)<=20u);
    }
    if(!strcmp(c,"unavailable")){
        /* Fresh UUID still cannot ARM while shared transport not admitted. */
        const char *arm="{\"v\":2,\"type\":\"ARM\",\"source\":\"VOICE\",\"session\":\"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb\",\"request\":1}";
        char out[513];size_t n=vs_receive(arm,strlen(arm),out,sizeof out);CHECK(n>0);out[n]='\0';
        CHECK(strstr(out,"CENTRAL_UNAVAILABLE"));
        CHECK(!vbl_mode(&gateway,ICR_VOICE,now));
        vbl_central_available(&gateway,true,now);run_ms(20);
    }
    send_request("START",now-pc_at);run_ms(20);CHECK(!vs_authorized());
    run_ms(350);CHECK(vs_starts()==old_starts && !vs_output() && !gateway.source_valid);
    printf("PASS retirement %s: checks=%lu; actual central terminal, no renewed authority/restart\n",c,(unsigned long)checks);
    return 0;
}
