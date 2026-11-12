#include "stm32_uart2.h"

static uart_transport_t transport;
static usart2_loopback_t loopback;
static UART_HandleTypeDef *handle;
static uint8_t rx_byte;
static volatile uint64_t hardware_tx_id;
static uint64_t irq_tx_id;
static volatile bool in_uart_irq, abort_done;
static bool abort_requested, initialized;
volatile stm32_uart2_status_t g_usart2_status;
volatile uint32_t g_usart2_loopback_command;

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
    hardware_tx_id = id; /* IRQs masked until START state/event are published. */
    HAL_StatusTypeDef status = HAL_UART_Transmit_IT(handle, data, (uint16_t)n);
    if (status == HAL_OK) return UT_PORT_OK;
    hardware_tx_id = 0;
    return status == HAL_BUSY ? UT_PORT_BUSY : UT_PORT_ERROR;
}

static ut_port_result_t port_rx(void *context)
{
    (void)context;
    HAL_StatusTypeDef status = HAL_UART_Receive_IT(handle, &rx_byte, 1);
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

static ut_port_result_t port_quiesce(void *context)
{
    (void)context;
    if (!abort_requested) {
        HAL_NVIC_DisableIRQ(USART2_IRQn);
        hardware_tx_id = 0;
        abort_done = false;
        abort_requested = true;
        if (HAL_UART_Abort_IT(handle) != HAL_OK) return UT_PORT_ERROR;
    }
    if (!abort_done) return UT_PORT_BUSY;
    /* No DMA is allowed by this binding. Abort callback retires HAL buffer
     * ownership; peripheral reset then discards old shift-register/IRQ state.
     * Restore exactly the existing huart2.Init; no clock/pin/priority changes. */
    __HAL_RCC_USART2_FORCE_RESET();
    __HAL_RCC_USART2_RELEASE_RESET();
    HAL_NVIC_ClearPendingIRQ(USART2_IRQn);
    if (HAL_UART_Init(handle) != HAL_OK) return UT_PORT_ERROR;
    abort_requested = false;
    HAL_NVIC_EnableIRQ(USART2_IRQn);
    return UT_PORT_OK;
}

static void publish(void)
{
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
    g_usart2_status.loopback_state = loopback.state;
    g_usart2_status.loopback_error = loopback.error;
    g_usart2_status.loopback_verified = loopback.verified;
    g_usart2_status.loopback_mask = loopback.verified_mask;
    g_usart2_status.loopback_tx_start = loopback.tx_starts;
    g_usart2_status.loopback_tx_tc = loopback.tx_completes;
    g_usart2_status.loopback_rx_bytes = stats.rx_bytes - loopback.baseline.rx_bytes;
}

void stm32_uart2_init(UART_HandleTypeDef *uart)
{
    /* One init after HAL/Cube init per MCU reset. Re-init of a live port would
     * reuse generations, so deliberately refuse it rather than clearing state. */
    if (initialized) return;
    if (uart == NULL || uart->Instance != USART2 || uart->hdmatx != NULL || uart->hdmarx != NULL ||
        uart->Init.BaudRate != 115200 || uart->Init.WordLength != UART_WORDLENGTH_8B ||
        uart->Init.StopBits != UART_STOPBITS_1 || uart->Init.Parity != UART_PARITY_NONE ||
        uart->Init.Mode != UART_MODE_TX_RX || uart->Init.HwFlowCtl != UART_HWCONTROL_NONE) return;
    handle = uart;
    lb_init(&loopback);
    ut_port_t port = {NULL, port_lock, port_unlock, port_now, port_tx, port_rx, port_quiesce, port_pending};
    /* RX may interrupt immediately when ut_init restores PRIMASK after arm. */
    initialized = true;
    (void)ut_init(&transport, &port, lb_packet, &loopback);
    g_usart2_status.initialized = 1;
    publish();
}

void stm32_uart2_step(uint32_t now_ms)
{
    if (!initialized) return;
    uint32_t command = g_usart2_loopback_command;
    g_usart2_loopback_command = 0;
    if (command == LB_START_KEY) {
        if (lb_start(&loopback, &transport, now_ms) != UT_OK)
            ++g_usart2_status.loopback_commands_rejected;
    } else if (command == LB_CANCEL_KEY) lb_cancel(&loopback, &transport);
    else if (command != 0) ++g_usart2_status.loopback_commands_rejected;

    ut_poll(&transport, now_ms, UT_RX_BUDGET);
    ut_tx_event_t event;
    for (size_t i = 0; i < UT_TX_EVENTS && ut_take_tx_event(&transport, &event); ++i)
        lb_tx_event(&loopback, &event);
    lb_step(&loopback, &transport, now_ms);
    publish();
}

void stm32_uart2_irq_begin(void)
{
    if (!initialized) return;
    in_uart_irq = true;
    irq_tx_id = hardware_tx_id;
}

void stm32_uart2_irq_end(void) { in_uart_irq = false; }

void HAL_UART_RxCpltCallback(UART_HandleTypeDef *uart)
{
    if (!initialized || uart != handle || !in_uart_irq) return;
    uint32_t error = uart->ErrorCode;
    if (error != HAL_UART_ERROR_NONE) {
        ut_error_isr(&transport, error);
        HAL_NVIC_DisableIRQ(USART2_IRQn);
        return;
    }
    if (!ut_rx_isr(&transport, rx_byte, HAL_GetTick())) {
        HAL_NVIC_DisableIRQ(USART2_IRQn);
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
    ut_tx_tc_isr(&transport, in_uart_irq ? irq_tx_id : 0, HAL_GetTick());
    if (in_uart_irq && irq_tx_id == hardware_tx_id) hardware_tx_id = 0;
}

void HAL_UART_ErrorCallback(UART_HandleTypeDef *uart)
{
    if (initialized && uart == handle) {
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
