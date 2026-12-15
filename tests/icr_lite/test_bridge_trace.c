/* Real Bridge app/core/trace; peripheral task and RF event scripts only. */
#define main retained_bridge_main
static void trace_hook(void);
#define BRIDGE_TRACE_HOOK trace_hook
#include "test_bridge_app.c"
#undef main
static const char *trace_case;
static bool inject_rf;
#ifdef CONFIG_B_LITE_VOICE
/* No host serial/socket access: console and listener are scripted stubs. */
int __wrap_fcntl(int fd,int cmd,...){(void)fd;(void)cmd;return 0;}
ssize_t __wrap_read(int fd,void *buffer,size_t n){(void)fd;(void)buffer;(void)n;return -1;}
void vudp_listener_init(vudp_listener_t *s){memset(s,0,sizeof *s);s->fd=-1;}
void vudp_listener_poll(vudp_listener_t *s,bool online,uint32_t generation,uint32_t at,uint16_t port)
{(void)s;(void)online;(void)generation;(void)at;(void)port;}
#endif
int __real_icr_decode_result(const uint8_t *,size_t,icr_packet_t *);
int __wrap_icr_decode_result(const uint8_t *raw,size_t n,icr_packet_t *p)
{
    if(inject_rf){inject_rf=false;return ICR_PARSE_CRC;}
    return __real_icr_decode_result(raw,n,p);
}
static void trace_hook(void)
{
    if(iteration==20){
#ifdef CONFIG_B_LITE_VOICE
        /* Fake STATUS fixture is FAULT until changed deliberately; console
         * diagnostic arming rejects it without touching transport/motion. */
        CHECK(!trace_arm(tick));bridge.status.state=ICR_READY;
        CHECK(trace_arm(tick));CHECK(!trace_arm(tick+1));
#else
        CHECK(bt_arm(&trace,tick));CHECK(!bt_arm(&trace,tick+1));
#endif
    }
    if(iteration==64){
        CHECK(trace.armed && !trace.frozen && trace_hand_seen && trace_hand.flags==ICR_VALID && !trace_hand.command);
        if(!strcmp(trace_case,"suspend") || !strcmp(trace_case,"recovered") || !strcmp(trace_case,"send_error")){
            ++g_rf_link_status.suspensions;++g_rf_link_status.timeouts;
            if(!strcmp(trace_case,"send_error"))++g_rf_link_status.send_errors;
            g_rf_link_status.tx_suspended=strcmp(trace_case,"recovered")!=0;
            g_rf_link_status.recovered=1;g_rf_link_status.diagnostic.callback.ticket=99;
            g_rf_link_status.diagnostic.callback.latency_ms=51;
            g_rf_link_status.diagnostic.first_timeout.valid=true;
            g_rf_link_status.diagnostic.first_timeout.at_ms=tick;
        }else if(!strcmp(trace_case,"line"))event_kind=UART_FRAME_ERR;
        else if(!strcmp(trace_case,"uart_crc"))status_frame(false,true);
        else if(!strcmp(trace_case,"partial"))status_frame(true,false);
        else if(!strcmp(trace_case,"rf_crc"))inject_rf=true;
        else if(!strcmp(trace_case,"voice_stop")){
#ifdef CONFIG_B_LITE_VOICE
            voice.stop_pending=true;
#else
            CHECK(0);
#endif
        }
        else if(!strcmp(trace_case,"hand_stop")){
            bridge.have_stop=true;bridge.stop=(icr_packet_t){.type=ICR_STOP,.source=ICR_HAND};
            trace_capture(BT_HAND_STOP,0);
        }else CHECK(strcmp(trace_case,"neutral")==0);
    }
    if(trace.submitted){
        CHECK(bt_host_exports==1 && (stops || link_faults));
        CHECK(bt_host_export.tx_attempted && bt_host_export.tx_ok && bt_host_export.tx_expected==49);
        CHECK(bt_host_export.event_at<=bt_host_export.tx_at);
        uint32_t hash=bt_checksum(&bt_host_export);trace_capture(BT_HARD_FAULT,1234);
        CHECK(bt_checksum(&trace.record)==hash && !bt_arm(&trace,tick));
    }
}
static void format_test(void)
{
    bt_record_t r=bt_host_export;uint32_t words[BT_WORDS];char line[100];
    memcpy(words,&r,sizeof words);
    for(unsigned i=0;i<BT_WORDS;i+=BT_LINE_WORDS){
        CHECK(bt_line(&r,i,line,sizeof line)>0);unsigned offset=999;
        CHECK(sscanf(line,"BT_DATA %u",&offset)==1 && offset==i);
        const char *c=strchr(line,' ');CHECK(c!=NULL);c=strchr(c+1,' ');
        for(unsigned j=i;j<BT_WORDS && j<i+BT_LINE_WORDS;++j){
            unsigned word=0;int n=0;CHECK(c && sscanf(c," %x%n",&word,&n)==1 && n>0);
            CHECK(word==words[j]);c+=n;
        }
    }
    CHECK(bt_line(&r,BT_WORDS,line,sizeof line)==0 && bt_line(&r,0,line,2)==0);
    uint32_t old=bt_checksum(&r);++r.detail;CHECK(bt_checksum(&r)!=old);
}
int main(int argc,char **argv)
{
    CHECK(argc==2);trace_case=argv[1];char *args[]={argv[0],"stable",NULL};
    (void)retained_bridge_main(2,args);
    if(!strcmp(trace_case,"neutral") || !strcmp(trace_case,"suspend") || !strcmp(trace_case,"recovered")){
        CHECK(!trace.frozen && !bt_host_exports && !stops);
        if(strcmp(trace_case,"neutral"))CHECK(g_rf_link_status.timeouts==1 && commands>5);
    }
    else {
        CHECK(trace.frozen && trace.submitted && bt_host_exports==1);
        unsigned reason=!strcmp(trace_case,"send_error")?BT_RF_SUSPEND:
            !strcmp(trace_case,"line")?BT_UART_LINE:!strcmp(trace_case,"uart_crc")?BT_UART_PARSE:
            !strcmp(trace_case,"partial")?BT_UART_EXPIRE:!strcmp(trace_case,"rf_crc")?BT_RF_DECODE:
            !strcmp(trace_case,"voice_stop")?BT_VOICE_STOP:BT_HAND_STOP;
        CHECK(bt_host_export.reason==reason && bt_host_export.hand_seen && bt_host_export.hand_flags==ICR_VALID);
        CHECK(bt_host_export.status_session_lo==10 && bt_host_export.hand_session_lo==10);
        if(reason==BT_RF_SUSPEND){CHECK(bt_host_export.rf_timeouts==1 && bt_host_export.cb_ticket==99 && bt_host_export.cb_latency==51);}
        if(reason==BT_UART_LINE)CHECK(bt_host_export.uart_line_mask==(1u<<UART_FRAME_ERR) && !bt_host_export.recovery_active);
        if(reason==BT_UART_PARSE)CHECK(icr_parse_recoverable((int32_t)bt_host_export.detail)); /* COBS byte flip may fail before CRC. */
        if(reason==BT_RF_DECODE)CHECK((int32_t)bt_host_export.detail==ICR_PARSE_CRC);
        if(reason==BT_UART_EXPIRE)CHECK((int32_t)bt_host_export.detail==ICR_PARSE_PARTIAL && bt_host_export.parser_used_before>0);
        format_test();
    }
    printf("PASS first-event trace %s frozen=%u exports=%u commands=%u stops=%u; fake HAL/RF only\n",trace_case,trace.frozen,bt_host_exports,commands,stops);return 0;
}
