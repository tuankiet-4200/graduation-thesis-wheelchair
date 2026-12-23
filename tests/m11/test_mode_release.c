/* Released input is a mode witness only: real codecs/RF/central, no devices. */
#include "icr.h"
#include "hand_rf.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static icr_runtime_t r;
static uint32_t now=100,serial;
static icr_packet_t input(bool held)
{
 return (icr_packet_t){.type=ICR_COMMAND,.source=ICR_HAND,.bridge=20,.hand=30,
 .session=r.session,.seq=++serial,.beacon=now,.flags=(uint8_t)(ICR_INPUT_VALID|(held?ICR_INPUT_HELD:0))};
}
static void proof(bool held){icr_packet_t p=input(held);assert(icr_receive(&r,&p,now));}
static icr_packet_t control(unsigned flag,bool stationary)
{
 icr_packet_t p={.type=ICR_VOICE_REQUEST,.source=ICR_VOICE,.bridge=20,.hand=99,
 .session=r.session,.seq=++serial,.beacon=now,.flags=(uint8_t)flag};
 return icr_voice_receive(&r,&p,stationary,now);
}
static void reset(unsigned mode){icr_init(&r,10);icr_mode(&r,(uint8_t)mode);now=100;serial=0;}
static void cases(void)
{
 for(unsigned mode=ICR_HAND;mode<=ICR_VOICE;mode+=3){
  reset(mode);proof(false);
  assert(!r.released && !r.have_rx && !r.authorized && !r.hand_neutral && !r.starts);
  icr_packet_t q=control(ICR_V_QUERY,true);assert(q.age&ICR_Q_HAND_RELEASED);
  q=control(mode==ICR_HAND?ICR_V_MODE_VOICE:ICR_V_MODE_HAND,true);
  assert(q.flags==ICR_R_MODE && r.selected!=mode && !r.starts && !r.authorized);
  assert(!(control(ICR_V_QUERY,true).age&ICR_Q_HAND_RELEASED)); /* no old epoch reuse */
 }
 for(unsigned which=0;which<9;++which){
  reset(ICR_HAND);proof(false);
  if(which==0)proof(true);
  if(which==1)now+=ICR_BEACON_MS;
  if(which==2)icr_fault(&r,ICR_MOTION);
  if(which==3){r.authorized=true;r.state=ICR_RUNNING;r.command=1;}
  if(which==4)r.intent=4;
  if(which==5){r.selected=ICR_VOICE;r.released=true;r.have_rx=true;r.voice_outcome=ICR_R_AUTHORIZED;r.last_rx=now;r.beacon=now;}
  if(which==6)r.input_seen=false;
  if(which==7){now=1;r.input_beacon=2;} /* backwards/invalid clock */
  icr_packet_t q=control(ICR_V_MODE_VOICE,which!=8);
  assert(q.flags!=ICR_R_MODE && !r.starts);
 }
 reset(ICR_VOICE);proof(false);icr_packet_t p=input(true);p.bridge=21;
 assert(!icr_receive(&r,&p,now) || !r.bridge); /* unbound identities bind to mode owner via accepted mode */
 reset(ICR_HAND);proof(false);p=input(true);assert(icr_receive(&r,&p,now));
 assert(!icr_receive(&r,&p,now));assert(!(control(ICR_V_QUERY,true).age&ICR_Q_HAND_RELEASED));
 reset(ICR_VOICE);now=UINT32_MAX-10;proof(false);now=5;
 assert(control(ICR_V_MODE_HAND,true).flags==ICR_R_MODE); /* bounded tick wrap */
 /* Released mode input cannot serve as the Neutral/press motion proof or K0. */
 reset(ICR_HAND);proof(false);
 p=(icr_packet_t){.type=ICR_COMMAND,.source=ICR_HAND,.bridge=20,.hand=30,.session=r.session,
 .seq=100,.beacon=now,.intent=1,.command=1,.flags=ICR_VALID|ICR_PRESS|ICR_ENABLE};
 assert(!icr_receive(&r,&p,now) && !r.starts && !r.authorized);
 /* Ordinary release -> Neutral -> fresh press -> direction remains available. */
 icr_hand_t h;icr_hand_init(&h,30);icr_packet_t s=icr_status(&r,now);s.bridge=20;icr_hand_status(&h,&s,now);
 for(unsigned i=0;i<30;++i){++now;icr_hand_input(&h,true,true,false,1,now,now);}assert(!h.qualified && !h.active);
 for(unsigned i=0;i<30;++i){++now;icr_hand_input(&h,false,true,false,1,now,now);}assert(!h.active);
 for(unsigned i=0;i<30;++i){++now;icr_hand_input(&h,true,true,false,0,now,now);}assert(h.qualified);
 for(unsigned i=0;i<21;++i){++now;icr_hand_input(&h,false,true,false,0,now,now);}assert(h.active && !h.moved);
 ++now;icr_hand_input(&h,false,true,false,1,now,now);assert(h.active && h.command==1);
 ++now;icr_hand_input(&h,true,true,false,1,now,now);assert(!h.active && h.stop_pending);
 /* New mode-input bits must remain orthogonal to ordinary V2 restriction.
  * Real path: released report9 -> press-in-Neutral31 -> dwell/restrict28 ->7.
  * The restrict packet carries neither VALID nor ENABLE and may not become
  * a fabricated Neutral; it only retains the current already-qualified hold. */
 reset(ICR_HAND);
 p=(icr_packet_t){.type=ICR_COMMAND,.source=ICR_HAND,.bridge=20,.hand=30,.session=r.session,
 .seq=++serial,.beacon=now,.flags=ICR_VALID|ICR_INPUT_VALID};
 assert(icr_receive(&r,&p,now) && r.released && !r.starts);
 p.seq=++serial;p.intent=1;p.flags=ICR_VALID|ICR_ENABLE|ICR_PRESS|ICR_INPUT_VALID|ICR_INPUT_HELD;
 assert(icr_receive(&r,&p,now) && r.hand_control && r.hand_neutral && !r.starts);
 uint64_t before_transition=r.session;
 p.seq=++serial;p.flags=ICR_PRESS|ICR_INPUT_VALID|ICR_INPUT_HELD;
 assert(icr_receive(&r,&p,now) && r.session==before_transition && r.hand_control && !r.authorized && !r.starts);
 icr_runtime_t wrong=r;icr_packet_t bad=p;bad.seq++;bad.intent++;
 assert(icr_receive(&wrong,&bad,now) && wrong.session!=before_transition && !wrong.authorized);
 p.seq=++serial;p.flags=ICR_VALID|ICR_ENABLE|ICR_PRESS;p.command=1;
 assert(icr_receive(&r,&p,now) && r.starts==1 && r.authorized);
 p=(icr_packet_t){.type=ICR_STOP,.source=ICR_HAND};assert(icr_receive(&r,&p,now) && !r.authorized);
 /* Rebooted Hand/Bridge retire an idle epoch, then need a NEW proof.
  * They do not become motion binding or revive movement. */
 reset(ICR_VOICE);r.bridge=20;r.hand=30;proof(false);uint64_t old_epoch=r.session;
 p=input(false);p.hand=31;assert(!icr_receive(&r,&p,now) && r.session!=old_epoch && !r.input_seen && !r.authorized);
 p.session=r.session;p.seq=1;assert(icr_receive(&r,&p,now));assert(control(ICR_V_MODE_HAND,true).flags==ICR_R_MODE);
 reset(ICR_VOICE);proof(false);old_epoch=r.session;r.authorized=true;r.state=ICR_RUNNING;r.command=1;
 p=input(false);p.hand=31;assert(!icr_receive(&r,&p,now) && r.session==old_epoch && r.authorized); /* no inactive-source revocation */
 reset(ICR_VOICE);proof(false);p=input(false);p.bridge=21;assert(!icr_receive(&r,&p,now));
 p.session=r.session;p.seq=1;assert(icr_receive(&r,&p,now));
 p=(icr_packet_t){.type=ICR_MODE,.source=ICR_BRIDGE,.session=r.session,.bridge=20,.seq=1,.beacon=now,.command=ICR_HAND};
 assert(icr_voice_receive(&r,&p,true,now).flags!=ICR_R_MODE);
 p.bridge=21;assert(icr_voice_receive(&r,&p,true,now).flags==ICR_R_MODE && !r.starts);
 /* Existing restrictive MODE OFF and cross-source STOP still revoke immediately. */
 reset(ICR_HAND);r.authorized=true;r.state=ICR_RUNNING;r.command=1;
 p=(icr_packet_t){.type=ICR_MODE,.source=ICR_BRIDGE,.bridge=20,.session=r.session,.seq=5,.beacon=now,.command=0};
 (void)icr_voice_receive(&r,&p,false,now);assert(!r.authorized && !r.command && r.output_inhibited);
 reset(ICR_HAND);r.authorized=true;r.state=ICR_RUNNING;r.command=1;
 p=(icr_packet_t){.type=ICR_STOP,.source=ICR_VOICE}; /* normal Voice STOP uses the request path */
 assert(control(ICR_V_STOP,false).flags==ICR_R_STOPPED && !r.authorized && r.output_inhibited);
 /* Mode-only RF validation never creates a source lease; it checks raw age/replay. */
 hr_bridge_t rf;hr_bridge_init(&rf,20);hr_packet_t ch;
 s=icr_status(&r,now);assert(hr_bridge_challenge(&rf,&s,now,&ch));
 hr_packet_t hp={.type=HR_REPORT,.session=s.session,.bridge=20,.hand=30,.challenge=ch.challenge,
 .seq=1,.after=1,.flags=HR_SAMPLE|HR_INPUT_VALID};
 assert(hr_bridge_input(&rf,&hp,now+1,&p));assert(p.flags==ICR_INPUT_VALID && !rf.source_valid && !rf.released);
 assert(!hr_bridge_input(&rf,&hp,now+1,&p));hp.hand=31;hp.seq=1;assert(hr_bridge_input(&rf,&hp,now+2,&p));
 hp.hand=30;hp.seq=2;assert(!hr_bridge_input(&rf,&hp,now+3,&p)); /* old boot retired, not re-enveloped */
 hp.hand=31;assert(!hr_bridge_input(&rf,&hp,now+HR_TTL_MS,&p));
}
int main(void){cases();puts("PASS mode release: both directions, held/stale/fault/authority, epoch/replay/wrap, no motion credit, ordinary deadman");}
