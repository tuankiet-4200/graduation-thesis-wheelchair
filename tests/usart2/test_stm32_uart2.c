#include "stm32_uart2.h"
#include "stm32_app.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned long checks;
#define CHECK(x) do { ++checks; if (!(x)) { \
    fprintf(stderr,"FAIL %s:%d: %s\n",__FILE__,__LINE__,#x); exit(EXIT_FAILURE); \
} } while (0)

USART_TypeDef fake_usart2;
static UART_HandleTypeDef uart;
static uint32_t clock_ms, primask, pending_irq, starts, arms, aborts, resets, inits;
static bool irq_enabled=true, inject_at_unlock, defer_abort;
static uint8_t *rx_storage;
static const uint8_t *tx_storage;
static size_t tx_size;
static HAL_StatusTypeDef arm_result=HAL_OK;

uint32_t __get_PRIMASK(void) { return primask; }
void __disable_irq(void) { primask=1; }
void __DMB(void) { }
void __set_PRIMASK(uint32_t key)
{
    primask=key;
    /* Exercise an RX interrupt immediately after the first HAL arm, before
     * stm32_uart2_init returns, matching the real interrupt-enable boundary. */
    if(key==0 && inject_at_unlock && rx_storage!=NULL) {
        inject_at_unlock=false;
        *rx_storage=0; rx_storage=NULL;
        stm32_uart2_irq_begin(); HAL_UART_RxCpltCallback(&uart); stm32_uart2_irq_end();
    }
}
uint32_t HAL_GetTick(void) { return clock_ms; }
uint32_t NVIC_GetPendingIRQ(int irq) { CHECK(irq==USART2_IRQn); return pending_irq; }
void HAL_NVIC_DisableIRQ(int irq) { CHECK(irq==USART2_IRQn); irq_enabled=false; }
void HAL_NVIC_EnableIRQ(int irq) { CHECK(irq==USART2_IRQn); irq_enabled=true; }
void HAL_NVIC_ClearPendingIRQ(int irq) { CHECK(irq==USART2_IRQn && primask==0); pending_irq=0; }
void fake_force_reset(void)
{
    CHECK(primask==0 && !irq_enabled && rx_storage==NULL && tx_storage==NULL);
    ++resets; fake_usart2.SR=0;
}
void fake_release_reset(void) { CHECK(primask==0 && !irq_enabled); }
HAL_StatusTypeDef HAL_UART_Init(UART_HandleTypeDef *h)
{
    CHECK(h==&uart && primask==0 && !irq_enabled && resets>inits);
    ++inits; h->ErrorCode=HAL_UART_ERROR_NONE; return HAL_OK;
}
HAL_StatusTypeDef HAL_UART_Transmit_IT(UART_HandleTypeDef *h,const uint8_t *p,uint16_t n)
{
    CHECK(h==&uart && primask==1 && irq_enabled && n>0 && n<=PROTO_UART_MAX);
    CHECK(tx_storage==NULL); ++starts; tx_storage=p; tx_size=n; return HAL_OK;
}
HAL_StatusTypeDef HAL_UART_Receive_IT(UART_HandleTypeDef *h,uint8_t *p,uint16_t n)
{
    CHECK(h==&uart && n==1 && rx_storage==NULL);
    ++arms;
    if(arm_result!=HAL_OK) return arm_result;
    rx_storage=p; h->ErrorCode=HAL_UART_ERROR_NONE; return HAL_OK;
}
HAL_StatusTypeDef HAL_UART_Abort_IT(UART_HandleTypeDef *h)
{
    CHECK(h==&uart && primask==0 && !irq_enabled); ++aborts;
    if(!defer_abort) {
        tx_storage=NULL; rx_storage=NULL;
        HAL_UART_AbortCpltCallback(h); /* Synchronous no-DMA HAL 1.8.5 path. */
    }
    return HAL_OK;
}

