/* Fresh native tests; production gesture/RF/Bridge/central code, no IO. */
#include "triple_click.h"
#include "hand_mode_bridge.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static unsigned checks,groups;
#define C(x) do{++checks;if(!(x)){fprintf(stderr,"line %d: %s\n",__LINE__,#x);assert(x);}}while(0)
static tc_t t;
static uint32_t clock_ms;
static unsigned gestures;
static tc_diag_t diagnostics[64];static unsigned diagnostic_count;
static void sample(bool high,bool neutral,unsigned duration)
{for(unsigned i=0;i<duration;++i){
    if(tc_step(&t,high,neutral,clock_ms))++gestures;
    tc_diag_t d;if(tc_diag_take(&t,&d)){C(diagnostic_count<64);diagnostics[diagnostic_count++]=d;C(!tc_diag_take(&t,&d));}
    ++clock_ms;
}}
static void init(uint32_t at)
{tc_config_t c;tc_defaults(&c);C(tc_init(&t,&c));clock_ms=at;gestures=0;diagnostic_count=0;sample(true,true,30);}
static void click(unsigned low,unsigned gap){sample(false,true,low);sample(true,true,gap);}
static bool reason_seen(tc_reason_t reason)
{for(unsigned i=0;i<diagnostic_count;++i)if(diagnostics[i].reason==reason)return true;return false;}
static void gesture_tests(void)
{
    tc_config_t defaults;tc_defaults(&defaults);C(MB_DEBOUNCE_MS==20 && defaults.press_min_ms==60 && defaults.press_max_ms==400 && defaults.gap_min_ms==60 && defaults.gap_max_ms==600 && defaults.total_ms==2000);
    init(0);click(60,60);C(!gestures);click(60,60);C(!gestures);sample(false,true,60);sample(true,true,20);C(!gestures);sample(true,true,1);C(gestures==1);++groups;
    C(diagnostic_count==6 && diagnostics[0].edge==TC_PRESS && diagnostics[0].press_ms==20);
    C(diagnostics[1].edge==TC_RELEASE && diagnostics[1].clicks==1 && diagnostics[1].press_ms==60);
    C(diagnostics[2].edge==TC_PRESS && diagnostics[2].gap_ms==60);
    C(diagnostics[5].reason==TC_COMPLETE && diagnostics[5].clicks==3 && diagnostics[5].total_ms==320); /* No1s minimum. */
    sample(true,true,10000);C(diagnostic_count==6); /* No held/idle/poll flood. */
    init(0);click(400,390);click(400,390);click(400,21);C(gestures==1 && reason_seen(TC_COMPLETE));C(diagnostics[5].total_ms==2000);++groups;
    init(0);click(400,391);click(400,390);click(400,21);C(!gestures && reason_seen(TC_TOTAL_EXPIRED));++groups;
    init(0);click(60,600);click(60,600);click(60,21);C(gestures==1);++groups;
    init(UINT32_MAX-250);click(100,100);click(100,100);click(100,30);C(gestures==1);++groups;
    const unsigned presses[]={19,59,60,61,399,400,401,500};
    for(unsigned i=0;i<8;++i){init(0);click(presses[i],100);click(100,100);click(100,700);C(gestures==(unsigned)(presses[i]>=60 && presses[i]<=400));++groups;}
    const unsigned gaps[]={59,60,61,599,600,601};
    for(unsigned i=0;i<6;++i){init(0);click(100,gaps[i]);click(100,100);click(100,700);C(gestures==(unsigned)(gaps[i]>=60 && gaps[i]<=600));++groups;}
    init(0);click(59,100);C(reason_seen(TC_PRESS_SHORT));++groups;
    init(0);click(401,100);C(reason_seen(TC_PRESS_LONG));++groups;
    init(0);click(100,59);click(100,100);C(reason_seen(TC_GAP_SHORT));++groups;
    init(0);click(100,602);C(reason_seen(TC_GAP_EXPIRED));++groups;
    init(0);click(100,601);click(100,100);C(reason_seen(TC_GAP_LONG));++groups;
    init(0);click(100,100);sample(false,false,50);sample(false,true,50);sample(true,true,100);click(100,700);C(!gestures && reason_seen(TC_ELIGIBILITY_LOST));++groups;
    init(0);click(100,100);sample(false,true,100);sample(true,true,1);sample(false,true,1);sample(true,true,100);click(100,700);C(!gestures && reason_seen(TC_RELEASE_BOUNCE));++groups;
    init(0);for(int i=0;i<6;++i)click(100,100);C(gestures==1);sample(true,true,700);for(int i=0;i<3;++i)click(100,100);C(gestures==2);++groups;
    init(1000);click(100,100);clock_ms=1;for(int i=0;i<2;++i)click(100,100);C(!gestures && reason_seen(TC_CLOCK_REVERSED));++groups;
    tc_config_t c={60,250,80,350,500};C(tc_init(&t,&c));clock_ms=0;gestures=0;sample(true,true,30);for(int i=0;i<3;++i)click(100,100);C(!gestures);++groups;
    init(0);for(int i=0;i<3;++i){sample(false,true,10);sample(true,true,30);}C(!gestures);++groups;
    init(0);click(100,700);C(!gestures && reason_seen(TC_GAP_EXPIRED));++groups; /* Single. */
    init(0);click(100,100);click(100,700);C(!gestures && reason_seen(TC_GAP_EXPIRED));++groups; /* Double. */
    init(0);click(2000,700);C(!gestures && reason_seen(TC_PRESS_LONG));++groups; /* Long hold. */
    init(0);sample(false,true,10);sample(false,false,1);C(reason_seen(TC_ELIGIBILITY_LOST));sample(true,true,700);C(!gestures);++groups;
    init(0);click(100,100);click(100,100);sample(false,true,100);sample(true,true,19);sample(true,false,1);sample(true,true,700);C(!gestures && reason_seen(TC_ELIGIBILITY_LOST));++groups;
    C(!tc_diag_take(NULL,NULL));C(!strcmp(tc_edge_name(TC_RELEASE),"RELEASE") && !strcmp(tc_reason_name(TC_PRESS_LONG),"PRESS_LONG"));
}
static icr_runtime_t central;
static hr_bridge_t rf;
static hr_hand_t handset;
static icr_hand_t publisher;
static vbl_t v;
static hmb_t b;
static uint32_t now;
static unsigned mode_requests;
static hr_packet_t request(uint32_t id,uint32_t attempt,uint8_t op)
{
    icr_packet_t status=icr_status(&central,now);hr_packet_t c;
    hr_bridge_context(&rf,status.session);C(hr_bridge_challenge(&rf,&status,now,&c));
    C(hr_hand_challenge(&handset,&publisher,&c,now));
    return (hr_packet_t){.type=HR_MODE_REQUEST,.bridge=20,.session=c.session,.hand=30,.seq=id,.intent=attempt,
        .command=op,.flags=HR_SAMPLE|ICR_VALID,.challenge=c.challenge,.after=1,.age=0};
}
static void setup(uint8_t mode)
{
    now=100;mode_requests=0;b=(hmb_t){0};rf=(hr_bridge_t){0};handset=(hr_hand_t){0};icr_hand_init(&publisher,30);
    icr_init(&central,10);icr_mode(&central,mode);hr_bridge_init(&rf,20);vbl_init(&v,20);
    icr_packet_t s=icr_status(&central,now);vbl_status(&v,&s,now);
}
static void send_control(hr_packet_t p)
{++now;hmb_receive(&b,&rf,&v,&p,now);}
static void pump(bool stationary)
{
    icr_packet_t input={.type=ICR_COMMAND,.source=ICR_HAND,.session=central.session,.bridge=20,.hand=30,
        .seq=now,.beacon=now,.flags=ICR_INPUT_VALID};
    C(icr_receive(&central,&input,now));hmb_input_forwarded(&b,&input,now);
    icr_packet_t p;
    if(vbl_take(&v,now,&p)){
        if(p.type==ICR_MODE)++mode_requests;
        icr_packet_t reply=icr_voice_receive(&central,&p,stationary,now);
        if(reply.type){hmb_result(&b,&v,&reply,now);vbl_result(&v,&reply);}
    }
    ++now;icr_packet_t s=icr_status(&central,now);vbl_status(&v,&s,now);hmb_tick(&b,&v,now);
}
static void run(bool stationary){for(unsigned i=0;i<8 && hmb_busy(&b);++i)pump(stationary);}
static void bridge_tests(void)
{
    for(unsigned direction=0;direction<2;++direction){
        uint8_t mode=direction?ICR_VOICE:ICR_HAND;setup(mode);hr_packet_t p=request(1,1,HM_TOGGLE);send_control(p);run(true);
        C(b.ready && b.reply.flags==HM_CONFIRMED && mode_requests==1 && !central.starts && !central.authorized);
        C(central.selected==(direction?ICR_HAND:ICR_VOICE));
        p=request(1,1,HM_TOGGLE);send_control(p);run(true);C(mode_requests==1); /* replay freshly re-enveloped */
        p=request(1,2,HM_QUERY);send_control(p);run(true);C(b.reply.flags==HM_STATUS && mode_requests==1);++groups;
        p=request(1,1,HM_TOGGLE);unsigned rejected=b.rejected;send_control(p);C(b.rejected==rejected+1);++groups;
        p=request(2,1,HM_TOGGLE);send_control(p);run(true);C(mode_requests==2 && central.selected==mode);++groups;
    }
    setup(ICR_HAND);hr_packet_t p=request(1,1,HM_TOGGLE);send_control(p);run(false);
    C(mode_requests==1 && b.reply.flags==HM_REFUSED && central.selected==ICR_HAND && !central.authorized);++groups;
    setup(ICR_VOICE);central.authorized=true;central.state=ICR_RUNNING;central.command=1;
    icr_packet_t s=icr_status(&central,now);vbl_status(&v,&s,now);p=request(1,1,HM_TOGGLE);send_control(p);
    C(!hmb_busy(&b) && !v.queued && !mode_requests);++groups;
    setup(ICR_VOICE);icr_fault(&central,ICR_MOTION);s=icr_status(&central,now);vbl_status(&v,&s,now);
    /* Binding challenges intentionally remain available in FAULT, never permission. */
    s.state=ICR_IDLE;s.intent=0;hr_packet_t ch;C(hr_bridge_challenge(&rf,&s,now,&ch));
    p=(hr_packet_t){.type=HR_MODE_REQUEST,.bridge=20,.session=s.session,.hand=30,.seq=1,.intent=1,.flags=9,.challenge=ch.challenge,.after=1};
    send_control(p);C(!v.queued && central.fault==ICR_MOTION && central.selected==ICR_VOICE);++groups;
    /* Direct MODE still cannot bypass fault; F-01 entry retains fault. */
    icr_packet_t m={.type=ICR_MODE,.source=ICR_BRIDGE,.bridge=20,.session=central.session,.seq=1,.beacon=now,.command=ICR_HAND};
    icr_packet_t r=icr_voice_receive(&central,&m,true,now);C(r.flags!=ICR_R_MODE && central.selected==ICR_VOICE);
    m.session=central.session;m.beacon=now;++m.seq;r=icr_recovery_mode_hand(&central,&m,true,now);
    C(r.flags==ICR_R_MODE && central.selected==ICR_HAND && central.fault==ICR_MOTION && !central.authorized);++groups;
    setup(ICR_HAND);p=request(1,1,HM_TOGGLE);send_control(p);
    const char *open="{\"v\":2,\"session\":\"11111111111111111111111111111111\",\"request\":1,\"source\":\"VOICE\",\"type\":\"ARM\"}";
    char out[512];vudp_peer_t peer={.ip=123,.port=999};size_t n=vbl_receive(&v,open,strlen(open),peer,now,out,sizeof out);
    C(n && strstr(out,"MODE_PENDING"));
    char stop[512];strcpy(stop,open);char *word=strstr(stop,"ARM");memmove(word+4,word+3,strlen(word+3)+1);memcpy(word,"STOP",4);
    n=vbl_receive(&v,stop,strlen(stop),peer,now,out,sizeof out);C(!n && v.queued && v.pending.flags==ICR_V_STOP);
    hmb_tick(&b,&v,now);C(!hmb_busy(&b) && b.reply.flags==HM_UNKNOWN && !v.control_lock);++groups;
    setup(ICR_HAND);p=request(1,1,HM_TOGGLE);send_control(p);hmb_cancel(&b,&v);C(!v.queued && v.stop_pending && b.reply.flags==HM_UNKNOWN);++groups;
    setup(ICR_HAND);p=request(1,1,HM_TOGGLE);send_control(p);now+=21;vbl_tick(&v,now);hmb_tick(&b,&v,now);C(b.reply.flags==HM_UNKNOWN && !v.control_lock && !mode_requests);++groups;
    setup(ICR_HAND);p=request(1,1,HM_TOGGLE);p.after=0;send_control(p);C(!hmb_busy(&b) && b.rejected==1);++groups;
    setup(ICR_HAND);p=request(1,1,HM_TOGGLE);now+=120;send_control(p);C(!hmb_busy(&b));++groups;
    setup(ICR_HAND);p=request(1,1,HM_TOGGLE);send_control(p);send_control(p);run(true);
    C(mode_requests==1 && b.reply.flags==HM_CONFIRMED);++groups;
    setup(ICR_VOICE);p=request(9,2,HM_QUERY);send_control(p);run(true);
    C(mode_requests==0 && b.reply.flags==HM_STATUS && central.selected==ICR_VOICE);++groups;
    setup(ICR_HAND);p=request(1,1,HM_TOGGLE);send_control(p);
    icr_packet_t wire;C(vbl_take(&v,now,&wire));r=icr_voice_receive(&central,&wire,true,now);
    icr_packet_t bad=r;++bad.intent;hmb_result(&b,&v,&bad,now);C(b.state==HMB_STOP);
    hmb_result(&b,&v,&r,now);vbl_result(&v,&r);C(b.state==HMB_STATUS);
    s=icr_status(&central,++now);++s.session;vbl_status(&v,&s,now);hmb_tick(&b,&v,now);C(!v.queued && !mode_requests);
    now+=HM_UI_MS;hmb_tick(&b,&v,now);C(b.reply.flags==HM_UNKNOWN && !v.control_lock);++groups;
    setup(ICR_HAND);p=request(1,1,HM_TOGGLE);send_control(p);
    C(vbl_take(&v,now,&wire));r=icr_voice_receive(&central,&wire,true,now);hmb_result(&b,&v,&r,now);vbl_result(&v,&r);
    icr_fault(&central,ICR_MOTION);s=icr_status(&central,++now);vbl_status(&v,&s,now);hmb_tick(&b,&v,now);
    C(!v.queued && central.fault==ICR_MOTION && central.selected==ICR_HAND && b.reply.flags==HM_UNKNOWN);++groups;
    setup(ICR_HAND);v.protocol.bound=true;p=request(1,1,HM_TOGGLE);send_control(p);C(!hmb_busy(&b) && !mode_requests && b.reply.flags==HM_UNKNOWN);++groups;
    setup(ICR_HAND);p=request(1,1,HM_TOGGLE);send_control(p);run(true);p=request(1,1,HM_TOGGLE);p.hand=31;send_control(p);run(true);
    p=request(2,1,HM_TOGGLE);p.hand=30;unsigned rejected=b.rejected;send_control(p);C(b.rejected==rejected+1 && mode_requests==2);++groups;
}
static void immediate_deadman(void)
{
    icr_hand_t h;icr_hand_init(&h,30);
    icr_packet_t context={.type=ICR_STATUS,.source=ICR_STM32,.bridge=20,.session=10,.beacon=1,.state=ICR_IDLE};
    icr_hand_status(&h,&context,1);
    tc_config_t cfg;tc_defaults(&cfg);tc_t observer;C(tc_init(&observer,&cfg));
    for(uint32_t at=10;at<100;++at){
        bool high=at<40;uint8_t cmd=at>60?1u:0u;
        icr_hand_input(&h,high,true,false,cmd,at,at);
        C(!tc_step(&observer,high,!cmd,at));
        if(at==60)C(h.active && h.restrict_pending);
        if(at==61)C(h.active && h.command==1); /* No extra click wait for movement. */
    }
    icr_hand_input(&h,true,true,false,0,100,100);
    C(h.stop_pending && !h.active && !h.command); /* First HIGH, zero debounce wait. */
    icr_packet_t stop;C(icr_hand_take(&h,100,100,true,&stop) && stop.type==ICR_STOP);++groups;
}
static void hand_tests(void)
{
    setup(ICR_HAND);hm_hand_t h={0};hr_packet_t p=request(1,1,HM_TOGGLE),out;
    hm_hand_gesture(&h,20,now+1);C(!hm_hand_packet(&h,&handset,30,now+1,now+1,true,&out));
    ++now;p=request(1,1,HM_TOGGLE);C(hm_hand_packet(&h,&handset,30,now+1,now+1,true,&out));
    C(out.seq==1 && out.intent==1 && out.command==HM_TOGGLE);uint8_t raw[HR_BYTES];C(hr_encode(&out,raw));C(raw[0]==5 && hr_decode(raw,sizeof raw,&p)==1);
    h.assembling=false;h.waiting=true;h.sent_at=now;
    p.type=HR_MODE_RESULT;p.flags=HM_CONFIRMED;p.command=ICR_VOICE;p.after=p.age=0;
    ++p.intent;C(!hm_hand_result(&h,&p,30));--p.intent;
    hm_hand_tick(&h,now+500);C(h.uncertain && !h.known && !hm_hand_result(&h,&p,30));++groups;
    now+=501;hm_hand_gesture(&h,20,now);C(h.serial==1 && h.attempt==2 && h.query);
    p=request(1,2,HM_QUERY);++now;C(hm_hand_packet(&h,&handset,30,now,now,true,&out));C(out.command==HM_QUERY);
    h.assembling=false;h.waiting=true;p=out;p.type=HR_MODE_RESULT;p.flags=HM_STATUS;p.command=ICR_VOICE;p.after=p.age=0;
    C(hm_hand_result(&h,&p,30) && h.known && !h.uncertain);C(!hm_hand_result(&h,&p,30));++groups;
    hm_hand_gesture(&h,20,now);C(h.serial==2 && !h.query);h.assembling=false;h.waiting=true;
    p.seq=2;p.intent=1;p.flags=HM_REFUSED;C(hm_hand_result(&h,&p,30) && h.known && h.outcome==HM_REFUSED);++groups;
    h=(hm_hand_t){.serial=12,.bridge=19,.uncertain=true};hm_hand_gesture(&h,20,now);
    C(h.query && h.serial==12); /* New Bridge cannot turn unknown into another toggle. */
    h=(hm_hand_t){.serial=12,.bridge=20,.uncertain=true};hm_hand_gesture(&h,20,now);
    C(h.query && h.serial==12 && h.attempt==1);++groups;
    h=(hm_hand_t){0};hm_hand_gesture(&h,20,now);hm_hand_tick(&h,now+201);
    C(!h.assembling && h.uncertain && h.outcome==HM_UNKNOWN);++groups;
    p=(hr_packet_t){.type=HR_MODE_REQUEST,.session=10,.bridge=20,.hand=30,.challenge=1,.seq=1,.intent=1,.flags=9,.after=1};
    C(hr_encode(&p,raw));raw[0]=4;uint16_t crc;C(proto_crc16(raw,44,&crc)==PROTO_OK);raw[44]=(uint8_t)crc;raw[45]=(uint8_t)(crc>>8);
    C(hr_decode(raw,sizeof raw,&out)==ICR_PARSE_SCHEMA);++groups;
    h=(hm_hand_t){.serial=UINT32_MAX-1};hm_hand_gesture(&h,20,now);C(h.exhausted && !h.assembling);++groups;
}
int main(void){gesture_tests();immediate_deadman();bridge_tests();hand_tests();printf("PASS Triple Click: %u groups / %u checks\n",groups,checks);return 0;}
