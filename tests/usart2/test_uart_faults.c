#include "stm32_uart2.h"
#include "stm32_app.h"
#include "../protocol/reference_vectors.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned scenarios;
static unsigned long checks;
#define CHECK(x) do { ++checks; if(!(x)) { fprintf(stderr,"FAIL %s:%d: %s\n",__FILE__,__LINE__,#x); exit(1); } } while(0)
USART_TypeDef fake_usart2;
static UART_HandleTypeDef uart;
static uint32_t clock_ms, primask, pending, starts, aborts, resets, init_calls;
static bool irq=true, inside_irq, defer_abort, fail_abort, fail_init;
static uint32_t abort_ticks=1;
static bool drop_echo, stale_echo;
static uint8_t old_frame[PROTO_UART_MAX];
static size_t old_length;
static uint8_t *rx;
static const uint8_t *tx;
static uint8_t saved[PROTO_UART_MAX], dr;
static size_t tx_length, tx_cursor;

uint32_t __get_PRIMASK(void) { return primask; }
void __disable_irq(void) { primask=1; }
void __set_PRIMASK(uint32_t key) { primask=key; }
void __DMB(void) { }
uint32_t HAL_GetTick(void) { return clock_ms; }
uint32_t NVIC_GetPendingIRQ(int n) { CHECK(n==USART2_IRQn); return pending; }
void HAL_NVIC_DisableIRQ(int n) { CHECK(n==USART2_IRQn); irq=false; }
void HAL_NVIC_EnableIRQ(int n)
{
    CHECK(n==USART2_IRQn && rx!=NULL && (primask==1 || inside_irq)); irq=true;
}
void HAL_NVIC_ClearPendingIRQ(int n) { CHECK(n==USART2_IRQn && !irq && primask==0); pending=0; }
void fake_force_reset(void) { CHECK(!irq && primask==0 && tx==NULL && rx==NULL); ++resets; fake_usart2.SR=0; }
void fake_release_reset(void) { CHECK(!irq && primask==0); }
HAL_StatusTypeDef HAL_UART_Init(UART_HandleTypeDef *h)
{
    CHECK(h==&uart && !irq && primask==0); ++init_calls;
    if(fail_init) return HAL_ERROR;
    h->ErrorCode=0; return HAL_OK;
}
HAL_StatusTypeDef HAL_UART_Transmit_IT(UART_HandleTypeDef *h,const uint8_t *p,uint16_t n)
{
    CHECK(h==&uart && primask==1 && tx==NULL && n>0 && n<=sizeof saved);
    tx=p; tx_length=n; tx_cursor=0; memcpy(saved,p,n); ++starts; return HAL_OK;
}
HAL_StatusTypeDef HAL_UART_Receive_IT(UART_HandleTypeDef *h,uint8_t *p,uint16_t n)
{
    CHECK(h==&uart && rx==NULL && n==1 && (primask==1 || inside_irq));
    rx=p; h->ErrorCode=0; return HAL_OK;
}
HAL_StatusTypeDef HAL_UART_Abort_IT(UART_HandleTypeDef *h)
{
    CHECK(h==&uart && !irq && primask==0); ++aborts;
    if(tx!=NULL) CHECK(memcmp(tx,saved,tx_length)==0);
    clock_ms+=abort_ticks; /* Fake SysTick progresses only while unmasked. */
    if(fail_abort) return HAL_ERROR;
    if(!defer_abort) { tx=NULL; rx=NULL; h->ErrorCode=0; HAL_UART_AbortCpltCallback(h); }
    return HAL_OK;
}
static void begin(void) { CHECK(primask==0); inside_irq=true; stm32_uart2_irq_begin(); }
static void end(void) { stm32_uart2_irq_end(); inside_irq=false; }
static void deliver_pending_rx(void)
{
    if(!irq || rx==NULL || (fake_usart2.SR&USART_SR_RXNE)==0) return;
    uint32_t error=fake_usart2.SR&(USART_SR_PE|USART_SR_FE|USART_SR_NE|USART_SR_ORE);
    *rx=dr; rx=NULL; fake_usart2.SR=0; pending=0; uart.ErrorCode=error;
    begin(); HAL_UART_RxCpltCallback(&uart);
    if(error!=0) { CHECK(uart.ErrorCode==error && rx==NULL); HAL_UART_ErrorCallback(&uart); }
    end();
}
static void pump(void)
{
    deliver_pending_rx();
    /* Deterministic approximate wire: ten bytes/tick. No physical timing claim. */
    for(unsigned i=0;i<10 && irq && tx!=NULL;++i) {
        CHECK(memcmp(tx,saved,tx_length)==0);
        uint8_t byte=tx[tx_cursor];
        if(stale_echo && g_usart2_fault_status.phase==UFI_PROBE_WAIT) {
            CHECK(tx_length==old_length); byte=old_frame[tx_cursor];
        }
        ++tx_cursor;
        if(!drop_echo) {
        if((fake_usart2.SR&USART_SR_RXNE)!=0) fake_usart2.SR|=USART_SR_ORE;
        else dr=byte;
        fake_usart2.SR|=USART_SR_RXNE;
        if(rx!=NULL) pending=1;
        deliver_pending_rx();
        }
        if(tx_cursor==tx_length && irq) {
            tx=NULL; begin(); HAL_UART_TxCpltCallback(&uart); end();
        }
    }
}
static void safe(void)
{
    CHECK(primask==0 && !inside_irq);
    CHECK(g_stm32_app_status.state==SF_FAULT_LATCHED && g_stm32_app_status.reason==SAFE_RNG);
    CHECK(g_stm32_app_status.epoch==0 && g_stm32_app_status.reserved_grants==0);
    CHECK(g_stm32_app_status.armed==0 && g_stm32_app_status.motor_enabled==0);
    CHECK(g_stm32_app_status.left_setpoint==0 && g_stm32_app_status.right_setpoint==0);
}
static void step(void)
{
    stm32_app_step(clock_ms); stm32_uart2_step(clock_ms); pump(); safe(); ++clock_ms;
}
static void run_case(unsigned id)
{
    uint32_t before=g_usart2_fault_status.run;
    g_usart2_fault_command=UFI_KEY_BASE+id; step();
    CHECK(g_usart2_fault_status.run==before+1 && g_usart2_fault_status.state==UFI_RUNNING);
    for(unsigned i=0;i<1500 && g_usart2_fault_status.state==UFI_RUNNING;++i) step();
    if(g_usart2_fault_status.state!=UFI_PASS) {
        fprintf(stderr,"case=%u phase=%u error=%u rx=%u reject=%u start=%u tc=%u fail=%u recovery=%u clock=%u\n",
            id,(unsigned)g_usart2_fault_status.phase,(unsigned)g_usart2_fault_status.error,
            g_usart2_fault_status.delta.rx_packets,g_usart2_fault_status.delta.rx_rejected,
            g_usart2_fault_status.delta.tx_start,g_usart2_fault_status.delta.tx_tc,
            g_usart2_fault_status.delta.tx_fail,g_usart2_fault_status.delta.recoveries,clock_ms);
    }
    CHECK(g_usart2_fault_status.state==UFI_PASS && g_usart2_fault_status.error==UFI_OK);
    CHECK(g_usart2_fault_status.unexpected_packets==0 && g_usart2_test_diag.safe_failures==0);
    CHECK(g_usart2_status.ready==1 && g_usart2_status.offline==0);
    ++scenarios;
}
static void external_error(uint32_t error)
{
    CHECK(rx!=NULL && irq); *rx=0x55; rx=NULL; uart.ErrorCode=error;
    begin(); HAL_UART_RxCpltCallback(&uart);
    CHECK(rx==NULL && uart.ErrorCode==error);
    HAL_UART_ErrorCallback(&uart); end();
}
int main(int argc, char **argv)
{
    puts("M3.2C: production binding/runner + deterministic fake HAL peripheral model; NOT board measurements");
    uart=(UART_HandleTypeDef){.Instance=USART2,.Init={115200,0,0,0,UART_MODE_TX_RX,0}};
    stm32_app_init(0); stm32_uart2_init(&uart); step();
    if(argc==2) {
        if(strcmp(argv[1],"--runtime-guard")==0) {
            sf_result_t boot;
            CHECK(stm32_app_runtime_seed(UINT64_C(0x8877665511223344),clock_ms,&boot)==SF_OK);
            g_usart2_fault_command=UFI_KEY_BASE+UFI_ORE; stm32_uart2_step(clock_ms);
            g_usart2_loopback_command=LB_START_KEY; stm32_uart2_step(clock_ms);
            CHECK(g_usart2_test_diag.commands_rejected==1 && g_usart2_status.loopback_commands_rejected==1);
            CHECK(g_usart2_fault_status.state==UFI_IDLE && starts==0 && aborts==0);
            CHECK((g_stm32_app_status.active_faults&SF_FAULT_TRANSPORT)!=0 && g_stm32_app_status.motor_enabled==0);
            printf("RESULT: 1 runtime/UART isolation scenario passed, 0 failed, %lu checks\n",checks);
            return 0;
        }
        bool no_abort=strcmp(argv[1],"--abort-fail")==0;
        bool no_init=strcmp(argv[1],"--init-fail")==0;
        bool delayed=strcmp(argv[1],"--abort-defer")==0;
        drop_echo=strcmp(argv[1],"--drop-echo")==0;
        stale_echo=strcmp(argv[1],"--stale-probe")==0;
        CHECK(no_abort || no_init || delayed || drop_echo || stale_echo);
        fail_abort=no_abort; fail_init=no_init; defer_abort=delayed;
        if(stale_echo) {
            const char *hex=reference_vectors[0].uart;
            while(*hex) {
                char *next; unsigned long value=strtoul(hex,&next,16);
                CHECK(next!=hex && value<=255 && old_length<sizeof old_frame);
                old_frame[old_length++]=(uint8_t)value; hex=next;
                while(*hex==' ') ++hex;
            }
        }
        g_usart2_fault_command=UFI_KEY_BASE+(drop_echo||stale_echo?UFI_SYNTHETIC_ERROR:UFI_ABORT_ACTIVE);
        step();
        for(unsigned i=0;i<300 && g_usart2_fault_status.state==UFI_RUNNING;++i) step();
        CHECK(g_usart2_fault_status.state==UFI_FAIL);
        if(no_abort || no_init || delayed) {
            CHECK(g_usart2_fault_status.error==UFI_ERROR_OFFLINE);
            CHECK(g_usart2_status.offline==1 && g_usart2_status.ready==0 && !irq);
            CHECK(g_usart2_status.tx_state==UT_TX_QUARANTINED);
            CHECK(g_usart2_status.counters.recovery_failures==1 && aborts==1);
            if(no_abort || delayed) CHECK(tx!=NULL && memcmp(tx,saved,tx_length)==0 && resets==0);
            HAL_UART_TxCpltCallback(&uart); step();
            CHECK(g_usart2_status.offline==1 && g_usart2_status.counters.tx_tc==0);
        } else if(drop_echo) CHECK(g_usart2_fault_status.error==UFI_ERROR_TIMEOUT);
        else CHECK(g_usart2_fault_status.error==UFI_ERROR_PACKET && g_usart2_fault_status.unexpected_packets==1);
        CHECK(g_usart2_test_diag.safe_failures==0 && g_usart2_test_diag.quiesce_mask_violations==0);
        printf("PASS negative %s: diagnostic FAIL as expected, safe hold retained\n",argv[1]);
        printf("RESULT: 1 negative fault scenario passed, 0 failed, %lu checks\n",checks);
        return 0;
    }
    for(unsigned id=UFI_CRC;id<=UFI_ORE;++id) {
        run_case(id);
        ufi_status_t s=g_usart2_fault_status;
        if(id<=UFI_MISSING_DELIMITER) {
            static const proto_status_t errors[]={PROTO_OK,PROTO_ERR_CRC,PROTO_ERR_COBS,PROTO_ERR_LENGTH,
                PROTO_ERR_SCHEMA,PROTO_ERR_GAP,PROTO_ERR_GAP};
            CHECK(s.cycles_verified==1 && s.delta.rx_packets==1 && s.delta.rx_rejected==1);
            CHECK(s.delta.tx_start==2 && s.delta.tx_tc==2 && s.delta.tx_fail==0 && s.delta.recoveries==0);
            CHECK(s.last_rejection==errors[id] && s.generation_after==s.generation_before);
        } else if(id==UFI_RING_OVERFLOW) {
            CHECK(s.delta.rx_bytes==285 && s.delta.rx_overflow==1 && s.delta.rx_packets==1);
            CHECK(s.delta.tx_start==10 && s.delta.tx_tc==9 && s.delta.tx_fail==1 && s.delta.recoveries==1);
        } else if(id==UFI_TX_START_FAIL) {
            CHECK(s.synthetic_start_failures==1 && s.delta.tx_start==1 && s.delta.tx_tc==1 && s.delta.tx_fail==1);
        } else if(id==UFI_TX_TIMEOUT || id==UFI_ABORT_ACTIVE) {
            CHECK(s.delta.tx_start==2 && s.delta.tx_tc==1 && s.delta.tx_fail==1 && s.delta.stale_callbacks==1);
        } else if(id==UFI_REPEAT) {
            CHECK(s.cycles_verified==8 && s.delta.rx_packets==8 && s.delta.rx_bytes==464);
            CHECK(s.delta.tx_start==16 && s.delta.tx_tc==16 && s.delta.recoveries==8 && s.delta.stale_callbacks==8);
            CHECK(s.generation_after-s.generation_before==8);
        } else if(id==UFI_SYNTHETIC_ERROR) {
            CHECK(s.synthetic_stream_faults==1 && s.delta.rx_packets==1 && s.delta.recoveries==1);
        } else {
            CHECK(id==UFI_ORE && s.delta.hal_errors!=0 && (s.delta.last_hal_error&HAL_UART_ERROR_ORE)!=0);
        }
        if(id!=UFI_ORE) CHECK(s.delta.hal_errors==0);
        printf("TRACE case=%u PASS cycles=%u RX=%u rejected=%u START/TC/FAIL=%u/%u/%u recoveries=%u late=%u\n",
            id,s.cycles_verified,s.delta.rx_packets,s.delta.rx_rejected,s.delta.tx_start,s.delta.tx_tc,
            s.delta.tx_fail,s.delta.recoveries,s.delta.stale_callbacks);
    }
    /* Every real binding error path is exercised with a fake HAL source, kept
     * separate from firmware's synthetic recovery request. */
    for(uint32_t error=1;error<=8;error*=2) {
        uint32_t old=g_usart2_status.counters.recoveries;
        external_error(error); step(); step();
        CHECK(g_usart2_status.counters.recoveries==old+1 && g_usart2_status.ready==1);
    }
    ++scenarios; puts("PASS fake HAL PE/FE/NE/ORE, no rearm clearing ErrorCode, IRQ exclusion during unmasked HAL");
    /* Re-run after many recoveries: no stale ring/event data may satisfy probe. */
    run_case(UFI_REPEAT);
    uint32_t rejected=g_usart2_test_diag.commands_rejected;
    g_usart2_fault_command=UFI_KEY_BASE; step(); CHECK(g_usart2_test_diag.commands_rejected==rejected+1);
    g_usart2_fault_command=UFI_KEY_BASE+UFI_CRC; step();
    g_usart2_loopback_command=LB_START_KEY; step(); CHECK(g_usart2_status.loopback_commands_rejected==1);
    g_usart2_fault_command=UFI_CANCEL_KEY; step(); step();
    CHECK(g_usart2_fault_status.state==UFI_FAIL && g_usart2_fault_status.error==UFI_ERROR_CANCEL);
    ++scenarios; puts("PASS command guards/cancel and repeated-run isolation");
    /* HAL call takes the whole 10ms budget despite returning success: core must
     * use live clock, not the older poll timestamp, and leave port offline. */
    abort_ticks=10;
    g_usart2_fault_command=UFI_KEY_BASE+UFI_TX_START_FAIL; step(); step();
    CHECK(g_usart2_status.offline==1 && g_usart2_status.ready==0);
    CHECK(!irq && g_usart2_test_diag.quiesce_mask_violations==0);
    CHECK(g_usart2_fault_status.state==UFI_FAIL && g_usart2_fault_status.error==UFI_ERROR_OFFLINE);
    ++scenarios; puts("PASS quiesce success at 10ms goes offline; global tick progressed while HAL ran");
    CHECK(aborts==resets && init_calls==resets && starts>0);
    printf("RESULT: %u fault scenarios passed, 0 failed, %lu checks\n",scenarios,checks);
    return 0;
}
