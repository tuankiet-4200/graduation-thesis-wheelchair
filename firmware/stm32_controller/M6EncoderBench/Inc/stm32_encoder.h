#ifndef M6_STM32_ENCODER_H
#define M6_STM32_ENCODER_H
#include <stdbool.h>
#include <stdint.h>
#include "stm32f4xx_hal.h"

typedef enum { SE_OK, SE_ARGUMENT, SE_CLOCK, SE_INIT, SE_START } se_error_t;
typedef struct {
    TIM_HandleTypeDef timer;
    bool ready;
    se_error_t error;
} stm32_encoder_t;

/* TIM2 PA0/PA1 AF1 are audited MCU functions; headers are accessible per user.
 * Onboard loading remains UNVERIFIED. Provisional PULLUP, filter=0: verify
 * output topology, pull requirements and actual HIGH/LOW levels on hardware. */
se_error_t stm32_encoder_init(stm32_encoder_t *e);
bool stm32_encoder_read(const stm32_encoder_t *e, uint32_t *raw);
#endif
