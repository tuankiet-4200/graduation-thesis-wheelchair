#include "stm32_runtime.h"
#include "main.h"

static runtime_foundation_t runtime;
extern RNG_HandleTypeDef hrng; /* CubeMX owns declaration/MSP, runtime owns use. */
#define rng_handle hrng
static bool platform_initialized;
volatile stm32_runtime_status_t g_stm32_runtime_status;
const char g_stm32_runtime_build_tag[]="M3.3C_ATOMIC_INHIBIT_V1";

static void publish_begin(void)
{
    ++g_stm32_runtime_status.publish_seq; /* odd: multiword update in progress */
    __DMB();
}

static void publish_end(void)
{
    __DMB();
    ++g_stm32_runtime_status.publish_seq; /* even: complete, no IRQ masking */
}

static bool rng_clock_valid(void)
{
    uint32_t pll=RCC->PLLCFGR;
    return (RCC->CR & (RCC_CR_PLLON|RCC_CR_PLLRDY))==(RCC_CR_PLLON|RCC_CR_PLLRDY) &&
        (pll & RCC_PLLCFGR_PLLSRC)==0 && (pll & RCC_PLLCFGR_PLLM)==16u &&
        ((pll & RCC_PLLCFGR_PLLN)>>RCC_PLLCFGR_PLLN_Pos)==192u &&
        (pll & RCC_PLLCFGR_PLLP)==0 && ((pll & RCC_PLLCFGR_PLLQ)>>RCC_PLLCFGR_PLLQ_Pos)==4u;
}

static rt_clock_t clock_sample(void *context)
{
    (void)context;
    /* Snapshot can straddle one tick; core compares in a window with 2ms
     * quantization tolerance. No global IRQ masking or SysTick register write. */
    uint32_t ms=HAL_GetTick(), cycles=DWT->CYCCNT;
    uint32_t required=SysTick_CTRL_ENABLE_Msk|SysTick_CTRL_TICKINT_Msk|SysTick_CTRL_CLKSOURCE_Msk;
    bool valid=SystemCoreClock==16000000u && HAL_GetTickFreq()==HAL_TICK_FREQ_1KHZ &&
        SysTick->LOAD==15999u && (SysTick->CTRL & required)==required &&
        (RCC->CFGR & RCC_CFGR_SWS)==RCC_CFGR_SWS_HSI &&
        (RCC->CFGR & (RCC_CFGR_HPRE|RCC_CFGR_PPRE1|RCC_CFGR_PPRE2))==0 &&
        (RCC->CR & RCC_CR_HSIRDY)!=0 &&
        (DWT->CTRL & (DWT_CTRL_CYCCNTENA_Msk|DWT_CTRL_NOCYCCNT_Msk))==DWT_CTRL_CYCCNTENA_Msk;
    return (rt_clock_t){ms,cycles,valid,(CoreDebug->DHCSR & CoreDebug_DHCSR_C_DEBUGEN_Msk)!=0};
}

ut_clock_state_t stm32_runtime_commit_clock(void *context, uint32_t now_ms)
{
    (void)context;
    if (!platform_initialized || STM32_UART_DIAGNOSTIC_MODE || !runtime.started ||
        runtime.status.time_faults!=0 ||
        (uint32_t)(now_ms-runtime.last_safety_tick)>runtime.config.max_safety_interval_ms ||
        !clock_sample(NULL).valid) return UT_CLOCK_FAULT;
    /* A tick may pend while PRIMASK is set. Retry, never mistake it for a
     * timebase failure or authorize using a frozen pre-boundary HAL value. */
    if ((SCB->ICSR & SCB_ICSR_PENDSTSET_Msk)!=0) return UT_CLOCK_RETRY;
    return UT_CLOCK_VALID;
}

uint32_t stm32_runtime_commit_cycles(void *context)
{
    (void)context;
    return DWT->CYCCNT;
}

static rt_io_t rng_start(void *context)
{
    (void)context;
    g_stm32_runtime_status.clock_config_valid=rng_clock_valid()?1u:0u;
    if (!rng_clock_valid()) return RT_IO_ERROR;
    g_stm32_runtime_status.rng_clock_hz=48000000u;
    rng_handle.Instance=RNG;
    g_stm32_runtime_status.rng_hal_init_attempted=1;
    HAL_StatusTypeDef result=HAL_RNG_Init(&rng_handle);
    g_stm32_runtime_status.rng_hal_init_result=(uint32_t)result;
    return result==HAL_OK?RT_IO_OK:RT_IO_ERROR;
}

