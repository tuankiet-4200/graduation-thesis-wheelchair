#include "mpu6050.h"
#include "sdkconfig.h"
#include "hand_mounting.h"
#include "esp_idf_version.h"
#include "driver/i2c_master.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#if defined(CONFIG_HAND_CONTROL_GESTURE_INPUT) || defined(CONFIG_ICR_ENABLED)
#include "freertos/queue.h"
#include "hand_control_input.h"
static StaticQueue_t control_queue_control;
static uint8_t control_storage[sizeof(hc_snapshot_t)];
static QueueHandle_t control_queue;
bool mpu6050_control_read(hc_snapshot_t *out)
{
    return out && control_queue && xQueuePeek(control_queue,out,0)==pdTRUE;
}
#endif
#ifdef CONFIG_RF_OBSERVATION_ENABLED
#include "freertos/queue.h"
#include "mpu_observation.h"
static StaticQueue_t observation_control;
static uint8_t observation_storage[sizeof(go_snapshot_t)];
static QueueHandle_t observation_queue;
bool mpu6050_observation_read(go_snapshot_t *out)
{
    return out && observation_queue && xQueuePeek(observation_queue,out,0)==pdTRUE;
}
#endif
#ifdef CONFIG_HAND_GESTURE_ENABLED
#include "hand_gesture.h"
#include "esp_timer.h"
#if defined(CONFIG_HAND_CONTROL_GESTURE_INPUT) || defined(CONFIG_ICR_ENABLED)
#define GESTURE_ROLE "CONTROL_INPUT"
#else
#define GESTURE_ROLE "LOG_ONLY"
#endif
static hand_gesture_t gesture;
static bool calibration_started;
#if defined(CONFIG_HAND_CONTROL_GESTURE_INPUT) || defined(CONFIG_ICR_ENABLED)
static void control_publish(bool have_sample,uint32_t at)
{
    if (!control_queue) return;
    hc_snapshot_t s=hc_capture(&gesture,have_sample,at);
    (void)xQueueOverwrite(control_queue,&s);
}
#endif
#ifdef CONFIG_RF_OBSERVATION_ENABLED
static uint32_t gesture_ms(void);
static void observation_publish(bool have_sample,uint32_t at)
{
    if(!observation_queue) return; /* Optional telemetry must not stop IMU sampling. */
    go_snapshot_t s=mpu_observation_sample(&gesture,have_sample,at,gesture_ms());
    (void)xQueueOverwrite(observation_queue,&s);
}
#endif
static uint32_t gesture_logged_ms;
static hg_state_t gesture_logged_state=HG_INVALID;
static uint32_t gesture_ms(void) { return (uint32_t)((uint64_t)esp_timer_get_time()/1000u); }
static void gesture_setup(void)
{
    hg_config_t c=hg_default_config();
    c.enter_deg=(float)CONFIG_HAND_GESTURE_ENTER_DEG;
    c.neutral_deg=(float)CONFIG_HAND_GESTURE_NEUTRAL_DEG;
    c.dwell_ms=CONFIG_HAND_GESTURE_DWELL_MS;
#ifdef CONFIG_HAND_GESTURE_NEUTRAL_DWELL_MS
    c.neutral_dwell_ms=CONFIG_HAND_GESTURE_NEUTRAL_DWELL_MS;
#endif
    c.forward_axis=CONFIG_HAND_GESTURE_FORWARD_AXIS;
    c.cal_settle_ms=CONFIG_HAND_GESTURE_CAL_SETTLE_MS;
    c.cal_window_ms=CONFIG_HAND_GESTURE_CAL_WINDOW_MS;
    c.cal_deadline_ms=CONFIG_HAND_GESTURE_CAL_DEADLINE_MS;
    c.cal_spread_deg=(float)CONFIG_HAND_GESTURE_CAL_SPREAD_DEG;
    c.cal_rms_deg=(float)CONFIG_HAND_GESTURE_CAL_RMS_DEG;
    c.cal_mean_gyro_dps=(float)CONFIG_HAND_GESTURE_CAL_MEAN_GYRO_DPS;
    c.cal_gyro_excursion_deg=(float)CONFIG_HAND_GESTURE_CAL_GYRO_EXCURSION_DEG;
#ifdef CONFIG_HAND_GESTURE_FORWARD_POSITIVE
    c.forward_sign=1;
#else
    c.forward_sign=-1;
#endif
#ifdef CONFIG_HAND_GESTURE_LEFT_POSITIVE
    c.left_sign=1;
#else
    c.left_sign=-1;
#endif
#ifdef CONFIG_HAND_GESTURE_MAPPING_VERIFIED
    c.mapping_verified=true;
#endif
    if(!hg_init(&gesture,c)) ESP_LOGE("gesture","invalid config; classifier stays INVALID, RF unchanged");
}
static void gesture_log(bool force)
{
    uint32_t now=gesture_ms(),age=now-gesture_logged_ms;
    if(force || age>=500u || (gesture.state!=gesture_logged_state && age>=200u)) {
#ifdef CONFIG_ICR_ENABLED
        hc_icr_diag_t d={0};bool have_diag=hc_icr_diag_read(&d);
        (void)d;(void)have_diag; /* Some host SDK mocks discard log arguments. */
#define ICR_DIAG_FORMAT " btn[ok/raw/db/why/q/intent/age]=%u/%u/%u/%u/%u/%lu/%lu"
#define ICR_DIAG_ARGS ,(unsigned)have_diag,(unsigned)d.raw_high,(unsigned)d.debounced,(unsigned)d.reason,(unsigned)d.qualified,(unsigned long)d.intent,(unsigned long)(have_diag?gesture_ms()-d.at_ms:0)
#else
#define ICR_DIAG_FORMAT ""
#define ICR_DIAG_ARGS
#endif
        ESP_LOGI("gesture",GESTURE_ROLE " pitch_rel=%.1f roll_rel=%.1f state=%s reason=%s cal=%u need_neutral=%u map=%s refP=%.1f refR=%.1f collecting=%u cal_n=%lu cal_restarts=%lu reject[g/a/i/o]=%lu/%lu/%lu/%lu spread=%.2f rms=%.2f meanG=%.2f excursion=%.2f" ICR_DIAG_FORMAT,
            (double)gesture.pitch_deg,(double)gesture.roll_deg,hg_state_name(gesture.state),
            hg_reason_name(gesture.reason),(unsigned)gesture.calibrated,(unsigned)gesture.need_neutral,
            gesture.config.mapping_verified?"VERIFIED":"UNVERIFIED",
            (double)gesture.reference_pitch_deg,(double)gesture.reference_roll_deg,
            (unsigned)gesture.calibrating,(unsigned long)gesture.cal_count,
            (unsigned long)gesture.cal_restarts,
            (unsigned long)gesture.cal_rejects[HG_CAL_GYRO],
            (unsigned long)gesture.cal_rejects[HG_CAL_ACCEL_VARIATION],
            (unsigned long)gesture.cal_rejects[HG_CAL_INVALID_ACCEL],
            (unsigned long)gesture.cal_rejects[HG_CAL_OTHER],
            (double)gesture.cal_spread_deg,(double)gesture.cal_rms_deg,
            (double)gesture.cal_mean_gyro_dps,(double)gesture.cal_gyro_excursion_deg ICR_DIAG_ARGS);
#undef ICR_DIAG_FORMAT
#undef ICR_DIAG_ARGS
        gesture_logged_ms=now; gesture_logged_state=gesture.state;
    }
}
#endif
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
#if defined(CONFIG_HAND_CONTROL_GESTURE_INPUT) || defined(CONFIG_ICR_ENABLED)
        control_publish(false,0);
