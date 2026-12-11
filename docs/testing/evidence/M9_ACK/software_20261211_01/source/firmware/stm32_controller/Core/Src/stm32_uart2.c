#include "stm32_uart2.h"
#include "prefault_trace.h"
#include "stm32_app.h"
#include "stm32_runtime.h"
#include "uart_profile.h"
#include "rx_backlog_trace.h"

static uart_transport_t transport;
static usart2_loopback_t loopback;
static usart2_fault_test_t fault_test; /* main only */
static UART_HandleTypeDef *handle;
static uint8_t rx_byte;
static volatile uint64_t hardware_tx_id;
static uint64_t irq_tx_id;
static volatile bool in_uart_irq, abort_done;
static bool abort_requested, initialized;
/* Main-only. Every entry point that can mutate loopback/fault_test marks this
 * before calling it. ISR callbacks only mutate the separate test flags/diag.
 * Mode1 still publishes the entire test snapshot on every step. */
static bool test_diagnostics_dirty = true;
/* Main publishes flags/64-bit ID under PRIMASK; UART ISR consumes them. */
static volatile bool test_drop_tc, test_pause_rx_once, test_rx_paused;
static volatile uint64_t test_late_id;
#if !STM32_DEMO_RUNTIME
static uint64_t applied_action_revision;
#endif
static uint32_t hardware_started_at;
volatile stm32_uart2_status_t g_usart2_status;
volatile uint32_t g_usart2_loopback_command;
volatile uint32_t g_usart2_fault_command;
volatile ufi_status_t g_usart2_fault_status;
volatile stm32_uart2_test_diag_t g_usart2_test_diag;

static uint32_t port_lock(void *context)
{
    (void)context;
    uint32_t key = __get_PRIMASK();
    __disable_irq();
    __DMB();
    return key;
}

static void port_unlock(void *context, uint32_t key)
{
    (void)context;
    __DMB();
    __set_PRIMASK(key);
}

static uint32_t port_now(void *context) { (void)context; return HAL_GetTick(); }

static ut_port_result_t port_tx(void *context, const uint8_t *data, size_t n, uint64_t id)
{
    (void)context;
    if (n == 0 || n > PROTO_UART_MAX || handle == NULL) return UT_PORT_ERROR;
    if (fault_test.status.state==UFI_RUNNING) test_diagnostics_dirty=true;
    if (ufi_tx_view(&fault_test,id,&data,&n) != UT_PORT_OK) return UT_PORT_ERROR;
    if (n == 0 || n > PROTO_UART_MAX) return UT_PORT_ERROR;
    hardware_tx_id = id; /* IRQs masked until START state/event are published. */
    HAL_StatusTypeDef status = HAL_UART_Transmit_IT(handle, data, (uint16_t)n);
    if (status == HAL_OK) {
        hardware_started_at=HAL_GetTick();
        /* Accepted active HAL transfer, deliberately held before first TXE.
         * Main cancels it on START; other IRQs keep running. Test only. */
        if ((fault_test.actions & UFI_HOLD_TX_IRQ) != 0 && id==fault_test.fault_ticket.transfer_id)
            HAL_NVIC_DisableIRQ(USART2_IRQn);
        return UT_PORT_OK;
    }
    hardware_tx_id = 0;
    return status == HAL_BUSY ? UT_PORT_BUSY : UT_PORT_ERROR;
}

static ut_port_result_t port_rx(void *context)
{
    (void)context;
    UP_CALL(up_arm_begin());
    HAL_StatusTypeDef status = HAL_UART_Receive_IT(handle, &rx_byte, 1);
    UP_CALL(up_arm_end((uint32_t)status));
    if (status == HAL_OK) HAL_NVIC_EnableIRQ(USART2_IRQn);
    return status == HAL_OK ? UT_PORT_OK : status == HAL_BUSY ? UT_PORT_BUSY : UT_PORT_ERROR;
}

static bool port_pending(void *context)
{
    (void)context;
    /* Read SR, never DR: HAL is the sole byte consumer. Pending errors and IRQ
     * are conservative cut blockers, including a byte not yet copied by ISR. */
    return (handle->Instance->SR & (USART_SR_RXNE | USART_SR_ORE | USART_SR_FE | USART_SR_NE | USART_SR_PE)) != 0 ||
           NVIC_GetPendingIRQ(USART2_IRQn) != 0 || in_uart_irq;
}

