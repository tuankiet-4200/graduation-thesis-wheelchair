#include "wheel_speed.h"
#include <float.h>
#include <limits.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
static unsigned checks;
#define CHECK(x) do { ++checks; if (!(x)) { fprintf(stderr,"FAIL line %d: %s\n",__LINE__,#x); exit(1); } } while(0)
static encoder_speed_t e;
static encoder_speed_config_t config(void) { return wheel_speed_defaults().left_b; }
static encoder_speed_sample_t sample(int64_t p,uint32_t t)
{ return (encoder_speed_sample_t){p,123,t,t/10u,1,0,0}; }
static encoder_speed_status_t feed(int64_t p,uint32_t t)
{ encoder_speed_sample_t s=sample(p,t); return encoder_speed_update(&e,&s); }
static encoder_speed_result_t result(uint32_t t)
{ encoder_speed_result_t r; encoder_speed_get(&e,t,&r); return r; }
static void near(float actual,float expected,float tolerance) { CHECK(isfinite(actual)); CHECK(fabsf(actual-expected)<=tolerance); }
static void invalid(uint32_t t,encoder_speed_status_t status)
{ encoder_speed_result_t r=result(t); CHECK(!r.valid); CHECK(isnan(r.rpm)&&isnan(r.linear_mps)); CHECK(r.status==(uint32_t)status); }
static void start(encoder_speed_config_t c) { CHECK(encoder_speed_init(&e,&c)); }
static void math_cases(void)
{
    encoder_speed_config_t c=config();
    start(c); invalid(0,ES_WARMUP); CHECK(!result(0).fresh);
    for(uint32_t t=0;t<=100;t+=10) CHECK(feed(0,t)==(t<100?ES_WARMUP:ES_VALID));
    encoder_speed_result_t r=result(100); CHECK(r.valid&&r.fresh&&r.delta_counts==0); near(r.rpm,0,0); near(r.linear_mps,0,0);
    const int32_t counts[]={140,-140,1,-1};
    const float rpms[]={60,-60,0.42857143f,-0.42857143f};
    for(unsigned i=0;i<4;++i) {
        start(c); CHECK(feed(0,0)==ES_WARMUP); CHECK(feed(counts[i],100)==ES_VALID);
        r=result(100); CHECK(r.interval_ms==100&&r.delta_counts==counts[i]); near(r.rpm,rpms[i],0.00001f);
        if(i==0) near(r.linear_mps,0.13508848f,0.0000001f);
    }
    c.window_ms=1000; start(c);
    for(uint32_t t=0;t<=1000;t+=10) (void)feed((int64_t)t*14/10,t);
    r=result(1000); CHECK(r.valid&&r.delta_counts==1400&&r.interval_ms==1000); near(r.rpm,60,0.00001f);
    c=config(); c.window_ms=10; start(c); (void)feed(0,0); CHECK(feed(1,10)==ES_VALID); near(result(10).rpm,4.2857143f,0.00001f);
    c.cpr=700; start(c); (void)feed(0,0); (void)feed(7,10); near(result(10).rpm,60,0.00001f);
    c=config(); start(c);
    const uint32_t times[]={0,40,90,110,130,150};
    const uint32_t intervals[]={0,0,0,110,130,110};
    for(unsigned i=0;i<6;++i) {
        (void)feed((int64_t)times[i]*14/10,times[i]);
        r=result(times[i]); CHECK(r.interval_ms==intervals[i]);
        if(i>=3) { CHECK(r.valid); near(r.rpm,60,0.00001f); }
    }
    /* More than 15 ring rollovers, nonzero initial position, alternating jitter;
       analytic constant-rate input gives 60RPM independently of endpoint choice. */
    start(c); uint32_t tick=0;
    for(unsigned i=0;i<2200;++i) {
        (void)feed(-9000+(int64_t)tick*7,tick); r=result(tick);
        CHECK(e.used<=ES_CAPACITY&&e.next<ES_CAPACITY);
        if(tick>=100) { CHECK(r.valid&&r.interval_ms>=100&&r.interval_ms<=114); near(r.rpm,300,0.00004f); }
        tick+=(i%2u==0?10u:15u);
    }
    /* Reversal contributes signed displacement; no command-derived zeroing. */
    start(c); for(uint32_t t=0;t<=100;t+=10) (void)feed((int64_t)t*14/10,t);
    (void)feed(70,150); r=result(150); CHECK(r.valid&&r.delta_counts==0); near(r.rpm,0,0);
    (void)feed(0,200); CHECK(result(200).delta_counts==-140); near(result(200).rpm,-60,0.00001f);
    start(c); for(uint32_t t=0;t<2200;++t) {
        (void)feed(t,t); if(t>=100) { CHECK(result(t).valid); near(result(t).rpm,42.857143f,0.00001f); }
    }
    c.window_ms=1000; start(c);
    for(uint32_t t=0;t<1400;++t) (void)feed(t,t);
    invalid(1399,ES_HISTORY_LIMIT); CHECK(e.used==ES_CAPACITY);
}
static void lifecycle(void)
{
    encoder_speed_config_t c=config();
    e=(encoder_speed_t){0}; invalid(0,ES_UNINITIALIZED);
    CHECK(feed(0,0)==ES_UNINITIALIZED);
    start(c); (void)feed(0,UINT32_MAX-49u); CHECK(feed(140,50)==ES_VALID); near(result(50).rpm,60,0.00001f);
    CHECK(feed(140,50)==ES_TIME_ORDER); invalid(50,ES_TIME_ORDER);
    CHECK(feed(9999,60)==ES_WARMUP); CHECK(feed(10139,160)==ES_VALID); near(result(160).rpm,60,0.00001f);
    CHECK(feed(0,159)==ES_TIME_ORDER); invalid(160,ES_TIME_ORDER);
    (void)feed(0,0); CHECK(feed(1,UINT32_C(0x80000000))==ES_TIME_ORDER);
    start(c); (void)feed(0,0); CHECK(feed(140,101)==ES_GAP); invalid(101,ES_GAP);
    CHECK(feed(280,201)==ES_VALID); near(result(201).rpm,60,0.00001f);
    CHECK(result(301).valid&&result(301).fresh); invalid(302,ES_STALE); CHECK(!result(302).fresh);
    CHECK(feed(-900000,310)==ES_WARMUP); CHECK(feed(-899860,410)==ES_VALID); near(result(410).rpm,60,0.00001f);
    invalid(409,ES_TIME_ORDER); CHECK(!result(410).valid);
    for(unsigned kind=0;kind<4;++kind) {
        start(c); (void)feed(0,0); (void)feed(140,100);
        encoder_speed_sample_t s=sample(INT64_MAX,110);
        if(kind==0)s.valid=0;
        if(kind==1)s.error=1;
        if(kind==2)s.faults=2;
        CHECK(encoder_speed_update(&e,kind==3?NULL:&s)==ES_BAD_SAMPLE); invalid(110,ES_BAD_SAMPLE);
        CHECK(feed(-2000,120)==ES_WARMUP); CHECK(feed(-1860,220)==ES_VALID); near(result(220).rpm,60,0.00001f);
    }
    encoder_speed_reset(&e); invalid(0,ES_WARMUP); CHECK(!result(0).fresh); CHECK(feed(90,0)==ES_WARMUP);
    CHECK(encoder_speed_init(&e,&e.config)); CHECK(e.used==0); CHECK(feed(7000,5)==ES_WARMUP);
    CHECK(encoder_speed_update(NULL,NULL)==ES_UNINITIALIZED); encoder_speed_reset(NULL);
    encoder_speed_get(NULL,0,NULL); encoder_speed_get(&e,0,NULL);
    CHECK(!encoder_speed_init(NULL,&c)); CHECK(!encoder_speed_init(&e,NULL)); invalid(0,ES_BAD_CONFIG);
    encoder_speed_reset(&e); CHECK(feed(0,0)==ES_BAD_CONFIG);
    for(unsigned kind=0;kind<14;++kind) {
        c=config();
        switch(kind) {
        case 0:c.cpr=0;break; case 1:c.direction_sign=0;break;case 2:c.direction_sign=2;break;
        case 3:c.diameter_m=0;break;case 4:c.diameter_m=-1;break;case 5:c.diameter_m=NAN;break;
        case 6:c.diameter_m=INFINITY;break;case 7:c.diameter_m=FLT_MAX;break;
        case 8:c.window_ms=0;break;case 9:c.window_ms=1001;break;case 10:c.max_gap_ms=0;break;
        case 11:c.stale_ms=1001;break;case 12:c.stale_ms=0;break;default:c.max_gap_ms=1001;break;
        }
        CHECK(!encoder_speed_init(&e,&c)); invalid(0,ES_BAD_CONFIG);
    }
    c=config();c.stale_ms=50; start(c);(void)feed(0,0);CHECK(feed(1,51)==ES_GAP);
}
static void numeric(void)
{
    encoder_speed_config_t c=config(); c.window_ms=1;
    const int64_t starts[]={INT64_MIN,INT64_MAX,INT64_MAX,INT64_MIN,0};
    const int64_t ends[]={INT64_MAX,INT64_MIN,INT64_MAX-1,INT64_MIN+1,INT64_MIN};
    for(unsigned i=0;i<5;++i) {
        start(c); (void)feed(starts[i],0); encoder_speed_status_t status=feed(ends[i],1);
        if(i<2) { CHECK(status==ES_ARITHMETIC); invalid(1,ES_ARITHMETIC); }
        else { CHECK(status==ES_VALID); CHECK(result(1).delta_counts==(i==2?-1:i==3?1:INT64_MIN)); }
    }
    c.direction_sign=-1;start(c);(void)feed(0,0);CHECK(feed(INT64_MIN,1)==ES_ARITHMETIC);
    CHECK(feed(1000,2)==ES_WARMUP); CHECK(feed(999,3)==ES_VALID); CHECK(result(3).delta_counts==1);
    c=config();c.window_ms=1;c.cpr=1;c.diameter_m=1e37f;start(c);(void)feed(0,0);
    CHECK(feed(INT64_MAX,1)==ES_ARITHMETIC); invalid(1,ES_ARITHMETIC);
    c=config();c.window_ms=1;c.cpr=UINT32_MAX;start(c);(void)feed(0,0);
    CHECK(feed(INT64_MAX,1)==ES_VALID); CHECK(isfinite(result(1).rpm));
}
static void dual(void)
{
    wheel_speed_t w; wheel_speed_config_t c=wheel_speed_defaults();wheel_speed_result_t r;
    CHECK(c.right_a.direction_sign==-1&&c.left_b.direction_sign==1);
    CHECK(wheel_speed_init(&w,&c));
    for(uint32_t t=0;t<=300;t+=10) {
        encoder_speed_sample_t a=sample(-(int64_t)t*14/10,t),b=sample((int64_t)t*28/10,t);
        a.delta=INT32_MAX;b.delta=INT32_MIN; /* Diagnostics never normalized a second time. */
        wheel_speed_update(&w,&a,&b);wheel_speed_get(&w,t,&r);
        if(t>=100) { near(r.right_a.rpm,60,0.00001f);near(r.left_b.rpm,120,0.00002f);CHECK(r.right_a.delta_counts==140&&r.left_b.delta_counts==280); }
    }
    encoder_speed_sample_t a=sample(9999,310),b=sample(868,310);a.faults=1;
    wheel_speed_update(&w,&a,&b);wheel_speed_get(&w,310,&r);CHECK(!r.right_a.valid&&r.left_b.valid);
    CHECK(wheel_speed_init(&w,&c));a=sample(0,0);b=a;wheel_speed_update(&w,&a,&b);
    a=sample(140,100);b=sample(-140,100);wheel_speed_update(&w,&a,&b);wheel_speed_get(&w,100,&r);
    near(r.right_a.rpm,-60,0.00001f);near(r.left_b.rpm,-60,0.00001f);
    c.left_b.cpr=700;CHECK(wheel_speed_init(&w,&c));a=sample(0,0);b=a;wheel_speed_update(&w,&a,&b);
    a=sample(-140,100);b=sample(140,100);wheel_speed_update(&w,&a,&b);wheel_speed_get(&w,100,&r);
    near(r.right_a.rpm,60,0.00001f);near(r.left_b.rpm,120,0.00002f);
    wheel_speed_get(&w,201,&r);CHECK(!r.right_a.valid&&!r.left_b.valid);
    CHECK(!wheel_speed_init(NULL,&c)); CHECK(!wheel_speed_init(&w,NULL));
    wheel_speed_update(NULL,NULL,NULL);wheel_speed_get(NULL,0,NULL);
}
int main(void)
{
    math_cases();lifecycle();numeric();dual();
    printf("RESULT: encoder speed %u checks PASS; sizeof encoder=%zu dual=%zu bytes\n",checks,sizeof(encoder_speed_t),sizeof(wheel_speed_t));return 0;
}
