#include "uart_profile.h"
#if STM32_UART_PROFILE
#include "stm32f4xx_hal.h"

volatile uart_profile_status_t g_uart_profile={.version=1};
static volatile up_uart_t *current;
static uint32_t active, open_spans, starts[UP_SPANS], irq_starts[UP_SPANS];
static uint32_t parents[UP_SPANS], start_irq, start_count, start_invalid, start_irq_valid;
static uint32_t irq_entry, irq_entry_valid, arm_tracking, recovery_parent;
static uint32_t hw_parent, adapter_parent;
static const up_uart_t empty_uart;

static uint32_t cycles_valid(void)
{
    return (DWT->CTRL & (DWT_CTRL_CYCCNTENA_Msk|DWT_CTRL_NOCYCCNT_Msk))==DWT_CTRL_CYCCNTENA_Msk;
}
static up_stamp_t stamp(void)
{
    up_stamp_t s={.seen=1};
    s.cycles=DWT->CYCCNT; s.ms=HAL_GetTick(); s.cycles_valid=cycles_valid();
    return s;
}
static void publish_stamp(volatile up_stamp_t *dst, up_stamp_t s)
{
    dst->ms=s.ms; dst->cycles=s.cycles; dst->cycles_valid=s.cycles_valid;
    __DMB(); dst->seen=1;
}
/* ISR is the only writer. Bounded retry, never wait for an odd sequence.
 * No PRIMASK: if an IRQ interrupts a read, retry or mark the sample invalid. */
static uint32_t irq_read(uint32_t *cycles, uint32_t *count, uint32_t *invalid)
{
    for (unsigned i=0;i<2;++i) {
        uint32_t a=g_uart_profile.irq.seq;
        __DMB();
        *cycles=g_uart_profile.irq.cycles; *count=g_uart_profile.irq.count;
        *invalid=g_uart_profile.irq.invalid_cycles;
        __DMB();
        if ((a&1u)==0 && a==g_uart_profile.irq.seq) return 1;
    }
    return 0;
}

void up_hw_init_begin(void)
{
    hw_parent=g_uart_profile.stage; g_uart_profile.stage=UP_HW_INIT;
    if (!g_uart_profile.hw_init.enter.seen) publish_stamp(&g_uart_profile.hw_init.enter,stamp());
}
void up_hw_init_end(void)
{
    if (!g_uart_profile.hw_init.exit.seen) publish_stamp(&g_uart_profile.hw_init.exit,stamp());
    g_uart_profile.stage=hw_parent;
}
void up_adapter_begin(void)
{
    adapter_parent=g_uart_profile.stage; g_uart_profile.stage=UP_ADAPTER_INIT;
    if (!g_uart_profile.adapter_init.enter.seen) publish_stamp(&g_uart_profile.adapter_init.enter,stamp());
}
void up_adapter_end(void)
{
    if (!g_uart_profile.adapter_init.exit.seen) publish_stamp(&g_uart_profile.adapter_init.exit,stamp());
    g_uart_profile.stage=adapter_parent;
}
void up_runtime_ready(void)
{
    if (!g_uart_profile.runtime_ready.seen) {
        g_uart_profile.core_hz=SystemCoreClock;
        publish_stamp(&g_uart_profile.runtime_ready,stamp());
    }
}
void up_stage(uint32_t stage) { g_uart_profile.stage=stage; }

