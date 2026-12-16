/* Actual B2/Motion/Monitor/PI and HAND V2/VOICE core, modeled IO/encoder input. */
#define main retained_motion_main
#include "../icr_motion/test_motion.c"
#undef main
#include "obstacle_owner.h"
static obstacle_owner_t owner;
static om_config_t config(om_policy_t policy)
{
    om_config_t c={.max_service_gap_ms=20,.availability_policy=policy};
    c.sensor[0]=(om_sensor_config_t){0,100,150,500,1};c.sensor[1]=c.sensor[0];c.sensor[1].sensor_id=1;
    return c;
}
static void setup(fixture_t *f,om_policy_t policy)
{init(f,true);om_config_t c=config(policy);CHECK(obstacle_owner_init(&owner,&c,f->now,1));}
static void event(fixture_t *f,unsigned side,uint32_t id,int distance)
{
    f->now+=10;
    om_event_t e={.sensor_id=(uint8_t)side};
    if(distance<0){e.type=OM_EVENT_READ_ERROR;e.error=1;}
    else {e.type=OM_EVENT_MEASUREMENT;e.measurement=(sm_measurement_t){.sensor_id=(uint8_t)side,
        .sample_id=id,.acquired_ms=f->now,.distance_mm=(uint32_t)distance,.status=SM_MEAS_VALID};}
    obstacle_owner_update(&owner,&f->b,&f->r,&e,f->now);
    sample(f,0,0);b2_step(&f->b,&f->r,&f->feedback,f->now);
}
static bool authorize(fixture_t *f,bool voice,uint8_t command)
{
    if(voice){
        icr_mode(&f->r,ICR_VOICE);
        icr_packet_t p={.type=ICR_VOICE_REQUEST,.source=ICR_VOICE,.session=f->r.session,.bridge=33,.hand=99,
            .seq=100,.beacon=f->now,.flags=ICR_V_OPEN};
        CHECK(obstacle_owner_voice(&owner,&f->r,&p,true,f->now).flags==ICR_R_AUTHORIZED);
        p.seq=101;p.intent=101;p.command=command;p.flags=ICR_V_START;
        icr_packet_t reply=obstacle_owner_voice(&owner,&f->r,&p,true,f->now);
        return reply.flags==ICR_R_ACCEPTED;
    }
    icr_packet_t p=packet(f,0,ICR_VALID);CHECK(obstacle_owner_receive(&owner,&f->r,&p,f->now));
    p=packet(f,0,7);CHECK(obstacle_owner_receive(&owner,&f->r,&p,f->now));
    p=packet(f,command,7);return obstacle_owner_receive(&owner,&f->r,&p,f->now);
}
int main(void)
{
    fixture_t f;CASE("shared central policy: both sources x all commands x all obstacle/failure states");
    const int ranges[7][2]={{300,300},{90,300},{300,90},{90,90},{-1,90},{90,-1},{-1,-1}};
    const uint32_t masks[7]={0,1,2,3,2,1,0};
    for(unsigned policy=0;policy<2;++policy)for(unsigned voice=0;voice<2;++voice)
    for(unsigned scenario=0;scenario<7;++scenario)for(uint8_t command=1;command<=4;++command){
        setup(&f,(om_policy_t)policy);event(&f,0,1,ranges[scenario][0]);event(&f,1,1,ranges[scenario][1]);
        uint32_t expected=policy==0&&scenario>=4?15:masks[scenario];
        CHECK(obstacle_owner_mask(&owner,f.now)==expected);
        bool allow=(expected&(1u<<(command-1u)))==0;
        CHECK(authorize(&f,voice!=0,command)==allow);
        sample(&f,0,0);b2_step(&f.b,&f.r,&f.feedback,f.now);
        if(f.b.starts!=(allow?1u:0u))fprintf(stderr,"context p%u v%u s%u cmd%u active%d state%u stationary%u faults%u icr%u auth%d\n",policy,voice,scenario,command,f.b.active,(unsigned)f.b.motion.output.state,f.b.motion.output.stationary_ms,f.b.faults,f.r.state,f.r.authorized);
        if(f.b.faults)fprintf(stderr,"reason %u odom%u firststage%u sample%u prior%u\n",(unsigned)f.b.motion.output.reason,(unsigned)f.b.motion.odometry.result.reason,f.b.first.stage,f.b.first.sample_id,f.b.first.motion_last_ms);
        CHECK(f.r.starts==(allow?1u:0u));CHECK(f.b.starts==(allow?1u:0u));CHECK(f.b.active==allow);
        if(!allow)CHECK(!f.enabled&&!f.output&&!f.r.authorized);
        for(unsigned i=0;i<2;++i)if(ranges[scenario][i]<0)CHECK(owner.output.sensor[i].state==OM_SENSOR_FAULT&&!owner.output.sensor[i].measurement.valid);
    }
    CASE("active restricted direction STOP/revoke and clear/recovery never restarts");
    for(unsigned source=0;source<2;++source)for(uint8_t command=1;command<=2;++command){
        setup(&f,OM_POLICY_DEMO_DEGRADED);event(&f,0,1,300);event(&f,1,1,300);
        CHECK(authorize(&f,source!=0,command));sample(&f,0,0);b2_step(&f.b,&f.r,&f.feedback,f.now);CHECK(f.b.active);
        event(&f,command-1u,2,90);CHECK(owner.output.stop_required&&!f.enabled&&!f.r.authorized&&!f.b.active);
        CHECK(!f.b.pi[0].result.enabled&&!f.b.pi[1].result.enabled);uint32_t stops=f.r.stops;
        event(&f,command-1u,3,300);CHECK(owner.output.stop_required&&f.r.stops==stops);
        for(unsigned n=0;n<30;++n){f.now+=10;sample(&f,0,0);obstacle_owner_update(&owner,&f.b,&f.r,NULL,f.now);b2_step(&f.b,&f.r,&f.feedback,f.now);(void)obstacle_owner_ack(&owner,&f.b,&f.r,!f.enabled,f.now);}
        CHECK(!owner.output.stop_required&&!f.r.authorized&&f.b.starts==1&&!f.output);
    }
    CASE("active degraded failure retains authority; recovered blocked sensor STOPs; near beams do not stop pivots");
    setup(&f,OM_POLICY_DEMO_DEGRADED);event(&f,0,1,300);event(&f,1,1,300);
    CHECK(authorize(&f,true,1));sample(&f,0,0);b2_step(&f.b,&f.r,&f.feedback,f.now);
    event(&f,0,2,-1);CHECK(f.b.active&&f.r.authorized&&!owner.output.stop_required);
    event(&f,1,2,-1);CHECK(f.b.active&&f.r.authorized&&!owner.output.stop_required);
    event(&f,0,3,90);CHECK(!f.b.active&&!f.r.authorized&&owner.output.stop_required);
    for(uint8_t pivot=3;pivot<=4;++pivot){
        setup(&f,OM_POLICY_DEMO_DEGRADED);event(&f,0,1,300);event(&f,1,1,300);
        CHECK(authorize(&f,true,pivot));sample(&f,0,0);b2_step(&f.b,&f.r,&f.feedback,f.now);
        event(&f,0,2,90);event(&f,1,2,90);CHECK(f.b.active&&f.r.authorized&&!owner.output.stop_required);
    }
    CASE("degraded stale/invalid remains unavailable, healthy peer restricts, fresh recovery is automatic");
    setup(&f,OM_POLICY_DEMO_DEGRADED);event(&f,0,1,90);event(&f,1,1,90);
    om_event_t invalid={.type=OM_EVENT_MEASUREMENT,.sensor_id=0,.measurement={.sensor_id=0,.sample_id=2,.acquired_ms=(f.now+=10),.status=SM_MEAS_INVALID,.error=4}};
    obstacle_owner_update(&owner,&f.b,&f.r,&invalid,f.now);CHECK(obstacle_owner_mask(&owner,f.now)==2&&!owner.output.sensor[0].measurement.valid);
    event(&f,0,3,90);CHECK(obstacle_owner_mask(&owner,f.now)==3);CHECK(!f.r.authorized);
    /* Same-clock fast commit gate ages immutable acquisition even without update. */
    CHECK(obstacle_owner_mask(&owner,f.now+21)==15);
    for(unsigned i=0;i<50;++i){f.now+=10;obstacle_owner_update(&owner,&f.b,&f.r,NULL,f.now);}
    CHECK(obstacle_owner_mask(&owner,f.now)==0&&owner.output.sensor[0].state==OM_SENSOR_FAULT);
    event(&f,1,4,90);CHECK(obstacle_owner_mask(&owner,f.now)==2);
    CASE("degraded never masks context/service faults, communication loss or motor faults");
    setup(&f,OM_POLICY_DEMO_DEGRADED);CHECK(authorize(&f,true,3));sample(&f,0,0);b2_step(&f.b,&f.r,&f.feedback,f.now);
    f.now+=21;obstacle_owner_update(&owner,&f.b,&f.r,NULL,f.now);CHECK(owner.output.incident_reasons&OM_R_SERVICE_GAP);CHECK(!f.enabled&&!f.r.authorized);
    setup(&f,OM_POLICY_DEMO_DEGRADED);CHECK(authorize(&f,true,3));sample(&f,0,0);b2_step(&f.b,&f.r,&f.feedback,f.now);
    for(unsigned i=0;i<17;++i){f.now+=10;obstacle_owner_update(&owner,&f.b,&f.r,NULL,f.now);b2_restrict(&f.b,&f.r,f.now);}
    CHECK(!f.enabled&&!f.r.authorized&&f.r.comm_soft>0);
    setup(&f,OM_POLICY_DEMO_DEGRADED);CHECK(authorize(&f,true,4));sample(&f,0,0);b2_step(&f.b,&f.r,&f.feedback,f.now);
    b2_trip(&f.b,&f.r,B2_MONITOR);event(&f,0,1,300);event(&f,1,1,300);CHECK(f.r.fault&&f.b.first.valid&&!f.enabled);
    icr_packet_t stop_packet={.type=ICR_STOP,.source=ICR_HAND};CHECK(obstacle_owner_receive(&owner,&f.r,&stop_packet,f.now));CHECK(f.r.fault&&!f.r.authorized);
    printf("PASS obstacle owner %u cases/%u checks; actual cores, modeled hardware only\n",cases,checks);return 0;
}
