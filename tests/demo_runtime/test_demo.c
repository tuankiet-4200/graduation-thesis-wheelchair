#include "demo_runtime.h"
#include "stm32_runtime.h"
#include "cobs.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
USART_TypeDef test_usart2;
RNG_TypeDef test_rng;
RCC_TypeDef test_rcc;
DWT_Type test_dwt;
CoreDebug_Type test_debug;
SysTick_Type test_systick;
SCB_Type test_scb;
RNG_HandleTypeDef hrng;
uint32_t SystemCoreClock=16000000;
static UART_HandleTypeDef uart;
static uint32_t tick,mask,irq_pending,starts,tx_started;
static unsigned checks;
static bool irq_enabled=true,inject_unlock,rng_available;
static uint8_t *rx_storage;
static const uint8_t *tx_storage;
static size_t tx_length;
static proto_packet_t last_grant;
#define CHECK(x) do { ++checks; if(!(x)) { fprintf(stderr,"FAIL %s:%d: %s\n",__FILE__,__LINE__,#x); exit(1); } } while(0)
uint32_t HAL_GetTick(void)
{
    if(rng_available) {
        const uint32_t words[]={0xaabbccdd,0x11223344,0x88776655};
        uint32_t i=g_stm32_runtime_status.runtime.words_read;
        test_rng.SR=RNG_SR_DRDY; test_rng.DR=words[i<3u?i:2u];
    }
    return tick;
}
uint32_t HAL_GetTickFreq(void) { return 1; }
uint32_t __get_IPSR(void) { return 0; }
uint32_t __get_PRIMASK(void) { return mask; }
void __disable_irq(void) { mask=1; }
void __set_PRIMASK(uint32_t n)
{
    mask=n;
    if(!mask && inject_unlock && rx_storage) {
        inject_unlock=false; *rx_storage=0; rx_storage=NULL;
        stm32_uart2_irq_begin(); HAL_UART_RxCpltCallback(&uart); stm32_uart2_irq_end();
    }
}
void __DMB(void) { }
void __DSB(void) { }
void __ISB(void) { }
uint32_t NVIC_GetPendingIRQ(int i) { CHECK(i==USART2_IRQn); return irq_pending; }
void HAL_NVIC_DisableIRQ(int i) { CHECK(i==USART2_IRQn); irq_enabled=false; }
void HAL_NVIC_EnableIRQ(int i) { CHECK(i==USART2_IRQn); irq_enabled=true; }
void HAL_NVIC_ClearPendingIRQ(int i) { CHECK(i==USART2_IRQn && mask==0); irq_pending=0; }
void fake_force_reset(void) { CHECK(!mask && !irq_enabled); test_usart2.SR=0; }
void fake_release_reset(void) { CHECK(!mask && !irq_enabled); }
HAL_StatusTypeDef HAL_RNG_Init(RNG_HandleTypeDef *h)
{ CHECK(h==&hrng); h->State=HAL_RNG_STATE_READY; return HAL_OK; }
HAL_StatusTypeDef HAL_UART_Init(UART_HandleTypeDef *h)
{ CHECK(h==&uart && !mask && !irq_enabled); h->ErrorCode=0; return HAL_OK; }
HAL_StatusTypeDef HAL_UART_Receive_IT(UART_HandleTypeDef *h,uint8_t *p,uint16_t n)
{ CHECK(h==&uart && n==1 && rx_storage==NULL); rx_storage=p; return HAL_OK; }
HAL_StatusTypeDef HAL_UART_Transmit_IT(UART_HandleTypeDef *h,const uint8_t *p,uint16_t n)
{
    CHECK(h==&uart && mask && irq_enabled && tx_storage==NULL && n<=PROTO_UART_MAX);
    tx_storage=p; tx_length=n; tx_started=tick; ++starts;
    uint8_t raw[PROTO_RAW_MAX]; size_t rn;
    CHECK(n>=3 && p[0]==0 && p[n-1u]==0);
    CHECK(proto_cobs_decode(p+1,n-2u,raw,sizeof raw,&rn)==PROTO_OK);
    CHECK(proto_raw_decode(raw,rn,&last_grant)==PROTO_OK && last_grant.type==PROTO_GRANT);
    CHECK(last_grant.body.grant.phase==PROTO_PROBE); return HAL_OK;
}
HAL_StatusTypeDef HAL_UART_Abort_IT(UART_HandleTypeDef *h)
{
    CHECK(h==&uart && !mask && !irq_enabled); rx_storage=NULL; tx_storage=NULL;
    HAL_UART_AbortCpltCallback(h); return HAL_OK;
}
static void safe(void)
{
    CHECK(!mask && g_stm32_app_status.motor_enabled==0 && g_stm32_app_status.motor_output_inhibited==1);
    CHECK(g_stm32_app_status.left_setpoint==0 && g_stm32_app_status.right_setpoint==0);
    CHECK(g_stm32_app_status.decision_motion_permit==0 && g_stm32_app_status.armed==0);
    CHECK(g_stm32_work_status.enabled==0 && g_stm32_work_status.faults==0 && g_stm32_work_status.disabled==0);
}
static void at(uint32_t t) { tick=t; test_dwt.CYCCNT=t*16000u; }
static void step(void)
{
    uint32_t before=g_usart2_status.native_slice->bytes;
    demo_runtime_step();
    CHECK(g_usart2_status.native_slice->bytes-before<=8);
    CHECK(g_usart2_status.native_slice->last_frames<=1); safe();
}
static void service(unsigned n) { for(unsigned i=0;i<n;++i) step(); }
static void advance_to(uint32_t end)
{
    while(tick<end) {
        at(tick+1u);
        if(tx_storage && (uint32_t)(tick-tx_started)>=3u) {
            tx_storage=NULL; stm32_uart2_irq_begin(); HAL_UART_TxCpltCallback(&uart); stm32_uart2_irq_end();
        }
        step();
    }
}
static void receive(uint8_t b)
{
    CHECK(rx_storage && irq_enabled && !mask); *rx_storage=b; rx_storage=NULL;
    stm32_uart2_irq_begin(); HAL_UART_RxCpltCallback(&uart); stm32_uart2_irq_end();
}
static void send_packet(proto_packet_t p)
{
    uint8_t b[PROTO_UART_MAX]; size_t n;
    CHECK(proto_uart_encode(&p,b,sizeof b,&n)==PROTO_OK);
    for(size_t i=0;i<n;++i) receive(b[i]);
}
static proto_packet_t hello(uint64_t boot)
{
    proto_packet_t p={.version=1,.type=PROTO_BRIDGE_HELLO,.source=PROTO_BRIDGE};
    p.body.hello.bridge_boot_id=boot; return p;
}
static proto_packet_t report(uint64_t hand)
{
    proto_packet_t p={.version=1,.type=PROTO_REPORT,.source=PROTO_GESTURE,
        .epoch=last_grant.epoch,.seq=last_grant.seq};
    p.body.report.tx_boot_id=hand; return p;
}
static void complete(void)
{
    CHECK(tx_storage && tx_length==30); tx_storage=NULL;
    stm32_uart2_irq_begin(); HAL_UART_TxCpltCallback(&uart); stm32_uart2_irq_end(); step();
}
static void boot(bool seed)
{
    test_rcc.CR=RCC_CR_HSIRDY|RCC_CR_PLLON|RCC_CR_PLLRDY;
    test_rcc.PLLCFGR=16u|(192u<<6)|(4u<<24);
    test_systick.CTRL=7; test_systick.LOAD=15999;
    uart=(UART_HandleTypeDef){.Instance=USART2,.Init={115200,0,0,0,12,0}};
    demo_runtime_init(&uart);
    CHECK(g_usart2_status.initialized==1 && g_usart2_status.publications==1); safe();
    if(seed) {
        rng_available=true;
        for(unsigned i=0;i<3;++i) { at(i+1u); step(); }
        CHECK(g_stm32_runtime_status.runtime.epoch_result==RT_OK && g_stm32_app_status.epoch!=0);
    }
}
static void session(void)
{
    boot(true); send_packet(hello(UINT64_C(0x1112131415161718))); service(5);
    CHECK(g_stm32_grant_status.rx_hello==1 && starts==1 && g_stm32_grant_status.starts==1);
    advance_to(5); complete(); CHECK(g_stm32_grant_status.completions==1);
    at(6);
}
int main(int argc,char **argv)
{
    CHECK(argc==2); const char *mode=argv[1];
    if(!strcmp(mode,"rng-timeout")) {
        boot(false); advance_to(10); CHECK(g_stm32_runtime_status.runtime.epoch_result==RT_RNG_TIMEOUT);
        CHECK(g_stm32_app_status.epoch==0 && starts==0);
    } else if(!strcmp(mode,"cadence")) {
        boot(true); service(20); CHECK(g_stm32_runtime_status.runtime.safety_runs==0);
        at(4); CHECK(stm32_runtime_commit_clock(NULL,4)==UT_CLOCK_RETRY);
        step(); service(20); CHECK(g_stm32_runtime_status.runtime.safety_runs==1);
        CHECK(stm32_runtime_commit_clock(NULL,4)==UT_CLOCK_VALID);
        test_scb.ICSR=SCB_ICSR_PENDSTSET_Msk;
        CHECK(stm32_runtime_commit_clock(NULL,4)==UT_CLOCK_RETRY); test_scb.ICSR=0;
        at(5); step(); CHECK(g_stm32_runtime_status.runtime.safety_runs==1);
        at(8); step(); CHECK(g_stm32_runtime_status.runtime.safety_runs==2);
        CHECK(g_stm32_runtime_status.runtime.missed_deadlines==0);
    } else if(!strcmp(mode,"deadline") || !strcmp(mode,"clock")) {
        boot(true);
        if(!strcmp(mode,"deadline")) at(6); else { at(4); test_rcc.CFGR=4; }
        step(); CHECK(g_stm32_app_status.epoch==0 && g_stm32_runtime_status.runtime.time_faults!=0);
        if(!strcmp(mode,"deadline")) CHECK(g_stm32_runtime_status.runtime.missed_deadlines==1);
    } else {
        session();
        proto_packet_t r=report(UINT64_C(0x2122232425262728));
        proto_packet_t stop={.version=1,.type=PROTO_STOP_REQUEST,.source=PROTO_GESTURE};
        if(!strcmp(mode,"progression")) {
            send_packet(r); service(4); CHECK(g_stm32_grant_status.reports_staged==1);
            /* Same-batch duplicate is rejected before closure. Under the
             * integration guard ordinary reports are discarded, not consumed. */
            send_packet(r); send_packet(r); service(8); CHECK(g_stm32_grant_status.reports_rejected==1);
            advance_to(199); CHECK(g_stm32_grant_status.offers>1 && g_stm32_app_status.motor_enabled==0);
            send_packet(r); service(4); CHECK(g_stm32_grant_status.reports_rejected==2);
            advance_to(206); CHECK(g_stm32_runtime_status.runtime.time_faults==0);
        } else if(!strcmp(mode,"stop-first") || !strcmp(mode,"report-first")) {
            if(!strcmp(mode,"stop-first")) send_packet(stop);
            send_packet(r);
            if(!strcmp(mode,"report-first")) send_packet(stop);
            service(8); CHECK(g_stm32_grant_status.rx_stop==1); safe();
        } else if(!strcmp(mode,"fe") || !strcmp(mode,"ore") || !strcmp(mode,"overflow")) {
            if(!strcmp(mode,"overflow")) {
                for(unsigned i=0;i<257;++i) { if(rx_storage && irq_enabled) receive(1); }
                CHECK(g_usart2_status.native_counters->rx_overflow==1);
            } else {
                uart.ErrorCode=!strcmp(mode,"fe")?HAL_UART_ERROR_FE:HAL_UART_ERROR_ORE;
                HAL_UART_ErrorCallback(&uart);
            }
            step(); CHECK(g_usart2_status.native_counters->recoveries==1);
            CHECK(g_stm32_app_status.epoch!=r.epoch && g_stm32_grant_status.hello_seen==0);
            uint32_t staged=g_stm32_grant_status.reports_staged;
            send_packet(r); service(4); CHECK(g_stm32_grant_status.reports_staged==staged);
            send_packet(hello(UINT64_C(0x1112131415161718))); service(5);
            CHECK(g_stm32_grant_status.rx_hello==2 && g_stm32_work_status.enabled==0);
        } else if(!strcmp(mode,"malformed")) {
            uint8_t b[PROTO_UART_MAX]; size_t n; CHECK(proto_uart_encode(&r,b,sizeof b,&n)==PROTO_OK);
            b[n-2u]^=1; for(size_t i=0;i<n;++i) receive(b[i]);
            const uint8_t bad[]={0,0xff,0}; for(size_t i=0;i<sizeof bad;++i) receive(bad[i]);
            send_packet(r); service(10);
            CHECK(g_usart2_status.native_counters->rx_rejected==2 && g_stm32_grant_status.reports_staged==1);
        } else if(!strcmp(mode,"backlog")) {
            receive(0); receive(2); receive(1); irq_pending=1;
            for(unsigned i=0;i<11;++i) { step(); at(tick+1u); }
            irq_pending=0; service(2);
            CHECK(g_stm32_grant_status.backlog_events>=1 && g_usart2_status.native_counters->recoveries>=1);
        } else if(!strcmp(mode,"disconnect")) {
            advance_to(6+201); CHECK(!g_stm32_app_status.armed);
            send_packet(r); service(4); CHECK(g_stm32_grant_status.reports_rejected>=1);
        } else if(!strcmp(mode,"bridge-reset")) {
            send_packet(hello(UINT64_C(0x3132333435363738))); service(4);
            CHECK(g_stm32_app_status.epoch!=r.epoch); send_packet(r); service(4);
            CHECK(g_stm32_grant_status.reports_staged==0);
        } else if(!strcmp(mode,"hand-reset")) {
            send_packet(r); service(4);
            advance_to(24); service(2); CHECK(tx_storage!=NULL); at(25); complete(); at(26);
            proto_packet_t fresh=report(UINT64_C(0x4142434445464748)); send_packet(fresh); service(4);
            /* No source was ever authorized/bound while GUARD+TRANSPORT latch.
             * A previously unknown Hand ID cannot imply a detected reset. */
            CHECK(last_grant.body.grant.phase==PROTO_PROBE && !g_stm32_app_status.armed);
            fresh.body.report.command_id=PROTO_FORWARD; fresh.body.report.flags=PROTO_ENABLE_HELD;
            send_packet(fresh); service(4); safe();
        } else if(!strcmp(mode,"gate-race")) {
            send_packet(r); service(3); uint32_t committed=g_stm32_grant_status.commit.accepted;
            inject_unlock=true; service(1);
            CHECK(!inject_unlock && g_stm32_grant_status.commit.accepted==committed);
            service(4); CHECK(!g_stm32_app_status.decision_motion_permit);
        } else if(!strcmp(mode,"reinit")) {
            demo_runtime_init(&uart); safe();
            CHECK(g_stm32_runtime_status.runtime.reinit_rejected==1 && g_stm32_app_status.epoch==0);
            send_packet(r); service(4); CHECK(g_stm32_grant_status.reports_staged==0);
        } else if(!strcmp(mode,"tx-timeout")) {
            advance_to(24); CHECK(tx_storage!=NULL);
            uint64_t old_epoch=last_grant.epoch;
            /* No automatic model TC. Deadline10 is still enforced without WB. */
            for(uint32_t t=25;t<=34;++t) { at(t); step(); }
            CHECK(g_usart2_status.native_counters->tx_fail==1 && g_usart2_status.native_counters->recoveries==1);
            CHECK(g_stm32_app_status.epoch!=old_epoch);
            HAL_UART_TxCpltCallback(&uart);
            CHECK(g_usart2_status.native_counters->stale_callbacks==1); safe();
        } else CHECK(false);
    }
    safe(); printf("RESULT: Demo_Comm %s PASS, %u checks (fake HAL/time, NOT hardware)\n",mode,checks);
    return 0;
}
