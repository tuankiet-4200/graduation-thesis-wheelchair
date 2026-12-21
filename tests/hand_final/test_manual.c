#include "hand_manual.h"
#include "triple_click.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
static tc_t t;static uint32_t now;static unsigned modes,prepare,commit;
static void poll(bool high,bool neutral,bool safe,unsigned n)
{for(unsigned i=0;i<n;++i,++now){modes+=tc_manual_step(&t,high,neutral,safe,now)?1u:0u;prepare+=t.manual_prepare?1u:0u;commit+=t.manual_commit?1u:0u;}}
static void init(void){tc_config_t c;tc_defaults(&c);assert(tc_init(&t,&c));now=0;modes=prepare=commit=0;poll(true,true,true,30);}
static void prefix(void){poll(false,true,true,150);poll(true,true,true,150);poll(false,true,true,150);poll(true,true,true,150);}
static hg_sample_t pose(float pitch,float roll)
{float p=pitch*.01745329252f,r=roll*.01745329252f;return (hg_sample_t){.valid=true,.accel_g={-sinf(p),cosf(p)*sinf(r),cosf(p)*cosf(r)}};}
static hg_config_t cfg(void){hg_config_t c=hg_default_config();c.enter_deg=14;c.neutral_deg=12;c.backward_enter_deg=13;c.neutral_dwell_ms=40;c.mapping_verified=true;return c;}
typedef struct {uint8_t bytes[2][HM_REF_BYTES];size_t len[2];unsigned writes,fail;} store_fake_t;
static bool read_fake(void *ctx,const char *key,uint8_t *bytes,size_t *n)
{
 store_fake_t *f=ctx;unsigned slot=!strcmp(key,"previous")?1u:0u;
 if(!f->len[slot]||*n<f->len[slot])return false;
 *n=f->len[slot];memcpy(bytes,f->bytes[slot],*n);return true;
}
static bool write_fake(void *ctx,const char *key,const uint8_t *bytes,size_t n)
{
 store_fake_t *f=ctx;unsigned slot=!strcmp(key,"previous")?1u:0u;
 if(++f->writes==f->fail)return false;
 assert(n==HM_REF_BYTES);memcpy(f->bytes[slot],bytes,n);f->len[slot]=n;return true;
}
int main(void)
{
 init();prefix();poll(false,true,true,150);poll(true,true,true,30);assert(modes==1 && prepare==1 && !commit);poll(true,true,true,1000);assert(modes==1);
 init();prefix();poll(false,true,true,3020);assert(prepare==1 && !commit && !modes);poll(false,true,true,1);assert(commit==1 && !modes);poll(false,true,true,4000);assert(commit==1);poll(true,true,true,1000);
 for(unsigned hold=401;hold<3000;hold+=500){init();prefix();poll(false,true,true,hold);poll(true,true,true,1000);assert(!modes&&!commit);}
 init();prefix();poll(false,false,true,3100);assert(!modes && commit==1); /* old Neutral not required */
 init();prefix();poll(false,true,true,1000);poll(false,true,false,20);poll(false,true,true,3100);assert(!commit && !modes);
 init();poll(false,true,true,5000);assert(!prepare && !commit && !modes); /* ordinary hold */
 hm_cal_t cal;hg_config_t c=cfg();hg_sample_t s=pose(20,-30);float p=0,r=0;
 hm_cal_begin(&cal,c,0);for(uint32_t at=0;at<=3000;at+=20)hm_cal_sample(&cal,&s,at,at);
 assert(hm_cal_finish(&cal,3000,&p,&r));assert(fabsf(p-20)<.01f&&fabsf(r+30)<.01f);
 uint8_t bytes[HM_REF_BYTES];assert(hm_ref_encode(p,r,bytes));float x,y;assert(hm_ref_decode(bytes,sizeof bytes,&x,&y));assert(!hm_ref_decode(bytes,sizeof bytes-1,&x,&y));
 for(unsigned i=0;i<HM_REF_BYTES;++i){bytes[i]^=1;assert(!hm_ref_decode(bytes,sizeof bytes,&x,&y));bytes[i]^=1;}
 store_fake_t storage={0};hm_store_t store={&storage,read_fake,write_fake};
 assert(!hm_store_load(&store,&x,&y));assert(hm_store_save(&store,20,-30));
 assert(hm_store_load(&store,&x,&y)&&x==20&&y==-30);
 for(unsigned fail=1;fail<=2;++fail){storage.writes=0;storage.fail=fail;
  assert(!hm_store_save(&store,15,5));assert(hm_store_load(&store,&x,&y)&&x==20&&y==-30);}
 storage.fail=0;storage.writes=0;assert(hm_store_save(&store,15,5));assert(hm_store_load(&store,&x,&y)&&x==15&&y==5);
 storage.bytes[0][10]^=1;assert(hm_store_load(&store,&x,&y)&&x==20&&y==-30); /* interrupted/corrupt new record */
 storage.len[1]=5;assert(!hm_store_load(&store,&x,&y));
 hand_gesture_t g;assert(hg_init(&g,c));assert(!g.calibrated);assert(hm_ref_apply(&g,p,r));assert(g.calibrated&&g.need_neutral && g.state==HG_INVALID);
 /* interrupted/invalid calibration cannot mutate the previous active reference */
 hm_cal_begin(&cal,c,0);for(uint32_t at=0;at<1500;at+=20)hm_cal_sample(&cal,&s,at,at);
 assert(!hm_cal_finish(&cal,1500,&x,&y));assert(g.reference_pitch_deg==p);
 hm_cal_begin(&cal,c,0);hg_sample_t moving=s;moving.gyro_dps[0]=10;
 hm_cal_sample(&cal,&moving,0,0);assert(cal.failed);assert(!hm_cal_finish(&cal,3000,&x,&y));assert(g.reference_pitch_deg==p);
 hm_cal_begin(&cal,c,0);moving.valid=false;hm_cal_sample(&cal,&moving,0,0);assert(cal.failed);
 /* exact backward13, hysteresis above12, Neutral at12; other directions14 */
 assert(hm_ref_apply(&g,0,0));g.config.filter_tau_ms=.001f;uint32_t at=0;
 for(unsigned n=0;n<8;++n,at+=20){s=pose(0,0);hg_update(&g,&s,at,at);}assert(g.state==HG_NEUTRAL);
 for(unsigned n=0;n<20;++n,at+=20){s=pose(-13.01f,0);hg_update(&g,&s,at,at);}assert(g.state==HG_BACKWARD);
 for(unsigned n=0;n<10;++n,at+=20){s=pose(-12.2f,0);hg_update(&g,&s,at,at);}assert(g.state==HG_BACKWARD);
 for(unsigned n=0;n<10;++n,at+=20){s=pose(-11.99f,0);hg_update(&g,&s,at,at);}assert(g.state==HG_NEUTRAL);
 for(unsigned n=0;n<10;++n,at+=20){s=pose(0,0);hg_update(&g,&s,at,at);}
 for(unsigned n=0;n<10;++n,at+=20){s=pose(13.1f,0);hg_update(&g,&s,at,at);}assert(g.state!=HG_FORWARD);
 for(unsigned n=0;n<10;++n,at+=20){s=pose(14.1f,0);hg_update(&g,&s,at,at);}assert(g.state==HG_FORWARD);
 puts("PASS manual calibration/reference integrity/gesture arbitration/backward hysteresis");return 0;
}
