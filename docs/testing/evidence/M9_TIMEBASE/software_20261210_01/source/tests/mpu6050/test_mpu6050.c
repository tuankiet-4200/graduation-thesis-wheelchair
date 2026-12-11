#include "mpu6050.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

static unsigned checks,tests;
#define CHECK(x) do { ++checks; if(!(x)) { fprintf(stderr,"FAIL line %d: %s\n",__LINE__,#x); exit(1); } } while(0)
typedef struct {
    uint8_t regs[256],address,write_regs[4],write_values[4];
    unsigned calls,fail_at,writes,reads;
    bool drop_write;
} fake_t;
static int read_fake(void *ctx,uint8_t addr,uint8_t reg,uint8_t *b,size_t n)
{
    fake_t *f=ctx; CHECK(addr==f->address && n>0 && (size_t)reg+n<=256);
    ++f->reads;
    if(++f->calls==f->fail_at) return -9;
    CHECK(n==1 || (reg==0x3b && n==14));
    memcpy(b,f->regs+reg,n); return 0;
}
static int write_fake(void *ctx,uint8_t addr,uint8_t reg,uint8_t value)
{
    fake_t *f=ctx; CHECK(addr==f->address);
    if(++f->calls==f->fail_at) return -9;
    CHECK(f->writes<4); f->write_regs[f->writes]=reg; f->write_values[f->writes]=value;
    ++f->writes;
    if(!f->drop_write) f->regs[reg]=value;
    return 0;
}
static mpu_io_t io(fake_t *f) { return (mpu_io_t){f,read_fake,write_fake}; }
static fake_t fresh(uint8_t address)
{
    fake_t f={.address=address}; f.regs[0x75]=0x68; f.regs[0x6b]=0x40; return f;
}
static void signed_boundaries(void)
{
    uint8_t b[14]={0}; mpu_sample_t s;
    for(unsigned pattern=0;pattern<=65535u;++pattern) {
        b[0]=(uint8_t)(pattern/256u); b[1]=(uint8_t)pattern;
        b[6]=b[0]; b[7]=b[1]; b[12]=b[0]; b[13]=b[1];
        int expected=pattern<32768u?(int)pattern:-(65536-(int)pattern);
        CHECK(mpu6050_decode(b,sizeof b,&s)==MPU_OK && s.valid);
        CHECK(s.accel_raw[0]==expected && s.temperature_raw==expected && s.gyro_raw[2]==expected);
        CHECK(isfinite(s.accel_g[0]) && isfinite(s.gyro_dps[2]));
    }
}
static void units_and_offsets(void)
{
    const uint8_t b[]={0x40,0,0xc0,0,0x20,0,0x80,0,0,0x83,0xff,0x7d,0,0};
    mpu_sample_t s; CHECK(mpu6050_decode(b,sizeof b,&s)==MPU_OK);
    CHECK(s.accel_g[0]==1.0f && s.accel_g[1]==-1.0f && s.accel_g[2]==0.5f);
    CHECK(s.gyro_dps[0]==1.0f && s.gyro_dps[1]==-1.0f && s.gyro_dps[2]==0.0f);
    CHECK(s.temperature_raw==-32768);
    /* Valid zeros are not claimed to detect a sleeping/broken sensor. */
    uint8_t zero[14]={0}; CHECK(mpu6050_decode(zero,sizeof zero,&s)==MPU_OK && s.valid);
}
static void identity(void)
{
    for(unsigned v=0;v<=255;++v) CHECK(mpu6050_identity_valid((uint8_t)v)==(v==104u));
    for(unsigned a=0x68;a<=0x69;++a) {
        fake_t f=fresh((uint8_t)a); mpu6050_t m;
        CHECK(mpu6050_configure(&m,io(&f),(uint8_t)a)==MPU_OK && m.ready);
        CHECK(m.who_am_i==0x68 && m.address==a && f.reads==5 && f.writes==4);
        const uint8_t regs[]={0x6b,0x6c,0x1b,0x1c},values[]={1,0,0,0};
        CHECK(memcmp(regs,f.write_regs,4)==0 && memcmp(values,f.write_values,4)==0);
    }
    fake_t f=fresh(0x68); f.regs[0x75]=0x69; mpu6050_t m;
    CHECK(mpu6050_configure(&m,io(&f),0x68)==MPU_IDENTITY && !m.ready && f.writes==0);
}
static void invalid_arguments(void)
{
    mpu_sample_t s={.valid=true}; uint8_t b[15]={0}; mpu6050_t m={0}; fake_t f=fresh(0x68);
    CHECK(mpu6050_decode(NULL,14,&s)==MPU_ARGUMENT && !s.valid);
    CHECK(mpu6050_decode(b,14,NULL)==MPU_ARGUMENT);
    for(size_t n=0;n<=15;++n) if(n!=14) CHECK(mpu6050_decode(b,n,&s)==MPU_ARGUMENT && !s.valid);
    CHECK(mpu6050_configure(NULL,io(&f),0x68)==MPU_ARGUMENT);
    CHECK(mpu6050_configure(&m,io(&f),0x67)==MPU_ARGUMENT && !m.ready);
    CHECK(mpu6050_configure(&m,(mpu_io_t){0},0x68)==MPU_ARGUMENT);
    CHECK(mpu6050_check(NULL)==MPU_ARGUMENT && mpu6050_check(&m)==MPU_NOT_READY);
    CHECK(mpu6050_read(NULL,&s)==MPU_ARGUMENT && !s.valid);
    CHECK(mpu6050_read(&m,NULL)==MPU_ARGUMENT);
    CHECK(mpu6050_read(&m,&s)==MPU_NOT_READY && !s.valid);
}
static void all_init_failures(void)
{
    for(unsigned fail=1;fail<=9;++fail) {
        fake_t f=fresh(0x68); f.fail_at=fail; mpu6050_t m;
        CHECK(mpu6050_configure(&m,io(&f),0x68)==MPU_IO_ERROR);
        CHECK(!m.ready && m.last_io_error==-9 && f.calls==fail);
        mpu_sample_t s={.valid=true}; CHECK(mpu6050_read(&m,&s)==MPU_NOT_READY && !s.valid);
    }
}
static void read_errors_and_recovery(void)
{
    fake_t f=fresh(0x69); mpu6050_t m; mpu_sample_t s;
    CHECK(mpu6050_configure(&m,io(&f),0x69)==MPU_OK);
    f.regs[0x3f]=0x40; CHECK(mpu6050_read(&m,&s)==MPU_OK && s.valid && s.accel_g[2]==1);
    f.fail_at=f.calls+1u; CHECK(mpu6050_read(&m,&s)==MPU_IO_ERROR);
    CHECK(!s.valid && !m.ready && m.last_register==0x3b && m.last_io_error==-9);
    f=fresh(0x69); CHECK(mpu6050_configure(&m,io(&f),0x69)==MPU_OK);
    CHECK(mpu6050_read(&m,&s)==MPU_OK && s.valid);
}
static void config_and_sleep(void)
{
    const uint8_t regs[]={0x6b,0x6c,0x1b,0x1c},bad[]={0x40,0x3f,0x08,0x18};
    for(unsigned i=0;i<4;++i) {
        fake_t f=fresh(0x68); mpu6050_t m;
        CHECK(mpu6050_configure(&m,io(&f),0x68)==MPU_OK);
        f.regs[regs[i]]=bad[i]; CHECK(mpu6050_check(&m)==MPU_CONFIG_ERROR && !m.ready);
        CHECK(m.last_register==regs[i] && m.last_value==bad[i]);
    }
    fake_t f=fresh(0x68); f.drop_write=true; mpu6050_t m;
    CHECK(mpu6050_configure(&m,io(&f),0x68)==MPU_CONFIG_ERROR && !m.ready);
}
static void run(const char *name,void (*fn)(void)) { fn();++tests;printf("PASS %s\n",name); }
int main(void)
{
    run("all signed big-endian patterns and temperature/gyro offsets",signed_boundaries);
    run("independent g/dps reference values and zero-data limitation",units_and_offsets);
    run("WHO_AM_I 0x68 at both addresses and exact configuration",identity);
    run("NULL/length/not-ready arguments invalidate output",invalid_arguments);
    run("each initialization read/write failure stops immediately",all_init_failures);
    run("burst I2C errors invalidate stale sample and allow explicit reinit",read_errors_and_recovery);
    run("sleep/standby/range reset and failed writes detected by readback",config_and_sleep);
    printf("RESULT: MPU6050 %u tests PASS, %u checks (host only)\n",tests,checks);return 0;
}
