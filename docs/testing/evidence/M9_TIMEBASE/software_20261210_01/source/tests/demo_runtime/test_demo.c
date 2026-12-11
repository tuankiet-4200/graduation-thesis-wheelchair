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
static uint32_t tick,mask,irq_pending,starts,tx_started,ipsr;
static unsigned checks;
static bool irq_enabled=true,inject_unlock,rng_available,logical_mode,hold_abort;
static uint8_t *rx_storage;
static const uint8_t *tx_storage;
static size_t tx_length;
static proto_packet_t last_grant;
/* Synthetic elapsed work charged at the next clock observation, not measured
 * MCU execution cost. Shared by every real Runtime/GL clock sample. */
static uint32_t work_cost_us, work_paid_bytes;
static uint64_t work_now_us;
#define CHECK(x) do { ++checks; if(!(x)) { fprintf(stderr,"FAIL %s:%d: %s\n",__FILE__,__LINE__,#x); exit(1); } } while(0)
uint32_t HAL_GetTick(void)
{
#if STM32_M9_RX_CHECKPOINTS
    if (g_m9_rx_diag.timing_phase==M9_PHASE_RX_SERVICE) CHECK(mask==0 && ipsr==0);
#endif
    if (work_cost_us!=0 && g_usart2_status.native_slice!=NULL) {
        uint32_t bytes=g_usart2_status.native_slice->bytes;
        work_now_us+=(uint64_t)(bytes-work_paid_bytes)*work_cost_us;
        work_paid_bytes=bytes;
        tick=(uint32_t)(work_now_us/1000u);
        test_dwt.CYCCNT=(uint32_t)(work_now_us*16u);
    }
    if(rng_available) {
        const uint32_t words[]={0xaabbccdd,0x11223344,0x88776655};
        uint32_t i=g_stm32_runtime_status.runtime.words_read;
        test_rng.SR=RNG_SR_DRDY; test_rng.DR=words[i<3u?i:2u];
    }
    return tick;
}
uint32_t HAL_GetTickFreq(void) { return 1; }
uint32_t __get_IPSR(void) { return ipsr; }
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
    CHECK(last_grant.body.grant.phase<=PROTO_RUN); return HAL_OK;
}
HAL_StatusTypeDef HAL_UART_Abort_IT(UART_HandleTypeDef *h)
{
    CHECK(h==&uart && !mask && !irq_enabled); rx_storage=NULL; tx_storage=NULL;
    if(!hold_abort) HAL_UART_AbortCpltCallback(h);
    return HAL_OK;
}
static void safe(void)
{
    CHECK(!mask && g_stm32_app_status.motor_enabled==0 && g_stm32_app_status.motor_output_inhibited==1);
    CHECK(g_stm32_app_status.left_setpoint==0 && g_stm32_app_status.right_setpoint==0);
    if(!logical_mode)
        CHECK(g_stm32_app_status.decision_motion_permit==0 && g_stm32_app_status.armed==0);
    CHECK(g_stm32_work_status.enabled==0 && g_stm32_work_status.faults==0 && g_stm32_work_status.disabled==0);
}
static void at(uint32_t t) { tick=t; test_dwt.CYCCNT=t*16000u; }
static void step(void)
{
    uint32_t before=g_usart2_status.native_slice->bytes;
#if STM32_M9_RX_CHECKPOINTS
    uint32_t checkpoints=g_m9_rx_diag.rx_checkpoints;
#endif
    demo_runtime_step();
#ifdef PHYSICAL_ACK_TEST
    if (m9_test_poll_enabled) m9_local_ack_poll();
#endif
    CHECK(g_usart2_status.native_slice->bytes-before<=UT_RX_SLICE_BYTES);
    CHECK(g_usart2_status.native_slice->last_frames<=1); safe();
#if STM32_M9_RX_CHECKPOINTS
    CHECK(g_m9_rx_diag.rx_checkpoints-checkpoints<=5);
#endif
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

/* D3.2 uses the real Demo binding, UART callbacks, M2 and atomic gate.
 * Inputs are explicit test events; no target command register/auto-ACK exists. */
static void state_is(sf_state_t state)
{
    if(g_stm32_app_status.state!=state)
        fprintf(stderr,"STATE mismatch at=%u expected=%s actual=%s reason=%u faults=%u\n",
            tick,sf_state_name(state),sf_state_name(g_stm32_app_status.state),
            (unsigned)g_stm32_app_status.reason,g_stm32_app_status.active_faults);
    CHECK(g_stm32_app_status.state==state); safe();
    printf("STATE t=%u %s faults=%u inhibited=%u enable=%u left=%d right=%d\n",
        tick,sf_state_name(state),g_stm32_app_status.active_faults,
        g_stm32_app_status.motor_output_inhibited,g_stm32_app_status.motor_enabled,
        (int)g_stm32_app_status.left_setpoint,(int)g_stm32_app_status.right_setpoint);
}
static void reply(uint8_t command,uint8_t flags)
{
    proto_packet_t p=report(UINT64_C(0x2122232425262728));
    p.body.report.command_id=command; p.body.report.flags=flags;
    send_packet(p); service(8);
}
static void wait_grant(uint8_t phase)
{
    uint32_t before=starts;
    send_packet(hello(UINT64_C(0x1112131415161718))); service(5);
    unsigned bound=0;
    while(starts==before && bound++<100u) { advance_to(tick+1u); service(4); }
    CHECK(starts>before && last_grant.body.grant.phase==phase);
    bound=0;
    while(tx_storage && bound++<10u) advance_to(tick+1u);
    CHECK(tx_storage==NULL && g_stm32_grant_status.last_tx==GE_OK);
    advance_to(tick+1u); /* Timestamped REPORT must be strictly after TC. */
}
static void ack(bool held)
{
    CHECK(stm32_app_demo_ack_input(held)); service(3);
}
static void valid_ack(void)
{
    ack(false); ack(true); state_is(SF_WAIT_NEUTRAL);
    CHECK(g_stm32_app_status.active_faults==0 && !g_stm32_app_status.armed);
}
static void arm_after_ack(void)
{
    wait_grant(PROTO_PROBE); reply(PROTO_STOP,0); state_is(SF_WAIT_ARM);
    wait_grant(PROTO_ARM_GATE); reply(PROTO_STOP,PROTO_ARM_EDGE); state_is(SF_ARMED_IDLE);
    CHECK(g_stm32_app_status.armed && !g_stm32_app_status.decision_motion_permit);
    wait_grant(PROTO_RUN); reply(PROTO_FORWARD,PROTO_ENABLE_HELD); state_is(SF_MOVING);
    CHECK(g_stm32_app_status.decision_motion_permit==1); /* Output still inhibited. */
}
static void uart_fault(uint32_t error)
{
    uint64_t old=g_stm32_app_status.epoch;
    uint32_t recoveries=g_usart2_status.native_counters->recoveries;
    uart.ErrorCode=error; HAL_UART_ErrorCallback(&uart); step();
    CHECK(g_usart2_status.native_counters->recoveries==recoveries+1u);
    CHECK(g_stm32_app_status.epoch!=old && g_stm32_app_status.epoch!=0);
    state_is(SF_FAULT_LATCHED);
    CHECK((g_stm32_app_status.active_faults&SF_FAULT_GUARD)!=0);
}
static void recover_neutral(void)
{
    wait_grant(PROTO_PROBE); reply(PROTO_STOP,0);
    state_is(SF_FAULT_LATCHED); CHECK(g_stm32_app_status.active_faults==0);
}

/* Real codec, ISR binding, Demo worker and atomic gate. A contiguous HELLO +
 * REPORT arrives at 115200/8N1; main services every 2ms, within Safety's bound.
 * No Work Budget engine or fabricated UART faults. The old 8-byte slice faults
 * at high-water44; the M9 32-byte slice must close it without changing guards. */
static void timed_pair(proto_packet_t response)
{
    uint8_t wire[2u*PROTO_UART_MAX]; size_t first=0,second=0;
    proto_packet_t h=hello(UINT64_C(0x1112131415161718));
    CHECK(proto_uart_encode(&h,wire,sizeof wire,&first)==PROTO_OK);
    CHECK(proto_uart_encode(&response,wire+first,sizeof wire-first,&second)==PROTO_OK);
    CHECK(first==29 && second==31);
    size_t position=0;
    uint32_t start=tick;
    for (unsigned i=1;i<=20;++i) {
        at(start+i);
        size_t arrived=(size_t)(i*1152u/100u); /* floor(ms * 11.52 bytes/ms) */
        if (arrived>first+second) arrived=first+second;
        while (position<arrived) { receive(wire[position]); ++position; }
        if (tx_storage && (uint32_t)(tick-tx_started)>=3u) {
            tx_storage=NULL;
            stm32_uart2_irq_begin(); HAL_UART_TxCpltCallback(&uart); stm32_uart2_irq_end();
        }
        if (i%2u==0) step();
    }
    CHECK(position==first+second);
}

static void burst_response(uint8_t phase,uint8_t command,uint8_t flags)
{
    wait_grant(phase);
    proto_packet_t p=report(UINT64_C(0x2122232425262728));
    p.body.report.command_id=command; p.body.report.flags=flags;
    timed_pair(p);
    printf("RX burst slice=%u highwater=%u backlog=%u recoveries=%u state=%s\n",
        (unsigned)UT_RX_SLICE_BYTES,g_usart2_status.native_counters->rx_high_water,
        g_stm32_grant_status.backlog_events,g_usart2_status.native_counters->recoveries,
        sf_state_name(g_stm32_app_status.state));
    CHECK(g_usart2_status.native_counters->hal_errors==0);
    CHECK(g_usart2_status.native_counters->rx_overflow==0);
    CHECK(g_stm32_grant_status.backlog_events==0);
    CHECK(g_usart2_status.native_counters->recoveries==0);
    CHECK(g_stm32_runtime_status.runtime.time_faults==0);
}

/* UART wire time and worker dispatch are independent. No CPU/WCET cost is
 * invented:3.1ms is a dispatch interval, not a claimed frame-decode duration. */
static void rx_service_matrix(const char *mode)
{
    bool one_ms=!strcmp(mode,"rx-matrix-1ms");
    bool two_ms=!strcmp(mode,"rx-matrix-2ms");
    bool jitter=!strcmp(mode,"rx-matrix-jitter");
    bool slow=!strcmp(mode,"rx-matrix-3p1ms");
    bool sustained=!strcmp(mode,"rx-matrix-sustained");
    CHECK(one_ms || two_ms || jitter || slow || sustained);
    logical_mode=true; session(); reply(PROTO_STOP,0); valid_ack();
    wait_grant(PROTO_PROBE);
    uint8_t wire[256]; size_t first=0,second=0,length=sizeof wire;
    if (sustained) memset(wire,1,sizeof wire); /* no clean boundary */
    else {
        proto_packet_t h=hello(UINT64_C(0x1112131415161718));
        proto_packet_t p=report(UINT64_C(0x2122232425262728));
        CHECK(proto_uart_encode(&h,wire,sizeof wire,&first)==PROTO_OK);
        CHECK(proto_uart_encode(&p,wire+first,sizeof wire-first,&second)==PROTO_OK);
        CHECK(first==29 && second==31); length=first+second;
    }
    uint64_t origin=(uint64_t)tick*1000u;
    uint32_t interval=one_ms?1000u:slow?3100u:2000u;
    uint32_t next=interval,dispatches=0,dropped=0;
    size_t position=0;
    uint32_t commits=g_stm32_grant_status.commit.accepted;
    for (uint32_t us=100;us<=30000;us+=100) {
        uint64_t absolute=origin+us;
        tick=(uint32_t)(absolute/1000u); test_dwt.CYCCNT=(uint32_t)(absolute*16u);
        size_t arrived=(size_t)(us*1152u/100000u); /*115200/8N1*/
        if (arrived>length) arrived=length;
        while (position<arrived) {
            if (rx_storage && irq_enabled) receive(wire[position]);
            else ++dropped; /* wire can continue during genuine recovery */
            ++position;
        }
        if (tx_storage && (uint32_t)(tick-tx_started)>=3u) {
            tx_storage=NULL;
            stm32_uart2_irq_begin(); HAL_UART_TxCpltCallback(&uart); stm32_uart2_irq_end();
        }
        if (us>=next) {
            step(); ++dispatches;
            next+=jitter && dispatches==2u?3100u:interval;
        }
    }
    CHECK(position==length);
    CHECK(g_usart2_status.native_counters->hal_errors==0);
    CHECK(g_usart2_status.native_counters->rx_overflow==0);
    CHECK(g_usart2_status.native_slice->max_bytes<=UT_RX_SLICE_BYTES);
    if (slow) {
        CHECK(g_stm32_runtime_status.runtime.missed_deadlines>0);
        CHECK(g_stm32_app_status.active_faults&SF_FAULT_TIMEBASE);
        CHECK(g_stm32_app_status.epoch==0 && !g_stm32_app_status.armed);
    } else if (sustained || (UT_RX_SLICE_BYTES==8 && !one_ms)) {
        CHECK(g_stm32_grant_status.backlog_events>0);
        CHECK(g_usart2_status.native_counters->recoveries>0);
        CHECK(g_stm32_runtime_status.runtime.time_faults==0);
        CHECK(!g_stm32_app_status.armed && !g_stm32_app_status.decision_motion_permit);
    } else {
        CHECK(g_stm32_grant_status.backlog_events==0);
        CHECK(g_usart2_status.native_counters->recoveries==0 && dropped==0);
        CHECK(g_stm32_runtime_status.runtime.time_faults==0);
        CHECK(g_stm32_grant_status.commit.accepted>commits);
        CHECK(g_stm32_app_status.state==SF_WAIT_ARM);
    }
    safe();
    printf("MATRIX slice=%u mode=%s highwater=%u backlog=%u recoveries=%u "
        "timefault=%u missed=%u maxSafety=%u dropped=%u state=%s\n",
        (unsigned)UT_RX_SLICE_BYTES,mode,g_usart2_status.native_counters->rx_high_water,
        g_stm32_grant_status.backlog_events,g_usart2_status.native_counters->recoveries,
        g_stm32_runtime_status.runtime.time_faults,g_stm32_runtime_status.runtime.missed_deadlines,
        g_stm32_runtime_status.runtime.max_safety_ms,dropped,sf_state_name(g_stm32_app_status.state));
}
static void timing_case(const char *mode)
{
    bool idle=!strcmp(mode,"timing-idle");
    bool violation=!strcmp(mode,"timing-violation");
    bool cancel=!strcmp(mode,"timing-cancel");
    CHECK(idle || violation || cancel || !strcmp(mode,"timing-cost"));
    logical_mode=true;
    if (idle) {
        boot(true); advance_to(1000);
        CHECK(g_stm32_runtime_status.runtime.safety_runs==250);
        CHECK(g_stm32_runtime_status.runtime.time_faults==0);
#if STM32_M9_RX_CHECKPOINTS
        CHECK(g_m9_rx_diag.rx_checkpoints==0); /* no formal idle RX polling */
#endif
        safe(); return;
    }
    session(); reply(PROTO_STOP,0); valid_ack(); wait_grant(PROTO_PROBE);
    /* Align to a real periodic service, not a manufactured anchor. */
    for (unsigned bound=0;g_stm32_runtime_status.scheduler.control_stamp_ms!=tick && bound<8;++bound)
        advance_to(tick+1u);
    CHECK(g_stm32_runtime_status.scheduler.control_stamp_ms==tick);
    if (cancel) {
        uint32_t before=starts;
        for (unsigned bound=0;starts==before && bound<30;++bound) advance_to(tick+1u);
        CHECK(tx_storage!=NULL);
    }
    uint32_t anchor=g_stm32_runtime_status.scheduler.control_stamp_ms;
    uint32_t runs=g_stm32_runtime_status.runtime.safety_runs;
    uint32_t app_steps=g_stm32_app_status.steps;
    work_now_us=(uint64_t)anchor*1000u+3900u;
    work_paid_bytes=g_usart2_status.native_slice->bytes;
    work_cost_us=violation || cancel?300u:80u;
    tick=(uint32_t)(work_now_us/1000u); test_dwt.CYCCNT=(uint32_t)(work_now_us*16u);
    proto_packet_t response=report(UINT64_C(0x2122232425262728));
    send_packet(response); step();
    work_cost_us=0;
    CHECK(g_stm32_runtime_status.scheduler.period_ms==4);
    CHECK(g_stm32_runtime_status.scheduler.deadline_ms==5);
    CHECK(g_usart2_status.native_counters->hal_errors==0);
    CHECK(g_usart2_status.native_counters->rx_overflow==0);
    bool expect_fault=violation || cancel || !STM32_M9_RX_CHECKPOINTS;
    if (expect_fault) {
        CHECK(g_stm32_runtime_status.runtime.time_faults&RT_TIME_DEADLINE);
        CHECK(g_stm32_runtime_status.runtime.first_deadline.safety_interval_ms>5);
        CHECK(g_stm32_app_status.active_faults&SF_FAULT_TIMEBASE);
        CHECK(g_stm32_app_status.epoch==0 && !g_stm32_app_status.armed);
#if STM32_M9_RX_CHECKPOINTS
        CHECK(g_m9_rx_diag.first_deadline_phase==M9_PHASE_RX_SERVICE);
        CHECK(g_m9_rx_diag.first_deadline_rx_bytes<=UT_RX_SLICE_BYTES);
        if (cancel) {
            CHECK(g_usart2_status.native_slice->last_frames==0);
            CHECK(g_usart2_status.native_counters->recoveries==0);
            advance_to(tick+1u); service(2);
            CHECK(g_usart2_status.native_counters->recoveries==1);
            CHECK(!g_stm32_app_status.armed && !g_stm32_app_status.decision_motion_permit);
        }
#endif
    } else {
        CHECK(g_stm32_runtime_status.runtime.time_faults==0);
        CHECK(g_stm32_runtime_status.runtime.first_deadline.valid==0);
        CHECK(g_stm32_runtime_status.runtime.safety_runs-runs==1);
        CHECK(g_stm32_app_status.steps-app_steps==1); /* actual application service */
        CHECK(g_stm32_runtime_status.runtime.max_safety_ms<=5);
        CHECK(g_stm32_runtime_status.scheduler.service.over_max_cycles==0);
        CHECK(g_stm32_app_status.state==SF_WAIT_ARM);
    }
    safe();
    printf("TIMING checkpoints=%u mode=%s byte_cost_us=%u timefault=%u maxSafety=%u "
        "first_interval=%u epoch=%016llx (SYNTHETIC CPU cost, not MCU WCET)\n",
        (unsigned)STM32_M9_RX_CHECKPOINTS,mode,violation || cancel?300u:80u,
        g_stm32_runtime_status.runtime.time_faults,g_stm32_runtime_status.runtime.max_safety_ms,
        g_stm32_runtime_status.runtime.first_deadline.safety_interval_ms,
        (unsigned long long)g_stm32_app_status.epoch);
}

static void recovery_case(const char *mode)
{
    if(!strcmp(mode,"recover-rng")) {
        boot(false); advance_to(10); ack(true);
        send_packet(hello(99)); service(5);
        CHECK(g_stm32_app_status.active_faults&SF_FAULT_RNG);
        CHECK(g_stm32_app_status.epoch==0 && starts==0); state_is(SF_FAULT_LATCHED); return;
    }
    session(); state_is(SF_FAULT_LATCHED);
    CHECK(g_stm32_app_status.reason==SAFE_GUARD && g_stm32_app_status.active_faults==0);
    CHECK(g_usart2_status.native_counters->hal_errors==0 && g_stm32_grant_status.failures==0);
    if(!strcmp(mode,"recover-early")) {
        mask=1; CHECK(!stm32_app_demo_ack_input(true)); mask=0;
        ipsr=16; CHECK(!stm32_app_demo_ack_input(true)); ipsr=0;
        ack(true); state_is(SF_FAULT_LATCHED);
        reply(PROTO_STOP,0); ack(true); state_is(SF_FAULT_LATCHED);
        valid_ack(); arm_after_ack(); return;
    }
    reply(PROTO_STOP,0); state_is(SF_FAULT_LATCHED);
    if(!strcmp(mode,"recover-stale-ack")) {
        advance_to(tx_started+80u); ack(false); ack(true);
        state_is(SF_FAULT_LATCHED);
        recover_neutral(); ack(true); state_is(SF_FAULT_LATCHED);
        valid_ack(); arm_after_ack(); return;
    }
    if(!strcmp(mode,"recover-ack-stop")) {
        CHECK(stm32_app_demo_ack_input(true)); /* Candidate, no commit yet. */
        send_packet((proto_packet_t){.version=1,.type=PROTO_STOP_REQUEST,.source=PROTO_GESTURE});
        service(8); state_is(SF_FAULT_LATCHED);
        recover_neutral(); ack(true); state_is(SF_FAULT_LATCHED);
        valid_ack(); arm_after_ack(); return;
    }
    if(!strcmp(mode,"recover-ack-recovery")) {
        CHECK(stm32_app_demo_ack_input(true)); /* Valid candidate, not published. */
        uart_fault(HAL_UART_ERROR_FE); /* New generation must cancel old ACK. */
        recover_neutral(); ack(true); state_is(SF_FAULT_LATCHED);
        valid_ack(); arm_after_ack(); return;
    }
    valid_ack();
    if (!strcmp(mode,"recover-uart-burst")) {
        burst_response(PROTO_PROBE,PROTO_STOP,0); state_is(SF_WAIT_ARM);
        burst_response(PROTO_ARM_GATE,PROTO_STOP,PROTO_ARM_EDGE); state_is(SF_ARMED_IDLE);
        const uint8_t directions[]={PROTO_FORWARD,PROTO_REVERSE,PROTO_LEFT,PROTO_RIGHT};
        for (unsigned round=0;round<10;++round)
            for (unsigned i=0;i<sizeof directions;++i) {
                burst_response(PROTO_RUN,directions[i],PROTO_ENABLE_HELD);
                state_is(SF_MOVING);
            }
        bool active_tx=tx_storage!=NULL;
        send_packet((proto_packet_t){.version=1,.type=PROTO_STOP_REQUEST,.source=PROTO_GESTURE});
        service(8); CHECK(!g_stm32_app_status.armed && !g_stm32_app_status.decision_motion_permit);
        CHECK(g_stm32_grant_status.backlog_events==0);
        /* Epoch revoke while a GRANT is on wire retains the existing certified
         * cancel/recovery policy; this is a valid STOP, not abnormal backlog. */
        CHECK(g_usart2_status.native_counters->recoveries==(active_tx?1u:0u)); return;
    }
    if(!strcmp(mode,"recover-held-direction")) {
        wait_grant(PROTO_PROBE); reply(PROTO_FORWARD,PROTO_ENABLE_HELD);
        state_is(SF_WAIT_NEUTRAL);
        wait_grant(PROTO_PROBE); reply(PROTO_STOP,0); state_is(SF_WAIT_ARM);
        wait_grant(PROTO_ARM_GATE); reply(PROTO_FORWARD,PROTO_ENABLE_HELD);
        state_is(SF_WAIT_NEUTRAL); /* Held direction never substitutes for ARM. */
        arm_after_ack(); return;
    }
    arm_after_ack();
    if(!strcmp(mode,"recover-run")) return;
    if(!strcmp(mode,"recover-estop")) {
        stm32_app_runtime_tick(tick,SF_FAULT_ESTOP); state_is(SF_FAULT_LATCHED);
        uart_fault(HAL_UART_ERROR_FE);
        wait_grant(PROTO_PROBE); reply(PROTO_STOP,0); ack(false); ack(true);
        CHECK(g_stm32_app_status.active_faults&SF_FAULT_ESTOP);
        state_is(SF_FAULT_LATCHED); return;
    }
    if(!strcmp(mode,"recover-uncertified")) {
        uint32_t before=starts;
        for(unsigned i=0;starts==before && i<30u;++i) advance_to(tick+1u);
        CHECK(tx_storage!=NULL); hold_abort=true;
        uint32_t recovered=g_usart2_status.native_counters->recoveries;
        uart.ErrorCode=HAL_UART_ERROR_FE; HAL_UART_ErrorCallback(&uart); step();
        CHECK(g_usart2_status.native_counters->recoveries==recovered);
        CHECK((g_stm32_app_status.active_faults&(SF_FAULT_RX_STREAM|SF_FAULT_TRANSPORT))==
              (SF_FAULT_RX_STREAM|SF_FAULT_TRANSPORT));
        ack(false); ack(true); state_is(SF_FAULT_LATCHED);
        HAL_UART_AbortCpltCallback(&uart); hold_abort=false; step();
        CHECK(g_usart2_status.native_counters->recoveries==recovered+1u);
        CHECK((g_stm32_app_status.active_faults&(SF_FAULT_RX_STREAM|SF_FAULT_TRANSPORT))==0);
        CHECK(g_stm32_app_status.active_faults&SF_FAULT_GUARD);
        recover_neutral(); ack(true); state_is(SF_FAULT_LATCHED);
        valid_ack(); arm_after_ack(); return;
    }
    if(!strcmp(mode,"recover-timeout")) {
        uint32_t issued=tx_started;
        advance_to(issued+199u); state_is(SF_MOVING);
        /* The periodic dispatcher is 4ms. M2's exact 199/200 predicate is
         * covered by tests/control; integration must stop by the next service. */
        advance_to(issued+204u); state_is(SF_FAULT_LATCHED);
        CHECK(g_stm32_app_status.reason==SAFE_LINK_TIMEOUT);
        recover_neutral(); state_is(SF_FAULT_LATCHED); valid_ack(); arm_after_ack(); return;
    }
    if(!strcmp(mode,"recover-critical-clock") || !strcmp(mode,"recover-critical-deadline")) {
        if(!strcmp(mode,"recover-critical-clock")) { test_rcc.CFGR=4; advance_to(tick+1u); }
        else { at(tick+6u); step(); }
        CHECK(g_stm32_app_status.active_faults&SF_FAULT_TIMEBASE);
        test_rcc.CFGR=0; ack(false); ack(true);
        send_packet(hello(99)); service(5); CHECK(g_stm32_app_status.epoch==0);
        CHECK(g_stm32_app_status.active_faults&SF_FAULT_TIMEBASE);
        CHECK(g_stm32_runtime_status.runtime.time_faults!=0);
        state_is(SF_FAULT_LATCHED); return;
    }
    if(!strcmp(mode,"recover-stop-first") || !strcmp(mode,"recover-report-first")) {
        wait_grant(PROTO_RUN);
        proto_packet_t r=report(UINT64_C(0x2122232425262728));
        r.body.report.command_id=PROTO_FORWARD; r.body.report.flags=PROTO_ENABLE_HELD;
        proto_packet_t stop={.version=1,.type=PROTO_STOP_REQUEST,.source=PROTO_GESTURE};
        if(!strcmp(mode,"recover-stop-first")) send_packet(stop);
        send_packet(r);
        if(!strcmp(mode,"recover-report-first")) send_packet(stop);
        service(10); state_is(SF_WAIT_NEUTRAL);
        CHECK(!g_stm32_app_status.armed && g_stm32_app_status.active_faults==0); return;
    }
    CHECK(!strcmp(mode,"recover-cycles") || !strcmp(mode,"recover-tx"));
    for(unsigned cycle=0;cycle<3u;++cycle) {
        proto_packet_t old=report(UINT64_C(0x2122232425262728));
        old.body.report.command_id=PROTO_FORWARD; old.body.report.flags=PROTO_ENABLE_HELD;
        if(!strcmp(mode,"recover-tx")) {
            uint32_t before=starts;
            for(unsigned i=0;starts==before && i<30u;++i) advance_to(tick+1u);
            CHECK(tx_storage!=NULL);
        }
        uart_fault(cycle==1u?HAL_UART_ERROR_ORE:HAL_UART_ERROR_FE);
        if(!strcmp(mode,"recover-tx")) {
            CHECK(g_stm32_grant_status.failures>0);
            stm32_uart2_irq_begin(); HAL_UART_TxCpltCallback(&uart); stm32_uart2_irq_end();
            CHECK(g_usart2_status.native_counters->stale_callbacks>0);
        }
        uint32_t staged=g_stm32_grant_status.reports_staged;
        send_packet(old); service(8); CHECK(g_stm32_grant_status.reports_staged==staged);
        ack(true); state_is(SF_FAULT_LATCHED); /* Old held ACK cannot auto-recover. */
        recover_neutral(); ack(true); state_is(SF_FAULT_LATCHED); valid_ack();
        if(cycle==0) {
            wait_grant(PROTO_PROBE); reply(PROTO_STOP,0); state_is(SF_WAIT_ARM);
            uart_fault(HAL_UART_ERROR_FE); /* Fault during re-arm. */
            recover_neutral(); valid_ack();
        }
        arm_after_ack();
    }
}
#ifdef PHYSICAL_ACK_TEST
#include "../physical_input/ack_fixture.inc"
#endif
int main(int argc,char **argv)
{
    CHECK(argc==2); const char *mode=argv[1];
    if (strncmp(mode,"timing-",7)==0) {
        timing_case(mode);
        printf("RESULT: timing case PASS %u checks (synthetic elapsed work, no hardware)\n",checks);
        return 0;
    }
    if (strncmp(mode,"rx-matrix-",10)==0) {
        rx_service_matrix(mode);
        printf("RESULT: RX service matrix PASS %u checks (fake wire/dispatch time, NOT WCET/hardware)\n",checks);
        return 0;
    }
#ifdef PHYSICAL_ACK_TEST
    if (strncmp(mode,"physical-",9)==0) {
        logical_mode=true; physical_ack_case(mode); safe();
        printf("PASS physical PE4 ACK %s: %u checks (fake HAL/time, no hardware)\n",mode,checks);
        return 0;
    }
#endif
    logical_mode=strncmp(mode,"recover-",8)==0;
    if(logical_mode) recovery_case(mode);
    else if(!strcmp(mode,"rng-timeout")) {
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
            /* D3.2 consumes the first neutral after verified session health.
             * Both replays must now fail, including the cross-batch replay. */
            send_packet(r); send_packet(r); service(8); CHECK(g_stm32_grant_status.reports_rejected==2);
            advance_to(199); CHECK(g_stm32_grant_status.offers>1 && g_stm32_app_status.motor_enabled==0);
            send_packet(r); service(4); CHECK(g_stm32_grant_status.reports_rejected==3);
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
            /* The neutral bound the first Hand. Its replacement revokes the
             * old session, but never unlocks motion without local ACK/re-arm. */
            CHECK(g_stm32_app_status.epoch!=r.epoch);
            CHECK(last_grant.body.grant.phase==PROTO_PROBE && !g_stm32_app_status.armed);
            fresh.body.report.command_id=PROTO_FORWARD; fresh.body.report.flags=PROTO_ENABLE_HELD;
            send_packet(fresh); service(4); safe();
        } else if(!strcmp(mode,"gate-race")) {
            /* Stop before the closing delimiter, independently of slice size.
             * A new IRQ byte at closure must block this commit. */
            uint8_t wire[PROTO_UART_MAX]; size_t length=0;
            CHECK(proto_uart_encode(&r,wire,sizeof wire,&length)==PROTO_OK);
            for (size_t i=0;i+1u<length;++i) receive(wire[i]);
            service((unsigned)((length-1u+UT_RX_SLICE_BYTES-1u)/UT_RX_SLICE_BYTES));
            uint32_t committed=g_stm32_grant_status.commit.accepted;
            receive(wire[length-1u]);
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
