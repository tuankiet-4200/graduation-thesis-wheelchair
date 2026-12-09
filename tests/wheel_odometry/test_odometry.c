#include "../m73_test_support.h"
#include "wheel_odometry.h"
#include "encoder_count.h"
#include <limits.h>
#include <float.h>
static wheel_odometry_t initialized(dd_geometry_t g,wheel_feedback_t s)
{
    wheel_odometry_t o;wheel_odometry_config_t c=wheel_odometry_defaults(&g);
    CHECK(wheel_odometry_init(&o,&c));CHECK(wheel_odometry_reset(&o,&s,s.right_a.timestamp_ms));return o;
}
static void equations(void)
{
    CASE("equal positive/negative/opposite/unequal measured displacement");
    const int32_t dr[]={1400,-1400,1400,1400};const int32_t dl[]={1400,-1400,-1400,700};
    const double expected_s[]={1,-1,0,.75},expected_angle[]={0,0,DD_PI/2,DD_PI/8};
    for(unsigned i=0;i<4;++i){
        wheel_feedback_t s=feedback(0,0,55,-27,0,0);wheel_odometry_t o=initialized(fixture_geometry(),s);
        s=feedback(10,1,55+dr[i],-27+dl[i],dr[i],dl[i]);CHECK(wheel_odometry_update(&o,&s,10)==ODOM_OK);
        NEAR(o.result.center_signed_m,expected_s[i]*DD_PI*.043);NEAR(o.result.heading_rad,expected_angle[i]);
        NEAR(o.result.center_path_m,fabs(expected_s[i])*DD_PI*.043);
        CHECK(o.result.wheel_path_m>=o.result.center_path_m);
    }
    dd_geometry_t g={.04,.06,.2,1400,2800};wheel_feedback_t s=feedback(0,0,0,0,0,0);wheel_odometry_t o=initialized(g,s);
    s=feedback(10,1,1400,2800,1400,2800);CHECK(wheel_odometry_update(&o,&s,10)==ODOM_OK);
    NEAR(o.result.delta_right_m,DD_PI*.04);NEAR(o.result.delta_left_m,DD_PI*.06);NEAR(o.result.heading_rad,-DD_PI*.1);
}
static void reference(void)
{
    CASE("reference/reset/duplicates and unwrapped multi-turn heading");
    dd_geometry_t g=fixture_geometry();wheel_odometry_config_t c=wheel_odometry_defaults(&g);wheel_odometry_t o;
    CHECK(wheel_odometry_init(&o,&c));wheel_feedback_t s=feedback(0,0,100,100,0,0);
    CHECK(wheel_odometry_update(&o,&s,0)==ODOM_NO_REFERENCE);CHECK(!o.result.valid);
    CHECK(wheel_odometry_reset(&o,&s,0));
    for(uint32_t i=1;i<=8;++i){s=feedback(i*10u,i,100+(int64_t)i*1400,100-(int64_t)i*1400,1400,-1400);CHECK(wheel_odometry_update(&o,&s,i*10u)==ODOM_OK);}
    NEAR(o.result.heading_rad,4*DD_PI);CHECK(o.result.heading_rad>2*DD_PI);
    double heading=o.result.heading_rad;CHECK(wheel_odometry_update(&o,&s,81)==ODOM_DUPLICATE);
    CHECK(o.result.delta_heading_rad==0);NEAR(o.result.heading_rad,heading);
    CHECK(wheel_odometry_reset(&o,&s,81));CHECK(o.result.reference_epoch==2);CHECK(o.result.heading_rad==0 && o.result.center_signed_m==0);
    odom_result_t out;CHECK(wheel_odometry_get(&o,&out));CHECK(out.valid);CHECK(!wheel_odometry_get(NULL,&out));CHECK(!out.valid);CHECK(!wheel_odometry_get(&o,NULL));
}
static void invalid(void)
{
    CASE("invalid stale gaps order discontinuity latching and explicit recovery");
    wheel_feedback_t base=feedback(0,0,0,0,0,0),s;wheel_odometry_t o;
    for(unsigned mode=0;mode<10;++mode){
        o=initialized(fixture_geometry(),base);s=feedback(10,1,1,1,1,1);uint32_t now=10;
        odom_reason_t expected=ODOM_BAD_SAMPLE;
        switch(mode){
        case 0:s.right_a.valid=0;break;
        case 1:now=31;expected=ODOM_STALE;break;
        case 2:s.acquisition_epoch=2;expected=ODOM_DISCONTINUITY;break;
        case 3:s.right_a.timestamp_ms=s.left_b.timestamp_ms=101;now=101;expected=ODOM_GAP;break;
        case 4:s.right_a.timestamp_ms=s.left_b.timestamp_ms=0;now=0;expected=ODOM_TIME_ORDER;break;
        case 5:s.right_a.sample_count=s.left_b.sample_count=2;expected=ODOM_DISCONTINUITY;break;
        case 6:s.right_a.delta=0;expected=ODOM_DISCONTINUITY;break;
        case 7:s.right_a.sample_count=s.left_b.sample_count=0;expected=ODOM_DISCONTINUITY;break;
        case 8:s.right_a.timestamp_ms=s.left_b.timestamp_ms=20;expected=ODOM_TIME_ORDER;break;
        case 9:s.left_b.faults=1;break;
        }
        CHECK(wheel_odometry_update(&o,&s,now)==expected);CHECK(!o.result.valid && o.result.heading_rad==0 && o.result.center_signed_m==0);
        s=feedback(20,2,2,2,1,1);CHECK(wheel_odometry_update(&o,&s,20)==expected);
        CHECK(wheel_odometry_reset(&o,&s,20));CHECK(o.result.valid && o.result.heading_rad==0);
    }
    o=initialized(fixture_geometry(),base);CHECK(wheel_odometry_update(&o,&base,21)==ODOM_STALE);
    CHECK(!wheel_odometry_reset(&o,&base,21));
    o=initialized(fixture_geometry(),base);
    CHECK(wheel_odometry_update(&o,&base,10)==ODOM_DUPLICATE);
    CHECK(wheel_odometry_update(&o,&base,9)==ODOM_TIME_ORDER);
}
static void boundaries(void)
{
    CASE("checked arithmetic, counter/time wraps, finite accumulation");
    wheel_feedback_t s=feedback(UINT32_MAX-5u,UINT32_MAX,INT64_MAX,INT64_MIN,0,0);wheel_odometry_t o=initialized(fixture_geometry(),s);
    s=feedback(4,0,INT64_MAX-1,INT64_MIN+1,-1,1);CHECK(wheel_odometry_update(&o,&s,4)==ODOM_OK);
    s=feedback(14,1,INT64_MIN,INT64_MAX,0,0);CHECK(wheel_odometry_update(&o,&s,14)==ODOM_ARITHMETIC);
    CHECK(o.previous.right_a.position==INT64_MAX-1);
    dd_geometry_t g=fixture_geometry();wheel_odometry_config_t c=wheel_odometry_defaults(&g);
    c.stale_ms=0;CHECK(!wheel_odometry_init(&o,&c));CHECK(!wheel_odometry_reset(&o,&s,14));
    c=wheel_odometry_defaults(&g);c.max_gap_ms=UINT32_C(0x80000000);CHECK(!wheel_odometry_init(&o,&c));
    CHECK(!wheel_odometry_init(NULL,&c));CHECK(!wheel_odometry_init(&o,NULL));CHECK(wheel_odometry_update(NULL,&s,0)==ODOM_BAD_SAMPLE);
    CHECK(!wheel_odometry_reset(NULL,&s,0));
    s=feedback(0,0,0,0,0,0);o=initialized(g,s);o.result.center_signed_m=DBL_MAX;
    s=feedback(10,1,1,1,1,1);CHECK(wheel_odometry_update(&o,&s,10)==ODOM_ARITHMETIC);
    NEAR(o.result.heading_rad,0);CHECK(o.previous.right_a.position==0);
    o=initialized(g,feedback(0,0,0,0,0,0));o.result.reference_epoch=UINT32_MAX;CHECK(!wheel_odometry_reset(&o,&s,10));
    for(unsigned width=16;width<=32;width+=16){
        encoder_count_t raw;uint32_t start=width==16?UINT16_MAX-1u:UINT32_MAX-1u;
        CHECK(encoder_count_reset(&raw,(uint8_t)width,start)==EC_OK);
        o=initialized(g,feedback(0,0,0,0,0,0));
        CHECK(encoder_count_sample(&raw,1)==EC_OK);CHECK(raw.delta==3);
        s=feedback(10,1,raw.position,raw.position,raw.delta,raw.delta);CHECK(wheel_odometry_update(&o,&s,10)==ODOM_OK);
        CHECK(encoder_count_sample(&raw,start)==EC_OK);CHECK(raw.delta==-3);
        s=feedback(20,2,raw.position,raw.position,raw.delta,raw.delta);CHECK(wheel_odometry_update(&o,&s,20)==ODOM_OK);NEAR(o.result.center_signed_m,0);
        CHECK(encoder_count_sample(&raw,(uint32_t)(((uint64_t)start+(UINT64_C(1)<<(width-1u)))% (UINT64_C(1)<<width)))==EC_HALF_RANGE);
    }
}
static void stress(void)
{
    CASE("100000 measured increments versus analytic reference");
    dd_geometry_t g=fixture_geometry();wheel_odometry_t o=initialized(g,feedback(0,0,0,0,0,0));
    for(uint32_t i=1;i<=100000;++i){
        wheel_feedback_t s=feedback(i*10u,i,(int64_t)i*7,(int64_t)i*7,7,7);
        CHECK(wheel_odometry_update(&o,&s,i*10u)==ODOM_OK);
        CHECK(o.result.valid && o.result.heading_rad==0);
    }
    NEAR(o.result.center_signed_m,DD_PI*.043*500.0);
}
int main(void){equations();reference();invalid();boundaries();stress();report("wheel_odometry");return 0;}