static void safe(void)
{
    CHECK(g_stm32_app_status.state==SF_FAULT_LATCHED);
    CHECK(g_stm32_app_status.reason==SAFE_RNG && g_stm32_app_status.epoch==0);
    CHECK(g_stm32_app_status.reserved_grants==0 && g_stm32_app_status.armed==0);
    CHECK(g_stm32_app_status.motor_enabled==0);
    CHECK(g_stm32_app_status.left_setpoint==0 && g_stm32_app_status.right_setpoint==0);
}
static void step(uint32_t at)
{
    clock_ms=at; stm32_app_step(at); stm32_uart2_step(at); CHECK(primask==0); safe();
}
static void receive(uint8_t byte)
{
    CHECK(irq_enabled && primask==0 && rx_storage!=NULL);
    *rx_storage=byte; rx_storage=NULL;
    stm32_uart2_irq_begin(); HAL_UART_RxCpltCallback(&uart); stm32_uart2_irq_end();
}
static void tc(void)
{
    CHECK(irq_enabled && tx_storage!=NULL);
    tx_storage=NULL; /* HAL no longer reads it after true TC. */
    stm32_uart2_irq_begin(); HAL_UART_TxCpltCallback(&uart); stm32_uart2_irq_end();
}
static void start_run(uint32_t at)
{
    g_usart2_loopback_command=LB_START_KEY; step(at); step(at+1u);
    CHECK(g_usart2_status.loopback_state==LB_RUNNING && tx_storage!=NULL);
}

static void runtime_step(uint32_t at)
{
    clock_ms=at;
    if(at%5u==0) stm32_app_runtime_tick(at,0);
    stm32_uart2_step(at);
    CHECK(primask==0 && g_stm32_app_status.state==SF_FAULT_LATCHED);
    CHECK(g_stm32_app_status.motor_enabled==0 && g_stm32_app_status.armed==0);
    CHECK(g_stm32_app_status.left_setpoint==0 && g_stm32_app_status.right_setpoint==0);
    CHECK((g_stm32_app_status.active_faults&36u)==36u);
    CHECK(g_stm32_app_status.motor_output_inhibited==1 && g_stm32_app_status.decision_motion_permit==0);
}
static void runtime_packet(proto_packet_t p)
{
    uint8_t b[PROTO_UART_MAX]; size_t n;
    CHECK(proto_uart_encode(&p,b,sizeof b,&n)==PROTO_OK);
    for(size_t i=0;i<n;++i) receive(b[i]);
}
static int runtime_binding(void)
{
    stm32_app_init(0);
    sf_result_t boot;
    CHECK(stm32_app_runtime_seed(UINT64_C(0x1122334455667788),0,&boot)==SF_OK);
    CHECK(boot==SF_NOT_READY);
    uart=(UART_HandleTypeDef){.Instance=USART2,
        .Init={115200,UART_WORDLENGTH_8B,UART_STOPBITS_1,UART_PARITY_NONE,UART_MODE_TX_RX,UART_HWCONTROL_NONE}};
    stm32_uart2_init(&uart);
    for(uint32_t t=0;t<=200;++t) runtime_step(t);
    CHECK(starts==0 && g_stm32_grant_status.offers==0);
    proto_packet_t hello={.version=1,.type=PROTO_BRIDGE_HELLO,.source=PROTO_BRIDGE};
    hello.body.hello.bridge_boot_id=UINT64_C(0x1112131415161718);
    clock_ms=201; runtime_packet(hello); runtime_step(201);
    CHECK(g_stm32_grant_status.queued==1 && starts==0);
    runtime_step(202); CHECK(starts==1 && tx_size==30 && tx_storage!=NULL);
    uint8_t copy[PROTO_UART_MAX]; size_t n=tx_size; memcpy(copy,tx_storage,n);
    clock_ms=204;
    for(size_t i=0;i<n;++i) receive(copy[i]);
    tc(); runtime_step(205);
    CHECK(g_stm32_grant_status.completions==1 && g_usart2_status.counters.rx_rejected==1);
    CHECK(g_stm32_grant_status.rx_hello==1 && g_stm32_grant_status.reports_staged==0);
    proto_packet_t r={.version=1,.type=PROTO_REPORT,.source=PROTO_GESTURE,
        .epoch=UINT64_C(0x1122334455667789),.seq=0};
    r.body.report.tx_boot_id=UINT64_C(0x2122232425262728);
    clock_ms=206; runtime_packet(r); runtime_step(206);
    CHECK(g_stm32_grant_status.reports_staged==1 && g_stm32_grant_status.batches_discarded==1);
    CHECK(g_stm32_grant_status.rx_at_ms==206);
    proto_packet_t stop={.version=1,.type=PROTO_STOP_REQUEST,.source=PROTO_GESTURE};
    clock_ms=207; runtime_packet(stop);
    r.body.report.command_id=PROTO_FORWARD; r.body.report.flags=PROTO_ENABLE_HELD;
    runtime_packet(r); runtime_step(207);
    CHECK(g_stm32_grant_status.rx_stop==1 && g_stm32_grant_status.reports_rejected==1);
    clock_ms=208; uart.ErrorCode=HAL_UART_ERROR_ORE; fake_usart2.SR=USART_SR_ORE;
    stm32_uart2_irq_begin(); HAL_UART_ErrorCallback(&uart); stm32_uart2_irq_end(); runtime_step(208);
    CHECK(aborts==1 && resets==1 && g_stm32_grant_status.recovery_sessions==1);
    CHECK(g_stm32_grant_status.hello_seen==0 && g_stm32_app_status.epoch==UINT64_C(0x112233445566778a));
    clock_ms=209; runtime_packet(hello);
    for(uint32_t t=209;t<=224;++t) runtime_step(t);
    CHECK(starts==2 && g_stm32_grant_status.last_transfer_id==2);
    HAL_UART_TxCpltCallback(&uart); /* No IRQ token: cannot retire active TX. */
    CHECK(tx_storage!=NULL); clock_ms=225; tc(); runtime_step(225);
    CHECK(g_stm32_grant_status.completions==2 && g_stm32_grant_status.guard_violations==0);
    printf("RESULT: 1 M3.3B HAL/runtime routing scenario passed, 0 failed, %lu checks\n",checks);
    return EXIT_SUCCESS;
}

