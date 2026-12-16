/* USER CODE BEGIN Header */
/**
  ******************************************************************************
  * @file           : main.c
  * @brief          : Main program body
  ******************************************************************************
  * @attention
  *
  * Copyright (c) 2026 STMicroelectronics.
  * All rights reserved.
  *
  * This software is licensed under terms that can be found in the LICENSE file
  * in the root directory of this software component.
  * If no LICENSE file comes with this software, it is provided AS-IS.
  *
  ******************************************************************************
  */
/* USER CODE END Header */
/* Includes ------------------------------------------------------------------*/
#include "main.h"

/* Private includes ----------------------------------------------------------*/
/* USER CODE BEGIN Includes */
#include "uart_profile.h"
#if STM32_ICR_RUNTIME
#include "icr_stm32.h"
#if STM32_OBSTACLE
#include "obstacle_hw.h"
#endif
#else
#include "stm32_app.h"
#include "stm32_uart2.h"
#include "stm32_runtime.h"
#include "rx_backlog_trace.h"
#include "demo_runtime.h"
#endif
#if STM32_M9_LOCAL_ACK
#include "m9_local_ack.h"
#endif

/* USER CODE END Includes */

/* Private typedef -----------------------------------------------------------*/
/* USER CODE BEGIN PTD */

/* USER CODE END PTD */

/* Private define ------------------------------------------------------------*/
/* USER CODE BEGIN PD */

/* USER CODE END PD */

/* Private macro -------------------------------------------------------------*/
/* USER CODE BEGIN PM */

/* USER CODE END PM */

/* Private variables ---------------------------------------------------------*/
RNG_HandleTypeDef hrng;

UART_HandleTypeDef huart2;

/* USER CODE BEGIN PV */
static uint32_t led_transition_ms;
#if !STM32_DEMO_RUNTIME && !STM32_ICR_RUNTIME
static work_hooks_t runtime_work;
#endif
static bool led_high;

/* USER CODE END PV */

/* Private function prototypes -----------------------------------------------*/
void SystemClock_Config(void);
static void MX_GPIO_Init(void);
static void MX_USART2_UART_Init(void);
/* USER CODE BEGIN PFP */

/* USER CODE END PFP */

/* Private user code ---------------------------------------------------------*/
/* USER CODE BEGIN 0 */

/* USER CODE END 0 */

/**
  * @brief  The application entry point.
  * @retval int
  */
