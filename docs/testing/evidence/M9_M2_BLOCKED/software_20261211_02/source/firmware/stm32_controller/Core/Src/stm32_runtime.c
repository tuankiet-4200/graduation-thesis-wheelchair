#include "stm32_runtime.h"
#include "rx_backlog_trace.h"
#include "main.h"
#include "uart_profile.h"
#include "prefault_trace.h"
#if STM32_PREFAULT_TRACE
static uint32_t trace_cycles(void *unused) { (void)unused; return DWT->CYCCNT; }
static uint32_t trace_ms(void *unused) { (void)unused; return HAL_GetTick(); }
#endif

static runtime_foundation_t runtime;
extern RNG_HandleTypeDef hrng; /* CubeMX owns declaration/MSP, runtime owns use. */
#define rng_handle hrng
static bool platform_initialized;
volatile stm32_runtime_status_t g_stm32_runtime_status;
#if STM32_M9_M2_DIAGNOSTICS
const char g_stm32_runtime_build_tag[]="M9_M2_CLOSURE_DIAGNOSTIC_VM_OFF_D1";
#elif SF_ACK_DIAGNOSTICS
const char g_stm32_runtime_build_tag[]="M9_ACK_EDGE_DIAGNOSTIC_VM_OFF_D1";
#elif STM32_M9_RX_CHECKPOINTS
const char g_stm32_runtime_build_tag[]="M9_RX32_SAFETY_CHECKPOINT_VM_OFF_V5";
#elif STM32_M9_LOCAL_ACK
const char g_stm32_runtime_build_tag[]="M9_RX32_SW_CANDIDATE_VM_OFF_V4";
#elif STM32_DEMO_RUNTIME
const char g_stm32_runtime_build_tag[]="M4.2C_DEMO_RECOVERY_MOCK_D3_2_V1";
#else
const char g_stm32_runtime_build_tag[]="M4.1_UART_SLICING_EXPERIMENT_V1";
static work_budget_t work_budget;
#endif
volatile wb_status_t g_stm32_work_status;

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

static void publish_scheduler(void)
{
    g_stm32_runtime_status.scheduler.version=2;
    g_stm32_runtime_status.scheduler.enabled=platform_initialized && !STM32_UART_DIAGNOSTIC_MODE && runtime.started?1u:0u;
    g_stm32_runtime_status.scheduler.period_ms=runtime.config.period_ms;
    g_stm32_runtime_status.scheduler.deadline_ms=runtime.config.max_safety_interval_ms;
    g_stm32_runtime_status.scheduler.control_stamp_ms=runtime.last_safety_tick;
    g_stm32_runtime_status.scheduler.control_stamp_cycles=runtime.last_safety_cycles;
    g_stm32_runtime_status.scheduler.checkpoints=runtime.checkpoints;
    g_stm32_runtime_status.scheduler.service=runtime.service;
}

static void freeze_first_work(bool first_pending)
{
    if (first_pending && runtime.status.first_deadline.valid!=0) {
#if STM32_M9_RX_CHECKPOINTS
        g_m9_rx_diag.first_deadline_phase=g_m9_rx_diag.timing_phase;
        g_m9_rx_diag.first_deadline_rx_bytes=g_m9_rx_diag.rx_checkpoint_bytes;
        g_m9_rx_diag.first_deadline_rx_checkpoints=g_m9_rx_diag.rx_checkpoints;
#endif
        g_stm32_runtime_status.first_deadline_work=g_stm32_runtime_status.work;
        UP_CALL(up_freeze(runtime.status.first_deadline.now_ms,runtime.status.first_deadline.now_cycles));
    }
}

static bool scheduler_context(void)
{
    return platform_initialized && !STM32_UART_DIAGNOSTIC_MODE && runtime.started &&
        __get_IPSR()==0 && __get_PRIMASK()==0;
}

#if !STM32_DEMO_RUNTIME
static bool work_context(void *unused)
{ (void)unused; return scheduler_context(); }

static rt_time_check_t work_clock(void *unused)
{
    (void)unused;
    rt_time_check_t c=rt_inspect_time(&runtime);
    bool pending=(SCB->ICSR&SCB_ICSR_PENDSTSET_Msk)!=0;
    PFT_CALL(pft_systick(pending)); /* Cache exact pending flag used below. */
    RBT_CALL(rbt_systick_pending(pending));
    if (pending) c.control_due=true; /* DEFER only. */
    return c;
}

static void work_fault(void *unused, wb_reason_t why, wb_phase_t phase)
{
    (void)unused; (void)why; (void)phase;
    if (!scheduler_context()) return;
    bool first=runtime.status.first_deadline.valid==0;
    publish_begin();
    (void)rt_checkpoint(&runtime); /* Preserve genuine deadline/clock evidence. */
    rt_work_fault(&runtime);
    freeze_first_work(first);
    g_stm32_runtime_status.runtime=runtime.status;
    publish_scheduler(); publish_end();
}