void up_uart_begin(void)
{
    up_stamp_t at=stamp();
    ++g_uart_profile.publish_seq;
    uint32_t index=g_uart_profile.last_valid ? g_uart_profile.last_index^1u : 0u;
    current=&g_uart_profile.bank[index];
    *current=empty_uart; /* Avoid a large automatic zero-initialized temporary. */
    current->enter=at; current->sequence=++g_uart_profile.service_sequence;
    current->cycles_valid=at.cycles_valid;
    start_irq_valid=irq_read(&start_irq,&start_count,&start_invalid);
    open_spans=0; active=1; g_uart_profile.stage=UP_STEP;
}
void up_uart_end(void)
{
    if (!active) return;
    up_stamp_t at=stamp();
    uint32_t irq, count, invalid;
    uint32_t good=irq_read(&irq,&count,&invalid);
    current->exit=at; current->step_cycles=at.cycles-current->enter.cycles;
    current->cycles_valid&=at.cycles_valid;
    current->usart_irq_cycles=irq-start_irq; current->usart_irq_count=count-start_count;
    current->irq_sample_valid=good && start_irq_valid && invalid==start_invalid;
    current->accounting_valid=current->cycles_valid && current->irq_sample_valid && open_spans==0;
    if (current->step_cycles>=current->usart_irq_cycles)
        current->step_minus_usart_irq_cycles=current->step_cycles-current->usart_irq_cycles;
    else current->accounting_valid=0;
    if (current->span_calls[UP_GL]!=0) {
        if (current->span_cycles[UP_GL]>=current->span_cycles[UP_UT])
            current->gl_outside_ut_cycles=current->span_cycles[UP_GL]-current->span_cycles[UP_UT];
        else current->accounting_valid=0;
    }
    uint32_t covered=current->span_cycles[UP_GL]+current->span_cycles[UP_PUBLISH];
    if (current->step_cycles>=covered) current->uart_other_cycles=current->step_cycles-covered;
    else current->accounting_valid=0;
    current->valid=1; __DMB();
    g_uart_profile.last_index=current==&g_uart_profile.bank[0]?0u:1u;
    g_uart_profile.last_valid=1; active=0; g_uart_profile.stage=UP_IDLE;
    ++g_uart_profile.publish_seq;
}
void up_outer_note(uint32_t ms, uint32_t cycles, uint32_t elapsed_ms, uint32_t elapsed_cycles)
{
    if (!g_uart_profile.last_valid || active) return;
    ++g_uart_profile.publish_seq;
    volatile up_uart_t *p=&g_uart_profile.bank[g_uart_profile.last_index];
    p->outer_start_ms=ms; p->outer_start_cycles=cycles;
    p->outer_ms=elapsed_ms; p->outer_cycles=elapsed_cycles;
    __DMB(); p->outer_valid=1;
    ++g_uart_profile.publish_seq;
}
void up_span_begin(up_span_t s)
{
    if (!active || (unsigned)s>=UP_SPANS) return;
    uint32_t bit=UINT32_C(1)<<(unsigned)s;
    if ((open_spans&bit)!=0) return;
    starts[s]=DWT->CYCCNT; irq_starts[s]=g_uart_profile.irq.cycles;
    parents[s]=g_uart_profile.stage; g_uart_profile.stage=UP_SPAN_STAGE+(uint32_t)s;
    open_spans|=bit;
    if (s==UP_QUIESCE && g_uart_profile.first_recovery.event.enter.seen &&
        !g_uart_profile.first_recovery.event.exit.seen && !g_uart_profile.first_recovery.quiesce_first.seen)
        publish_stamp(&g_uart_profile.first_recovery.quiesce_first,stamp());
}
uint32_t up_span_end(up_span_t s)
{
    if (!active || (unsigned)s>=UP_SPANS) return 0;
    uint32_t bit=UINT32_C(1)<<(unsigned)s;
    if ((open_spans&bit)==0) return 0;
    uint32_t elapsed=DWT->CYCCNT-starts[s];
    current->span_cycles[s]+=elapsed;
    current->span_irq_cycles[s]+=g_uart_profile.irq.cycles-irq_starts[s];
    ++current->span_calls[s]; open_spans&=~bit;
    g_uart_profile.stage=parents[s];
    if (g_uart_profile.first_recovery.event.enter.seen && !g_uart_profile.first_recovery.event.exit.seen) {
        if (s==UP_HAL_ABORT) g_uart_profile.first_recovery.abort_cycles+=elapsed;
        if (s==UP_HAL_INIT) g_uart_profile.first_recovery.init_cycles+=elapsed;
    }
    return elapsed;
}
void up_ut_path(uint32_t path) { if (active) current->ut_path=path; }