static rt_io_t rng_word(void *context, uint32_t *word)
{
    (void)context;
    if (!rng_clock_valid()) { g_stm32_runtime_status.clock_config_valid=0; return RT_IO_ERROR; }
    if (rng_handle.State!=HAL_RNG_STATE_READY) return RT_IO_ERROR;
    const uint32_t bad=RNG_SR_CECS|RNG_SR_SECS|RNG_SR_CEIS|RNG_SR_SEIS;
    uint32_t sr=RNG->SR;
    if ((sr & bad)!=0) { g_stm32_runtime_status.rng_error_flags|=sr & bad; return RT_IO_ERROR; }
    if ((sr & RNG_SR_DRDY)==0) return RT_IO_BUSY;
    /* HAL 1.8.5 blocking GenerateRandomNumber waits on HAL_GetTick when DRDY
     * disappears. Use word-wide CMSIS polling instead: one owner, one read,
     * no wait even with a stopped tick. HAL still owns peripheral init/MSP.
     * Recheck sticky/current health after DR read; a concurrent hardware seed
     * fault invalidates this word. No automatic restart/reseed on error. */
    uint32_t value=RNG->DR;
    sr=RNG->SR;
    if ((sr & bad)!=0) { g_stm32_runtime_status.rng_error_flags|=sr & bad; return RT_IO_ERROR; }
    *word=value;
    return RT_IO_OK;
}

static void rng_stop(void *context)
{
    (void)context;
    if (rng_handle.Instance==RNG) __HAL_RNG_DISABLE(&rng_handle);
}

static void publish_diagnostic_mode(void)
{
    g_stm32_runtime_status.runtime.rng_init=RT_DISABLED;
    g_stm32_runtime_status.runtime.epoch_result=RT_DISABLED;
    g_stm32_runtime_status.runtime.safety_init=g_stm32_app_status.init_result;
    g_stm32_runtime_status.runtime.boot_result=SF_NOT_READY;
    g_stm32_runtime_status.runtime.tick_ms=g_stm32_app_status.last_tick_ms;
    g_stm32_runtime_status.runtime.state=g_stm32_app_status.state;
    g_stm32_runtime_status.runtime.reason=g_stm32_app_status.reason;
    g_stm32_runtime_status.runtime.fault_mask=g_stm32_app_status.active_faults;
    g_stm32_runtime_status.runtime.motor_disabled=g_stm32_app_status.motor_enabled==0 &&
        g_stm32_app_status.left_setpoint==0 && g_stm32_app_status.right_setpoint==0;
}

void stm32_runtime_init(void)
{
    if (platform_initialized) {
        if (STM32_UART_DIAGNOSTIC_MODE) return;
        publish_begin();
        rt_port_t p={NULL,clock_sample,rng_start,rng_word,rng_stop};
        (void)rt_start(&runtime,&p,rt_default_config()); /* Explicit refusal, no reuse. */
        g_stm32_runtime_status.runtime=runtime.status;
        publish_end();
        return;
    }
    platform_initialized=true;
    publish_begin();
    g_stm32_runtime_status.version=2;
    g_stm32_runtime_status.build_tag=g_stm32_runtime_build_tag;
    g_stm32_runtime_status.mode=STM32_UART_DIAGNOSTIC_MODE?1u:0u;
    g_stm32_runtime_status.core_hz=SystemCoreClock;
    g_stm32_runtime_status.systick_reload=SysTick->LOAD;
    if (STM32_UART_DIAGNOSTIC_MODE) {
        publish_diagnostic_mode();
        g_stm32_runtime_status.initialized=1;
        publish_end();
        return; /* Legacy stm32_app_init stays SAFE_RNG; no runtime or RNG read. */
    }
    /* DWT is a CPU-active cross-check, not a replacement for HAL milliseconds
     * or an independent wall clock/watchdog. Keep existing trace configuration
     * and CYCCNT value (do not reset a debugger's counter). No new GPIO/timer. */
    CoreDebug->DEMCR|=CoreDebug_DEMCR_TRCENA_Msk;
    DWT->CTRL|=DWT_CTRL_CYCCNTENA_Msk;
    __DSB(); __ISB();
    rt_port_t p={NULL,clock_sample,rng_start,rng_word,rng_stop};
    (void)rt_start(&runtime,&p,rt_default_config());
    g_stm32_runtime_status.runtime=runtime.status;
    g_stm32_runtime_status.initialized=1;
    publish_end();
}

