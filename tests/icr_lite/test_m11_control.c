#define SESSION_NATIVE_NO_MAIN
#include "test_voice_session_native.c"
static unsigned query_id;
static void control(const char *type,const char *mode)
{
    char raw[513],extra[32]="";if(mode)(void)snprintf(extra,sizeof extra,",\"mode\":\"%s\"",mode);
    int n=snprintf(raw,sizeof raw,"{\"v\":2,\"type\":\"%s\",\"source\":\"VOICE\",\"session\":\"cccccccccccccccccccccccccccccccc\",\"request\":%u%s}",type,++query_id,extra);
    size_t got=vs_receive(raw,(size_t)n,last_json,sizeof last_json);if(got)last_json[got]='\0';else run_ms(20);
}
int main(int argc,char **argv)
{
    CHECK(argc==2);vs_init(2000000);const char *c=argv[1];
    if(!strcmp(c,"read")){
        uint32_t saved_rx=g_icr_stm32.runtime.last_rx,saved_seq=g_icr_stm32.runtime.voice_seq;
        control("QUERY_STATUS",NULL);CHECK(strstr(last_json,"\"kind\":\"B_LITE_CONTROL\"")!=NULL);
        CHECK(strstr(last_json,"\"mode\":\"VOICE\"") && strstr(last_json,"\"output_off\":true"));
        CHECK(g_icr_stm32.runtime.last_rx==saved_rx && g_icr_stm32.runtime.voice_seq==saved_seq && !vs_starts() && !vs_authorized());
        for(unsigned i=0;i<8;++i){run_ms(50);control("QUERY_STATUS",NULL);}CHECK(!vs_starts() && !vs_authorized());
    }else if(!strcmp(c,"mode")){
        vs_released_mode_input();
        control("MODE_REQUEST","HAND");CHECK(strstr(last_json,"\"status\":\"ACK\"") && gateway.mode==ICR_HAND);
        control("MODE_REQUEST","VOICE");CHECK(strstr(last_json,"\"status\":\"REJECT\"")); /* no fresh released HAND proof */
        icr_packet_t hand={.type=ICR_COMMAND,.source=ICR_HAND,.session=g_icr_stm32.runtime.session,
            .bridge=33,.hand=55,.seq=1,.beacon=now,.flags=ICR_INPUT_VALID};frame(hand);run_ms(5);
        for(unsigned k=0;k<7;++k){hand.seq++;hand.beacon=now;frame(hand);run_ms(30);}
        control("MODE_REQUEST","VOICE");CHECK(strstr(last_json,"\"status\":\"ACK\"") && gateway.mode==ICR_VOICE);
        CHECK(!vs_starts() && !vs_authorized());
        run_ms(240);vs_mode(ICR_HAND);run_ms(20);CHECK(gateway.mode==ICR_HAND); /* shared replay sequence */
    }else if(!strcmp(c,"busy")){
        arm();uint32_t source_at=gateway.source_at,saved_seq=gateway.wire_seq;
        control("MODE_REQUEST","HAND");CHECK(strstr(last_json,"BUSY"));
        const char *raw="{\"v\":2,\"type\":\"ARM\",\"source\":\"VOICE\",\"session\":\"dddddddddddddddddddddddddddddddd\",\"request\":1}";
        CHECK(vs_receive(raw,strlen(raw),last_json,sizeof last_json));CHECK(strstr(last_json,"BUSY"));
        CHECK(gateway.source_at==source_at && gateway.wire_seq==saved_seq && gateway.phase==VBL_ARMED && !vs_starts());
    }else if(!strcmp(c,"active")){
        begin();run_ms(40);uint32_t at=gateway.source_at,saved_seq=gateway.wire_seq;
        control("QUERY_STATUS",NULL);CHECK(strstr(last_json,"\"mode\":\"VOICE\"") && strstr(last_json,"\"state\":\"ACTIVE\""));
        CHECK(gateway.source_at==at && gateway.wire_seq==saved_seq && vs_starts()==1);
        control("MODE_REQUEST","HAND");CHECK(strstr(last_json,"BUSY"));
        send_request("STOP",0);run_ms(20);CHECK(!vs_authorized() && !vs_output());
    }else if(!strcmp(c,"preempt")){
        control("QUERY_STATUS",NULL);
        /* A physical gesture preempts only a read-only query, never motion. */
        char raw[513];int n=snprintf(raw,sizeof raw,"{\"v\":2,\"type\":\"QUERY_STATUS\",\"source\":\"VOICE\",\"session\":\"cccccccccccccccccccccccccccccccc\",\"request\":99}");
        CHECK(!vs_receive(raw,(size_t)n,last_json,sizeof last_json));icr_packet_t old=gateway.pending;
        CHECK(vbl_control_stop(&gateway,now));CHECK(!gateway.app_control && gateway.pending.flags==ICR_V_STOP);
        icr_packet_t reply={.type=ICR_RESULT,.source=ICR_STM32,.bridge=old.bridge,.hand=old.hand,.seq=old.seq,.flags=ICR_R_STATUS};
        vbl_result(&gateway,&reply);CHECK(gateway.pending.flags==ICR_V_STOP);CHECK(!vs_starts());
    }else if(!strcmp(c,"schema")){
        const char *bad[]={
          "{\"v\":1,\"type\":\"QUERY_STATUS\",\"source\":\"VOICE\",\"session\":\"cccccccccccccccccccccccccccccccc\",\"request\":1}",
          "{\"v\":2,\"type\":\"MODE_REQUEST\",\"source\":\"VOICE\",\"session\":\"cccccccccccccccccccccccccccccccc\",\"request\":1,\"mode\":\"OFF\"}",
          "{\"v\":2,\"type\":\"MODE_REQUEST\",\"source\":\"VOICE\",\"session\":\"cccccccccccccccccccccccccccccccc\",\"request\":1,\"mode\":\"HAND\",\"mode\":\"VOICE\"}"};
        for(unsigned i=0;i<3;++i){vudp_request_t q={0};CHECK(vudp_decode(bad[i],strlen(bad[i]),&q)!=2);}
        CHECK(!vs_starts());
    }else if(!strcmp(c,"timeout")){
        uint32_t stops=g_icr_stm32.runtime.stops;vs_drop_results(1);control("QUERY_STATUS",NULL);run_ms(125);
        CHECK(strstr(last_json,"CENTRAL_REJECTED_OR_TIMEOUT"));CHECK(!gateway.stop_pending && g_icr_stm32.runtime.stops==stops && !vs_starts());
    }else CHECK(0);
    printf("PASS M11 control %s profile%u checks%u\n",c,B2_ALLOW_VM,checks);return 0;
}