static ut_port_result_t quiesce_result(ut_port_result_t result, uint32_t start)
{
    uint32_t elapsed=HAL_GetTick()-start;
    g_usart2_test_diag.quiesce_last_ms=elapsed;
    if(elapsed>g_usart2_test_diag.quiesce_max_ms) g_usart2_test_diag.quiesce_max_ms=elapsed;
    UP_CALL(up_quiesce_end((uint32_t)result));
    return result;
}

static ut_port_result_t port_quiesce(void *context)
{
    (void)context;
    UP_CALL(up_span_begin(UP_QUIESCE));
    uint32_t start=HAL_GetTick();
    ++g_usart2_test_diag.quiesce_calls;
    g_usart2_test_diag.quiesce_primask_last=__get_PRIMASK();
    if (__get_PRIMASK() != 0) {
        ++g_usart2_test_diag.quiesce_mask_violations;
        return quiesce_result(UT_PORT_ERROR,start);
    }
    if (!abort_requested) {
        uint32_t key = port_lock(NULL);
        HAL_NVIC_DisableIRQ(USART2_IRQn);
        hardware_tx_id = 0;
        test_drop_tc=test_pause_rx_once=test_rx_paused=false;
        test_late_id=0;
        abort_done = false;
        abort_requested = true;
        port_unlock(NULL, key);
#if STM32_UART_PROFILE
        up_span_begin(UP_HAL_ABORT);
        HAL_StatusTypeDef aborted=HAL_UART_Abort_IT(handle);
        (void)up_span_end(UP_HAL_ABORT);
        if (aborted != HAL_OK) return quiesce_result(UT_PORT_ERROR,start);
#else
        if (HAL_UART_Abort_IT(handle) != HAL_OK) return quiesce_result(UT_PORT_ERROR,start);
#endif
    }
    if (!abort_done) return quiesce_result(UT_PORT_BUSY,start);
    /* No DMA is allowed by this binding. Abort callback retires HAL buffer
     * ownership; peripheral reset then discards old shift-register/IRQ state.
     * Restore exactly the existing huart2.Init; no clock/pin/priority changes. */
    __HAL_RCC_USART2_FORCE_RESET();
    __HAL_RCC_USART2_RELEASE_RESET();
    HAL_NVIC_ClearPendingIRQ(USART2_IRQn);
#if STM32_UART_PROFILE
    up_span_begin(UP_HAL_INIT);
    HAL_StatusTypeDef restored=HAL_UART_Init(handle);
    (void)up_span_end(UP_HAL_INIT);
    if (restored != HAL_OK) return quiesce_result(UT_PORT_ERROR,start);
#else
    if (HAL_UART_Init(handle) != HAL_OK) return quiesce_result(UT_PORT_ERROR,start);
#endif
    abort_requested = false;
    /* UART IRQ remains disabled until core flush/restart + successful arm_rx.
     * Global interrupts were enabled for all HAL abort/reset/init operations. */
    return quiesce_result(UT_PORT_OK,start);
}

static void publish(void)
{
    UP_CALL(up_span_begin(UP_PUBLISH));
    ut_stats_t stats;
    ut_rx_cut_t cut = ut_rx_cut(&transport);
    ut_snapshot(&transport, &stats);
    g_usart2_status.ready = transport.ready ? 1u : 0u;
    g_usart2_status.offline = transport.offline ? 1u : 0u;
    g_usart2_status.rx_generation = cut.generation;
    g_usart2_status.rx_cursor = cut.cursor;
    g_usart2_status.rx_pending = cut.bytes_pending ? 1u : 0u;
    g_usart2_status.parser_partial = cut.parser_partial ? 1u : 0u;
    g_usart2_status.parser_discard_partial = cut.discard_partial ? 1u : 0u;
    g_usart2_status.tx_state = transport.tx_state;
    g_usart2_status.counters = stats;
    g_usart2_status.slice = transport.slice;
    if (test_diagnostics_dirty || stm32_app_uart_tests_allowed()) {
        g_usart2_status.loopback_state = loopback.state;
        g_usart2_status.loopback_error = loopback.error;
        g_usart2_status.loopback_verified = loopback.verified;
        g_usart2_status.loopback_mask = loopback.verified_mask;
        g_usart2_status.loopback_tx_start = loopback.tx_starts;
        g_usart2_status.loopback_tx_tc = loopback.tx_completes;
        g_usart2_fault_status=fault_test.status;
        test_diagnostics_dirty=false;
    }
    /* This legacy loopback field also counts runtime RX while LB is idle. */
    g_usart2_status.loopback_rx_bytes = stats.rx_bytes - loopback.baseline.rx_bytes;
    ++g_usart2_status.publications;
    g_usart2_status.published_at_ms=HAL_GetTick();
    UP_CALL((void)up_span_end(UP_PUBLISH));
}

