#ifndef OBSTACLE_TEST_MAIN_H
#define OBSTACLE_TEST_MAIN_H
#include "../../icr_motion/shim/main.h"
extern GPIO_TypeDef fake_gpiob,fake_gpioc;
#define GPIOB (&fake_gpiob)
#define GPIOC (&fake_gpioc)
#define GPIO_PIN_5 (1u<<5)
#define GPIO_PIN_8 (1u<<8)
#define GPIO_PIN_9 (1u<<9)
#define GPIO_MODE_OUTPUT_OD 4u
#define GPIO_MODE_AF_OD 5u
#define GPIO_SPEED_FREQ_HIGH 3u
#define GPIO_AF4_I2C1 4u
#define __HAL_RCC_GPIOB_CLK_ENABLE() ((void)0)
#define __HAL_RCC_GPIOC_CLK_ENABLE() ((void)0)
#define __HAL_RCC_I2C1_CLK_ENABLE() ((void)0)
#define __HAL_RCC_I2C1_FORCE_RESET() ((void)0)
#define __HAL_RCC_I2C1_RELEASE_RESET() ((void)0)
#define I2C1_EV_IRQn 3u
#define I2C1_ER_IRQn 4u
#define I2C_DUTYCYCLE_2 0u
#define I2C_ADDRESSINGMODE_7BIT 0u
#define I2C_DUALADDRESS_DISABLE 0u
#define I2C_GENERALCALL_DISABLE 0u
#define I2C_NOSTRETCH_DISABLE 0u
#define I2C_MEMADD_SIZE_8BIT 1u
#define I2C_CR1_STOP 0x200u
#define I2C_SR1_RXNE 0x40u
#define I2C_IT_EVT 1u
#define I2C_IT_BUF 2u
#define HAL_I2C_STATE_BUSY_RX 3u
#define __HAL_I2C_ENABLE_IT(h,b) ((void)(h),(void)(b))
#define __HAL_I2C_DISABLE_IT(h,b) ((void)(h),(void)(b))
typedef struct {uint32_t CR1,SR1;} I2C_TypeDef;
extern I2C_TypeDef fake_i2c;
#define I2C1 (&fake_i2c)
typedef struct {uint32_t ClockSpeed,DutyCycle,AddressingMode,DualAddressMode,GeneralCallMode,NoStretchMode;} I2C_InitTypeDef;
typedef struct {I2C_TypeDef *Instance;I2C_InitTypeDef Init;uint32_t State,XferCount;} I2C_HandleTypeDef;
HAL_StatusTypeDef HAL_I2C_Init(I2C_HandleTypeDef *);
HAL_StatusTypeDef HAL_I2C_DeInit(I2C_HandleTypeDef *);
HAL_StatusTypeDef HAL_I2C_Mem_Read_IT(I2C_HandleTypeDef *,uint16_t,uint16_t,uint16_t,uint8_t *,uint16_t);
HAL_StatusTypeDef HAL_I2C_Mem_Write_IT(I2C_HandleTypeDef *,uint16_t,uint16_t,uint16_t,uint8_t *,uint16_t);
void HAL_I2C_EV_IRQHandler(I2C_HandleTypeDef *);
void HAL_I2C_ER_IRQHandler(I2C_HandleTypeDef *);
void HAL_I2C_MemRxCpltCallback(I2C_HandleTypeDef *);
void HAL_I2C_MemTxCpltCallback(I2C_HandleTypeDef *);
void HAL_I2C_ErrorCallback(I2C_HandleTypeDef *);
void HAL_NVIC_ClearPendingIRQ(unsigned);
void HAL_NVIC_SetPriority(unsigned,unsigned,unsigned);
#endif