void up_irq_begin(uint32_t recoveries)
{
    irq_entry=DWT->CYCCNT; irq_entry_valid=cycles_valid();
    uint32_t sr=USART2->SR; /* Never DR. Before HAL's SR/DR consumption. */
    if ((sr&USART_SR_FE)!=0 && !g_uart_profile.first_fe.at.seen) {
        g_uart_profile.first_fe.sr=sr;
        g_uart_profile.first_fe.cr1=USART2->CR1; g_uart_profile.first_fe.cr3=USART2->CR3;
        g_uart_profile.first_fe.brr=USART2->BRR; g_uart_profile.first_fe.recoveries=recoveries;
        g_uart_profile.first_fe.stage=g_uart_profile.stage;
        g_uart_profile.first_fe.service_sequence=g_uart_profile.service_sequence;
        up_stamp_t at={1,HAL_GetTick(),irq_entry,irq_entry_valid};
        publish_stamp(&g_uart_profile.first_fe.at,at);
    }
}
void up_irq_end(void)
{
    uint32_t elapsed=DWT->CYCCNT-irq_entry;
    ++g_uart_profile.irq.seq; __DMB();
    ++g_uart_profile.irq.count;
    if (irq_entry_valid && cycles_valid()) {
        g_uart_profile.irq.cycles+=elapsed;
        if (elapsed>g_uart_profile.irq.max_cycles) g_uart_profile.irq.max_cycles=elapsed;
    } else ++g_uart_profile.irq.invalid_cycles;
    __DMB(); ++g_uart_profile.irq.seq;
}
void up_arm_begin(void)
{
    arm_tracking=0;
    if (!g_uart_profile.first_rx_arm.enter.seen) arm_tracking|=1u;
    if (g_uart_profile.first_recovery.event.enter.seen && !g_uart_profile.first_recovery.event.exit.seen &&
        !g_uart_profile.first_recovery.rearm.enter.seen) arm_tracking|=2u;
    if (!g_uart_profile.first_rx_ready.seen) arm_tracking|=4u;
    if (!arm_tracking) return;
    up_stamp_t at=stamp();
    if ((arm_tracking&1u)!=0) publish_stamp(&g_uart_profile.first_rx_arm.enter,at);
    if ((arm_tracking&2u)!=0) publish_stamp(&g_uart_profile.first_recovery.rearm.enter,at);
}
void up_arm_end(uint32_t status)
{
    if (!arm_tracking) return;
    up_stamp_t at=stamp();
    if ((arm_tracking&1u)!=0) {
        g_uart_profile.first_rx_arm.status=status;
        publish_stamp(&g_uart_profile.first_rx_arm.exit,at);
    }
    if ((arm_tracking&2u)!=0) {
        g_uart_profile.first_recovery.rearm.status=status;
        publish_stamp(&g_uart_profile.first_recovery.rearm.exit,at);
    }
    if (status==(uint32_t)HAL_OK && !g_uart_profile.first_rx_ready.seen)
        publish_stamp(&g_uart_profile.first_rx_ready,at);
    arm_tracking=0;
}
void up_hello(uint64_t id)
{
    if (g_uart_profile.first_hello.at.seen) return;
    g_uart_profile.first_hello.bridge_id=id;
    g_uart_profile.first_hello.stage=g_uart_profile.stage;
    g_uart_profile.first_hello.service_sequence=g_uart_profile.service_sequence;
    publish_stamp(&g_uart_profile.first_hello.at,stamp());
}
void up_recovery_begin(uint32_t recoveries, uint32_t faults)
{
    recovery_parent=g_uart_profile.stage; g_uart_profile.stage=UP_RECOVERY;
    if (g_uart_profile.first_recovery.event.enter.seen) return;
    g_uart_profile.first_recovery.faults=faults;
    g_uart_profile.first_recovery.recoveries_before=recoveries;
    publish_stamp(&g_uart_profile.first_recovery.event.enter,stamp());
}
void up_recovery_end(uint32_t recoveries, uint32_t offline)
{
    if (g_uart_profile.first_recovery.event.enter.seen && !g_uart_profile.first_recovery.event.exit.seen &&
        (recoveries!=g_uart_profile.first_recovery.recoveries_before || offline)) {
        g_uart_profile.first_recovery.recoveries_after=recoveries;
        g_uart_profile.first_recovery.event.status=offline?2u:1u;
        publish_stamp(&g_uart_profile.first_recovery.event.exit,stamp());
    }
    g_uart_profile.stage=recovery_parent;
}
void up_quiesce_end(uint32_t result)
{
    uint32_t elapsed=up_span_end(UP_QUIESCE);
    if (g_uart_profile.first_recovery.event.enter.seen && !g_uart_profile.first_recovery.event.exit.seen) {
        ++g_uart_profile.first_recovery.quiesce_calls;
        g_uart_profile.first_recovery.quiesce_cycles+=elapsed;
        g_uart_profile.first_recovery.last_quiesce_result=result;
        publish_stamp(&g_uart_profile.first_recovery.quiesce_last_exit,stamp());
    }
}
void up_freeze(uint32_t ms, uint32_t cycles)
{
    if (g_uart_profile.first_deadline.valid) return;
    g_uart_profile.first_deadline.deadline_entry=(up_stamp_t){1,ms,cycles,cycles_valid()};
    g_uart_profile.first_deadline.frozen_at=stamp();
    g_uart_profile.first_deadline.previous_uart_valid=g_uart_profile.last_valid;
    if (g_uart_profile.last_valid)
        g_uart_profile.first_deadline.uart=g_uart_profile.bank[g_uart_profile.last_index];
    __DMB(); g_uart_profile.first_deadline.valid=1;
}
#else
typedef int up_disabled_translation_unit;
#endif
