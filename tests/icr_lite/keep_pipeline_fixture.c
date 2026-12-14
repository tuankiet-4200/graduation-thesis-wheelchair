/* Virtual-time host ABI for production Bridge/core and codec, no sockets/HAL.
 * The Python network fixture delays real RESULT datagrams, not authority logic. */
#include "voice_b_lite.h"
#include <stdlib.h>
static vbl_t gateway;
static icr_runtime_t runtime;
static uint32_t status_at;
static icr_packet_t wire(icr_packet_t packet,uint32_t now)
{
    uint8_t frame[ICR_FRAME_SIZE];icr_packet_t out={0};icr_parser_t parser={0};
    size_t length=icr_frame(&packet,frame);
    if(length!=ICR_FRAME_SIZE)abort();
    for(size_t i=0;i<length;++i){int code=icr_parse(&parser,frame[i],now,&out);if(i+1==length && code!=1)abort();}
    return out;
}
void kp_tick(uint32_t now)
{
    icr_tick(&runtime,now);vbl_tick(&gateway,now);
    if((uint32_t)(now-status_at)>=40u){
        icr_packet_t status=wire(icr_status(&runtime,now),now);vbl_status(&gateway,&status,now);status_at=now;
    }
}
static void service(uint32_t now)
{
    icr_packet_t packet;
    for(unsigned i=0;i<3 && vbl_take(&gateway,now,&packet);++i){
        packet=wire(packet,now);
        if(packet.type==ICR_STOP){if(!icr_receive(&runtime,&packet,now))abort();}
        else{
            icr_packet_t result=wire(icr_voice_receive(&runtime,&packet,true,now),now);
            vbl_result(&gateway,&result);
        }
    }
}
void kp_init(uint32_t now)
{
    icr_init(&runtime,100);vbl_init(&gateway,33);status_at=now;
    icr_packet_t status=icr_status(&runtime,now);vbl_status(&gateway,&status,now);
    if(!vbl_mode(&gateway,ICR_VOICE,now))abort();
    service(now);
    status=icr_status(&runtime,now);vbl_status(&gateway,&status,now);
}
size_t kp_receive(const char *raw,size_t n,uint32_t now,char *out,size_t capacity)
{
    kp_tick(now);size_t length=vbl_receive(&gateway,raw,n,(vudp_peer_t){123,456},now,out,capacity);
    if(length)return length;
    service(now);vudp_peer_t peer;
    return vbl_reply(&gateway,&peer,out,capacity);
}
void kp_hand_stop(uint32_t now)
{
    icr_packet_t packet={.type=ICR_STOP,.source=ICR_HAND};
    if(!icr_receive(&runtime,&packet,now))abort();
    kp_tick(now);
}
void kp_reboot(uint32_t now)
{
    icr_init(&runtime,runtime.session+100);status_at=now-40;kp_tick(now);
}
uint32_t kp_authorized(void){return runtime.authorized?1u:0u;}
uint32_t kp_starts(void){return runtime.starts;}
uint32_t kp_soft(void){return runtime.comm_soft;}
uint32_t kp_beacon(void){return runtime.beacon;}
uint32_t kp_sequence(void){return runtime.seq;}
uint32_t kp_bound(void){return gateway.protocol.bound?1u:0u;}
