#include "mpu6050.h"

/* InvenSense RM-MPU-6000A-00 rev4: PWR_MGMT_1/2, GYRO_CONFIG,
 * ACCEL_CONFIG. PLL-X gyro clock, SLEEP/CYCLE clear, axes enabled, FS=0. */
static const uint8_t registers[]={0x6b,0x6c,0x1b,0x1c};
static const uint8_t values[]={0x01,0x00,0x00,0x00};

bool mpu6050_identity_valid(uint8_t who) { return who==0x68; }
static int16_t signed_be(const uint8_t *p)
{
    int32_t value=(int32_t)p[0]*256+(int32_t)p[1];
    if(value>=32768) value-=65536;
    return (int16_t)value; /* Always representable; no signed shift/cast overflow. */
}
mpu_result_t mpu6050_decode(const uint8_t *b,size_t n,mpu_sample_t *out)
{
    if(out==NULL) return MPU_ARGUMENT;
    *out=(mpu_sample_t){0};
    if(b==NULL || n!=MPU6050_BLOCK_SIZE) return MPU_ARGUMENT;
    for(size_t i=0;i<3;++i) {
        out->accel_raw[i]=signed_be(b+2u*i);
        out->gyro_raw[i]=signed_be(b+8u+2u*i); /* Skip temperature bytes 6/7. */
        out->accel_g[i]=(float)out->accel_raw[i]/16384.0f;
        out->gyro_dps[i]=(float)out->gyro_raw[i]/131.0f;
    }
    out->temperature_raw=signed_be(b+6);
    out->valid=true;
    return MPU_OK;
}
static mpu_result_t read_reg(mpu6050_t *m,uint8_t reg,uint8_t *value)
{
    m->last_register=reg;
    m->last_io_error=m->io.read(m->io.context,m->address,reg,value,1);
    if(m->last_io_error!=0) { m->ready=false; return MPU_IO_ERROR; }
    m->last_value=*value;
    return MPU_OK;
}
mpu_result_t mpu6050_check(mpu6050_t *m)
{
    if(m==NULL) return MPU_ARGUMENT;
    if(!m->ready) return MPU_NOT_READY;
    for(size_t i=0;i<sizeof registers;++i) {
        uint8_t value;
        mpu_result_t r=read_reg(m,registers[i],&value);
        if(r!=MPU_OK) return r;
        if(value!=values[i]) { m->ready=false; return MPU_CONFIG_ERROR; }
    }
    return MPU_OK;
}
mpu_result_t mpu6050_configure(mpu6050_t *m,mpu_io_t io,uint8_t address)
{
    if(m==NULL) return MPU_ARGUMENT;
    *m=(mpu6050_t){.io=io,.address=address,.who_am_i=0xff};
    if(io.read==NULL || io.write==NULL || (address!=0x68 && address!=0x69))
        return MPU_ARGUMENT;
    mpu_result_t r=read_reg(m,0x75,&m->who_am_i);
    if(r!=MPU_OK) return r;
    if(!mpu6050_identity_valid(m->who_am_i)) return MPU_IDENTITY;
    for(size_t i=0;i<sizeof registers;++i) {
        m->last_register=registers[i];
        m->last_io_error=io.write(io.context,address,registers[i],values[i]);
        if(m->last_io_error!=0) return MPU_IO_ERROR;
    }
    m->ready=true;
    return mpu6050_check(m);
}
mpu_result_t mpu6050_read(mpu6050_t *m,mpu_sample_t *out)
{
    if(out==NULL) return MPU_ARGUMENT;
    *out=(mpu_sample_t){0};
    if(m==NULL) return MPU_ARGUMENT;
    if(!m->ready) return MPU_NOT_READY;
    uint8_t block[MPU6050_BLOCK_SIZE];
    m->last_register=0x3b;
    m->last_io_error=m->io.read(m->io.context,m->address,0x3b,block,sizeof block);
    if(m->last_io_error!=0) { m->ready=false; return MPU_IO_ERROR; }
    return mpu6050_decode(block,sizeof block,out);
}