int main(int argc,char **argv)
{
    if(argc==2 && strcmp(argv[1],"--grant-runtime")==0) return runtime_binding();
    puts("M3.2B HAL binding: actual binding + fake HAL, NOT board/HAL driver execution");
    stm32_app_init(0); safe();
    uart=(UART_HandleTypeDef){.Instance=USART2,
        .Init={115200,UART_WORDLENGTH_8B,UART_STOPBITS_1,UART_PARITY_NONE,UART_MODE_TX_RX,UART_HWCONTROL_NONE}};
    stm32_uart2_init(NULL); CHECK(g_usart2_status.initialized==0);
    uart.Init.BaudRate=9600; stm32_uart2_init(&uart); CHECK(g_usart2_status.initialized==0);
    uart.Init.BaudRate=115200; uart.hdmatx=&uart; stm32_uart2_init(&uart);
    CHECK(g_usart2_status.initialized==0); uart.hdmatx=NULL;
    inject_at_unlock=true; stm32_uart2_init(&uart);
    CHECK(g_usart2_status.initialized==1 && g_usart2_status.ready==1);
    CHECK(g_usart2_status.counters.rx_bytes==1 && arms==2 && rx_storage!=NULL);
    for(uint32_t now=0;now<200;++now) step(now);
    CHECK(starts==0 && g_usart2_status.loopback_state==LB_IDLE);
    puts("PASS configuration guard, RX at init unlock, default disabled, safe boot");

    start_run(200);
    uint32_t seen=0;
    for(uint32_t now=202;now<280 && g_usart2_status.loopback_state==LB_RUNNING;++now) {
        clock_ms=now;
        if(tx_storage!=NULL && seen!=starts) {
            /* Untagged callbacks outside bracketed USART2 IRQ cannot complete TX. */
            uint32_t before=g_usart2_status.counters.tx_tc;
            HAL_UART_TxCpltCallback(&uart); step(now);
            CHECK(g_usart2_status.counters.tx_tc==before && tx_storage!=NULL);
            uint8_t copy[PROTO_UART_MAX]; size_t n=tx_size;
            memcpy(copy,tx_storage,n);
            for(size_t i=0;i<n;++i) receive(copy[i]);
            tc(); seen=starts;
        }
        step(now);
    }
    CHECK(g_usart2_status.loopback_state==LB_PASS && g_usart2_status.loopback_error==LB_ERROR_NONE);
    CHECK(g_usart2_status.loopback_verified==6 && g_usart2_status.loopback_mask==63);
    CHECK(g_usart2_status.loopback_tx_start==6 && g_usart2_status.loopback_tx_tc==6);
    CHECK(g_usart2_status.loopback_rx_bytes==173 && g_usart2_status.counters.stale_callbacks==6);
    CHECK(aborts==0 && resets==0);
    puts("PASS six vectors through actual binding, IRQ ownership, untagged callback rejection, M2 stays SAFE_RNG");

    start_run(300); uint32_t arms_before=arms;
    CHECK(rx_storage!=NULL); *rx_storage=0x42; rx_storage=NULL;
    uart.ErrorCode=HAL_UART_ERROR_ORE; fake_usart2.SR=USART_SR_ORE; pending_irq=1;
    stm32_uart2_irq_begin(); HAL_UART_RxCpltCallback(&uart);
    CHECK(arms==arms_before && uart.ErrorCode==HAL_UART_ERROR_ORE);
    HAL_UART_ErrorCallback(&uart); stm32_uart2_irq_end();
    step(302);
    CHECK(g_usart2_status.ready==1 && g_usart2_status.counters.hal_errors>=1);
    CHECK(aborts==1 && resets==1 && inits==1 && irq_enabled && pending_irq==0);
    CHECK(g_usart2_status.loopback_state==LB_FAIL && g_usart2_status.counters.tx_fail==1);
    step(303);
    CHECK((g_usart2_status.counters.faults_latched & UT_FAULT_RX_HW)!=0);
    puts("PASS error-before-RX-callback preserves ErrorCode, abort/reset/clear IRQ precedes RX restart");

    start_run(400);
    g_usart2_loopback_command=LB_CANCEL_KEY; step(402);
    CHECK(g_usart2_status.loopback_state==LB_FAIL && g_usart2_status.loopback_error==LB_ERROR_CANCEL);
    CHECK(aborts==2 && resets==2 && tx_storage==NULL); step(403);
    arms_before=arms; arm_result=HAL_BUSY; receive(0); arm_result=HAL_OK;
    CHECK(arms==arms_before+1); step(404);
    CHECK(g_usart2_status.counters.rx_arm_errors==1 && g_usart2_status.ready==1);
    CHECK(aborts==3 && resets==3);
    puts("PASS cancel retires TX, HAL RX rearm BUSY forces recovery, sticky fault does not clear Safety");

    start_run(500); uint8_t saved[PROTO_UART_MAX]; size_t n=tx_size;
    memcpy(saved,tx_storage,n); defer_abort=true;
    step(510); CHECK(g_usart2_status.ready==1); /* Start at 501; age 9. */
    step(511); CHECK(g_usart2_status.ready==0 && !irq_enabled);
    CHECK(tx_storage!=NULL && memcmp(tx_storage,saved,n)==0 && resets==3);
    step(520); CHECK(g_usart2_status.offline==0);
    step(521); CHECK(g_usart2_status.offline==1 && resets==3);
    CHECK(tx_storage!=NULL && memcmp(tx_storage,saved,n)==0);
    HAL_UART_TxCpltCallback(&uart); step(522);
    CHECK(g_usart2_status.offline==1 && g_usart2_status.tx_state==UT_TX_QUARANTINED);
    puts("PASS missing abort completion quarantines stable TX and goes offline; no late resurrection");
    printf("RESULT: 5 binding scenarios passed, 0 failed, %lu checks\n",checks);
    return EXIT_SUCCESS;
}
