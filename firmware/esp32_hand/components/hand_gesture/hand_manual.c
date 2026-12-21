#include "hand_manual.h"
#include <math.h>
#include <string.h>
static uint32_t crc(const uint8_t *p,size_t n)
{
    uint32_t v=UINT32_MAX;
    for(size_t i=0;i<n;++i){v^=p[i];for(unsigned b=0;b<8;++b)v=(v>>1)^((v&1u)?UINT32_C(0xedb88320):0u);}
    return ~v;
}
static void put(uint8_t *p,uint32_t v){for(unsigned i=0;i<4;++i)p[i]=(uint8_t)(v>>(i*8u));}
static uint32_t get(const uint8_t *p){uint32_t v=0;for(unsigned i=0;i<4;++i)v|=(uint32_t)p[i]<<(i*8u);return v;}
static bool reference(float p,float r){return isfinite(p)&&isfinite(r)&&fabsf(p)<=60&&fabsf(r)<=180;}
bool hm_ref_encode(float p,float r,uint8_t out[HM_REF_BYTES])
{
    if(!out||!reference(p,r))return false;
    uint32_t a,b;memcpy(&a,&p,4);memcpy(&b,&r,4);
    put(out,UINT32_C(0x484e5246));put(out+4,1);put(out+8,HM_REF_PROFILE);
    put(out+12,a);put(out+16,b);put(out+20,crc(out,20));return true;
}
bool hm_ref_decode(const uint8_t *in,size_t n,float *p,float *r)
{
    if(!in||!p||!r||n!=HM_REF_BYTES||get(in)!=UINT32_C(0x484e5246)||
       get(in+4)!=1||get(in+8)!=HM_REF_PROFILE||get(in+20)!=crc(in,20))return false;
    uint32_t a=get(in+12),b=get(in+16);float x,y;memcpy(&x,&a,4);memcpy(&y,&b,4);
    if(!reference(x,y))return false;
    *p=x;*r=y;return true;
}
bool hm_ref_apply(hand_gesture_t *g,float p,float r)
{
    if(!g||!g->initialized||!reference(p,r))return false;
    hg_config_t config=g->config;if(!hg_init(g,config))return false;
    g->reference_pitch_deg=p;g->reference_roll_deg=r;g->calibrated=true;
    return true; /* still INVALID/need_neutral, no authority */
}
bool hm_raw_valid(const hg_sample_t *s)
{
    if(!s||!s->valid)return false;
    float a=0,g=0;
    for(unsigned i=0;i<3;++i){if(!isfinite(s->accel_g[i])||!isfinite(s->gyro_dps[i]))return false;
        a+=s->accel_g[i]*s->accel_g[i];g+=s->gyro_dps[i]*s->gyro_dps[i];}
    return isfinite(a)&&a>=.64f&&a<=1.44f&&isfinite(g)&&g<=14400;
}
void hm_cal_begin(hm_cal_t *c,hg_config_t config,uint32_t now)
{
    *c=(hm_cal_t){.started=now,.active=true};
    if(!hg_init(&c->candidate,config)||!hg_begin_calibration(&c->candidate,now)){c->failed=true;c->active=false;}
}
void hm_cal_sample(hm_cal_t *c,const hg_sample_t *s,uint32_t at,uint32_t now)
{
    if(!c||!c->active||c->failed)return;
    if((uint32_t)(now-c->started)>=4000u||!hm_raw_valid(s)||(uint32_t)(now-at)>=c->candidate.config.stale_ms||
       (c->count && (!((uint32_t)(at-c->last_sample)>0 && (uint32_t)(at-c->last_sample)<c->candidate.config.stale_ms)))){c->failed=true;return;}
    uint32_t dt=c->count?at-c->last_sample:0;
    float norm=0,gyro=0,spread=0,mean2=0,excursion=0;
    for(unsigned i=0;i<3;++i){norm+=s->accel_g[i]*s->accel_g[i];gyro+=s->gyro_dps[i]*s->gyro_dps[i];}
    norm=sqrtf(norm);++c->count;c->last_sample=at;
    for(unsigned i=0;i<3;++i){float u=s->accel_g[i]/norm;
        c->integral[i]+=(s->gyro_dps[i]+c->previous_gyro[i])*.0005f*(float)dt;
        c->previous_gyro[i]=s->gyro_dps[i];
        c->integral_low[i]=fminf(c->integral_low[i],c->integral[i]);
        c->integral_high[i]=fmaxf(c->integral_high[i],c->integral[i]);
        float gs=c->integral_high[i]-c->integral_low[i];excursion+=gs*gs;
        if(c->count==1)c->low[i]=c->high[i]=u;
        c->low[i]=fminf(c->low[i],u);c->high[i]=fmaxf(c->high[i],u);
        float span=c->high[i]-c->low[i];spread+=span*span;c->sum[i]+=u;
        float mean=c->sum[i]/(float)c->count;mean2+=mean*mean;}
    hg_config_t *cfg=&c->candidate.config;
    if(sqrtf(excursion)>cfg->cal_gyro_excursion_deg||sqrtf(gyro)>cfg->cal_mean_gyro_dps||sqrtf(spread)*57.2957795f>cfg->cal_spread_deg||
       sqrtf(fmaxf(0,1-mean2))*57.2957795f>cfg->cal_rms_deg){c->failed=true;return;}
    (void)hg_update(&c->candidate,s,at,now);
    if(c->candidate.cal_restarts || (!c->candidate.calibrating && !c->candidate.calibrated))c->failed=true;
}
bool hm_cal_finish(hm_cal_t *c,uint32_t now,float *p,float *r)
{
    bool ok=c&&c->active&&!c->failed&&c->candidate.calibrated&&c->count>=50&&
        (uint32_t)(now-c->started)>=3000u && (uint32_t)(now-c->started)<4000u &&
        (uint32_t)(now-c->last_sample)<c->candidate.config.stale_ms;
    if(c)c->active=false;
    if(!ok||!p||!r)return false;
    *p=c->candidate.reference_pitch_deg;*r=c->candidate.reference_roll_deg;return true;
}

static bool store_read(const hm_store_t *s,const char *key,float *p,float *r,uint8_t bytes[HM_REF_BYTES])
{
    size_t n=HM_REF_BYTES;
    return s && s->read && s->read(s->context,key,bytes,&n) && hm_ref_decode(bytes,n,p,r);
}
bool hm_store_load(const hm_store_t *s,float *p,float *r)
{
    uint8_t bytes[HM_REF_BYTES];
    return store_read(s,"reference",p,r,bytes)||store_read(s,"previous",p,r,bytes);
}
bool hm_store_save(const hm_store_t *s,float p,float r)
{
    uint8_t bytes[HM_REF_BYTES],old[HM_REF_BYTES],check[HM_REF_BYTES];float a,b;
    if(!s||!s->write_commit||!hm_ref_encode(p,r,bytes))return false;
    if(store_read(s,"reference",&a,&b,old) && !s->write_commit(s->context,"previous",old,sizeof old))return false;
    return s->write_commit(s->context,"reference",bytes,sizeof bytes) &&
           store_read(s,"reference",&a,&b,check) && memcmp(bytes,check,sizeof bytes)==0;
}