static void packet_rx(void *context, const proto_packet_t *packet)
{
    (void)context;
    if (fault_test.status.state==UFI_RUNNING || loopback.state==LB_RUNNING)
        test_diagnostics_dirty=true;
    if(fault_test.status.state==UFI_RUNNING) ufi_packet(&fault_test,packet);
    else lb_packet(&loopback,packet);
}

#if !STM32_DEMO_RUNTIME
static void sync_test_actions(void)
{
    if(applied_action_revision==fault_test.action_revision) return;
    uint32_t key=port_lock(NULL);
    test_drop_tc=(fault_test.actions & UFI_DROP_TC)!=0;
    test_pause_rx_once=(fault_test.actions & UFI_PAUSE_RX)!=0;
    test_late_id=(fault_test.actions & UFI_LATE_TC)!=0?fault_test.fault_ticket.transfer_id:0;
    applied_action_revision=fault_test.action_revision;
    port_unlock(NULL,key);
}

static void resume_test_rx(uint32_t now)
{
    uint32_t key=port_lock(NULL);
    /* Actual peripheral ORE test: RE stays on, only RX rearm was suspended.
     * TXE/TC kept running. Re-enable RX after 5 ms, never forge SR/ErrorCode. */
    if(test_rx_paused && !transport.fault && !transport.offline &&
       (uint32_t)(now-hardware_started_at)>=5u) {
        test_rx_paused=false;
        if(port_rx(NULL)!=UT_PORT_OK) ut_rx_arm_failed_isr(&transport);
    }
    port_unlock(NULL,key);
}

#endif

void stm32_uart2_init(UART_HandleTypeDef *uart)
{
    /* One init after HAL/Cube init per MCU reset. Re-init of a live port would
     * reuse generations, so deliberately refuse it rather than clearing state. */
    if (initialized) return;
    if (uart == NULL || uart->Instance != USART2 || uart->hdmatx != NULL || uart->hdmarx != NULL ||
        uart->Init.BaudRate != 115200 || uart->Init.WordLength != UART_WORDLENGTH_8B ||
        uart->Init.StopBits != UART_STOPBITS_1 || uart->Init.Parity != UART_PARITY_NONE ||
        uart->Init.Mode != UART_MODE_TX_RX || uart->Init.HwFlowCtl != UART_HWCONTROL_NONE) return;
    UP_CALL(up_adapter_begin());
    handle = uart;
    lb_init(&loopback);
    ufi_init(&fault_test);
    test_diagnostics_dirty=true;
    ut_port_t port = {NULL, port_lock, port_unlock, port_now, port_tx, port_rx, port_quiesce, port_pending};
    /* RX may interrupt immediately when ut_init restores PRIMASK after arm. */
    initialized = true;
#if STM32_DEMO_RUNTIME
    ut_result_t init=ut_init(&transport, &port, packet_rx, NULL);
    if (init==UT_ARGUMENT || ut_set_rx_policy(&transport,UT_RX_BOUNDED)!=UT_OK) {
        HAL_NVIC_DisableIRQ(USART2_IRQn);
        initialized=false;
        stm32_runtime_fatal();
        return;
    }
    /* A recoverable RX-arm failure stays faulted, bounded, and inhibited. */
#else
    (void)ut_init(&transport, &port, packet_rx, NULL);
#endif
    g_usart2_status.native_counters=&transport.stats;
    g_usart2_status.native_slice=&transport.slice;
    ut_configure_commit_clock(&transport,stm32_runtime_commit_clock,stm32_runtime_commit_cycles);
    (void)stm32_app_attach_uart(&transport); /* No-op in isolated diagnostic mode1. */
    g_usart2_status.initialized = 1;
    publish();
    UP_CALL(up_adapter_end());
}

