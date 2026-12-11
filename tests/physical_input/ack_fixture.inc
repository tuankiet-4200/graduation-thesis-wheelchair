/* Included into the existing real Demo/UART/Safety fixture; no copied runtime. */
GPIO_TypeDef m9_test_gpioe;
bool m9_test_poll_enabled;
static bool m9_gpio_clock;
void m9_test_gpio_clock(void) { CHECK(!mask && !ipsr); m9_gpio_clock=true; }
void HAL_GPIO_Init(GPIO_TypeDef *port,GPIO_InitTypeDef *config)
{
    CHECK(port==GPIOE && m9_gpio_clock && !mask && !ipsr);
    CHECK(config->Pin==GPIO_PIN_4 && config->Mode==GPIO_MODE_INPUT && config->Pull==GPIO_PULLUP);
}
GPIO_PinState HAL_GPIO_ReadPin(GPIO_TypeDef *port,uint16_t pin)
{ CHECK(port==GPIOE && pin==GPIO_PIN_4 && !mask && !ipsr); return port->high?GPIO_PIN_SET:GPIO_PIN_RESET; }
static void physical_wait(bool high,uint32_t duration)
{ m9_test_gpioe.high=high; step(); advance_to(tick+duration); service(4); }
static void physical_ack_case(const char *mode)
{
    session(); m9_test_gpioe.high=true; m9_local_ack_init(); m9_test_poll_enabled=true;
    if (!strcmp(mode,"physical-held-boot")) {
        physical_wait(false,25); CHECK(g_m9_ack_status.presses==0);
        reply(PROTO_STOP,0); state_is(SF_FAULT_LATCHED);
        physical_wait(false,25); state_is(SF_FAULT_LATCHED);
        physical_wait(true,20); physical_wait(false,20); state_is(SF_WAIT_NEUTRAL);
    } else if (!strcmp(mode,"physical-early")) {
        physical_wait(true,20); physical_wait(false,20); state_is(SF_FAULT_LATCHED);
        wait_grant(PROTO_PROBE); reply(PROTO_STOP,0);
        physical_wait(false,10); state_is(SF_FAULT_LATCHED);
        physical_wait(true,20); physical_wait(false,20); state_is(SF_WAIT_NEUTRAL);
    } else if (!strcmp(mode,"physical-context")) {
        uint32_t delivered=g_m9_ack_status.delivered;
        ipsr=16; m9_local_ack_poll(); ipsr=0;
        mask=1; m9_local_ack_poll(); mask=0;
        CHECK(g_m9_ack_status.rejected_context==2 && g_m9_ack_status.delivered==delivered);
        state_is(SF_FAULT_LATCHED); return;
    } else if (!strcmp(mode,"physical-tx-cancel")) {
        /* ACK epoch rotation during an active GRANT invokes existing certified
         * UART recovery/session GUARD. Do not bypass it or retry the held ACK. */
        reply(PROTO_STOP,0); physical_wait(true,20); physical_wait(false,20);
        CHECK(g_usart2_status.native_counters->recoveries==1);
        state_is(SF_FAULT_LATCHED);
        recover_neutral(); physical_wait(false,1); state_is(SF_FAULT_LATCHED);
    } else {
        wait_grant(PROTO_PROBE); reply(PROTO_STOP,0); physical_wait(true,23);
        if (!strcmp(mode,"physical-bounce")) {
            physical_wait(false,10); physical_wait(true,1); physical_wait(false,19);
            CHECK(g_m9_ack_status.presses==0); state_is(SF_FAULT_LATCHED);
            advance_to(tick+1u); service(4);
        } else {
            CHECK(!strcmp(mode,"physical-ack") || !strcmp(mode,"physical-active-fault"));
            if (!strcmp(mode,"physical-active-fault")) stm32_app_runtime_tick(tick,SF_FAULT_ESTOP);
            physical_wait(false,19); CHECK(g_m9_ack_status.presses==0);
            advance_to(tick+1u); service(4);
            if (!strcmp(mode,"physical-active-fault")) {
                state_is(SF_FAULT_LATCHED); CHECK(g_stm32_app_status.active_faults&SF_FAULT_ESTOP); return;
            }
        }
        state_is(SF_WAIT_NEUTRAL);
    }
    CHECK(g_stm32_app_status.armed==0 && g_stm32_app_status.decision_motion_permit==0);
    CHECK(g_stm32_app_status.motor_output_inhibited==1 && g_m9_ack_status.presses>=1);
    /* Holding ACK through a real runtime fault/recovery never ACKs again. */
    uint32_t presses=g_m9_ack_status.presses;
    uart_fault(HAL_UART_ERROR_FE); recover_neutral(); physical_wait(false,21);
    state_is(SF_FAULT_LATCHED); CHECK(g_m9_ack_status.presses==presses);
    wait_grant(PROTO_PROBE); reply(PROTO_STOP,0);
    physical_wait(true,23); physical_wait(false,20); state_is(SF_WAIT_NEUTRAL);
}