work_hooks_t stm32_runtime_work_hooks(void)
{
    if (!scheduler_context()) return (work_hooks_t){0};
    if (!work_budget.initialized) {
        wb_port_t port={NULL,work_clock,work_context,work_fault};
        (void)wb_init(&work_budget,port,&g_stm32_work_status,true);
        /* ENGINEERING TARGETS ONLY, not measured maxima or certified WCET.
         * Experimental admission is permissible solely with the immutable
         * motor inhibit + GUARD/TRANSPORT barrier installed by this milestone. */
        static const uint32_t cycles[WB_PHASES]={0,2000,1600,24000,4000,16000,
            12000,20000,12000,6000,3000,6000,5000,12000,12000};
        for (unsigned p=1;p<WB_PHASES;++p) {
            work_budget.policy[p]=(wb_policy_t){cycles[p],WB_ENGINEERING};
            g_stm32_work_status.phase[p].budget_cycles=cycles[p];
            g_stm32_work_status.phase[p].kind=WB_ENGINEERING;
        }
        work_budget.exit_cycles=1000; work_budget.dispatch_cycles=1000;
        work_budget.irq_cycles=2000; work_budget.sampling_cycles=1000;
        work_budget.control_cycles=24000;
        work_budget.defer_limit_ms=8; /* Two nominal periods, never infinite retry. */
    }
    if (!g_stm32_app_status.motor_output_inhibited ||
        (g_stm32_app_status.active_faults&(SF_FAULT_GUARD|SF_FAULT_TRANSPORT))!=
        (SF_FAULT_GUARD|SF_FAULT_TRANSPORT)) {
        work_fault(NULL,WB_CONTEXT,WB_NONE);
        work_budget.disabled=true; g_stm32_work_status.disabled=1;
    }
    return (work_hooks_t){&work_budget,wb_begin,wb_end};
}

#endif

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
#if STM32_DEMO_RUNTIME
    /* No prepared bank may publish across a due periodic Safety service.
     * Gate returns RETRY; main dispatches Safety after abort, outside PRIMASK. */
    if ((uint32_t)(now_ms-runtime.last_safety_tick)>=runtime.config.period_ms) return UT_CLOCK_RETRY;
#endif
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
        publish_scheduler();
        publish_end();
        return;
    }
    platform_initialized=true;
#if STM32_PREFAULT_TRACE
    if (!STM32_UART_DIAGNOSTIC_MODE)
        PFT_INIT(((pft_port_t){trace_cycles,trace_ms,NULL})); /* Before Runtime anchors. */
#endif
    publish_begin();
    g_stm32_runtime_status.version=2;
    g_stm32_runtime_status.build_tag=g_stm32_runtime_build_tag;
    g_stm32_runtime_status.mode=STM32_UART_DIAGNOSTIC_MODE?1u:0u;
    g_stm32_runtime_status.core_hz=SystemCoreClock;
    g_stm32_runtime_status.systick_reload=SysTick->LOAD;
    if (STM32_UART_DIAGNOSTIC_MODE) {
        publish_diagnostic_mode();
        g_stm32_runtime_status.initialized=1;
        publish_scheduler();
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
    UP_CALL(up_runtime_ready());
    publish_scheduler();
    publish_end();
}

void stm32_runtime_step(void)
{
    if (!platform_initialized) return;
    UP_CALL(up_stage(UP_RUNTIME));
    publish_begin();
    if (STM32_UART_DIAGNOSTIC_MODE) {
        stm32_app_step(HAL_GetTick()); publish_diagnostic_mode(); publish_end();
        UP_CALL(up_stage(UP_IDLE)); return;
    }
    uint32_t start_cycles=DWT->CYCCNT;
    bool first_pending=runtime.status.first_deadline.valid==0;
    rt_poll(&runtime);
    uint32_t poll_cycles=DWT->CYCCNT-start_cycles;
    /* The faulting poll is not the work which caused its own entry gap.
     * Freeze the previous completed poll/UART measurements before replacing. */
    freeze_first_work(first_pending);
    g_stm32_runtime_status.work.last_poll_cycles=poll_cycles;
    if (poll_cycles>g_stm32_runtime_status.work.max_poll_cycles)
        g_stm32_runtime_status.work.max_poll_cycles=poll_cycles;
    g_stm32_runtime_status.runtime=runtime.status;
    publish_scheduler();
    publish_end();
    UP_CALL(up_stage(UP_IDLE));
}

rt_time_check_t stm32_runtime_checkpoint(void)
{
    rt_time_check_t c={.fault_bits=RT_TIME_INVALID};
    if (!scheduler_context()) return c; /* No ISR/masked publisher or M2 call. */
    bool first_pending=runtime.status.first_deadline.valid==0;
    publish_begin();
    c=rt_checkpoint(&runtime);
    freeze_first_work(first_pending);
    g_stm32_runtime_status.runtime=runtime.status;
    publish_scheduler();
    publish_end();
    return c;
}

rt_admission_t stm32_runtime_admit(rt_work_bound_t bound)
{
    rt_admission_t a={.time={.fault_bits=RT_TIME_INVALID},.result=RT_ADMIT_FAULT};
    if (!scheduler_context()) return a;
    a=rt_admit(&runtime,bound);
    bool pending=(SCB->ICSR&SCB_ICSR_PENDSTSET_Msk)!=0;
    bool downgraded=pending && a.result==RT_ADMIT_ALLOW;
    if (downgraded) a.result=RT_ADMIT_DEFER; /* Same conservative pending-tick rule. */
    publish_begin();
    ++g_stm32_runtime_status.scheduler.admission_calls;
    switch (a.result) {
    case RT_ADMIT_ALLOW: ++g_stm32_runtime_status.scheduler.allowed; break;
    case RT_ADMIT_DEFER: ++g_stm32_runtime_status.scheduler.deferred; break;
    case RT_ADMIT_CONTROL_DUE: ++g_stm32_runtime_status.scheduler.control_due; break;
    case RT_ADMIT_UNSCHEDULABLE: ++g_stm32_runtime_status.scheduler.unschedulable; break;
    default: ++g_stm32_runtime_status.scheduler.fault; break;
    }
    if (downgraded) ++g_stm32_runtime_status.scheduler.pending_systick_defers;
    g_stm32_runtime_status.scheduler.last_admission=a;
    publish_scheduler();
    publish_end();
    return a;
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
    UP_CALL(up_outer_note(start_ms,start_cycles,elapsed_ms,elapsed_cycles));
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
