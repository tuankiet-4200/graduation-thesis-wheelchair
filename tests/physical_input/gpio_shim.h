#include "stm32f4xx_hal.h"
#include <stdbool.h>
typedef struct { bool high; } GPIO_TypeDef;
typedef struct { uint32_t Pin,Mode,Pull,Speed; } GPIO_InitTypeDef;
typedef enum { GPIO_PIN_RESET, GPIO_PIN_SET } GPIO_PinState;
extern GPIO_TypeDef m9_test_gpioe;
extern bool m9_test_poll_enabled;
#define GPIOE (&m9_test_gpioe)
#define GPIO_PIN_4 16u
#define GPIO_MODE_INPUT 0u
#define GPIO_PULLUP 1u
void m9_test_gpio_clock(void);
#define __HAL_RCC_GPIOE_CLK_ENABLE() m9_test_gpio_clock()
void HAL_GPIO_Init(GPIO_TypeDef *port,GPIO_InitTypeDef *config);
GPIO_PinState HAL_GPIO_ReadPin(GPIO_TypeDef *port,uint16_t pin);
#include "m9_local_ack.h"
