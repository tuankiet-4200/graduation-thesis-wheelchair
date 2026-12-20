#include "icr_stm32.h"
#include "momentary_button.h"
#include "voice_path_diag.h"
#if STM32_OBSTACLE
#include "obstacle_hw.h"
#endif
#if STM32_ICR_MOTION
#include "icr_motion_hw.h"
#endif
static UART_HandleTypeDef *port;
extern RNG_HandleTypeDef hrng;
extern void MX_RNG_Init(void);
static icr_runtime_t runtime;
static icr_parser_t parser;
static momentary_button_t recovery;
/* ISR producer, main consumer; every main access is protected by PRIMASK.
 * ISR only publishes transport data/error, never command or safety state. */
typedef struct { uint32_t at;uint8_t byte; } rx_entry_t;
static rx_entry_t ring[256];
static volatile uint16_t head,tail;
static volatile bool rx_error,tx_busy;
#if ICR_LITE
static volatile bool rx_hard_error;
static bool rx_repair_failed;
static void rx_fault(uint32_t now)
{
    if(rx_hard_error || rx_repair_failed)icr_fault(&runtime,ICR_TRANSPORT);
    else {
#if ICR_HAND_INTERACTIVE_V2
        icr_comm_observe(&runtime,now,ICR_C_UART);
#else
        icr_comm_interrupt(&runtime,now);
#endif
    }
}
static void mark_rx_error(bool hard)
{if(hard)rx_hard_error=true;rx_error=true;}
#endif
static uint8_t rx_byte,tx_frame[ICR_FRAME_SIZE];
static uint32_t status_at,last_step;
#if ICR_LITE
static icr_packet_t result_packet;
static bool result_pending;
#endif
volatile icr_stm32_status_t g_icr_stm32;
#if VPD_ENABLED
volatile vpd_stm32_t g_vpd_stm32={.magic=VPD_MAGIC,.words=sizeof(vpd_stm32_t)/4u};
static void vpd_tx_begin(uint32_t kind,uint32_t beacon,uint32_t at)
{
    g_vpd_stm32.tx_kind=kind;g_vpd_stm32.tx_since=at;
    if(kind==ICR_STATUS){
        if(g_vpd_stm32.status_attempt && at-g_vpd_stm32.status_begin_at>g_vpd_stm32.status_begin_gap_max)
            g_vpd_stm32.status_begin_gap_max=at-g_vpd_stm32.status_begin_at;
        ++g_vpd_stm32.status_attempt;g_vpd_stm32.status_begin_at=at;g_vpd_stm32.status_beacon=beacon;
    }
}
static void vpd_tx_return(HAL_StatusTypeDef rc,uint32_t kind)
{
    g_vpd_stm32.last_hal=(uint32_t)rc;
    if(rc==HAL_OK){if(kind==ICR_STATUS)++g_vpd_stm32.status_started;else ++g_vpd_stm32.result_started;}
    else {++g_vpd_stm32.hal_error;g_vpd_stm32.tx_kind=0;}
}
static void vpd_tx_done(uint32_t at)
{
    uint32_t elapsed=at-g_vpd_stm32.tx_since;
    if(elapsed>g_vpd_stm32.tx_duration_max)g_vpd_stm32.tx_duration_max=elapsed;
    if(g_vpd_stm32.tx_kind==ICR_STATUS){
        if(g_vpd_stm32.status_done && at-g_vpd_stm32.status_done_at>g_vpd_stm32.status_done_gap_max)
            g_vpd_stm32.status_done_gap_max=at-g_vpd_stm32.status_done_at;
        ++g_vpd_stm32.status_done;g_vpd_stm32.status_done_at=at;
    }else if(g_vpd_stm32.tx_kind==ICR_RESULT)++g_vpd_stm32.result_done;
    g_vpd_stm32.tx_done_at=at;g_vpd_stm32.tx_kind=0;
}
#endif
#if STM32_ICR_MOTION
#if B2_ALLOW_VM
#if ICR_LITE
const char g_icr_build[]="B_LITE_POWERED_BOUNDED_WIRE3";
#else
const char g_icr_build[]="ICR_B2_POWERED_BOUNDED";
#endif
#else
#if ICR_LITE
const char g_icr_build[]="B_LITE_VM_OFF_WIRE3";
#else
const char g_icr_build[]="ICR_B2_VM_OFF";
#endif
#endif
#else
const char g_icr_build[]="ICR_B1_COMMUNICATION_OUTPUT_INHIBITED";
#endif
static uint32_t lock(void) { uint32_t p=__get_PRIMASK();__disable_irq();__DMB();return p; }
static void unlock(uint32_t p) { __DMB();__set_PRIMASK(p); }
static void inhibit(void)
{
#if STM32_ICR_MOTION
    icr_motion_hw_restrict(&runtime,HAL_GetTick());
#else
    HAL_GPIO_WritePin(GPIOD,GPIO_PIN_2,GPIO_PIN_RESET);
#endif
}
#if ICR_HAND_INTERACTIVE_V2
static void byte_guard(void)
{
    uint32_t now=HAL_GetTick();icr_tick(&runtime,now);
    if(rx_error) {
#if ICR_LITE
        rx_fault(now);
#else
        icr_fault(&runtime,ICR_TRANSPORT);
#endif
    }
#if STM32_ICR_MOTION
    icr_motion_hw_check_inhibited(&runtime,now);
#else
    inhibit();
#endif
}
#endif
#if STM32_ICR_MOTION
bool icr_stm32_motion_guard(uint32_t now)
{
    icr_tick(&runtime,now);
    if(rx_error) {
#if ICR_LITE
        rx_fault(now);
#else
        icr_fault(&runtime,ICR_TRANSPORT);
#endif
    }
#if STM32_OBSTACLE
    if(!obstacle_hw_guard(&runtime,now))return false;
#endif
    return runtime.authorized && !runtime.fault && runtime.state==ICR_RUNNING;
}
#endif
void icr_stm32_init(UART_HandleTypeDef *uart)
{
    port=uart;
    __HAL_RCC_GPIOD_CLK_ENABLE();inhibit();
    GPIO_InitTypeDef gpio={.Pin=GPIO_PIN_2,.Mode=GPIO_MODE_OUTPUT_PP,.Pull=GPIO_NOPULL,.Speed=GPIO_SPEED_FREQ_LOW};
    HAL_GPIO_Init(GPIOD,&gpio);inhibit();
    __HAL_RCC_GPIOE_CLK_ENABLE();gpio.Pin=GPIO_PIN_4;gpio.Mode=GPIO_MODE_INPUT;gpio.Pull=GPIO_PULLUP;
    HAL_GPIO_Init(GPIOE,&gpio);mb_reset(&recovery);
    MX_RNG_Init();uint32_t a=0,b=0;uint64_t seed=0;
    if(HAL_RNG_GenerateRandomNumber(&hrng,&a)==HAL_OK && HAL_RNG_GenerateRandomNumber(&hrng,&b)==HAL_OK)
        seed=((uint64_t)a<<32)|b;
    icr_init(&runtime,seed);
#if STM32_ICR_MOTION
    icr_motion_hw_init(&runtime);
#endif
    g_icr_stm32.build=g_icr_build;
#if ICR_LITE
    rx_hard_error=false;rx_repair_failed=false;
    if(HAL_UART_Receive_IT(port,&rx_byte,1)!=HAL_OK)mark_rx_error(true);
#else
    if(HAL_UART_Receive_IT(port,&rx_byte,1)!=HAL_OK) rx_error=true;
#endif
    last_step=HAL_GetTick();status_at=last_step-ICR_STATUS_MS;
}
void HAL_UART_RxCpltCallback(UART_HandleTypeDef *uart)
{
    if(uart!=port) return;
    if(port->ErrorCode!=HAL_UART_ERROR_NONE) {
#if ICR_LITE
        mark_rx_error((port->ErrorCode&~(HAL_UART_ERROR_PE|HAL_UART_ERROR_NE|HAL_UART_ERROR_FE|HAL_UART_ERROR_ORE))!=0);
#else
        rx_error=true;
#endif
        return;
    }
    uint16_t next=(uint16_t)((head+1u)&255u);
    if(next==tail) {
        ++g_icr_stm32.overflows;
#if ICR_LITE
        mark_rx_error(true);
#else
        rx_error=true;
#endif
        return;
    }
    ring[head]=(rx_entry_t){.at=HAL_GetTick(),.byte=rx_byte};__DMB();head=next;
    if(HAL_UART_Receive_IT(port,&rx_byte,1)!=HAL_OK) {
#if ICR_LITE
        mark_rx_error(true);
#else
        rx_error=true;
#endif
    }
}
void HAL_UART_ErrorCallback(UART_HandleTypeDef *uart)
{
    if(uart==port) {
        ++g_icr_stm32.uart_errors;
#if ICR_LITE
        uint32_t line_errors=HAL_UART_ERROR_PE|HAL_UART_ERROR_NE|HAL_UART_ERROR_FE|HAL_UART_ERROR_ORE;
        mark_rx_error(!port->ErrorCode || (port->ErrorCode&~line_errors)!=0);
#else
        rx_error=true;
#endif
    }
}
void HAL_UART_TxCpltCallback(UART_HandleTypeDef *uart) { if(uart==port) {tx_busy=false;VPD_DO(vpd_tx_done(HAL_GetTick()));} }
static void repair(void)
{
#if ICR_LITE
    rx_fault(HAL_GetTick());inhibit();
    if(rx_repair_failed)return; /* One bounded repair; failure needs explicit repair/reset. */
#else
    icr_fault(&runtime,ICR_TRANSPORT);inhibit();
#endif
    /* RX abort/rearm is main-only; TX status may finish independently. */
    HAL_NVIC_DisableIRQ(USART2_IRQn);
    HAL_StatusTypeDef aborted=HAL_UART_AbortReceive(port);
    /* F407 error flags need SR then DR even when RXNE=0. Abort alone does not
     * clear them. Discard this DR value and all queued/partial input before
     * re-arming; none of it may become an application command. */
    __HAL_UART_CLEAR_OREFLAG(port);
    uint32_t mask=lock();tail=head;rx_error=true;parser=(icr_parser_t){0};unlock(mask);
    bool restored=aborted==HAL_OK && HAL_UART_Receive_IT(port,&rx_byte,1)==HAL_OK;
    if(restored) {
        rx_error=false;
#if ICR_LITE
        rx_hard_error=false;
#endif
    }
#if ICR_LITE
    else {rx_repair_failed=true;rx_hard_error=true;icr_fault(&runtime,ICR_TRANSPORT);inhibit();}
#endif
    HAL_NVIC_EnableIRQ(USART2_IRQn);
}
static void frame_error(int result)
{
    uint32_t now=HAL_GetTick();
    ++g_icr_stm32.parse_errors;
    g_icr_stm32.parse_reason=0u-(uint32_t)result;g_icr_stm32.parse_ms=now;
    icr_frame_error(&runtime,result,now);inhibit();
}
#if STM32_OBSTACLE
bool icr_stm32_obstacle_reinitialize(void)
{return icr_motion_hw_obstacle_reinitialize(&runtime,HAL_GetTick());}
#endif
void icr_stm32_step(void)
{
#if ICR_HAND_INTERACTIVE_V2
    g_icr_stm32.service_gap=HAL_GetTick()-last_step;
    if(g_icr_stm32.service_gap>g_icr_stm32.service_gap_max)g_icr_stm32.service_gap_max=g_icr_stm32.service_gap;
#endif
    inhibit();
    VPD_DO(if(HAL_GetTick()-last_step>g_vpd_stm32.main_gap_max)g_vpd_stm32.main_gap_max=HAL_GetTick()-last_step);
    if((uint32_t)(HAL_GetTick()-last_step)>ICR_QUEUE_MS) {
#if ICR_LITE
#if ICR_HAND_INTERACTIVE_V2
        icr_comm_observe(&runtime,HAL_GetTick(),ICR_C_SERVICE);
#else
        icr_comm_interrupt(&runtime,HAL_GetTick());
#endif
        inhibit(); /* Retire output before flushing or any further work. */
        uint32_t mask=lock();tail=head;parser=(icr_parser_t){0};unlock(mask);
#else
        icr_fault(&runtime,ICR_TRANSPORT);
#endif
    }
    last_step=HAL_GetTick();icr_tick(&runtime,last_step);
    if(rx_error) repair();
    unsigned count=0;
#if ICR_HAND_INTERACTIVE_V2
    uint32_t rx_started=HAL_GetTick();
#endif
    for(;;++count) {
        /* Fixed work bound; partial frames retain their original timestamps.
         * Fast byte guards avoid repeating full Motion/Monitor/PI side effects.
         * The next ordinary service step continues the frame, never renews it. */
        if(count>=ICR_UART_SLICE)break;
        rx_entry_t entry;bool have;
        uint32_t mask=lock();have=tail!=head;
#if ICR_HAND_INTERACTIVE_V2
        uint32_t pending=(uint32_t)((head-tail)&255u);
#endif
        if(have) { entry=ring[tail];tail=(uint16_t)((tail+1u)&255u); }unlock(mask);
        if(!have) break;
#if ICR_HAND_INTERACTIVE_V2
        if(pending>g_icr_stm32.rx_pending_max)g_icr_stm32.rx_pending_max=pending;
#endif
#if ICR_HAND_INTERACTIVE_V2
        byte_guard();
#else
        icr_tick(&runtime,HAL_GetTick());inhibit();
#endif
        if(rx_error) {
#if ICR_LITE
            rx_fault(HAL_GetTick());
#else
            icr_fault(&runtime,ICR_TRANSPORT);
#endif
            inhibit();break;
        }
        uint32_t byte_age=HAL_GetTick()-entry.at;
#if ICR_HAND_INTERACTIVE_V2
        if(byte_age>g_icr_stm32.rx_oldest_age_max)g_icr_stm32.rx_oldest_age_max=byte_age;
#endif
        if(byte_age>ICR_QUEUE_MS) {
#if ICR_LITE
#if ICR_HAND_INTERACTIVE_V2
            if(!runtime.comm_incident){
                g_icr_stm32.rx_incident_depth=pending;
                g_icr_stm32.rx_incident_byte_at=entry.at;g_icr_stm32.rx_incident_at=HAL_GetTick();
            }
            icr_comm_observe(&runtime,HAL_GetTick(),ICR_C_RESIDENCE);
#else
            icr_comm_interrupt(&runtime,HAL_GetTick());
#endif
            parser=(icr_parser_t){0};
#else
            icr_fault(&runtime,ICR_TRANSPORT);
#endif
            inhibit();continue;
        }
        icr_packet_t p;int result=icr_parse(&parser,entry.byte,entry.at,&p);
        if(result<0) frame_error(result);
        if(result>0) {
            g_icr_stm32.last_packet=p;
#if ICR_HAND_INTERACTIVE_V2
            if(p.type==ICR_COMMAND && p.source==ICR_HAND){g_icr_stm32.last_hand=p;g_icr_stm32.last_hand_ms=HAL_GetTick();}
            if(p.type==ICR_STOP){g_icr_stm32.stop_source=p.source;g_icr_stm32.stop_at=HAL_GetTick();}
#endif
#if ICR_LITE
            if(p.type==ICR_MODE || p.type==ICR_VOICE_REQUEST){
                bool restrictive=p.type==ICR_MODE || p.flags==ICR_V_STOP || p.flags==ICR_V_CLOSE;
                if(!result_pending || restrictive){
                    bool stationary=false;
#if STM32_ICR_MOTION
                    stationary=icr_motion_hw_stationary();
#endif
#if STM32_ICR_MOTION
                    if(runtime.fault && p.type==ICR_MODE && p.command==ICR_HAND){
                        bool qualified=!rx_error && icr_motion_hw_recovery_stationary(HAL_GetTick());
                        result_packet=icr_recovery_mode_hand(&runtime,&p,qualified,HAL_GetTick());
                    }else
#endif
#if STM32_OBSTACLE
                    result_packet=obstacle_hw_voice(&runtime,&p,stationary,HAL_GetTick());
#else
                    result_packet=icr_voice_receive(&runtime,&p,stationary,HAL_GetTick());
#endif
                    result_pending=result_packet.type==ICR_RESULT;
                }
            }else
#endif
#if STM32_OBSTACLE
            (void)obstacle_hw_receive(&runtime,&p,HAL_GetTick());
#else
            (void)icr_receive(&runtime,&p,HAL_GetTick());
#endif
#if ICR_HAND_INTERACTIVE_V2
            inhibit(); /* Decoded STOP/state changes precede later bytes/control. */
#endif
        }
#if ICR_HAND_INTERACTIVE_V2
        byte_guard(); /* Also catch time/error transitions during decode. */
#else
        inhibit(); /* STOP/fault cannot wait for feedback or the rest of the slice. */
#endif
    }
#if ICR_HAND_INTERACTIVE_V2
    uint32_t rx_ms=HAL_GetTick()-rx_started;
    if(rx_ms>g_icr_stm32.rx_slice_ms_max)g_icr_stm32.rx_slice_ms_max=rx_ms;
    uint32_t rx_mask=lock();uint32_t left=(uint32_t)((head-tail)&255u);unlock(rx_mask);
    if(left>g_icr_stm32.rx_left_max)g_icr_stm32.rx_left_max=left;
#endif
    /* Expire against wall clock only when no already-timestamped bytes await.
     * This is a parser timeout check, never a condition for accepting frames. */
    uint32_t mask=lock();bool empty=head==tail;unlock(mask);
    if(empty) { int result=icr_expire(&parser,HAL_GetTick());if(result<0) frame_error(result); }
    #if STM32_ICR_MOTION
#if ICR_HAND_INTERACTIVE_V2
    uint32_t feedback_started=HAL_GetTick();
#endif
    icr_motion_hw_step(&runtime,HAL_GetTick());
#if ICR_HAND_INTERACTIVE_V2
    uint32_t feedback_ms=HAL_GetTick()-feedback_started;
    if(feedback_ms>g_icr_stm32.feedback_ms_max)g_icr_stm32.feedback_ms_max=feedback_ms;
#endif
#endif
    mb_event_t edge=mb_poll(&recovery,HAL_GPIO_ReadPin(GPIOE,GPIO_PIN_4)==GPIO_PIN_SET,HAL_GetTick());
    #if STM32_ICR_MOTION
    if(icr_motion_hw_recover(&runtime,edge.pressed,!rx_error,HAL_GetTick())) ++g_icr_stm32.recoveries;
#else
    if(icr_recover(&runtime,edge.pressed,!rx_error,HAL_GetTick())) ++g_icr_stm32.recoveries;
#endif
    icr_tick(&runtime,HAL_GetTick());
    if(rx_error) {
#if ICR_LITE
        rx_fault(HAL_GetTick());
#else
        icr_fault(&runtime,ICR_TRANSPORT);
#endif
    }
    inhibit(); /* Final restriction before STATUS; B1 remains permanently inhibited. */
#if ICR_LITE
    if(!tx_busy && result_pending){
        result_packet.session=runtime.session;result_packet.beacon=HAL_GetTick();
        result_packet.command=runtime.selected;result_packet.state=runtime.state;
        if((result_packet.flags==ICR_R_ACCEPTED || result_packet.flags==ICR_R_CONTINUING ||
            result_packet.flags==ICR_R_AUTHORIZED) &&
           (runtime.fault ||
            (result_packet.flags==ICR_R_AUTHORIZED?
                (runtime.state!=ICR_READY || !runtime.released || runtime.selected!=ICR_VOICE ||
                 runtime.voice!=result_packet.hand):!runtime.authorized)))
            result_packet.flags=runtime.fault?ICR_R_FAULT:ICR_R_REVOKED;
        size_t n=icr_frame(&result_packet,tx_frame);result_pending=false;
        if(n){tx_busy=true;
            VPD_DO(vpd_tx_begin(ICR_RESULT,result_packet.beacon,HAL_GetTick()));
            HAL_StatusTypeDef sent=HAL_UART_Transmit_IT(port,tx_frame,(uint16_t)n);
            VPD_DO(vpd_tx_return(sent,ICR_RESULT));
            if(sent!=HAL_OK){
                tx_busy=false;icr_fault(&runtime,ICR_TRANSPORT);inhibit();
            }
        }
    }
#endif
    if(!tx_busy && (uint32_t)(HAL_GetTick()-status_at)>=ICR_STATUS_MS) {
        icr_packet_t status=icr_status(&runtime,HAL_GetTick());size_t n=icr_frame(&status,tx_frame);
        if(n) {
            tx_busy=true;
            VPD_DO(vpd_tx_begin(ICR_STATUS,status.beacon,HAL_GetTick()));
            HAL_StatusTypeDef sent=HAL_UART_Transmit_IT(port,tx_frame,(uint16_t)n);
            VPD_DO(vpd_tx_return(sent,ICR_STATUS));
            if(sent!=HAL_OK) { tx_busy=false;icr_fault(&runtime,ICR_TRANSPORT);inhibit(); }
        }
        status_at=HAL_GetTick();
    }
    VPD_DO(g_vpd_stm32.tick=HAL_GetTick();g_vpd_stm32.busy_age=tx_busy?HAL_GetTick()-g_vpd_stm32.tx_since:0;
        g_vpd_stm32.mode=runtime.selected;g_vpd_stm32.state=runtime.state;g_vpd_stm32.fault=runtime.fault;
        g_vpd_stm32.starts=runtime.starts;g_vpd_stm32.uart_errors=g_icr_stm32.uart_errors;
        g_vpd_stm32.session_lo=(uint32_t)runtime.session;g_vpd_stm32.session_hi=(uint32_t)(runtime.session>>32));
    ++g_icr_stm32.publication;__DMB();
    g_icr_stm32.runtime=runtime;g_icr_stm32.tick=HAL_GetTick();++g_icr_stm32.loops;
    g_icr_stm32.rx_bytes+=count;if(count>g_icr_stm32.max_slice) g_icr_stm32.max_slice=count;
    __DMB();++g_icr_stm32.publication;
#if STM32_ICR_MOTION
#if ICR_HAND_INTERACTIVE_V2
    uint32_t publish_started=HAL_GetTick();
#endif
    icr_motion_hw_publish((const icr_stm32_status_t *)&g_icr_stm32);
#if ICR_HAND_INTERACTIVE_V2
    uint32_t publish_ms=HAL_GetTick()-publish_started;
    if(publish_ms>g_icr_stm32.publish_ms_max)g_icr_stm32.publish_ms_max=publish_ms;
#endif
#endif
}

void icr_stm32_fatal(void)
{
#if STM32_ICR_MOTION
    icr_motion_hw_fatal(&runtime);
#endif
    __HAL_RCC_GPIOD_CLK_ENABLE();inhibit();
    GPIO_InitTypeDef gpio={.Pin=GPIO_PIN_2,.Mode=GPIO_MODE_OUTPUT_PP,.Pull=GPIO_NOPULL,.Speed=GPIO_SPEED_FREQ_LOW};
    HAL_GPIO_Init(GPIOD,&gpio);inhibit();icr_fault(&runtime,ICR_TRANSPORT);
}
