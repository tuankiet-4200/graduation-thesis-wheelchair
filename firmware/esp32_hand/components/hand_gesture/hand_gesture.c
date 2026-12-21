#include "hand_gesture.h"
#include <math.h>
#include <stddef.h>

#define RAD_TO_DEG 57.29577951308232f
#define CAL_SAMPLES 50u
#define MAX_POSE_DEG 60.0f

hg_config_t hg_default_config(void)
{
    return (hg_config_t){.enter_deg=20,.neutral_deg=10,.filter_tau_ms=80,
        .dwell_ms=120,.stale_ms=100,.forward_axis=0,.forward_sign=1,.left_sign=1,
        .cal_settle_ms=200,.cal_window_ms=1000,.cal_deadline_ms=3000,
        .cal_spread_deg=6,.cal_rms_deg=2,.cal_mean_gyro_dps=5,.cal_gyro_excursion_deg=8};
}
bool hg_init(hand_gesture_t *g,hg_config_t c)
{
    if(g==NULL) return false;
    *g=(hand_gesture_t){.state=HG_INVALID,.reason=HG_CAL_REQUIRED};
    if(!isfinite(c.enter_deg) || !isfinite(c.neutral_deg) || !isfinite(c.filter_tau_ms) ||
       c.neutral_deg<=0 || c.enter_deg<=c.neutral_deg || c.enter_deg>45 ||
       !isfinite(c.backward_enter_deg) || (c.backward_enter_deg!=0 &&
       (c.backward_enter_deg<=c.neutral_deg || c.backward_enter_deg>45)) ||
       c.filter_tau_ms<=0 || c.filter_tau_ms>1000 || c.dwell_ms==0 || c.dwell_ms>2000 ||
       (c.neutral_dwell_ms && (c.neutral_dwell_ms<40u || c.neutral_dwell_ms>c.dwell_ms)) ||
       c.stale_ms==0 || c.stale_ms>1000 || c.forward_axis>1 ||
       (c.forward_sign!=1 && c.forward_sign!=-1) || (c.left_sign!=1 && c.left_sign!=-1) ||
       c.cal_settle_ms>1000 || c.cal_window_ms<1000 || c.cal_window_ms>1500 ||
       c.cal_deadline_ms<=c.cal_settle_ms+c.cal_window_ms || c.cal_deadline_ms>5000 ||
       !isfinite(c.cal_spread_deg) || c.cal_spread_deg<=0 || c.cal_spread_deg>15 ||
       !isfinite(c.cal_rms_deg) || c.cal_rms_deg<=0 || c.cal_rms_deg>5 ||
       c.cal_rms_deg>=c.cal_spread_deg ||
       !isfinite(c.cal_mean_gyro_dps) || c.cal_mean_gyro_dps<=0 || c.cal_mean_gyro_dps>10 ||
       !isfinite(c.cal_gyro_excursion_deg) || c.cal_gyro_excursion_deg<=0 || c.cal_gyro_excursion_deg>15)
        return false;
    g->config=c; g->initialized=true; g->need_neutral=true; return true;
}
bool hg_begin_calibration(hand_gesture_t *g,uint32_t now)
{
    if(g==NULL || !g->initialized) return false;
    hg_config_t config=g->config;
    *g=(hand_gesture_t){.config=config,.initialized=true,.calibrating=true,
        .state=HG_INVALID,.reason=HG_CALIBRATING,.need_neutral=true,.cal_started_ms=now};
    return true;
}
static void count_reject(hand_gesture_t *g,hg_cal_cause_t cause)
{
    if(g->cal_rejects[cause]<UINT32_MAX) ++g->cal_rejects[cause];
}
static void invalidate(hand_gesture_t *g,hg_reason_t reason,hg_cal_cause_t cause)
{
    if(g==NULL || !g->initialized) return;
    if(g->calibrating) count_reject(g,cause);
    g->state=HG_INVALID; g->reason=reason; g->pending=HG_INVALID;
    g->calibrating=false; g->filtered=false; g->have_sample=false;
    g->need_neutral=true; g->pitch_deg=g->roll_deg=0;
}
void hg_invalidate(hand_gesture_t *g,hg_reason_t reason)
{
    invalidate(g,reason,reason==HG_ACCEL?HG_CAL_INVALID_ACCEL:HG_CAL_OTHER);
}
void hg_poll(hand_gesture_t *g,uint32_t now)
{
    if(g==NULL || !g->initialized) return;
    if(g->calibrating && (uint32_t)(now-g->cal_started_ms)>=g->config.cal_deadline_ms)
        hg_invalidate(g,HG_CAL_TIMEOUT);
    else if(g->have_sample && (uint32_t)(now-g->last_sample_ms)>=g->config.stale_ms)
        hg_invalidate(g,HG_STALE);
}
static void angles(const float a[3],float *pitch,float *roll)
{
    *pitch=atan2f(-a[0],sqrtf(a[1]*a[1]+a[2]*a[2]))*RAD_TO_DEG;
    *roll=atan2f(a[1],a[2])*RAD_TO_DEG;
}
static float relative(float angle,float reference)
{
    float r=angle-reference; /* atan2 ranges bound this to [-360,360]. */
    if(r>180) r-=360;
    if(r<-180) r+=360;
    return r;
}
static void dwell(hand_gesture_t *g,hg_state_t candidate,uint32_t at)
{
    if(candidate==HG_INVALID || candidate==HG_AMBIGUOUS) {
        g->state=candidate; g->pending=HG_INVALID; return;
    }
    if(g->state==candidate) { g->pending=HG_INVALID; g->reason=HG_OK; return; }
    if(g->pending!=candidate) { g->pending=candidate; g->pending_since_ms=at; }
    uint32_t required=candidate==HG_NEUTRAL && g->config.neutral_dwell_ms?
        g->config.neutral_dwell_ms:g->config.dwell_ms;
    if((uint32_t)(at-g->pending_since_ms)>=required) {
        g->state=candidate; g->reason=HG_OK;
        if(candidate==HG_NEUTRAL) g->need_neutral=false;
    } else {
        g->state=g->need_neutral?HG_INVALID:HG_AMBIGUOUS; g->reason=HG_DWELL;
    }
}
/* Discard a moving window, not the explicit attempt or its absolute timeout.
 * This sample is fresh but cannot contribute to the neutral reference. */
