#include "obstacle_acquisition.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned checks;
#define CHECK(x) do{++checks;if(!(x)){fprintf(stderr,"line%d %s\n",__LINE__,#x);exit(1);}}while(0)
typedef struct {
    bool released[2],missing[2],fail,hang,not_ready;
    uint8_t addr[2],bank[2],reg,side,n,*data,status[2];bool read;
    uint32_t starts,polls,max_outstanding,outstanding,addresses,init_order;
    uint16_t mm[2];
} fake_t;
static void xshut(void *p,unsigned i,bool on)
{fake_t *f=p;f->released[i]=on;if(!on){f->addr[i]=0x29;f->bank[i]=0;}}
static bool start(void *p,uint8_t addr,uint8_t reg,bool read,uint8_t *data,uint8_t n)
{
    fake_t *f=p;CHECK(!f->outstanding);++f->starts;
    if(f->fail)return false;
    unsigned found=2,count=0;
    for(unsigned i=0;i<2;++i)if(f->released[i]&&!f->missing[i]&&f->addr[i]==addr){found=i;++count;}
    if(count!=1u)return false;
    f->side=(uint8_t)found;f->reg=reg;f->read=read;f->data=data;f->n=n;++f->outstanding;
    if(f->outstanding>f->max_outstanding)f->max_outstanding=f->outstanding;
    return true;
}
static oa_bus_result_t poll(void *p)
{
    fake_t *f=p;++f->polls;if(f->hang)return OA_PENDING;CHECK(f->outstanding==1u);--f->outstanding;
    unsigned i=f->side;uint8_t r=f->reg,*d=f->data;
    if(f->read){
        memset(d,0,f->n);
        if(r==0xC0)d[0]=0xEE;
        if(r==0xC2)d[0]=0x10;
        if(r==0x91)d[0]=(uint8_t)(0x44u+i);
        if(r==0x83)d[0]=1;
        if(r==0x92)d[0]=0x85;
        if(r==0xB0)memset(d,0xFF,6);
        if(r==0x13)d[0]=f->not_ready?0:7;
        if(r==0x14){CHECK(f->n==12);d[0]=(uint8_t)(f->status[i]<<3);d[10]=(uint8_t)(f->mm[i]>>8);d[11]=(uint8_t)f->mm[i];}
    }else{
        if(r==0xFF)f->bank[i]=d[0];
        if(r==0x8A&&f->bank[i]==0){
            CHECK(i==0||f->addr[0]==0x30||f->missing[0]);
            f->addr[i]=d[0];++f->addresses;
        }
        if(r==0xB0){CHECK(f->n==6);CHECK(d[0]==0&&d[1]==0xF0&&d[2]==1&&d[3]==0);}
    }
    return OA_DONE;
}
static void cancel(void *p){((fake_t *)p)->outstanding=0;}
static void setup(oa_t *a,fake_t *f,uint32_t at)
{
    *f=(fake_t){.status={11,11},.mm={90,500}};
    oa_config_t c;oa_defaults(&c);oa_bus_t b={f,start,poll,cancel,xshut};CHECK(oa_init(a,&b,&c,at));
}
static unsigned run(oa_t *a,fake_t *f,uint32_t *now,uint32_t duration,om_event_t last[2])
{
    unsigned count=0;
    for(uint32_t n=0;n<duration;++n){
        om_event_t e;uint32_t before=f->starts+f->polls;
        if(oa_step(a,++*now,&e)){CHECK(e.sensor_id<2);last[e.sensor_id]=e;++count;}
        CHECK(f->starts+f->polls-before<=1u);
    }return count;
}
int main(void)
{
    oa_t a;fake_t f;uint32_t now=0;om_event_t last[2]={{0}};
    setup(&a,&f,0);CHECK(!f.released[0]&&!f.released[1]);CHECK(run(&a,&f,&now,1800,last)>2);
    CHECK(f.addresses==2&&f.addr[0]==0x30&&f.addr[1]==0x31&&f.max_outstanding==1);
    CHECK(a.sensor[0].initialized&&a.sensor[1].initialized&&a.sensor[0].model==0xEE);
    CHECK(last[0].measurement.status==SM_MEAS_VALID&&last[0].measurement.distance_mm==90);
    CHECK(last[1].measurement.distance_mm==500&&last[1].measurement.sensor_id==1);
    CHECK(last[0].measurement.acquired_ms!=last[1].measurement.acquired_ms);
    CHECK(last[0].measurement.acquired_ms<now&&a.stop_variable[0]!=a.stop_variable[1]);
    f.status[0]=4;run(&a,&f,&now,500,last);CHECK(last[0].measurement.status==SM_MEAS_INVALID);
    CHECK(last[0].measurement.error!=0&&!a.sensor[0].valid);
    f.status[0]=11;f.mm[0]=8190;run(&a,&f,&now,500,last);CHECK(last[0].measurement.status==SM_MEAS_INVALID);
    f.mm[0]=0;run(&a,&f,&now,500,last);CHECK(last[0].measurement.status==SM_MEAS_VALID&&last[0].measurement.distance_mm==0);
    uint32_t id=a.sensor[0].sample_id;f.fail=true;run(&a,&f,&now,250,last);
    CHECK(last[0].type==OM_EVENT_READ_ERROR&&a.sensor[0].sample_id==id);
    f.fail=false;run(&a,&f,&now,500,last);CHECK(last[0].measurement.status==SM_MEAS_VALID&&a.sensor[0].sample_id>id);
    f.hang=true;run(&a,&f,&now,300,last);CHECK(a.sensor[0].last_error==OA_E_I2C_TIMEOUT);
    f.hang=false;run(&a,&f,&now,500,last);CHECK(a.sensor[0].valid);
    f.not_ready=true;run(&a,&f,&now,600,last);CHECK(a.sensor[0].last_error==OA_E_RANGE_TIMEOUT);
    f.not_ready=false;run(&a,&f,&now,500,last);CHECK(a.sensor[1].valid);
    CHECK(!oa_reinitialize(&a,false,now));CHECK(oa_reinitialize(&a,true,now));
    f.addresses=0;run(&a,&f,&now,1600,last);CHECK(a.sensor[0].sample_id>id);
    setup(&a,&f,0);now=0;f.missing[1]=true;run(&a,&f,&now,1600,last);
    CHECK(a.sensor[0].initialized&&!a.sensor[1].initialized);CHECK(a.sensor[0].valid&&a.sensor[1].errors>0);
    setup(&a,&f,0);now=0;f.missing[0]=true;run(&a,&f,&now,1600,last);
    CHECK(!a.sensor[0].initialized&&a.sensor[1].initialized&&a.sensor[1].valid);
    setup(&a,&f,0);now=0;f.missing[0]=f.missing[1]=true;run(&a,&f,&now,200,last);
    CHECK(!a.sensor[0].initialized&&!a.sensor[1].initialized&&a.phase==3);
    setup(&a,&f,0);now=0;a.config.i2c_timeout_ms=100;a.config.init_timeout_ms=30;f.hang=true;
    run(&a,&f,&now,100,last);CHECK(a.sensor[0].last_error==OA_E_INIT_TIMEOUT&&a.sensor[1].last_error==OA_E_INIT_TIMEOUT);
    setup(&a,&f,0);now=0;f.hang=true;run(&a,&f,&now,100,last);CHECK(a.sensor[0].last_error==OA_E_I2C_TIMEOUT);
    setup(&a,&f,UINT32_MAX-10u);now=UINT32_MAX-10u;run(&a,&f,&now,1600,last);CHECK(a.sensor[0].valid);
    CHECK(oa_step(&a,now-10u,&last[0]));CHECK(!a.configured&&last[0].error==OA_E_CLOCK);
    printf("PASS acquisition %u checks; asynchronous register/bus model only\n",checks);return 0;
}
