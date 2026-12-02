/* M6.1 isolated entry point. No UART, Grant/Epoch, ESP32 or production FSM. */
#include "m6_bench.h"
#if !STM32_M6_MOTOR_BENCH
#error M6_sources_require_the_isolated_bench_profile
#endif

m6_mailbox_t g_m6_bench_input;
volatile m6_status_t g_m6_bench_status;
static m6_bench_t bench;
void Error_Handler(void);
void SystemClock_Config(void);

void HAL_MspInit(void)
{
    __HAL_RCC_SYSCFG_CLK_ENABLE();
    __HAL_RCC_PWR_CLK_ENABLE();
}

static void publish(uint32_t now)
{
    g_m6_bench_status = (m6_status_t){
        .version = 0x00060101, .state = bench.state, .reason = bench.reason,
        .acknowledged = bench.acknowledged, .last_sequence = bench.last_sequence,
        .enabled = bench.motor.enabled, .running = bench.motor.running,
        .allow_vm = M6_BENCH_ALLOW_VM, .compare = TIM4->CCR1, .tick_ms = now
    };
}

int main(void)
{
    HAL_Init();
    tb_motor_force_safe();
    /* Reset always discards any previous debug request/enable. */
    g_m6_bench_input.stop = 1;
    g_m6_bench_input.request = 0;
    SystemClock_Config();
    if (!m6_bench_init(&bench, M6_BENCH_ALLOW_VM != 0, HAL_GetTick()))
        Error_Handler();
    __HAL_RCC_GPIOA_CLK_ENABLE();
    HAL_GPIO_WritePin(GPIOA, GPIO_PIN_5, GPIO_PIN_RESET);
    GPIO_InitTypeDef led = {0};
    led.Pin = GPIO_PIN_5;
    led.Mode = GPIO_MODE_OUTPUT_PP;
    led.Pull = GPIO_NOPULL;
    led.Speed = GPIO_SPEED_FREQ_LOW;
    HAL_GPIO_Init(GPIOA, &led);
    uint32_t led_at = HAL_GetTick();
    bool high = false;
    for (;;) {
        uint32_t request = g_m6_bench_input.request;
        __DMB();
        uint32_t stop = g_m6_bench_input.stop; /* Last read: STOP wins. */
        uint32_t now = HAL_GetTick();
        m6_bench_step(&bench, now, stop, request);
        publish(now);
        if ((uint32_t)(now-led_at) >= 500u) {
            led_at = now; high = !high;
            HAL_GPIO_WritePin(GPIOA, GPIO_PIN_5, high ? GPIO_PIN_SET : GPIO_PIN_RESET);
        }
    }
}

/* Same HSI/PLL/bus settings as the existing main.c, no clock migration.
 * This profile does not initialize RNG or USART2. */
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


void Error_Handler(void)
{
    tb_motor_force_safe();
    bench.state = M6_FAULT;
    bench.reason = M6_HW_ERROR;
    bench.motor.enabled = false;
    bench.motor.running = false;
    publish(HAL_GetTick());
    __disable_irq();
    for (;;) { }
}
void SysTick_Handler(void) { HAL_IncTick(); }
void NMI_Handler(void) { Error_Handler(); }
void HardFault_Handler(void) { Error_Handler(); }
void MemManage_Handler(void) { Error_Handler(); }
void BusFault_Handler(void) { Error_Handler(); }
void UsageFault_Handler(void) { Error_Handler(); }