#if STM32_RX_BACKLOG_TRACE
static rbt_stamp_t trace_stamp(void *context)
{
    (void)context;
    rbt_stamp_t s={.cycles=DWT->CYCCNT,.ms=HAL_GetTick()};
    s.cycles_valid=(DWT->CTRL&(DWT_CTRL_CYCCNTENA_Msk|DWT_CTRL_NOCYCCNT_Msk))==DWT_CTRL_CYCCNTENA_Msk;
    return s;
}
static void trace_hardware(void *context, rbt_hardware_t *out)
{
    UART_HandleTypeDef *uart=context;
    out->sr=uart->Instance->SR; /* NEVER read DR; HAL remains sole byte consumer. */
    out->cr1=uart->Instance->CR1; out->cr3=uart->Instance->CR3; out->brr=uart->Instance->BRR;
    out->nvic_pending=NVIC_GetPendingIRQ(USART2_IRQn); out->valid=1;
}
#endif

void stm32_uart2_set_work_hooks(work_hooks_t hooks)
{
    if (initialized) ut_set_work_hooks(&transport,hooks);
    /* Binding only: main reset trace storage before starting Runtime/Safety. */
    RBT_CALL(if (initialized && !STM32_UART_DIAGNOSTIC_MODE && hooks.begin!=NULL && hooks.end!=NULL)
        rbt_init(&transport,hooks.context,(rbt_port_t){handle,trace_stamp,trace_hardware}));
}

void stm32_uart2_step(uint32_t now_ms)
{
    if (!initialized) return;
#if STM32_DEMO_RUNTIME
    (void)now_ms;
    (void)stm32_app_runtime_uart_step();
#else
    UP_CALL(up_uart_begin());
    PFT_CALL(pft_state(&transport,PFT_UART,0,NULL));
    if (stm32_app_runtime_uart_continue()) {
        UP_CALL(up_uart_end()); return;
    }
    if (work_begin(&transport.work,WB_UART_ADMIN)!=WB_ALLOW) {
        UP_CALL(up_uart_end()); return;
    }
    uint32_t request=g_usart2_fault_command;
    g_usart2_fault_command=0;
    if (request!=0) test_diagnostics_dirty=true;
    if(request==UFI_CANCEL_KEY) ufi_stop(&fault_test,&transport,UFI_ERROR_CANCEL);
    else if(request!=0) {
        if(!stm32_app_uart_tests_allowed() || request<=UFI_KEY_BASE || request>UFI_KEY_BASE+UFI_ORE || loopback.state==LB_RUNNING ||
           ufi_start(&fault_test,&transport,(ufi_case_t)(request-UFI_KEY_BASE),now_ms)!=UT_OK)
            ++g_usart2_test_diag.commands_rejected;
        else lb_init(&loopback);
    }
    uint32_t command = g_usart2_loopback_command;
    g_usart2_loopback_command = 0;
    if (command!=0) test_diagnostics_dirty=true;
    if (command == LB_START_KEY) {
        if (!stm32_app_uart_tests_allowed() || fault_test.status.state==UFI_RUNNING || lb_start(&loopback, &transport, now_ms) != UT_OK)
            ++g_usart2_status.loopback_commands_rejected;
    } else if (command == LB_CANCEL_KEY) lb_cancel(&loopback, &transport);
    else if (command != 0) ++g_usart2_status.loopback_commands_rejected;

    /* Runtime owns this transport's RX and TX events exclusively. Diagnostic
     * loopback/FI never fabricates a Bridge identity on this path. */
    if (!work_end(&transport.work,WB_UART_ADMIN)) { UP_CALL(up_uart_end()); return; }
    if (stm32_app_runtime_uart_step()) {
        /* Runtime UART snapshots are initialization-only. Observe native
         * counters/slice after debugger Suspend; never spend control budget
         * copying debugger-only state here. Mode1 still publishes below. */
        UP_CALL(up_uart_end()); return;
    }

    /* Covers ufi/lb step, TX events and safe-check stop, including transitions
     * to PASS/FAIL. This fallback is the isolated diagnostic path. */
    test_diagnostics_dirty=true;
    bool testing=fault_test.status.state==UFI_RUNNING;
    sync_test_actions();
    resume_test_rx(now_ms);
    ut_poll(&transport, now_ms, ufi_rx_budget(&fault_test));
    ut_tx_event_t event;
    for (size_t i = 0; i < UT_TX_EVENTS && ut_take_tx_event(&transport, &event); ++i)
        if(testing) ufi_tx_event(&fault_test,&transport,&event,now_ms);
        else lb_tx_event(&loopback, &event);
    if(testing) {
        ++g_usart2_test_diag.safe_checks;
        if(g_stm32_app_status.state!=SF_FAULT_LATCHED || g_stm32_app_status.reason!=SAFE_RNG ||
           g_stm32_app_status.epoch!=0 || g_stm32_app_status.reserved_grants!=0 ||
           g_stm32_app_status.armed!=0 || g_stm32_app_status.motor_enabled!=0 ||
           g_stm32_app_status.left_setpoint!=0 || g_stm32_app_status.right_setpoint!=0) {
            ++g_usart2_test_diag.safe_failures;
            ufi_stop(&fault_test,&transport,UFI_ERROR_SAFE);
        }
        ufi_step(&fault_test,&transport,now_ms);
    } else lb_step(&loopback, &transport, now_ms);
    publish();
    UP_CALL(up_uart_end());
#endif
}

