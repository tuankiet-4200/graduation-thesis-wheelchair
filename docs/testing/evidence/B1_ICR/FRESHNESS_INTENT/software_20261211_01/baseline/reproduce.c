#include "icr.h"
#include <stdio.h>
#include <string.h>
int main(int argc,char **argv) {
 if(argc!=2)return 2;
 if(strcmp(argv[1],"invalid_liveness")==0) {
  icr_runtime_t r;icr_init(&r,10);icr_packet_t p={.type=ICR_HELLO,.source=ICR_BRIDGE,.bridge=20};icr_receive(&r,&p,0);
  p=(icr_packet_t){.type=ICR_HELLO,.source=ICR_HAND,.session=r.session,.bridge=20,.hand=30};icr_receive(&r,&p,0);
  p=(icr_packet_t){.type=ICR_COMMAND,.source=ICR_HAND,.session=r.session,.bridge=20,.hand=30,.flags=ICR_VALID,.seq=1};icr_receive(&r,&p,0);
  for(unsigned t=20;t<=180;t+=20) { p.seq++;p.beacon=t;p.flags=0;icr_receive(&r,&p,t); }
  printf("fresh INVALID stream20ms: fault=%u last_rx=%u beacon=%u accepted=%u\n",r.fault,r.last_rx,r.beacon,r.accepted);
  return r.fault?1:0;
 }
 icr_hand_t h;icr_hand_init(&h,30);icr_packet_t p={.type=ICR_STATUS,.source=ICR_STM32,.session=10,.bridge=20,.hand=30,.state=ICR_READY};icr_hand_status(&h,&p,0);
 for(unsigned t=0;t<=30;t++)icr_hand_input(&h,true,true,0,t,t);
 for(unsigned t=31;t<=60;t++)icr_hand_input(&h,false,true,0,t,t);
 printf("fresh Neutral press: intent=%u active=%u\n",h.intent,h.active);
 icr_hand_input(&h,false,false,0,61,61);
 printf("next AMBIGUOUS during initial direction dwell: intent=%u active=%u STOP=%u\n",h.intent,h.active,h.stop_pending);
 return h.active?0:1;
}
