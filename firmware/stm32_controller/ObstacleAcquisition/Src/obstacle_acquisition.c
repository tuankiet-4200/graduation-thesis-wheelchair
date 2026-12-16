#if defined(STM32F407xx) && !STM32_OBSTACLE
typedef int oa_disabled_t;
#else
/* Register sequence adapted from Pololu1.3.1 / ST; full notices in ../LICENSE.vl53l0x.txt. */
#include "obstacle_acquisition.h"
#include <stddef.h>
#include <string.h>
#define HALF UINT32_C(0x80000000)
enum { WRITE, READ, WRITE_SCRATCH, POLL_SET, POLL_CLEAR, CHECK_ID, SPADS, ADDRESS, IO_MODE, SAVE_STOP, FINISH };
typedef struct { uint8_t op,reg,value,length; } instruction_t;
#define W(r,v) {WRITE,r,v,1}
#define R(r,o,n) {READ,r,o,n}
#define WS(r,o,n) {WRITE_SCRATCH,r,o,n}
#define PS(r,m) {POLL_SET,r,m,1}
#define PC(r,m) {POLL_CLEAR,r,m,1}
#define C(op) {op,0,0,0}
static const instruction_t init_program[]={
    R(0xC0,0,1),R(0xC2,1,1),C(CHECK_ID),C(ADDRESS),R(0xC0,0,1),C(CHECK_ID),
    R(0x89,4,1),C(IO_MODE),WS(0x89,4,1),W(0x88,0),W(0x80,1),W(0xFF,1),W(0,0),
    R(0x91,2,1),C(SAVE_STOP),W(0,1),W(0xFF,0),W(0x80,0),
    R(0x60,4,1),{IO_MODE,0,0x12,0},WS(0x60,4,1),W(0x44,0),W(0x45,0x20),W(1,0xFF),
    W(0x80,1),W(0xFF,1),W(0,0),W(0xFF,6),R(0x83,4,1),{IO_MODE,0,4,0},WS(0x83,4,1),
    W(0xFF,7),W(0x81,1),W(0x80,1),W(0x94,0x6B),W(0x83,0),PS(0x83,0xFF),
    W(0x83,1),R(0x92,3,1),W(0x81,0),W(0xFF,6),R(0x83,4,1),{IO_MODE,0,0x80,0},WS(0x83,4,1),
    W(0xFF,1),W(0,1),W(0xFF,0),W(0x80,0),R(0xB0,8,6),
    W(0xFF,1),W(0x4F,0),W(0x4E,0x2C),W(0xFF,0),W(0xB6,0xB4),C(SPADS),WS(0xB0,8,6),
#include "vl53_tuning.inc"
    W(0x0A,4),R(0x84,4,1),{IO_MODE,0,0x90,0},WS(0x84,4,1),W(0x0B,1),
    W(1,1),W(0,0x41),PS(0x13,7),W(0x0B,1),W(0,0),
    W(1,2),W(0,1),PS(0x13,7),W(0x0B,1),W(0,0),W(1,0xE8),C(FINISH)
};
static const instruction_t range_program[]={
    W(0x80,1),W(0xFF,1),W(0,0),WS(0x91,2,1),W(0,1),W(0xFF,0),W(0x80,0),
    W(0,1),PC(0,1),PS(0x13,7),R(0x14,16,12),W(0x0B,1),C(FINISH)
};
void oa_defaults(oa_config_t *c)
{ if(c)*c=(oa_config_t){10,2000,150,100,3,true}; }
static bool duration(uint32_t n) { return n && n<HALF; }
bool oa_init(oa_t *a,const oa_bus_t *b,const oa_config_t *c,uint32_t now)
{
    if(!a||!b||!c||!b->start||!b->poll||!b->cancel||!b->xshut ||
       !duration(c->i2c_timeout_ms)||!duration(c->init_timeout_ms)||!duration(c->range_timeout_ms)||
       !duration(c->cycle_ms)||!duration(c->boot_ms))return false;
    *a=(oa_t){.bus=*b,.config=*c,.configured=true,.last_now=now,.boot_at=now,.phase=0};
    for(unsigned i=0;i<2;++i){a->sensor[i].address=0x29;b->xshut(b->context,i,false);}
    return true;
}
bool oa_reinitialize(oa_t *a,bool off,uint32_t now)
{
    if(!a||!a->configured||!off)return false;
    oa_bus_t b=a->bus;oa_config_t c=a->config;
    uint32_t ids[2]={a->sensor[0].sample_id,a->sensor[1].sample_id};
    b.cancel(b.context);bool ok=oa_init(a,&b,&c,now);
    /* Keep sample ordering across explicitly requested device restart. */
    for(unsigned i=0;i<2;++i)a->sensor[i].sample_id=ids[i];
    return ok;
}
static bool error(oa_t *a,uint32_t now,uint32_t why,om_event_t *event)
{
    a->bus.cancel(a->bus.context);a->busy=false;a->have_poll=false;
    oa_sensor_t *s=&a->sensor[a->side];s->valid=false;s->last_error=why;s->last_event_ms=now;++s->errors;
    *event=(om_event_t){.type=OM_EVENT_READ_ERROR,.sensor_id=a->side,.error=why};
    if(a->phase==2){ /* Isolate an unassigned/partially initialized device. */
        a->bus.xshut(a->bus.context,a->side,false);s->initialized=false;
        ++a->init_side;a->phase=0;a->boot_at=now;
    }else {a->phase=3;a->cycle_at=now;a->side^=1u;}
    return true;
}
static bool execute(oa_t *a,uint32_t now,om_event_t *event)
{
    const instruction_t *p=a->phase==2?init_program:range_program;
    instruction_t op=p[a->pc];oa_sensor_t *s=&a->sensor[a->side];
    if(op.op==CHECK_ID){
        s->model=a->scratch[0];s->revision=a->scratch[1];
        if(s->model!=0xEE)return error(a,now,OA_E_IDENTITY,event);
        ++a->pc;return false;
    }
    if(op.op==IO_MODE){
        if(op.value==0){if(a->config.io_2v8)a->scratch[4]|=1u;else a->scratch[4]&=0xFEu;}
        else if(op.value==0x80)a->scratch[4]&=0xFBu;
        else if(op.value==0x90)a->scratch[4]&=0xEFu;
        else a->scratch[4]|=op.value;
        ++a->pc;return false;
    }
    if(op.op==SAVE_STOP){a->stop_variable[a->side]=a->scratch[2];++a->pc;return false;}
    if(op.op==SPADS){
        unsigned count=a->scratch[3]&0x7Fu,first=(a->scratch[3]&0x80u)?12u:0u,enabled=0;
        if(!count||count>48u)return error(a,now,OA_E_SPADS,event);
        for(unsigned i=0;i<48u;++i){
            uint8_t bit=(uint8_t)(1u<<(i%8u));
            if(i<first||enabled==count)a->scratch[8u+i/8u]&=(uint8_t)~bit;
            else if(a->scratch[8u+i/8u]&bit)++enabled;
        }
        if(enabled!=count)return error(a,now,OA_E_SPADS,event);
        ++a->pc;return false;
    }
    if(op.op==FINISH){
        if(a->phase==2){s->initialized=true;++a->init_side;a->phase=0;a->boot_at=now;return false;}
        if(s->sample_id==UINT32_MAX)return error(a,now,OA_E_ID_EXHAUSTED,event);
        s->raw_status=(uint8_t)((a->scratch[16]&0x78u)>>3);
        s->distance_mm=((uint32_t)a->scratch[26]<<8)|a->scratch[27];
        /* Raw device status11 = range complete; all other statuses unavailable.
         * Reject numerical no-range sentinels too. Full ST sigma/DMax estimation
         * is not implemented by this minimal driver; physical quality is gated. */
        s->valid=s->raw_status==11u&&s->distance_mm<8190u;
        s->acquired_ms=a->range_at;s->last_event_ms=now;s->last_error=s->valid?0u:(0x100u|s->raw_status);
        ++s->sample_id;
        *event=(om_event_t){.type=OM_EVENT_MEASUREMENT,.sensor_id=a->side,
            .measurement={.sensor_id=a->side,.distance_mm=s->distance_mm,.sample_id=s->sample_id,
                .acquired_ms=s->acquired_ms,.status=s->valid?SM_MEAS_VALID:SM_MEAS_INVALID,.error=s->last_error}};
        a->phase=3;a->cycle_at=now;a->side^=1u;return true;
    }
    if(a->busy){
        if((uint32_t)(now-a->transaction_at)>=a->config.i2c_timeout_ms)return error(a,now,OA_E_I2C_TIMEOUT,event);
        oa_bus_result_t r=a->bus.poll(a->bus.context);
        if(r==OA_PENDING)return false;
        a->busy=false;
        if(r!=OA_DONE)return error(a,now,OA_E_BUS,event);
        if(op.op==READ)memcpy(a->scratch+op.value,a->data,op.length);
        else if(op.op==ADDRESS)s->address=(uint8_t)(0x30u+a->side);
        else if(op.op==POLL_SET||op.op==POLL_CLEAR){
            bool ready=op.op==POLL_SET?(a->data[0]&op.value)!=0:(a->data[0]&op.value)==0;
            if(!ready){a->poll_at=now;a->have_poll=true;return false;}
        }
        a->have_poll=false;++a->pc;return false;
    }
    if(a->have_poll&&(uint32_t)(now-a->poll_at)<2u)return false;
    bool read=op.op==READ||op.op==POLL_SET||op.op==POLL_CLEAR;
    uint8_t reg=op.reg,n=op.length;
    if(op.op==ADDRESS){reg=0x8A;n=1;a->data[0]=(uint8_t)(0x30u+a->side);}
    else if(op.op==WRITE)a->data[0]=op.value;
    else if(op.op==WRITE_SCRATCH)memcpy(a->data,a->scratch+op.value,n);
    a->transaction_at=now;
    if(!a->bus.start(a->bus.context,s->address,reg,read,a->data,n))return error(a,now,OA_E_BUS,event);
    a->busy=true;return false;
}
bool oa_step(oa_t *a,uint32_t now,om_event_t *event)
{
    if(!event)return false;
    *event=(om_event_t){0};
    if(!a||!a->configured)return false;
    if((uint32_t)(now-a->last_now)>=HALF){
        bool emitted=error(a,now,OA_E_CLOCK,event);a->configured=false;return emitted;
    }
    a->last_now=now;
    if(a->phase==0){
        if(a->init_side>=2u){a->phase=3;a->side=0;a->cycle_at=now-a->config.cycle_ms;return false;}
        if((uint32_t)(now-a->boot_at)<a->config.boot_ms)return false;
        a->side=a->init_side;a->bus.xshut(a->bus.context,a->side,true);a->boot_at=now;a->phase=1;return false;
    }
    if(a->phase==1){
        if((uint32_t)(now-a->boot_at)<a->config.boot_ms)return false;
        memset(a->scratch,0,sizeof(a->scratch));a->phase=2;a->pc=0;a->deadline_start=now;return false;
    }
    if(a->phase==3){
        if((uint32_t)(now-a->cycle_at)<a->config.cycle_ms/2u)return false;
        if(!a->sensor[a->side].initialized){a->side^=1u;a->cycle_at=now;return false;}
        a->phase=4;a->pc=0;a->range_at=now;a->deadline_start=now;a->scratch[2]=a->stop_variable[a->side];
        return false;
    }
    uint32_t limit=a->phase==2?a->config.init_timeout_ms:a->config.range_timeout_ms;
    if((uint32_t)(now-a->deadline_start)>=limit)return error(a,now,a->phase==2?OA_E_INIT_TIMEOUT:OA_E_RANGE_TIMEOUT,event);
    return execute(a,now,event);
}
#endif