static void reject_cal_window(hand_gesture_t *g,const hg_sample_t *s,uint32_t at,hg_cal_cause_t cause)
{
    g->state=HG_INVALID; g->reason=HG_CAL_MOTION; g->pending=HG_INVALID;
    g->cal_count=0; g->filtered=false;
    if(g->cal_restarts<UINT32_MAX) ++g->cal_restarts;
    count_reject(g,cause);
    for(unsigned i=0;i<3;++i) {
        g->cal_sum[i]=0; g->previous_g[i]=s->accel_g[i];
    }
    g->have_sample=true; g->last_sample_ms=at;
}
/* Bounded stable-pose window, O(1) work/storage. Unit gravity rejects orientation
 * changes without mistaking small norm changes for tilt. Short gyro integration
 * is ONLY a window-local motion check, never an orientation/yaw estimate. */
static void calibration_sample(hand_gesture_t *g,const hg_sample_t *s,uint32_t at,uint32_t dt,float acc2)
{
    if((uint32_t)(at-g->cal_started_ms)<g->config.cal_settle_ms) {
        g->reason=HG_CAL_SETTLING; return;
    }
    if(g->cal_count>=128u) { hg_invalidate(g,HG_CAL_MOTION); return; }
    if(g->cal_count==0) {
        g->cal_window_started_ms=at; dt=0;
        g->cal_spread_deg=g->cal_rms_deg=g->cal_mean_gyro_dps=g->cal_gyro_excursion_deg=0;
        for(unsigned i=0;i<3;++i) {
            g->cal_sum[i]=0; g->cal_integral[i]=0;
            g->cal_integral_min[i]=g->cal_integral_max[i]=0;
        }
    }
    float norm=sqrtf(acc2),spread2=0,gyro_span2=0,mean2=0,mean_gyro2=0;
    ++g->cal_count;
    for(unsigned i=0;i<3;++i) {
        float u=s->accel_g[i]/norm;
        if(g->cal_count==1) g->cal_min[i]=g->cal_max[i]=u;
        g->cal_min[i]=fminf(g->cal_min[i],u); g->cal_max[i]=fmaxf(g->cal_max[i],u);
        float span=g->cal_max[i]-g->cal_min[i]; spread2+=span*span;
        g->cal_sum[i]+=u;
        float mean=g->cal_sum[i]/(float)g->cal_count; mean2+=mean*mean;
        if(dt!=0) g->cal_integral[i]+=(s->gyro_dps[i]+g->cal_previous_gyro[i])*0.0005f*(float)dt;
        g->cal_previous_gyro[i]=s->gyro_dps[i];
        g->cal_integral_min[i]=fminf(g->cal_integral_min[i],g->cal_integral[i]);
        g->cal_integral_max[i]=fmaxf(g->cal_integral_max[i],g->cal_integral[i]);
        float gs=g->cal_integral_max[i]-g->cal_integral_min[i]; gyro_span2+=gs*gs;
    }
    uint32_t elapsed=at-g->cal_window_started_ms;
    if(elapsed!=0) for(unsigned i=0;i<3;++i) {
        float mean=g->cal_integral[i]*1000.0f/(float)elapsed; mean_gyro2+=mean*mean;
    }
    /* Small-angle chord-equivalent degrees, conservative component-box spread. */
    g->cal_spread_deg=sqrtf(spread2)*RAD_TO_DEG;
    g->cal_rms_deg=sqrtf(fmaxf(0,1.0f-mean2))*RAD_TO_DEG;
    g->cal_mean_gyro_dps=sqrtf(mean_gyro2);
    g->cal_gyro_excursion_deg=sqrtf(gyro_span2);
    if(g->cal_spread_deg>g->config.cal_spread_deg) {
        reject_cal_window(g,s,at,HG_CAL_ACCEL_VARIATION); return;
    }
    if(g->cal_gyro_excursion_deg>g->config.cal_gyro_excursion_deg) {
        reject_cal_window(g,s,at,HG_CAL_GYRO); return;
    }
    g->reason=HG_CALIBRATING;
    if(g->cal_count<CAL_SAMPLES || elapsed<g->config.cal_window_ms) return;
    if(g->cal_rms_deg>g->config.cal_rms_deg) {
        reject_cal_window(g,s,at,HG_CAL_ACCEL_VARIATION); return;
    }
    if(g->cal_mean_gyro_dps>g->config.cal_mean_gyro_dps) {
        reject_cal_window(g,s,at,HG_CAL_GYRO); return;
    }
    angles(g->cal_sum,&g->reference_pitch_deg,&g->reference_roll_deg);
    if(fabsf(g->reference_pitch_deg)>MAX_POSE_DEG) { hg_invalidate(g,HG_POSE); return; }
    g->calibrated=true; g->calibrating=false; g->reason=HG_DWELL;
}
hg_state_t hg_update(hand_gesture_t *g,const hg_sample_t *s,uint32_t at,uint32_t now)
{
    if(g==NULL || !g->initialized) return HG_INVALID;
    hg_poll(g,now);
    if(s==NULL || !s->valid) { hg_invalidate(g,HG_IO); return g->state; }
    if((uint32_t)(now-at)>=g->config.stale_ms) {
        hg_invalidate(g,HG_STALE); return g->state;
    }
    uint32_t dt=20;
    if(g->have_sample) {
        dt=at-g->last_sample_ms;
        if(dt==0 || dt>=UINT32_C(0x80000000)) {
            hg_invalidate(g,HG_TIME); return g->state;
        }
    }
    for(unsigned i=0;i<3;++i) {
        if(!isfinite(s->accel_g[i])) {
            invalidate(g,HG_NONFINITE,HG_CAL_INVALID_ACCEL); return g->state;
        }
        if(!isfinite(s->gyro_dps[i])) { hg_invalidate(g,HG_NONFINITE); return g->state; }
    }
    float acc2=0,gyro2=0,change2=0;
    for(unsigned i=0;i<3;++i) {
        acc2+=s->accel_g[i]*s->accel_g[i];
        gyro2+=s->gyro_dps[i]*s->gyro_dps[i];
        float d=s->accel_g[i]-g->previous_g[i]; change2+=d*d;
    }
    if(!isfinite(acc2) || acc2<0.8f*0.8f || acc2>1.2f*1.2f) {
        hg_invalidate(g,HG_ACCEL); return g->state;
    }
    if(!isfinite(gyro2) || gyro2>120.0f*120.0f) {
        invalidate(g,HG_FAST_MOTION,HG_CAL_GYRO); return g->state;
    }
    if(g->have_sample && change2>0.35f*0.35f) {
        hg_invalidate(g,HG_FAST_MOTION); return g->state;
    }
    if(g->calibrating) {
        calibration_sample(g,s,at,dt,acc2);
        if(!g->calibrating && !g->calibrated) return g->state;
    }
    float alpha=(float)dt/(g->config.filter_tau_ms+(float)dt);
    for(unsigned i=0;i<3;++i) {
        g->filtered_g[i]=g->filtered?g->filtered_g[i]+alpha*(s->accel_g[i]-g->filtered_g[i]):s->accel_g[i];
        g->previous_g[i]=s->accel_g[i];
    }
    g->filtered=true; g->have_sample=true; g->last_sample_ms=at;
    if(!g->calibrated) return g->state;
    float p,r; angles(g->filtered_g,&p,&r);
    g->pitch_deg=relative(p,g->reference_pitch_deg);
    g->roll_deg=relative(r,g->reference_roll_deg);
    if(fabsf(p)>MAX_POSE_DEG || fabsf(g->pitch_deg)>MAX_POSE_DEG || fabsf(g->roll_deg)>MAX_POSE_DEG) {
        hg_invalidate(g,HG_POSE); return g->state;
    }
    float raw[2]={g->pitch_deg,g->roll_deg};
    float f=raw[g->config.forward_axis]*(float)g->config.forward_sign;
    float l=raw[1u-g->config.forward_axis]*(float)g->config.left_sign;
    float af=fabsf(f),al=fabsf(l),exit=g->config.neutral_deg;
    hg_state_t candidate=HG_AMBIGUOUS;
    if(af<=exit && al<=exit) candidate=HG_NEUTRAL;
    else if(!g->config.mapping_verified) {
        g->reason=HG_MAPPING; candidate=HG_INVALID;
    } else if(g->need_neutral) {
        g->reason=HG_DWELL; candidate=HG_INVALID;
    } else {
        bool forward=af>=al;
        float dominant=forward?af:al,other=forward?al:af;
        hg_state_t direction=forward?(f>0?HG_FORWARD:HG_BACKWARD):(l>0?HG_LEFT:HG_RIGHT);
        bool unambiguous=other<=exit || dominant-other>=10.0f;
        float entry=direction==HG_BACKWARD && g->config.backward_enter_deg!=0?
                    g->config.backward_enter_deg:g->config.enter_deg;
        if(unambiguous && (dominant>=entry ||
                           (g->state==direction && dominant>exit))) candidate=direction;
        else g->reason=HG_DIAGONAL;
    }
    dwell(g,candidate,at);
    return g->state;
}
const char *hg_state_name(hg_state_t s)
{
    static const char *const names[]={"INVALID","AMBIGUOUS","NEUTRAL","FORWARD","BACKWARD","LEFT","RIGHT"};
    return (unsigned)s<sizeof names/sizeof names[0]?names[s]:"INVALID";
}
const char *hg_reason_name(hg_reason_t r)
{
    static const char *const names[]={"CAL_REQUIRED","CALIBRATING","CAL_MOTION","CAL_TIMEOUT",
        "IO","STALE","TIME","NONFINITE","ACCEL","FAST_MOTION","POSE","MAPPING_UNVERIFIED",
        "DWELL","DIAGONAL_OR_BORDER","OK","CAL_SETTLING"};
    return (unsigned)r<sizeof names/sizeof names[0]?names[r]:"UNKNOWN";
}