void stm32_uart2_irq_begin(void)
{
    UP_CALL(up_irq_begin(transport.stats.recoveries));
    if (!initialized) return;
    in_uart_irq = true;
    irq_tx_id = hardware_tx_id;
}

void stm32_uart2_irq_end(void) { in_uart_irq = false; UP_CALL(up_irq_end()); }

void HAL_UART_RxCpltCallback(UART_HandleTypeDef *uart)
{
    if (!initialized || uart != handle || !in_uart_irq) return;
    uint32_t error = uart->ErrorCode;
    if (error != HAL_UART_ERROR_NONE) {
        ++g_usart2_test_diag.hal_error_callbacks;
        g_usart2_test_diag.hal_error_mask|=error;
        ut_error_isr(&transport, error);
        HAL_NVIC_DisableIRQ(USART2_IRQn);
        return;
    }
    if(test_late_id!=0) {
        ut_tx_tc_isr(&transport,test_late_id,HAL_GetTick());
        test_late_id=0;
        ++g_usart2_test_diag.synthetic_late_tc;
    }
    if (!ut_rx_isr(&transport, rx_byte, HAL_GetTick())) {
        HAL_NVIC_DisableIRQ(USART2_IRQn);
    } else if(test_pause_rx_once) {
        test_pause_rx_once=false; test_rx_paused=true;
        ++g_usart2_test_diag.rx_rearm_pauses;
    } else if (port_rx(NULL) != UT_PORT_OK) {
        ut_rx_arm_failed_isr(&transport);
        HAL_NVIC_DisableIRQ(USART2_IRQn);
    }
}

void HAL_UART_TxCpltCallback(UART_HandleTypeDef *uart)
{
    if (!initialized || uart != handle) return;
    /* HAL 1.8.5 IT path calls this only from UART_EndTransmit_IT after true TC.
     * No DMA/circular mode or deferred HAL callback is supported. */
    if(test_drop_tc && in_uart_irq) {
        test_drop_tc=false;
        ++g_usart2_test_diag.synthetic_tc_drops;
    } else ut_tx_tc_isr(&transport, in_uart_irq ? irq_tx_id : 0, HAL_GetTick());
    if (in_uart_irq && irq_tx_id == hardware_tx_id) hardware_tx_id = 0;
}

void HAL_UART_ErrorCallback(UART_HandleTypeDef *uart)
{
    if (initialized && uart == handle) {
        ++g_usart2_test_diag.hal_error_callbacks;
        g_usart2_test_diag.hal_error_mask|=uart->ErrorCode;
        ut_error_isr(&transport, uart->ErrorCode);
        /* Prevent a persistent peripheral error from starving main recovery.
         * Quiesce/reset restores this IRQ; its priority remains unchanged. */
        HAL_NVIC_DisableIRQ(USART2_IRQn);
    }
}

void HAL_UART_AbortCpltCallback(UART_HandleTypeDef *uart)
{
    if (initialized && uart == handle && abort_requested) abort_done = true;
}