int main(void)
{

  /* USER CODE BEGIN 1 */

  /* USER CODE END 1 */

  /* MCU Configuration--------------------------------------------------------*/

  /* Reset of all peripherals, Initializes the Flash interface and the Systick. */
  HAL_Init();

  /* USER CODE BEGIN Init */
#if !STM32_ICR_RUNTIME
  stm32_app_init(HAL_GetTick()); /* Safe context before PLL/peripheral bring-up. */
#endif

  /* USER CODE END Init */

  /* Configure the system clock */
  SystemClock_Config();

  /* USER CODE BEGIN SysInit */

  /* USER CODE END SysInit */

  /* Initialize all configured peripherals */
  MX_GPIO_Init();
  MX_USART2_UART_Init();
  /* USER CODE BEGIN 2 */
  // 1. Bật clock cho GPIOA
  RCC->AHB1ENR |= (1U << 0);

  // Đọc lại thanh ghi để đảm bảo clock đã được bật
  (void)RCC->AHB1ENR;

  // 2. Cấu hình PA5 là General Purpose Output (01)
  GPIOA->MODER &= ~(3U << 10);
  GPIOA->MODER |=  (1U << 10);

  // 3. Cấu hình PA5 là Push-Pull
  GPIOA->OTYPER &= ~(1U << 5);

  /* M3.1 keeps the proven PA5 diagnostic, without blocking the superloop. */
  led_transition_ms = HAL_GetTick();
  /* Trace RAM clearing precedes Runtime/Safety/RNG time anchors. */
#if STM32_ICR_RUNTIME
  icr_stm32_init(&huart2);
#else
  RBT_CALL(rbt_reset());
#if STM32_DEMO_RUNTIME
  demo_runtime_init(&huart2);
#if STM32_M9_LOCAL_ACK
  m9_local_ack_init();
#endif
#else
  stm32_runtime_init();
  stm32_uart2_init(&huart2);
  runtime_work = stm32_runtime_work_hooks();
  stm32_uart2_set_work_hooks(runtime_work);
#endif
#endif
  GPIOA->BSRR = (1U << 5);
  led_high = true;

  /* USER CODE END 2 */

  /* Infinite loop */
  /* USER CODE BEGIN WHILE */
  while (1)
  {
    /* USER CODE END WHILE */

    /* USER CODE BEGIN 3 */
    const uint32_t now_ms = HAL_GetTick();
#if STM32_ICR_RUNTIME
    icr_stm32_step();
    if ((uint32_t)(now_ms-led_transition_ms)>=
#if STM32_OBSTACLE
        (g_obstacle_status.warning_mask?125U:500U)
#else
        500U
#endif
    ) {
      led_transition_ms=now_ms; led_high=!led_high;
      GPIOA->BSRR=led_high ? (1U<<5) : (1U<<21);
    }
#elif STM32_DEMO_RUNTIME
    demo_runtime_step();
#if STM32_M9_LOCAL_ACK
    m9_local_ack_poll();
#endif
    if ((uint32_t)(now_ms-led_transition_ms)>=500U) {
      led_transition_ms=now_ms; led_high=!led_high;
      GPIOA->BSRR=led_high ? (1U<<5) : (1U<<21);
    }
#else
    stm32_runtime_step();
    const uint32_t uart_start_ms = HAL_GetTick();
    const uint32_t uart_start_cycles = DWT->CYCCNT;
    stm32_uart2_step(uart_start_ms);
    if (work_begin(&runtime_work, WB_MAIN_AUX) == WB_ALLOW)
    {
      stm32_runtime_note_uart(uart_start_ms, uart_start_cycles);

      if ((uint32_t)(now_ms - led_transition_ms) >= 500U)
      {
        led_transition_ms = now_ms;
        led_high = !led_high;
        GPIOA->BSRR = led_high ? (1U << 5) : (1U << 21);
      }
      (void)work_end(&runtime_work, WB_MAIN_AUX);
    }
    if (!STM32_UART_DIAGNOSTIC_MODE) stm32_runtime_step(); /* Post-worker Safety checkpoint. */
#endif
  }
  /* USER CODE END 3 */
}

/**
  * @brief System Clock Configuration
  * @retval None
  */
void SystemClock_Config(void)
{
  RCC_OscInitTypeDef RCC_OscInitStruct = {0};
  RCC_ClkInitTypeDef RCC_ClkInitStruct = {0};

  /** Configure the main internal regulator output voltage
  */
  __HAL_RCC_PWR_CLK_ENABLE();
  __HAL_PWR_VOLTAGESCALING_CONFIG(PWR_REGULATOR_VOLTAGE_SCALE1);

  /** Initializes the RCC Oscillators according to the specified parameters
  * in the RCC_OscInitTypeDef structure.
  */
  RCC_OscInitStruct.OscillatorType = RCC_OSCILLATORTYPE_HSI;
  RCC_OscInitStruct.HSIState = RCC_HSI_ON;
  RCC_OscInitStruct.HSICalibrationValue = RCC_HSICALIBRATION_DEFAULT;
  RCC_OscInitStruct.PLL.PLLState = RCC_PLL_ON;
  RCC_OscInitStruct.PLL.PLLSource = RCC_PLLSOURCE_HSI;
  RCC_OscInitStruct.PLL.PLLM = 16;
  RCC_OscInitStruct.PLL.PLLN = 192;
  RCC_OscInitStruct.PLL.PLLP = RCC_PLLP_DIV2;
  RCC_OscInitStruct.PLL.PLLQ = 4;
  if (HAL_RCC_OscConfig(&RCC_OscInitStruct) != HAL_OK)
  {
    Error_Handler();
  }

  /** Initializes the CPU, AHB and APB buses clocks
  */
  RCC_ClkInitStruct.ClockType = RCC_CLOCKTYPE_HCLK|RCC_CLOCKTYPE_SYSCLK
                              |RCC_CLOCKTYPE_PCLK1|RCC_CLOCKTYPE_PCLK2;
  RCC_ClkInitStruct.SYSCLKSource = RCC_SYSCLKSOURCE_HSI;
  RCC_ClkInitStruct.AHBCLKDivider = RCC_SYSCLK_DIV1;
  RCC_ClkInitStruct.APB1CLKDivider = RCC_HCLK_DIV1;
  RCC_ClkInitStruct.APB2CLKDivider = RCC_HCLK_DIV1;

  if (HAL_RCC_ClockConfig(&RCC_ClkInitStruct, FLASH_LATENCY_0) != HAL_OK)
  {
    Error_Handler();
  }
}

