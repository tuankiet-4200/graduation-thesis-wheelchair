#ifndef HAND_MPU6050_H
#define HAND_MPU6050_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define MPU6050_BLOCK_SIZE 14u
typedef enum { MPU_OK, MPU_ARGUMENT, MPU_IO_ERROR, MPU_IDENTITY,
               MPU_CONFIG_ERROR, MPU_NOT_READY } mpu_result_t;
/* Single task owner. Callbacks return 0 on success; transfers must have a
 * finite timeout. No callback may retain a borrowed buffer. */
typedef struct {
    void *context;
    int (*read)(void *, uint8_t address, uint8_t reg, uint8_t *, size_t);
    int (*write)(void *, uint8_t address, uint8_t reg, uint8_t value);
} mpu_io_t;
typedef struct {
    int16_t accel_raw[3], gyro_raw[3], temperature_raw;
    float accel_g[3], gyro_dps[3];
    bool valid;
} mpu_sample_t;
typedef struct {
    mpu_io_t io;
    uint8_t address, who_am_i, last_register, last_value;
    int last_io_error;
    bool ready;
} mpu6050_t;

/* WHO_AM_I is 0x68 at BOTH bus addresses (AD0 is not reflected in WHO_AM_I). */
bool mpu6050_identity_valid(uint8_t who);
mpu_result_t mpu6050_decode(const uint8_t *block, size_t length, mpu_sample_t *out);
/* Bounded register operations; caller must allow 100ms settling after success
 * before sampling. The ESP-IDF task supplies this wait without blocking RF. */
mpu_result_t mpu6050_configure(mpu6050_t *m, mpu_io_t io, uint8_t address);
mpu_result_t mpu6050_check(mpu6050_t *m);
/* On failure valid=false, ready=false for I/O failure; never reuse old data. */
mpu_result_t mpu6050_read(mpu6050_t *m, mpu_sample_t *out);
/* Opt-in IDF task; called once after boot entropy collection has ended. */
void mpu6050_bringup_start(void);
#endif
