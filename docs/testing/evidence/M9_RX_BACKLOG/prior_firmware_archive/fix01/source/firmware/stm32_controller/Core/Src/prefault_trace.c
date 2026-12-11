#include "prefault_trace.h"
#if STM32_PREFAULT_TRACE
#include <stdatomic.h>
#include <string.h>
volatile pft_status_t g_prefault_trace;
static pft_port_t port;
static bool initialized, have_ms, pending_tick;
static uint32_t latest_ms;
static void inc(uint32_t volatile *n) { if(*n!=UINT32_MAX) ++*n; }
static void count(uint16_t volatile *n)
{ if(*n!=UINT16_MAX) ++*n; else inc(&g_prefault_trace.saturated); }
void pft_init(pft_port_t p)
{
    if(initialized || p.cycles==NULL || p.ms==NULL) return;
    /* BSS already zero, explicit init stays before all Runtime time anchors. */
    memset((void *)&g_prefault_trace,0,sizeof g_prefault_trace);
    port=p; initialized=true; g_prefault_trace.version=1; g_prefault_trace.enabled=1;
}
bool pft_begin(uint32_t *start)
{
    if(!initialized || g_prefault_trace.frozen) return false;
    *start=port.cycles(port.context);
    ++g_prefault_trace.publish_seq; atomic_thread_fence(memory_order_release);
    return true;
}
void pft_end(uint32_t start)
{
    uint32_t cost=port.cycles(port.context)-start;
    inc(&g_prefault_trace.calls); g_prefault_trace.cost_last_cycles=cost;
    if(cost>g_prefault_trace.cost_max_cycles) g_prefault_trace.cost_max_cycles=cost;
    if(UINT64_MAX-g_prefault_trace.cost_total_cycles>=cost) g_prefault_trace.cost_total_cycles+=cost;
    else g_prefault_trace.cost_total_cycles=UINT64_MAX;
    atomic_thread_fence(memory_order_release); ++g_prefault_trace.publish_seq;
}
static volatile pft_record_t *slot(uint32_t ms,uint32_t cycles,uint32_t event)
{
    if(have_ms && (uint32_t)(ms-latest_ms)>=UINT32_C(0x80000000)) {
        inc(&g_prefault_trace.regressions); return NULL;
    }
    have_ms=true; latest_ms=ms;
    volatile pft_record_t *r=&g_prefault_trace.records[ms%PFT_CAPACITY];
    if(!r->valid || r->at_ms!=ms) {
        *r=(pft_record_t){.valid=1,.at_ms=ms,.first_cycles=cycles,
            .min_remaining_cycles=UINT32_MAX};
    } else count(&r->coalesced);
    r->last_cycles=cycles; r->events|=event; count(&r->samples); inc(&g_prefault_trace.samples);
    return r;
}
void pft_event(uint32_t ms,uint32_t cycles,uint32_t event)
{ (void)slot(ms,cycles,event); }
void pft_systick(bool pending) { pending_tick=pending; }
void pft_service(rt_clock_t entry,rt_clock_t end)
{
    volatile pft_record_t *r=slot(end.ms,end.cycles,PFT_SAFETY);
    if(r!=NULL) r->service_cycles=end.cycles-entry.cycles;
}
bool pft_state(const uart_transport_t *u,uint32_t event,uint32_t flags,const ut_rx_cut_t *cut)
{
    uint32_t ms=port.ms(port.context), cycles=port.cycles(port.context);
    volatile pft_record_t *r=slot(ms,cycles,event);
    if(r==NULL) return false;
    if((r->flags&PFT_STATE_VALID)==0) { r->first_generation=u->rx_generation; r->first_recoveries=u->stats.recoveries; }
    r->state_ms=ms; flags|=PFT_STATE_VALID;
    uint32_t head=u->head,tail=u->tail;
    if(u->ready) flags|=PFT_READY;
    if(u->fault) flags|=PFT_FAULT;
    if(u->offline) flags|=PFT_OFFLINE;
    if(u->recovering) flags|=PFT_RECOVERING;
    if(u->parser.used!=0) flags|=PFT_PARTIAL;
    if(u->discard_partial) flags|=PFT_DISCARD;
    if(u->pending_valid) flags|=PFT_TX_PENDING;
    if(cut!=NULL) { flags|=PFT_CUT_VALID; if(cut->bytes_pending) flags|=PFT_RX_PENDING; }
    r->head=head; r->tail=tail; r->parser_used=(uint32_t)u->parser.used;
    r->generation=u->rx_generation; r->recoveries=u->stats.recoveries;
    r->tx_state=(uint32_t)u->tx_state; r->tx_events=u->event_head-u->event_tail;
    r->faults=u->active_fault_reasons;
    if(head!=u->head || head-tail>UT_RX_CAPACITY) flags|=PFT_UNSTABLE;
    else if(head-tail>r->occupancy_max) r->occupancy_max=head-tail;
    if(cut!=NULL && (cut->cursor!=head || cut->generation!=u->rx_generation ||
        cut->recoveries!=u->stats.recoveries)) flags|=PFT_UNSTABLE;
    /* Transport-only sites do not know GL flags. Preserve the last GL sample
     * in this bin, explicitly marked valid, rather than inventing false bits. */
    const uint32_t gl=PFT_INTENT|PFT_BATCH|PFT_BLOCKED|PFT_GL_VALID;
    if((flags&PFT_GL_VALID)==0) flags|=r->flags&gl;
    r->flags=flags; r->flags_seen|=flags; r->faults_seen|=r->faults;
    return true;
}
void pft_cancel(const uart_transport_t *u,const ut_rx_cut_t *cut,uint32_t origin,uint32_t since)
{
    if(!pft_state(u,PFT_CANCEL,0,cut)) return;
    volatile pft_record_t *r=&g_prefault_trace.records[latest_ms%PFT_CAPACITY];
    if(origin<32u) r->cancel_origins|=UINT32_C(1)<<origin;
    r->backlog_since_ms=since;
}
static void admission(const work_budget_t *b,wb_phase_t phase,wb_result_t result,rt_time_check_t c,uint32_t event)
{
    volatile pft_record_t *r=slot(c.at.ms,c.at.cycles,event);
    if(r==NULL) return;
    uint64_t required=(uint64_t)b->policy[phase].unit_cycles+b->exit_cycles+b->dispatch_cycles+b->irq_cycles+b->sampling_cycles;
    uint32_t remaining=c.safety_age_cycles>=c.period_cycles?0u:c.period_cycles-c.safety_age_cycles;
    /* Blocker observations must not overwrite CLOSE timing in the same ms. */
    if(phase==WB_GL_CLOSE || event==PFT_FREEZE) {
        r->admission_valid=1; r->age_cycles=c.safety_age_cycles;
        if(c.safety_age_cycles>r->max_age_cycles) r->max_age_cycles=c.safety_age_cycles;
        r->required_cycles=required>UINT32_MAX?UINT32_MAX:(uint32_t)required;
        r->remaining_cycles=remaining; if(remaining<r->min_remaining_cycles) r->min_remaining_cycles=remaining;
    }
    r->waiting=b->status->phase[WB_GL_CLOSE].waiting?1u:0u;
    r->waiting_since_ms=b->status->phase[WB_GL_CLOSE].deferred_at;
    r->last_phase=(uint32_t)phase; r->last_result=(uint32_t)result;
    uint32_t reasons=0;
    if(required>=remaining) reasons|=PFT_BUDGET;
    if(c.control_due) reasons|=PFT_DUE;
    if(pending_tick) reasons|=PFT_SYSTICK;
    r->defer_reasons|=reasons;
    if(phase==WB_GL_CLOSE) r->close_defer_reasons|=reasons;
    if(result==WB_DEFER && (unsigned)phase<32u) r->blocking_phases|=UINT32_C(1)<<(unsigned)phase;
    if(phase==WB_GL_CLOSE && result==WB_ALLOW) count(&r->close_allow);
    if(phase==WB_GL_CLOSE && result==WB_DEFER) count(&r->close_defer);
}
void pft_admission(const work_budget_t *b,wb_phase_t phase,wb_result_t result,rt_time_check_t c)
{ admission(b,phase,result,c,result==WB_ALLOW?PFT_ALLOW:PFT_DEFER); }
void pft_freeze(const work_budget_t *b,wb_phase_t phase,wb_reason_t reason,rt_time_check_t c)
{
    admission(b,phase,WB_FAULT,c,PFT_FREEZE);
    g_prefault_trace.freeze_ms=c.at.ms; g_prefault_trace.freeze_phase=(uint32_t)phase;
    g_prefault_trace.freeze_reason=(uint32_t)reason;
    g_prefault_trace.frozen=1; /* pft_end completes cost and even publication once. */
}
#endif