/**
  * @brief RNG Initialization Function
  * @param None
  * @retval None
  */
void MX_RNG_Init(void)
{

  /* USER CODE BEGIN RNG_Init 0 */

  /* USER CODE END RNG_Init 0 */

  /* USER CODE BEGIN RNG_Init 1 */

  /* USER CODE END RNG_Init 1 */
  hrng.Instance = RNG;
  if (HAL_RNG_Init(&hrng) != HAL_OK)
  {
    Error_Handler();
  }
  /* USER CODE BEGIN RNG_Init 2 */

  /* USER CODE END RNG_Init 2 */

}

/**
  * @brief USART2 Initialization Function
  * @param None
  * @retval None
  */
static void MX_USART2_UART_Init(void)
{

  /* USER CODE BEGIN USART2_Init 0 */
  UP_CALL(up_hw_init_begin());

  /* USER CODE END USART2_Init 0 */

  /* USER CODE BEGIN USART2_Init 1 */

  /* USER CODE END USART2_Init 1 */
  huart2.Instance = USART2;
  huart2.Init.BaudRate = 115200;
  huart2.Init.WordLength = UART_WORDLENGTH_8B;
  huart2.Init.StopBits = UART_STOPBITS_1;
  huart2.Init.Parity = UART_PARITY_NONE;
  huart2.Init.Mode = UART_MODE_TX_RX;
  huart2.Init.HwFlowCtl = UART_HWCONTROL_NONE;
  huart2.Init.OverSampling = UART_OVERSAMPLING_16;
  if (HAL_UART_Init(&huart2) != HAL_OK)
  {
    Error_Handler();
  }
  /* USER CODE BEGIN USART2_Init 2 */
  UP_CALL(up_hw_init_end());

  /* USER CODE END USART2_Init 2 */

}

/**
  * @brief GPIO Initialization Function
  * @param None
  * @retval None
  */
static void MX_GPIO_Init(void)
{
  /* USER CODE BEGIN MX_GPIO_Init_1 */

  /* USER CODE END MX_GPIO_Init_1 */

  /* GPIO Ports Clock Enable */
  __HAL_RCC_GPIOA_CLK_ENABLE();

  /* USER CODE BEGIN MX_GPIO_Init_2 */

  /* USER CODE END MX_GPIO_Init_2 */
}

/* USER CODE BEGIN 4 */

/* USER CODE END 4 */

/**
  * @brief  This function is executed in case of error occurrence.
  * @retval None
  */
void Error_Handler(void)
{
  /* USER CODE BEGIN Error_Handler_Debug */
  /* User can add his own implementation to report the HAL error return state */
#if STM32_ICR_RUNTIME
  icr_stm32_fatal();
#else
  stm32_runtime_fatal();
#endif
  __disable_irq();
  while (1)
  {
  }
  /* USER CODE END Error_Handler_Debug */
}
#ifdef USE_FULL_ASSERT
/**
  * @brief  Reports the name of the source file and the source line number
  *         where the assert_param error has occurred.
  * @param  file: pointer to the source file name
  * @param  line: assert_param error line source number
  * @retval None
  */
void assert_failed(uint8_t *file, uint32_t line)
{
  /* USER CODE BEGIN 6 */
  /* User can add his own implementation to report the file name and line number,
     ex: printf("Wrong parameters value: file %s on line %d\r\n", file, line) */
  /* USER CODE END 6 */
}
#endif /* USE_FULL_ASSERT */
