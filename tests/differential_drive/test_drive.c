#include "../m73_test_support.h"
#include "wheel_speed.h"
#include <float.h>
#include <limits.h>
static void normalization(void)
{
    CASE("normalization and exactly-once estimator integration");
    wheel_feedback_t raw=feedback(0,0,-1400,1400,-7,7),out;
    CHECK(wheel_feedback_normalize(&raw.right_a,&raw.left_b,9,&out));
    CHECK(out.right_a.position==1400 && out.left_b.position==1400);
    CHECK(out.right_a.delta==7 && out.left_b.delta==7 && out.acquisition_epoch==9);
    CHECK(out.right_a.timestamp_ms==0 && out.right_a.sample_count==0);
    wheel_speed_config_t config=wheel_speed_defaults();
    CHECK(config.right_a.direction_sign==-1 && config.left_b.direction_sign==1);
    config.right_a.direction_sign=config.left_b.direction_sign=1;
    wheel_speed_t speed;CHECK(wheel_speed_init(&speed,&config));
    for(uint32_t i=0;i<=10;++i){
        raw=feedback(i*10u,i,-(int64_t)i*7,(int64_t)i*7,-7,7);
        CHECK(wheel_feedback_normalize(&raw.right_a,&raw.left_b,1,&out));
        wheel_speed_update(&speed,&out.right_a,&out.left_b);
    }
    wheel_speed_result_t result;wheel_speed_get(&speed,100,&result);
    CHECK(result.right_a.valid==1 && result.left_b.valid==1);
    NEAR(result.right_a.rpm,30);NEAR(result.left_b.rpm,30);
    raw=feedback(0,0,-INT64_MAX,INT64_MIN,-INT32_MAX,INT32_MIN);
    CHECK(wheel_feedback_normalize(&raw.right_a,&raw.left_b,1,&out));
    CHECK(out.right_a.position==INT64_MAX && out.left_b.position==INT64_MIN);
    CHECK(out.right_a.delta==INT32_MAX && out.left_b.delta==INT32_MIN);
    raw.right_a.position=INT64_MIN;
    CHECK(!wheel_feedback_normalize(&raw.right_a,&raw.left_b,1,&out));CHECK(!out.right_a.valid);
    raw.right_a.position=0;raw.right_a.delta=INT32_MIN;
    CHECK(!wheel_feedback_normalize(&raw.right_a,&raw.left_b,1,&out));
    raw=feedback(0,0,0,0,0,0);
    CHECK(!wheel_feedback_normalize(&raw.right_a,&raw.left_b,0,&out));
    raw.left_b.timestamp_ms=1;CHECK(!wheel_feedback_normalize(&raw.right_a,&raw.left_b,1,&out));
    raw.left_b.timestamp_ms=0;raw.left_b.sample_count=1;CHECK(!wheel_feedback_normalize(&raw.right_a,&raw.left_b,1,&out));
    raw.left_b.sample_count=0;raw.left_b.error=2;CHECK(!wheel_feedback_normalize(&raw.right_a,&raw.left_b,1,&out));
    raw.left_b.error=0;raw.right_a.faults=1;CHECK(!wheel_feedback_normalize(&raw.right_a,&raw.left_b,1,&out));
    raw.right_a.faults=0;raw.right_a.valid=2;CHECK(!wheel_feedback_normalize(&raw.right_a,&raw.left_b,1,&out));
    CHECK(!wheel_feedback_normalize(NULL,NULL,1,&out));CHECK(!wheel_feedback_normalize(NULL,NULL,1,NULL));
    out=feedback(0,1,-1,2,-1,2);CHECK(wheel_feedback_normalize(&out.right_a,&out.left_b,1,&out));CHECK(out.right_a.position==1);
    CHECK(!wheel_feedback_valid(NULL));
}
static void targets(void)
{
    CASE("four intents and STOP");dd_geometry_t g=fixture_geometry();dd_targets_t t;
    const int signs[5][2]={{0,0},{1,1},{-1,-1},{1,-1},{-1,1}};
    for(unsigned i=0;i<5;++i){
        CHECK(dd_demo_targets(&g,(motion_intent_t)i,30,&t));
        NEAR(t.right_rpm,signs[i][0]*30);NEAR(t.left_rpm,signs[i][1]*30);
    }
    CHECK(!dd_demo_targets(&g,(motion_intent_t)99,30,&t));CHECK(t.right_rpm==0 && t.left_rpm==0);
    CHECK(!dd_demo_targets(&g,MOTION_INTENT_FORWARD,NAN,&t));
    CHECK(!dd_demo_targets(&g,MOTION_INTENT_STOP,0,&t));
    g.track_m=DBL_MAX;g.diameter_right_m=g.diameter_left_m=1e-100;
    CHECK(!dd_demo_targets(&g,MOTION_INTENT_TURN_LEFT,30,&t));
    g=fixture_geometry();g.diameter_left_m=.086;CHECK(dd_demo_targets(&g,MOTION_INTENT_TURN_LEFT,30,&t));NEAR(t.right_rpm,30);NEAR(t.left_rpm,-15);
}
static void twist(void)
{
    CASE("twist conversion, proportional limits and numeric boundaries");
    dd_geometry_t g=fixture_geometry();dd_targets_t t;double c=DD_PI*g.diameter_right_m;
    CHECK(dd_from_twist(&g,.75*c,.5*c/g.track_m,30,&t));
    NEAR(t.right_rpm,30);NEAR(t.left_rpm,15);CHECK(t.limited);
    CHECK(dd_from_twist(&g,-.75*c,-.5*c/g.track_m,30,&t));NEAR(t.right_rpm,-30);NEAR(t.left_rpm,-15);
    CHECK(dd_from_twist(&g,0,0,30,&t));CHECK(t.right_rpm==0 && t.left_rpm==0 && !t.limited);
    CHECK(dd_from_twist(&g,c*.25,-c*.5/g.track_m,30,&t));NEAR(t.right_rpm,0);NEAR(t.left_rpm,30);
    CHECK(!dd_from_twist(&g,NAN,0,30,&t));CHECK(!dd_from_twist(&g,0,INFINITY,30,&t));
    CHECK(!dd_from_twist(&g,0,0,INFINITY,&t));CHECK(!dd_from_twist(&g,0,0,-1,&t));
    CHECK(!dd_from_twist(&g,DBL_MAX,DBL_MAX,30,&t));
    CHECK(!dd_from_twist(&g,nextafter(0.0,1.0),0,30,&t));
    CHECK(!dd_from_twist(NULL,0,0,30,&t));CHECK(!dd_from_twist(&g,0,0,30,NULL));
    CHECK(!dd_demo_targets(NULL,MOTION_INTENT_STOP,30,&t));CHECK(!dd_demo_targets(&g,MOTION_INTENT_STOP,30,NULL));
    for(uint32_t i=1;i<=10000;++i){
        double v=((double)(i%997u)-498.0)*.01,w=((double)(i%331u)-165.0)*.01;
        CHECK(dd_from_twist(&g,v,w,30,&t));CHECK(fabsf(t.right_rpm)<=30 && fabsf(t.left_rpm)<=30);
        double nr=(v+w*g.track_m/2.0)/c*60.0,nl=(v-w*g.track_m/2.0)/c*60.0;
        if(fabs(nr)>1e-6 && fabs(nl)>1e-6) CHECK(fabs((double)t.right_rpm*nl-(double)t.left_rpm*nr)<=1e-3*(1+fabs(nr)+fabs(nl)));
    }
}
static void geometry(void)
{
    CASE("invalid geometry");dd_geometry_t base=fixture_geometry();dd_targets_t t;
    const double bad[]={0,-1,NAN,INFINITY,DBL_MAX,nextafter(0.0,1.0)};
    for(unsigned j=0;j<sizeof(bad)/sizeof(bad[0]);++j){
        dd_geometry_t g=base;g.diameter_right_m=bad[j];CHECK(!dd_geometry_valid(&g));CHECK(!dd_demo_targets(&g,MOTION_INTENT_STOP,30,&t));
        g=base;g.diameter_left_m=bad[j];CHECK(!dd_geometry_valid(&g));
        if(j<4 || j==5){g=base;g.track_m=bad[j];CHECK(!dd_geometry_valid(&g));}
    }
    base.cpr_right=0;CHECK(!dd_geometry_valid(&base));base=fixture_geometry();base.cpr_left=0;CHECK(!dd_geometry_valid(&base));
}
int main(void){normalization();targets();twist();geometry();report("differential_drive");return 0;}