#endif
#ifdef CONFIG_RF_OBSERVATION_ENABLED
        observation_publish(false,0);
#endif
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
#ifdef CONFIG_HAND_GESTURE_ENABLED
    gesture_setup();
#endif
    for(;;) {
#ifdef CONFIG_HAND_GESTURE_ENABLED
        hg_poll(&gesture,gesture_ms());
#endif
        if(!imu.ready) {
            if(!discover(&imu)) {
#ifdef CONFIG_HAND_GESTURE_ENABLED
                hg_invalidate(&gesture,HG_IO);
#if defined(CONFIG_HAND_CONTROL_GESTURE_INPUT) || defined(CONFIG_ICR_ENABLED)
                control_publish(false,0);
#endif
                gesture_log(true);
#ifdef CONFIG_RF_OBSERVATION_ENABLED
                observation_publish(false,0);
#endif
#endif
                vTaskDelay(pdMS_TO_TICKS(1000)); continue;
            }
            vTaskDelay(pdMS_TO_TICKS(100)); /* Conservative wake/PLL settling. */
            previous=xTaskGetTickCount(); logged=previous;
#ifdef CONFIG_HAND_GESTURE_ENABLED
            if(!calibration_started && gesture.initialized) {
                calibration_started=hg_begin_calibration(&gesture,gesture_ms());
                ESP_LOGI("gesture",GESTURE_ROLE " neutral: settle=%lums stable_window=%lums deadline=%lums; wait for cal=1/NEUTRAL before bending; terminal failure needs explicit retry/restart",
                         (unsigned long)gesture.config.cal_settle_ms,
                         (unsigned long)gesture.config.cal_window_ms,
                         (unsigned long)gesture.config.cal_deadline_ms);
            }
#endif
        }
        TickType_t now=xTaskGetTickCount();
        bool log_due=(TickType_t)(now-logged)>=pdMS_TO_TICKS(500);
        mpu_result_t result=log_due?mpu6050_check(&imu):MPU_OK;
        mpu_sample_t sample={0};
#ifdef CONFIG_HAND_GESTURE_ENABLED
        uint32_t acquired_ms=gesture_ms();
#endif
        if(result==MPU_OK) result=mpu6050_read(&imu,&sample);
        if(result!=MPU_OK) {
#ifdef CONFIG_HAND_GESTURE_ENABLED
            hg_invalidate(&gesture,HG_IO);
#if defined(CONFIG_HAND_CONTROL_GESTURE_INPUT) || defined(CONFIG_ICR_ENABLED)
            control_publish(false,0);
#endif
            gesture_log(true);
#ifdef CONFIG_RF_OBSERVATION_ENABLED
            observation_publish(false,0);
#endif
#endif
            ESP_LOGW(TAG,"read/check=%u reg=0x%02x value=0x%02x io=%s; sample invalid, retry in 1s",
                     (unsigned)result,(unsigned)imu.last_register,(unsigned)imu.last_value,
                     esp_err_to_name(imu.last_io_error));
            imu.ready=false; vTaskDelay(pdMS_TO_TICKS(1000)); continue;
        }
        ++samples;
#ifdef CONFIG_HAND_GESTURE_ENABLED
        hg_sample_t input={.valid=sample.valid};
        for(unsigned i=0;i<3;++i) {
            input.accel_g[i]=sample.accel_g[i]; input.gyro_dps[i]=sample.gyro_dps[i];
        }
#ifdef CONFIG_HAND_GESTURE_FINAL_MOUNT_V2
        hg_final_mount_v2(&input);
#endif
        (void)hg_update(&gesture,&input,acquired_ms,gesture_ms());
#if defined(CONFIG_HAND_CONTROL_GESTURE_INPUT) || defined(CONFIG_ICR_ENABLED)
        control_publish(true,acquired_ms);
#endif
#ifdef CONFIG_RF_OBSERVATION_ENABLED
        observation_publish(true,acquired_ms);
#endif
        gesture_log(false);
#endif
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
#if defined(CONFIG_HAND_CONTROL_GESTURE_INPUT) || defined(CONFIG_ICR_ENABLED)
    control_queue=xQueueCreateStatic(1,sizeof(hc_snapshot_t),control_storage,&control_queue_control);
    if(!control_queue) ESP_LOGE(TAG,"control mailbox unavailable; no valid control samples");
#endif
#ifdef CONFIG_RF_OBSERVATION_ENABLED
    observation_queue=xQueueCreateStatic(1,sizeof(go_snapshot_t),observation_storage,&observation_control);
    if(!observation_queue) ESP_LOGW(TAG,"observation mailbox unavailable; IMU and neutral RF continue");
#endif
    if(xTaskCreateStatic(imu_task,"mpu6050",sizeof task_stack,NULL,1,task_stack,&task_control)==NULL)
        ESP_LOGE(TAG,"task unavailable; RF unchanged");
}
