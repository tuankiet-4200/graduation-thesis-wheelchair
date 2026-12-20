/* Actual Bridge safe_stop/line_error hooks with real RF5/core/Voice FSM. */
#define main original_bridge_main
#include "test_bridge_app.c"
#undef main
int __wrap_fcntl(int fd,int cmd,...){(void)fd;(void)cmd;return 0;}
ssize_t __wrap_read(int fd,void *buf,size_t n){(void)fd;(void)buf;(void)n;return -1;}
bool rl_use_latest(void){return true;}
bool rl_send_latest(const uint8_t *raw,size_t n,uint32_t at){(void)raw;(void)n;(void)at;return true;}
void vudp_listener_init(vudp_listener_t *s){memset(s,0,sizeof *s);s->fd=-1;}
void vudp_listener_poll(vudp_listener_t *s,bool online,uint32_t generation,uint32_t at,uint16_t port)
{(void)s;(void)online;(void)generation;(void)at;(void)port;}
static void active(void)
{
    scenario="rf_contract";vbl_init(&voice,33);hr_bridge_init(&hand_rf,33);
    voice.mode=ICR_VOICE;voice.phase=VBL_ACTIVE;voice.protocol.bound=true;
    memcpy(voice.protocol.session,"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",33);
    voice.protocol.watermark=7;voice.protocol.peer=(vudp_peer_t){123,456};
    voice.wire_active=2;voice.active=2;voice.source_valid=true;strcpy(voice.token,"not_an_authority_after_reset");
    voice.command=1;voice.now=tick;bridge.id=33;
}
int main(void)
{
    active();
    /* Same ownership transition as the production end-of-loop branch. */
    hand_rf.source_valid=true;hand_rf.source_at=1;
    hr_bridge_invalidate(&hand_rf);tick=500;
    CHECK(!hr_bridge_expire(&hand_rf,tick));CHECK(voice.phase==VBL_ACTIVE && voice.source_valid);
    safe_stop(BT_HAND_STOP,3);
    CHECK(bridge.have_stop && bridge.stop.type==ICR_STOP);
    CHECK(voice.phase==VBL_ENDING && voice.queued && voice.pending.session==0);
    CHECK(!voice.source_valid && !voice.protocol.bound && !voice.token[0]);
    safe_stop(BT_UART_LINE,16);CHECK(voice.phase==VBL_ENDING && voice.queued);
    vbl_central_available(&voice,false,tick);CHECK(!voice.central_available && voice.phase==VBL_ENDING);
    CHECK(!vbl_mode(&voice,ICR_VOICE,tick));
    voice.queued=false;voice.awaiting=true;
    icr_packet_t terminal={.type=ICR_RESULT,.source=ICR_STM32,.bridge=33,
        .hand=voice.pending.hand,.seq=voice.pending.seq,.intent=voice.pending.intent,
        .flags=ICR_R_REVOKED,.state=ICR_IDLE,.command=ICR_VOICE,.session=24,.beacon=tick};
    vbl_result(&voice,&terminal);CHECK(voice.ready_reply && voice.phase==VBL_IDLE);
    safe_stop(BT_HAND_STOP,3);CHECK(voice.ready_reply && bridge.have_stop);
    char text[513];vudp_peer_t peer;
    CHECK(vbl_reply(&voice,&peer,text,sizeof text)>0 && strstr(text,"REVOKED"));
    CHECK(peer.ip==123 && peer.port==456 && !voice.source_valid && !voice.protocol.bound);
    puts("PASS actual Bridge owner isolation, globalHandSTOP, repeated UART restriction preserves terminal-only query");
    return 0;
}
