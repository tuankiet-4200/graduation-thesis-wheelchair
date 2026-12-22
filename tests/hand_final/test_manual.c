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
static void prefix_at(bool neutral){poll(false,neutral,true,150);poll(true,neutral,true,150);poll(false,neutral,true,150);poll(true,neutral,true,150);}
static void prefix(void){prefix_at(true);}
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
 init();prefix_at(false);poll(false,false,true,3100);assert(prepare==1 && commit==1 && !modes); /* outside from first click */
 init();prefix_at(false);poll(false,false,true,150);poll(true,false,true,1000);assert(!modes&&!commit); /* outside short3 cannot switch */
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
 hand_gesture_t restored;assert(hg_init(&restored,c));assert(hm_ref_apply(&restored,x,y));
 assert(restored.reference_pitch_deg==15 && restored.reference_roll_deg==5 && restored.need_neutral && restored.state==HG_INVALID);
 storage.bytes[0][10]^=1;assert(hm_store_load(&store,&x,&y)&&x==20&&y==-30); /* interrupted/corrupt new record */
 storage.len[1]=5;assert(!hm_store_load(&store,&x,&y));
 hand_gesture_t g;assert(hg_init(&g,c));assert(!g.calibrated);assert(hm_ref_apply(&g,p,r));assert(g.calibrated&&g.need_neutral && g.state==HG_INVALID);
 /* interrupted/invalid calibration cannot mutate the previous active reference */
 hm_cal_begin(&cal,c,0);for(uint32_t at=0;at<1500;at+=20)hm_cal_sample(&cal,&s,at,at);
 assert(!hm_cal_finish(&cal,1500,&x,&y));assert(g.reference_pitch_deg==p);
 hm_cal_begin(&cal,c,0);hg_sample_t moving=s;moving.gyro_dps[0]=10;
 hm_cal_sample(&cal,&moving,0,0);assert(cal.failed&&cal.reason==HM_CAL_GYRO);assert(!hm_cal_finish(&cal,3000,&x,&y));assert(g.reference_pitch_deg==p);
 hm_cal_begin(&cal,c,0);moving.valid=false;hm_cal_sample(&cal,&moving,0,0);assert(cal.failed&&cal.reason==HM_CAL_RAW);
 hm_cal_begin(&cal,c,0);hm_cal_sample(&cal,&s,0,c.stale_ms);assert(cal.reason==HM_CAL_STALE);
 hm_cal_begin(&cal,c,0);hm_cal_sample(&cal,&s,0,4000);assert(cal.reason==HM_CAL_TIMEOUT);
 hm_cal_begin(&cal,c,0);hm_cal_sample(&cal,&s,0,0);hm_cal_sample(&cal,&s,0,0);assert(cal.reason==HM_CAL_SAMPLE_ORDER);
 hm_cal_begin(&cal,c,UINT32_MAX-1000u);
 for(uint32_t i=0;i<=150;++i){uint32_t at=UINT32_MAX-1000u+i*20u;hm_cal_sample(&cal,&s,at,at);}
 assert(hm_cal_finish(&cal,UINT32_MAX-1000u+3000u,&x,&y));
 /* Replace an existing reference with a pose well outside its Neutral region.
  * Candidate isolation + fake persistent store; no ESP NVS/hardware execution. */
 {
  hand_gesture_t active,reboot;store_fake_t disk={0};hm_store_t saved={&disk,read_fake,write_fake};
  assert(hg_init(&active,c)&&hm_ref_apply(&active,20,-30));assert(hm_store_save(&saved,20,-30));
  hg_sample_t replacement=pose(-10,25);float np=0,nr=0;
  hm_cal_begin(&cal,c,0);
  for(uint32_t at=0;at<=1000;at+=20)hm_cal_sample(&cal,&replacement,at,at);
  assert(!hm_cal_finish(&cal,1000,&np,&nr));
  assert(active.reference_pitch_deg==20&&active.reference_roll_deg==-30);
  assert(hm_store_load(&saved,&x,&y)&&x==20&&y==-30);
  hm_cal_begin(&cal,c,0);
  for(uint32_t at=0;at<=3000;at+=20)hm_cal_sample(&cal,&replacement,at,at);
  assert(hm_cal_finish(&cal,3000,&np,&nr));assert(fabsf(np+10)<.01f&&fabsf(nr-25)<.01f);
  assert(active.reference_pitch_deg==20&&active.reference_roll_deg==-30);
  assert(hm_store_save(&saved,np,nr)&&hm_ref_apply(&active,np,nr));
  assert(active.need_neutral&&active.state==HG_INVALID);
  assert(hg_init(&reboot,c)&&hm_store_load(&saved,&x,&y)&&hm_ref_apply(&reboot,x,y));
  assert(fabsf(reboot.reference_pitch_deg+10)<.01f&&fabsf(reboot.reference_roll_deg-25)<.01f);
  assert(reboot.need_neutral&&reboot.state==HG_INVALID);
 }
 /* exact backward13, hysteresis above12, Neutral at12; other directions14 */
 assert(hm_ref_apply(&g,0,0));g.config.filter_tau_ms=.001f;uint32_t at=0;
 for(unsigned n=0;n<8;++n,at+=20){s=pose(0,0);hg_update(&g,&s,at,at);}assert(g.state==HG_NEUTRAL);
 for(unsigned n=0;n<20;++n,at+=20){s=pose(-13.01f,0);hg_update(&g,&s,at,at);}assert(g.state==HG_BACKWARD);
 for(unsigned n=0;n<10;++n,at+=20){s=pose(-12.2f,0);hg_update(&g,&s,at,at);}assert(g.state==HG_BACKWARD);
 for(unsigned n=0;n<10;++n,at+=20){s=pose(-11.99f,0);hg_update(&g,&s,at,at);}assert(g.state==HG_NEUTRAL);
 for(unsigned n=0;n<10;++n,at+=20){s=pose(0,0);hg_update(&g,&s,at,at);}
 for(unsigned n=0;n<10;++n,at+=20){s=pose(13.1f,0);hg_update(&g,&s,at,at);}assert(g.state!=HG_FORWARD);
 for(unsigned n=0;n<10;++n,at+=20){s=pose(14.1f,0);hg_update(&g,&s,at,at);}assert(g.state==HG_FORWARD);
 /* Actual final mounting: axis1/sign-1 means Backward is positive roll. */
 c.forward_axis=1;c.forward_sign=-1;c.left_sign=-1;c.filter_tau_ms=.001f;
 assert(hg_init(&g,c)&&hm_ref_apply(&g,0,0));at=0;
 for(unsigned n=0;n<8;++n,at+=20){s=pose(0,0);hg_update(&g,&s,at,at);}
 for(unsigned n=0;n<10;++n,at+=20){s=pose(0,12.9f);hg_update(&g,&s,at,at);}assert(g.state!=HG_BACKWARD);
 for(unsigned n=0;n<10;++n,at+=20){s=pose(0,13.01f);hg_update(&g,&s,at,at);}assert(g.state==HG_BACKWARD);
 for(unsigned n=0;n<10;++n,at+=20){s=pose(0,12.2f);hg_update(&g,&s,at,at);}assert(g.state==HG_BACKWARD);
 for(unsigned n=0;n<10;++n,at+=20){s=pose(0,11.99f);hg_update(&g,&s,at,at);}assert(g.state==HG_NEUTRAL);
 puts("PASS manual calibration/reference integrity/gesture arbitration/backward hysteresis");return 0;
}
