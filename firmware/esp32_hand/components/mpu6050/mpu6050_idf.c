#include "mpu6050.h"
#include "sdkconfig.h"
#include "esp_idf_version.h"
#include "driver/i2c_master.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#if !CONFIG_IDF_TARGET_ESP32 || ESP_IDF_VERSION != ESP_IDF_VERSION_VAL(5,4,1)
#error "Audit MPU6050 I2C binding for a different ESP-IDF or chip"
#endif

#define TRANSFER_MS 10
static const char *TAG="mpu6050";
static StaticTask_t task_control;
static StackType_t task_stack[4096/sizeof(StackType_t)];
static i2c_master_bus_handle_t bus;
static i2c_master_dev_handle_t devices[2];
static bool started;

static int read_bytes(void *unused,uint8_t address,uint8_t reg,uint8_t *out,size_t n)
{
    (void)unused;
    if(address<0x68 || address>0x69 || out==NULL || n==0 || n>MPU6050_BLOCK_SIZE)
        return ESP_ERR_INVALID_ARG;
    return i2c_master_transmit_receive(devices[address-0x68],&reg,1,out,n,TRANSFER_MS);
}
static int write_byte(void *unused,uint8_t address,uint8_t reg,uint8_t value)
{
    (void)unused;
    if(address<0x68 || address>0x69) return ESP_ERR_INVALID_ARG;
    const uint8_t data[]={reg,value};
    return i2c_master_transmit(devices[address-0x68],data,sizeof data,TRANSFER_MS);
}
static bool discover(mpu6050_t *m)
{
    esp_err_t last=ESP_ERR_NOT_FOUND;
    for(unsigned i=0;i<2;++i) {
        uint8_t address=(uint8_t)(0x68u+i);
        last=i2c_master_probe(bus,address,TRANSFER_MS);
        if(last!=ESP_OK) continue;
        mpu_result_t r=mpu6050_configure(m,(mpu_io_t){NULL,read_bytes,write_byte},address);
        if(r==MPU_OK) {
            ESP_LOGI(TAG,"addr=0x%02x WHO_AM_I=0x%02x awake, accel=2g gyro=250dps",
                     (unsigned)address,(unsigned)m->who_am_i);
            return true;
        }
        ESP_LOGW(TAG,"addr=0x%02x init=%u WHO=0x%02x reg=0x%02x value=0x%02x io=%s",
                 (unsigned)address,(unsigned)r,(unsigned)m->who_am_i,
                 (unsigned)m->last_register,(unsigned)m->last_value,
                 esp_err_to_name(m->last_io_error));
    }
    ESP_LOGW(TAG,"no configured sensor at 0x68/0x69 (last probe=%s); retry in 1s; RF unchanged",
             esp_err_to_name(last));
    return false;
}
static void imu_task(void *unused)
{
    (void)unused;
    const i2c_master_bus_config_t config={.i2c_port=-1,
        .sda_io_num=GPIO_NUM_21,.scl_io_num=GPIO_NUM_22,
        .clk_source=I2C_CLK_SRC_DEFAULT,.glitch_ignore_cnt=7,
        .flags.enable_internal_pullup=true};
    esp_err_t e=i2c_new_master_bus(&config,&bus);
    for(unsigned i=0;e==ESP_OK && i<2;++i) {
        const i2c_device_config_t device={.dev_addr_length=I2C_ADDR_BIT_LEN_7,
            .device_address=(uint16_t)(0x68u+i),.scl_speed_hz=100000};
        e=i2c_master_bus_add_device(bus,&device,&devices[i]);
    }
    if(e!=ESP_OK) {
        ESP_LOGE(TAG,"bus setup failed: %s; RF unchanged",esp_err_to_name(e));
        for(unsigned i=0;i<2;++i) if(devices[i]) (void)i2c_master_bus_rm_device(devices[i]);
        if(bus) (void)i2c_del_master_bus(bus);
        vTaskDelete(NULL); return;
    }
    /* Handles allocated once. No application/driver device allocation in
     * periodic sampling or retry; all codec/IO work has this task as sole owner. */
    mpu6050_t imu={0};
    TickType_t previous=xTaskGetTickCount(),logged=previous;
    uint32_t samples=0;
    for(;;) {
        if(!imu.ready) {
            if(!discover(&imu)) { vTaskDelay(pdMS_TO_TICKS(1000)); continue; }
            vTaskDelay(pdMS_TO_TICKS(100)); /* Conservative wake/PLL settling. */
            previous=xTaskGetTickCount(); logged=previous;
        }
        TickType_t now=xTaskGetTickCount();
        bool log_due=(TickType_t)(now-logged)>=pdMS_TO_TICKS(500);
        mpu_result_t result=log_due?mpu6050_check(&imu):MPU_OK;
        mpu_sample_t sample={0};
        if(result==MPU_OK) result=mpu6050_read(&imu,&sample);
        if(result!=MPU_OK) {
            ESP_LOGW(TAG,"read/check=%u reg=0x%02x value=0x%02x io=%s; sample invalid, retry in 1s",
                     (unsigned)result,(unsigned)imu.last_register,(unsigned)imu.last_value,
                     esp_err_to_name(imu.last_io_error));
            imu.ready=false; vTaskDelay(pdMS_TO_TICKS(1000)); continue;
        }
        ++samples;
        if(log_due) {
            ESP_LOGI(TAG,"addr=0x%02x ax=%.2fg ay=%.2fg az=%.2fg gx=%.1fdps gy=%.1fdps gz=%.1fdps samples=%lu",
                (unsigned)imu.address,(double)sample.accel_g[0],(double)sample.accel_g[1],
                (double)sample.accel_g[2],(double)sample.gyro_dps[0],(double)sample.gyro_dps[1],
                (double)sample.gyro_dps[2],(unsigned long)samples);
            logged=now;
        }
        /* No catch-up burst if timeout/logging/preemption exceeded 20ms. */
        if((TickType_t)(xTaskGetTickCount()-previous)>=pdMS_TO_TICKS(20))
            previous=xTaskGetTickCount();
        vTaskDelayUntil(&previous,pdMS_TO_TICKS(20));
    }
}
void mpu6050_bringup_start(void)
{
    if(started) return;
    started=true;
    if(xTaskCreateStatic(imu_task,"mpu6050",sizeof task_stack,NULL,1,task_stack,&task_control)==NULL)
        ESP_LOGE(TAG,"task unavailable; RF unchanged");
}