void stm32_runtime_step(void)
{
    if (!platform_initialized) return;
    publish_begin();
    if (STM32_UART_DIAGNOSTIC_MODE) {
        stm32_app_step(HAL_GetTick()); publish_diagnostic_mode(); publish_end(); return;
    }
    uint32_t start_cycles=DWT->CYCCNT;
    bool first_pending=runtime.status.first_deadline.valid==0;
    rt_poll(&runtime);
    uint32_t poll_cycles=DWT->CYCCNT-start_cycles;
    /* The faulting poll is not the work which caused its own entry gap.
     * Freeze the previous completed poll/UART measurements before replacing. */
    if (first_pending && runtime.status.first_deadline.valid!=0)
        g_stm32_runtime_status.first_deadline_work=g_stm32_runtime_status.work;
    g_stm32_runtime_status.work.last_poll_cycles=poll_cycles;
    if (poll_cycles>g_stm32_runtime_status.work.max_poll_cycles)
        g_stm32_runtime_status.work.max_poll_cycles=poll_cycles;
    g_stm32_runtime_status.runtime=runtime.status;
    publish_end();
}

void stm32_runtime_note_uart(uint32_t start_ms, uint32_t start_cycles)
{
    if (!platform_initialized || STM32_UART_DIAGNOSTIC_MODE) return;
    uint32_t elapsed_ms=HAL_GetTick()-start_ms;
    uint32_t elapsed_cycles=DWT->CYCCNT-start_cycles;
    publish_begin();
    g_stm32_runtime_status.work.last_uart_ms=elapsed_ms;
    g_stm32_runtime_status.work.last_uart_cycles=elapsed_cycles;
    if (elapsed_ms>g_stm32_runtime_status.work.max_uart_ms)
        g_stm32_runtime_status.work.max_uart_ms=elapsed_ms;
    if (elapsed_cycles>g_stm32_runtime_status.work.max_uart_cycles)
        g_stm32_runtime_status.work.max_uart_cycles=elapsed_cycles;
    publish_end();
}

void stm32_runtime_fatal(void)
{
    /* Generic Cube Error_Handler: does not assert an unproven root cause.
     * No RNG material is used, even if clock/peripheral startup failed early. */
    /* Error_Handler may be reached inside a main-only startup publish.
     * No return to that publisher: keep it odd until the fatal copy is done. */
    if ((g_stm32_runtime_status.publish_seq & 1u)==0) publish_begin();
    g_stm32_runtime_status.platform_fatal=1;
    rng_stop(NULL);
    sf_result_t boot;
    (void)stm32_app_runtime_seed(0,HAL_GetTick(),&boot);
    stm32_app_runtime_tick(HAL_GetTick(),SF_FAULT_GUARD);
    g_stm32_runtime_status.runtime.seed_material=0;
    g_stm32_runtime_status.runtime.active_epoch=g_stm32_app_status.epoch;
    g_stm32_runtime_status.runtime.epoch_result=RT_INIT_ERROR;
    g_stm32_runtime_status.runtime.safety_init=g_stm32_app_status.init_result;
    g_stm32_runtime_status.runtime.state=g_stm32_app_status.state;
    g_stm32_runtime_status.runtime.reason=g_stm32_app_status.reason;
    g_stm32_runtime_status.runtime.fault_mask=g_stm32_app_status.active_faults;
    g_stm32_runtime_status.runtime.motor_disabled=g_stm32_app_status.motor_enabled==0 &&
        g_stm32_app_status.left_setpoint==0 && g_stm32_app_status.right_setpoint==0 &&
        g_stm32_app_status.armed==0 && g_stm32_app_status.reserved_grants==0;
    publish_end();
}
