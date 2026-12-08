#include "pi_speed.h"
#include <float.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static uint32_t checks, cases;
#define CHECK(x) do { ++checks; if (!(x)) { fprintf(stderr,"FAIL line %d: %s\n",__LINE__,#x);exit(1); } } while (0)
static pi_speed_t c;
static pi_speed_config_t config(float kp,float ki) { return (pi_speed_config_t){kp,ki,200,100}; }
static void near(float value,float expected,float tolerance)
{ CHECK(isfinite(value));if(fabsf(value-expected)>tolerance)fprintf(stderr,"numeric actual=%.9g expected=%.9g tolerance=%.9g\n",(double)value,(double)expected,(double)tolerance);CHECK(fabsf(value-expected)<=tolerance); }
static pi_speed_reason_t update(pi_speed_t *p,float target,float measured,uint32_t dt)
{ pi_speed_feedback_t f={measured,1,1};return pi_speed_update(p,target,&f,dt); }
static void start(float kp,float ki,int32_t dir)
{ pi_speed_config_t cfg=config(kp,ki);CHECK(pi_speed_init(&c,&cfg));CHECK(pi_speed_enable(&c,dir)==PI_ENABLED); }
static void safe(const pi_speed_t *p)
{ CHECK(!p->result.enabled);CHECK(p->result.signed_duty_permille==0);CHECK(p->result.integral_permille==0);CHECK(p->result.permitted_direction==0); }
static void invariants(const pi_speed_t *p)
{
    const pi_speed_result_t *r=&p->result;
    CHECK(isfinite(p->config.kp)&&isfinite(p->config.ki));
    CHECK(isfinite(r->target_rpm)&&isfinite(r->measured_rpm)&&isfinite(r->error_rpm));
    CHECK(isfinite(r->p_permille)&&isfinite(r->integral_permille)&&isfinite(r->unsaturated_permille));
    CHECK(r->integral_permille>=0&&r->integral_permille<=(float)p->config.max_duty_permille);
    CHECK(r->signed_duty_permille>=-(int32_t)p->config.max_duty_permille&&r->signed_duty_permille<=(int32_t)p->config.max_duty_permille);
    if(!r->enabled)safe(p);
    else { CHECK(r->permitted_direction==-1||r->permitted_direction==1);CHECK(r->signed_duty_permille*r->permitted_direction>=0); }
    if(r->fault!=PI_OK)CHECK(!r->enabled);
}
static void initialization(void)
{
    ++cases;c=(pi_speed_t){0};pi_speed_result_t d;
    CHECK(pi_speed_get(&c,&d)&&d.reason==PI_UNINITIALIZED&&d.signed_duty_permille==0);
    CHECK(update(&c,30,0,20)==PI_UNINITIALIZED);safe(&c);
    pi_speed_config_t cfg=config(2,5);CHECK(pi_speed_init(&c,&cfg));safe(&c);
    CHECK(update(&c,30,0,20)==PI_DISABLED);safe(&c);
    CHECK(pi_speed_get(&c,&d)&&d.fault==PI_OK);
    CHECK(pi_speed_enable(&c,1)==PI_ENABLED);CHECK(c.result.signed_duty_permille==0&&c.result.integral_permille==0);
    CHECK(!pi_speed_init(NULL,&cfg));CHECK(!pi_speed_init(&c,NULL));safe(&c);
    CHECK(pi_speed_enable(&c,1)==PI_BAD_CONFIG);pi_speed_reset(&c);CHECK(update(&c,30,0,20)==PI_BAD_CONFIG);
    CHECK(pi_speed_enable(NULL,1)==PI_ARGUMENT);CHECK(update(NULL,30,0,20)==PI_ARGUMENT);
    pi_speed_stop(NULL);pi_speed_disable(NULL);pi_speed_reset(NULL);
    CHECK(!pi_speed_get(NULL,&d));CHECK(!pi_speed_get(&c,NULL));
}
static void configuration(void)
{
    ++cases;
    for(unsigned i=0;i<14;++i) {
        pi_speed_config_t cfg=config(2,5);
        switch(i) {
        case 0:cfg.kp=-1;break;case 1:cfg.ki=-1;break;case 2:cfg.kp=NAN;break;case 3:cfg.ki=NAN;break;
        case 4:cfg.kp=INFINITY;break;case 5:cfg.ki=INFINITY;break;case 6:cfg.kp=-INFINITY;break;case 7:cfg.ki=-INFINITY;break;
        case 8:cfg.max_duty_permille=0;break;case 9:cfg.max_duty_permille=201;break;case 10:cfg.max_duty_permille=UINT32_MAX;break;
        case 11:cfg.max_dt_ms=0;break;case 12:cfg.max_dt_ms=101;break;default:cfg.max_dt_ms=UINT32_MAX;break;
        }
        CHECK(!pi_speed_init(&c,&cfg));safe(&c);invariants(&c);CHECK(c.result.fault==PI_BAD_CONFIG);
    }
    pi_speed_config_t cfg=config(0,0);cfg.max_duty_permille=1;cfg.max_dt_ms=1;
    CHECK(pi_speed_init(&c,&cfg));CHECK(pi_speed_enable(&c,-1)==PI_ENABLED);CHECK(update(&c,-30,0,1)==PI_OK);CHECK(c.result.signed_duty_permille==0);
    cfg=config(FLT_MAX,FLT_MAX);CHECK(pi_speed_init(&c,&cfg)); /* Finite config; arithmetic separately checked. */
}
static void proportional(void)
{
    ++cases;start(2,0,1);CHECK(update(&c,30,10,20)==PI_OK);near(c.result.error_rpm,20,0);near(c.result.p_permille,40,0);CHECK(c.result.signed_duty_permille==40);near(c.result.integral_permille,0,0);
    CHECK(update(&c,30,-10,20)==PI_OK);CHECK(c.result.signed_duty_permille==80);
    CHECK(update(&c,30,30,20)==PI_OK);CHECK(c.result.signed_duty_permille==0&&c.result.saturation==PI_SAT_LOWER);
    CHECK(update(&c,30,40,20)==PI_OK);CHECK(c.result.signed_duty_permille==0);CHECK(c.result.unsaturated_permille==-20);
    start(2,0,-1);CHECK(update(&c,-30,-10,20)==PI_OK);CHECK(c.result.signed_duty_permille==-40);near(c.result.error_rpm,20,0);
    CHECK(update(&c,-30,10,20)==PI_OK);CHECK(c.result.signed_duty_permille==-80);
    CHECK(update(&c,-30,-40,20)==PI_OK);CHECK(c.result.signed_duty_permille==0&&c.result.enabled);
}
static void integral(void)
{
    ++cases;start(0,5,1);CHECK(update(&c,30,10,20)==PI_OK);near(c.result.integral_permille,2,.000001f);CHECK(c.result.signed_duty_permille==2);
    CHECK(update(&c,30,10,40)==PI_OK);near(c.result.integral_permille,6,.000001f);
    CHECK(update(&c,30,30,20)==PI_OK);near(c.result.integral_permille,6,.000001f);CHECK(c.result.signed_duty_permille==6);
    CHECK(update(&c,30,50,20)==PI_OK);near(c.result.integral_permille,4,.000001f);
    start(0,5,-1);CHECK(update(&c,-30,-10,20)==PI_OK);CHECK(c.result.signed_duty_permille==-2);
}
static void combined(void)
{
    ++cases;start(2,5,1);CHECK(update(&c,30,10,20)==PI_OK);near(c.result.p_permille,40,0);near(c.result.integral_permille,2,.000001f);near(c.result.unsaturated_permille,42,.000001f);CHECK(c.result.signed_duty_permille==42);
    CHECK(c.result.target_rpm==30&&c.result.measured_rpm==10&&c.result.target_valid==1&&c.result.feedback_usable==1);
    CHECK(c.result.elapsed_ms==20&&c.result.enabled==1&&c.result.permitted_direction==1&&c.result.saturation==PI_SAT_NONE);
    unsigned char saved[sizeof c];memcpy(saved,&c,sizeof c);pi_speed_result_t diagnostic;
    CHECK(pi_speed_get(&c,&diagnostic)&&diagnostic.signed_duty_permille==42&&diagnostic.reason==PI_OK);
    CHECK(memcmp(saved,&c,sizeof c)==0); /* Getter never mutates controller state. */
    start(2,5,-1);CHECK(update(&c,-30,-10,20)==PI_OK);CHECK(c.result.signed_duty_permille==-42);invariants(&c);
}
static void rounding_and_limits(void)
{
    ++cases;start(1,0,1);CHECK(update(&c,30,10.25f,20)==PI_OK);CHECK(c.result.signed_duty_permille==19);
    CHECK(update(&c,30,29.25f,20)==PI_OK);CHECK(c.result.signed_duty_permille==0);
    CHECK(update(&c,200,0,20)==PI_OK);CHECK(c.result.signed_duty_permille==200&&c.result.saturation==PI_SAT_UPPER);
    CHECK(update(&c,201,0,20)==PI_OK);CHECK(c.result.signed_duty_permille==200);
    start(1,0,-1);CHECK(update(&c,-30,-10.25f,20)==PI_OK);CHECK(c.result.signed_duty_permille==-19);
    pi_speed_config_t cfg=config(100,5);cfg.max_duty_permille=37;CHECK(pi_speed_init(&c,&cfg));CHECK(pi_speed_enable(&c,1)==PI_ENABLED);
    CHECK(update(&c,30,0,20)==PI_OK);CHECK(c.result.signed_duty_permille==37);invariants(&c);
}
static void upper_antiwindup(void)
{
    ++cases;start(10,5,1);
    for(unsigned i=0;i<2000;++i) { CHECK(update(&c,30,0,20)==PI_OK);CHECK(c.result.signed_duty_permille==200);CHECK(c.result.integration_blocked==1);near(c.result.integral_permille,0,0); }
    CHECK(update(&c,30,29,20)==PI_OK);near(c.result.integral_permille,.1f,.000001f);CHECK(c.result.signed_duty_permille==10&&!c.result.integration_blocked);
}
static void lower_antiwindup(void)
{
    ++cases;start(10,100,1);for(unsigned i=0;i<10;++i)CHECK(update(&c,30,29,100)==PI_OK);
    near(c.result.integral_permille,100,.00001f);
    for(unsigned i=0;i<2000;++i) { CHECK(update(&c,30,50,100)==PI_OK);CHECK(c.result.signed_duty_permille==0&&c.result.integration_blocked==1);near(c.result.integral_permille,100,.00001f); }
    CHECK(update(&c,30,29,100)==PI_OK);near(c.result.integral_permille,110,.00001f);CHECK(c.result.signed_duty_permille==120);
}
static void boundary_crossing(void)
{
    ++cases;start(10,500,1);for(unsigned i=0;i<37;++i)CHECK(update(&c,30,29.5f,20)==PI_OK);
    near(c.result.integral_permille,185,.0001f);CHECK(update(&c,30,29,20)==PI_OK);
    CHECK(c.result.integration_blocked==1&&c.result.signed_duty_permille==195);near(c.result.integral_permille,185,.0001f);
    CHECK(update(&c,30,30.1f,20)==PI_OK);CHECK(!c.result.integration_blocked);near(c.result.integral_permille,184,.0001f);
    /* Clamped Ki-only step can reach the bound, without deadlock or winding past it. */
    start(0,1000,1);CHECK(update(&c,30,0,20)==PI_OK);CHECK(c.result.integral_limited&&c.result.integral_permille==200&&c.result.signed_duty_permille==200);
    for(unsigned i=0;i<1000;++i) { CHECK(update(&c,30,0,20)==PI_OK);CHECK(c.result.integral_permille==200); }
    CHECK(update(&c,30,31,20)==PI_OK);near(c.result.integral_permille,180,.0001f);CHECK(c.result.signed_duty_permille==180);
    for(unsigned i=0;i<1000;++i) { CHECK(update(&c,30,100,20)==PI_OK);CHECK(c.result.integral_permille==0&&c.result.signed_duty_permille==0); }
}
static void target_change_recovery(void)
{
    ++cases;start(10,5,1);CHECK(update(&c,30,0,20)==PI_OK);CHECK(c.result.signed_duty_permille==200);
    CHECK(update(&c,5,0,20)==PI_OK);near(c.result.integral_permille,.5f,.000001f);CHECK(c.result.signed_duty_permille==50);
    CHECK(update(&c,50,100,20)==PI_OK);CHECK(c.result.signed_duty_permille==0&&c.result.integration_blocked);
    CHECK(update(&c,110,100,20)==PI_OK);near(c.result.integral_permille,1.5f,.000001f);CHECK(c.result.signed_duty_permille==101);
}
static void stop_disable_reset(void)
{
    ++cases;start(2,5,1);CHECK(update(&c,30,0,20)==PI_OK);CHECK(c.result.signed_duty_permille>0);
    pi_speed_stop(&c);safe(&c);CHECK(c.result.reason==PI_STOPPED);
    CHECK(pi_speed_update(&c,NAN,NULL,0)==PI_STOPPED);safe(&c);CHECK(c.result.fault==PI_OK);
    CHECK(update(&c,30,0,20)==PI_STOPPED);safe(&c);
    CHECK(pi_speed_enable(&c,1)==PI_ENABLED);CHECK(update(&c,30,0,20)==PI_OK);pi_speed_disable(&c);safe(&c);
    CHECK(update(&c,30,0,20)==PI_DISABLED);safe(&c);
    CHECK(pi_speed_enable(&c,1)==PI_ENABLED);CHECK(update(&c,30,0,20)==PI_OK);pi_speed_reset(&c);safe(&c);CHECK(c.result.reason==PI_RESET);
    CHECK(update(&c,30,0,20)==PI_RESET);safe(&c);
    CHECK(pi_speed_init(&c,&c.config));safe(&c);
}
static void zero_and_reversal(void)
{
    ++cases;start(2,5,1);CHECK(update(&c,30,0,20)==PI_OK);CHECK(update(&c,0,0,20)==PI_ZERO_TARGET);safe(&c);
    CHECK(update(&c,30,0,20)==PI_ZERO_TARGET);safe(&c);
    CHECK(pi_speed_enable(&c,1)==PI_ENABLED);CHECK(update(&c,30,0,20)==PI_OK);
    CHECK(update(&c,-30,0,20)==PI_DIRECTION_CHANGE);safe(&c);CHECK(c.result.fault==PI_OK);
    CHECK(update(&c,-30,0,20)==PI_DIRECTION_CHANGE);safe(&c);
    CHECK(pi_speed_enable(&c,-1)==PI_ENABLED);CHECK(update(&c,-30,0,20)==PI_OK);CHECK(c.result.signed_duty_permille<0);
    CHECK(update(&c,30,0,20)==PI_DIRECTION_CHANGE);safe(&c);
    CHECK(pi_speed_enable(&c,-1)==PI_ENABLED);CHECK(update(&c,-0.0f,0,20)==PI_ZERO_TARGET);safe(&c);
}
static void enable_errors(void)
{
    ++cases;start(2,5,1);CHECK(update(&c,30,0,20)==PI_OK);CHECK(pi_speed_enable(&c,-1)==PI_BAD_STATE);safe(&c);
    CHECK(pi_speed_enable(&c,-1)==PI_BAD_STATE);pi_speed_reset(&c);CHECK(pi_speed_enable(&c,-1)==PI_ENABLED);
    pi_speed_disable(&c);CHECK(pi_speed_enable(&c,0)==PI_BAD_DIRECTION);safe(&c);
    CHECK(pi_speed_enable(&c,1)==PI_BAD_DIRECTION);pi_speed_reset(&c);CHECK(pi_speed_enable(&c,2)==PI_BAD_DIRECTION);safe(&c);
}
static void feedback_errors(void)
{
    ++cases;
    for(unsigned i=0;i<8;++i) {
        start(2,5,1);CHECK(update(&c,30,0,20)==PI_OK);pi_speed_feedback_t f={0,1,1};
        switch(i) {case 0:f.valid=0;break;case 1:f.fresh=0;break;case 2:f.measured_rpm=NAN;break;case 3:f.measured_rpm=INFINITY;break;case 4:f.measured_rpm=-INFINITY;break;case 5:f.valid=2;break;case 6:f.fresh=2;break;default:break;}
        CHECK(pi_speed_update(&c,30,i==7?NULL:&f,20)==PI_BAD_FEEDBACK);safe(&c);invariants(&c);
        CHECK(c.result.feedback_usable==0);
        CHECK(update(&c,30,0,20)==PI_BAD_FEEDBACK);CHECK(pi_speed_enable(&c,1)==PI_BAD_FEEDBACK);safe(&c);
        pi_speed_stop(&c);CHECK(c.result.fault==PI_BAD_FEEDBACK);CHECK(pi_speed_enable(&c,1)==PI_BAD_FEEDBACK);
        pi_speed_disable(&c);CHECK(c.result.fault==PI_BAD_FEEDBACK);
        pi_speed_reset(&c);safe(&c);CHECK(update(&c,30,0,20)==PI_RESET);CHECK(pi_speed_enable(&c,1)==PI_ENABLED);CHECK(update(&c,30,0,20)==PI_OK);
    }
}
static void target_errors(void)
{
    ++cases;const float values[]={NAN,INFINITY,-INFINITY};
    for(unsigned i=0;i<3;++i) {start(2,5,1);CHECK(update(&c,values[i],0,20)==PI_BAD_TARGET);safe(&c);invariants(&c);CHECK(!c.result.target_valid);CHECK(update(&c,30,0,20)==PI_BAD_TARGET);}
}
static void timing_errors(void)
{
    ++cases;const uint32_t times[]={0,101,UINT32_MAX};
    for(unsigned i=0;i<3;++i) {start(2,5,1);CHECK(update(&c,30,0,times[i])==PI_BAD_DT);safe(&c);CHECK(update(&c,30,0,20)==PI_BAD_DT);}
    pi_speed_config_t cfg=config(0,5);cfg.max_dt_ms=20;CHECK(pi_speed_init(&c,&cfg));CHECK(pi_speed_enable(&c,1)==PI_ENABLED);CHECK(update(&c,30,10,1)==PI_OK);near(c.result.integral_permille,.1f,.000001f);CHECK(update(&c,30,10,21)==PI_BAD_DT);safe(&c);
}
static void arithmetic_errors(void)
{
    ++cases;start(1,1,1);CHECK(update(&c,FLT_MAX,-FLT_MAX,20)==PI_ARITHMETIC);safe(&c);invariants(&c);
    start(FLT_MAX,0,1);CHECK(update(&c,2,0,20)==PI_ARITHMETIC);safe(&c);invariants(&c);
    start(0,FLT_MAX,1);CHECK(update(&c,FLT_MAX,0,100)==PI_ARITHMETIC);safe(&c);invariants(&c);
    start(1,0,1);CHECK(update(&c,FLT_MAX,0,20)==PI_OK);CHECK(c.result.signed_duty_permille==200);invariants(&c);
    start(1,0,-1);CHECK(update(&c,-FLT_MAX,0,20)==PI_OK);CHECK(c.result.signed_duty_permille==-200);invariants(&c);
    start(0,0,1);CHECK(update(&c,FLT_MAX,0,20)==PI_OK);CHECK(c.result.signed_duty_permille==0);invariants(&c);
}
static void invalid_state(void)
{
    ++cases;start(2,5,1);c.result.integral_permille=NAN;CHECK(update(&c,30,0,20)==PI_BAD_STATE);safe(&c);invariants(&c);
    start(2,5,1);c.result.integral_permille=201;CHECK(update(&c,30,0,20)==PI_BAD_STATE);safe(&c);
    start(2,5,1);c.result.enabled=2;CHECK(update(&c,30,0,20)==PI_BAD_STATE);safe(&c);
    start(2,5,1);c.result.permitted_direction=0;CHECK(update(&c,30,0,20)==PI_BAD_STATE);safe(&c);
    start(2,5,1);CHECK(update(&c,30,0,20)==PI_OK);c.result.enabled=0;
    (void)update(&c,30,0,20);safe(&c); /* No cached effort can survive a disabled update. */
    start(2,5,1);c.config.kp=NAN;CHECK(update(&c,30,0,20)==PI_BAD_CONFIG);safe(&c);invariants(&c);
}
static void independent_instances(void)
{
    ++cases;pi_speed_t right_a,left_b;pi_speed_config_t cr=config(2,5),cl=config(1,10);
    CHECK(pi_speed_init(&right_a,&cr)&&pi_speed_init(&left_b,&cl));CHECK(pi_speed_enable(&right_a,1)==PI_ENABLED&&pi_speed_enable(&left_b,1)==PI_ENABLED);
    CHECK(update(&right_a,30,10,20)==PI_OK&&update(&left_b,30,20,20)==PI_OK);
    CHECK(right_a.result.signed_duty_permille==42&&left_b.result.signed_duty_permille==12);
    unsigned char saved[sizeof left_b];memcpy(saved,&left_b,sizeof saved);
    pi_speed_reset(&right_a);CHECK(memcmp(saved,&left_b,sizeof saved)==0);
    CHECK(pi_speed_enable(&right_a,-1)==PI_ENABLED);CHECK(update(&right_a,-30,NAN,20)==PI_BAD_FEEDBACK);CHECK(memcmp(saved,&left_b,sizeof saved)==0);
    CHECK(update(&left_b,30,20,20)==PI_OK);near(left_b.result.integral_permille,4,.000001f);
    /* Already-normalized vehicle-forward feedback has the SAME sign on both;
       neither instance knows the physical A=-1/B=+1 mapping. */
    pi_speed_reset(&right_a);pi_speed_reset(&left_b);CHECK(pi_speed_enable(&right_a,1)==PI_ENABLED&&pi_speed_enable(&left_b,1)==PI_ENABLED);
    CHECK(update(&right_a,30,30,20)==PI_OK&&update(&left_b,30,30,20)==PI_OK);
    CHECK(right_a.result.signed_duty_permille==0&&left_b.result.signed_duty_permille==0);
}
static uint32_t random_state=UINT32_C(0x72a12345);
static uint32_t random_word(void)
{ random_state^=random_state<<13;random_state^=random_state>>17;random_state^=random_state<<5;return random_state; }
static void stress(void)
{
    ++cases;pi_speed_t wheels[2];pi_speed_config_t cfg=config(3,7);
    CHECK(pi_speed_init(&wheels[0],&cfg)&&pi_speed_init(&wheels[1],&cfg));
    for(unsigned i=0;i<100000;++i) {
        uint32_t r=random_word();pi_speed_t *p=&wheels[r&1u];uint32_t op=(r>>1)%12u;
        if(op==0)pi_speed_reset(p);
        else if(op==1)(void)pi_speed_enable(p,(r&256u)?1:-1);
        else if(op==2)pi_speed_stop(p);
        else if(op==3)pi_speed_disable(p);
        else {
            bool was_enabled=p->result.enabled!=0;pi_speed_reason_t old_fault=p->result.fault;
            float target=(float)((int32_t)(random_word()%121u)-60);
            float measured=(float)((int32_t)(random_word()%161u)-80);
            uint32_t dt=random_word()%105u;pi_speed_feedback_t f={measured,1,1};
            if(op==5)f.valid=0;
            if(op==6)f.fresh=0;
            if(op==7)f.measured_rpm=NAN;
            if(op==8)target=INFINITY;
            if(op==9)f.measured_rpm=-INFINITY;
            pi_speed_reason_t reason=pi_speed_update(p,target,&f,dt);
            if(!was_enabled||old_fault!=PI_OK)CHECK(p->result.signed_duty_permille==0);
            if(old_fault!=PI_OK)CHECK(p->result.fault==old_fault);
            if(reason==PI_OK) {CHECK(p->result.enabled==1);CHECK((target>0&&p->result.signed_duty_permille>=0)||(target<0&&p->result.signed_duty_permille<=0));}
        }
        invariants(&wheels[0]);invariants(&wheels[1]);
    }
}
int main(void)
{
    initialization();configuration();proportional();integral();combined();rounding_and_limits();upper_antiwindup();lower_antiwindup();boundary_crossing();target_change_recovery();stop_disable_reset();zero_and_reversal();enable_errors();feedback_errors();target_errors();timing_errors();arithmetic_errors();invalid_state();independent_instances();stress();
    printf("RESULT: PI speed %u cases, %u checks PASS; deterministic stress100000 steps; context=%zu bytes\n",cases,checks,sizeof(pi_speed_t));return 0;
}
