/* V2 Hand+actual STM32 platform, separately linked retained Bridge wire3/V1 core.
 * Raw bytes only cross the library boundary; no shared runtime/Hand ABI. */
#include "icr.h"
static void retained_init(icr_bridge_t *,uint64_t);
static void retained_status(icr_bridge_t *,const icr_packet_t *,uint32_t);
static bool retained_receive(icr_bridge_t *,const icr_packet_t *,uint32_t,uint32_t);
static bool retained_take(icr_bridge_t *,uint32_t,icr_packet_t *);
#define icr_bridge_init retained_init
#define icr_bridge_status retained_status
#define icr_bridge_receive retained_receive
#define icr_bridge_take retained_take
#include "test_hand_v2_platform.c"
#undef icr_bridge_init
#undef icr_bridge_status
#undef icr_bridge_receive
#undef icr_bridge_take
extern void rb_init(uint64_t);
extern int rb_status(const uint8_t *,uint32_t,uint8_t *);
extern int rb_receive(const uint8_t *,uint32_t,uint32_t);
extern int rb_take(uint32_t,uint8_t *);
static void retained_init(icr_bridge_t *b,uint64_t id)
{*b=(icr_bridge_t){.id=id};rb_init(id);}
static void retained_status(icr_bridge_t *b,const icr_packet_t *p,uint32_t t)
{
 uint8_t raw[ICR_RAW_SIZE],reply[ICR_RAW_SIZE];CHECK(icr_encode(p,raw));CHECK(rb_status(raw,t,reply));
 CHECK(icr_decode(reply,sizeof reply,&b->status));b->have_status=true;b->status_at=t;
}
static bool retained_receive(icr_bridge_t *b,const icr_packet_t *p,uint32_t at,uint32_t t)
{(void)b;uint8_t raw[ICR_RAW_SIZE];CHECK(icr_encode(p,raw));return rb_receive(raw,at,t)!=0;}
static bool retained_take(icr_bridge_t *b,uint32_t t,icr_packet_t *p)
{(void)b;uint8_t raw[ICR_RAW_SIZE];if(!rb_take(t,raw))return false;CHECK(icr_decode(raw,sizeof raw,p));return true;}
