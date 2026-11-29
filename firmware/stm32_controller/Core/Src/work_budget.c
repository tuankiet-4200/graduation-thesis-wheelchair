#include "work_budget.h"
#include "rx_backlog_trace.h"
#include "prefault_trace.h"
#include <stdatomic.h>

static void publish_begin(volatile wb_status_t *s)
{ ++s->publish_seq; atomic_thread_fence(memory_order_release); }
static void publish_end(volatile wb_status_t *s)
{ atomic_thread_fence(memory_order_release); ++s->publish_seq; }

bool wb_init(work_budget_t *b, wb_port_t p, volatile wb_status_t *s, bool experimental)
{
    if (b==NULL || b->initialized || s==NULL || p.inspect==NULL ||
        p.context_valid==NULL || p.fault==NULL) return false;
    b->port=p; b->status=s; b->initialized=true; b->experimental=experimental;
    s->version=2; s->enabled=1; s->experimental=experimental?1u:0u;
    return true;
}

/* Called only at an unlocked unit boundary, never inside a parser callback or
 * prepared transaction. Main-only fault hook may invalidate M2 authority. */
static void fail(work_budget_t *b, wb_phase_t p, wb_reason_t why,
                 rt_time_check_t c, uint32_t elapsed)
{
    volatile wb_status_t *s=b->status;
    publish_begin(s);
    ++s->faults; s->last_phase=(uint32_t)p; s->last_reason=(uint32_t)why;
    if (why==WB_UNSCHEDULABLE || why==WB_STARVATION || why==WB_CONTEXT) {
        ++s->unschedulable; b->disabled=true;
    }
    if (why==WB_UNIT_OVERRUN || why==WB_RELEASE_CROSSED || why==WB_INTERVAL) {
        ++s->overruns; ++s->phase[p].overruns;
        if (p==WB_RECOVERY) b->disabled=true; /* Never abort/reinit in a storm. */
    }
    s->disabled=b->disabled?1u:0u;
    if (!s->first_fault.valid) {
        s->first_fault=(wb_fault_snapshot_t){.phase=(uint32_t)p,.reason=(uint32_t)why,
            .kind=(uint32_t)b->policy[p].kind,.at_ms=c.at.ms,.start_cycles=c.at.cycles-elapsed,
            .end_cycles=c.at.cycles,.elapsed_cycles=elapsed,.unit_cycles=b->policy[p].unit_cycles,
            .safety_age_cycles=c.safety_age_cycles};
        s->first_fault.valid=1;
    }
    publish_end(s);
    PFT_CALL(pft_freeze(b,p,why,c)); /* Before Runtime/Safety fault callback. */
    b->port.fault(b->port.context,why,p);
}

wb_result_t wb_begin(void *context, wb_phase_t p)
{
    work_budget_t *b=context;
    if (b==NULL || !b->initialized || p<=WB_NONE || p>=WB_PHASES) return WB_FAULT;
    if (!b->port.context_valid(b->port.context)) return WB_FAULT; /* No ISR mutation. */
    if (b->disabled) return WB_FAULT;
    rt_time_check_t c=b->port.inspect(b->port.context);
    if (b->active!=WB_NONE) {
        fail(b,p,WB_CONTEXT,c,0); return WB_FAULT;
    }
    if (!c.available || c.fault_bits!=0) { fail(b,p,WB_CLOCK,c,0); return WB_FAULT; }
    if (c.safety_age_cycles>c.deadline_cycles) { fail(b,p,WB_INTERVAL,c,0); return WB_FAULT; }
    uint64_t required=(uint64_t)b->policy[p].unit_cycles+b->exit_cycles+b->dispatch_cycles+
                      b->irq_cycles+b->sampling_cycles;
    if (b->defer_limit_ms==0 || (b->policy[p].kind!=WB_VERIFIED && b->policy[p].kind!=WB_ENGINEERING) ||
        (b->policy[p].kind==WB_ENGINEERING && !b->experimental) ||
        b->policy[p].unit_cycles==0 || b->control_cycles==0 || required>UINT32_MAX ||
        required+b->control_cycles>=c.period_cycles) {
        fail(b,p,WB_UNSCHEDULABLE,c,0); return WB_FAULT;
    }
    bool defer=c.control_due || c.safety_age_cycles>=c.period_cycles ||
        required>=c.period_cycles-c.safety_age_cycles;
    volatile wb_status_t *s=b->status;
    /* Maintenance has no pending RX closure. Only its starvation escalation
     * is optional; admission, clock, interval and elapsed checks stay intact. */
    bool optional=p==WB_APP_PUBLISH || p==WB_UART_PUBLISH || p==WB_MAIN_AUX ||
        p==WB_GL_POST_MAINTENANCE;
    if (defer && !optional && s->phase[p].waiting &&
        (uint32_t)(c.at.ms-s->phase[p].deferred_at)>=b->defer_limit_ms) {
        /* Absolute, configured wait limit. No retry loop or timer refresh. */
        fail(b,p,WB_STARVATION,c,0); return WB_FAULT;
    }
    publish_begin(s);
    s->phase[p].budget_cycles=b->policy[p].unit_cycles;
    s->phase[p].kind=(uint32_t)b->policy[p].kind;
    s->last_phase=(uint32_t)p; s->remaining_cycles=c.safety_age_cycles>=c.period_cycles?0u:
        c.period_cycles-c.safety_age_cycles;
    s->required_cycles=(uint32_t)required;
    s->exit_cycles=b->exit_cycles; s->dispatch_cycles=b->dispatch_cycles;
    s->irq_cycles=b->irq_cycles; s->sampling_cycles=b->sampling_cycles; s->control_cycles=b->control_cycles;
    if (defer) {
        ++s->deferred; ++s->phase[p].deferred;
        if (!s->phase[p].waiting) { s->phase[p].waiting=true; s->phase[p].deferred_at=c.at.ms; }
    } else {
        ++s->allowed; ++s->phase[p].allowed; s->phase[p].waiting=false;
        b->active=p; b->start_cycles=c.at.cycles; s->active=(uint32_t)p;
    }
    publish_end(s);
#if STM32_PREFAULT_TRACE
    if (p==WB_GL_CLOSE || (defer && p!=WB_APP_PUBLISH && p!=WB_MAIN_AUX)) {
        PFT_CALL(pft_admission(b,p,defer?WB_DEFER:WB_ALLOW,c));
    }
#endif
    RBT_CALL(rbt_admission(b,p,defer?WB_DEFER:WB_ALLOW,c.at.ms,c.at.cycles,
        c.safety_age_cycles,(uint32_t)required,s->remaining_cycles,c.control_due));
    return defer?WB_DEFER:WB_ALLOW;
}

bool wb_end(void *context, wb_phase_t p)
{
    work_budget_t *b=context;
    if (b==NULL || !b->initialized || p<=WB_NONE || p>=WB_PHASES) return false;
    if (!b->port.context_valid(b->port.context)) return false;
    rt_time_check_t c=b->port.inspect(b->port.context);
    if (b->active!=p) {
        fail(b,p,WB_CONTEXT,c,0); return false;
    }
    uint32_t elapsed=c.at.cycles-b->start_cycles;
    volatile wb_status_t *s=b->status;
    publish_begin(s);
    ++s->phase[p].completed;
    if (elapsed>s->phase[p].max_cycles) s->phase[p].max_cycles=elapsed;
    b->active=WB_NONE; s->active=0;
    if (p==WB_RECOVERY) {
        /* Recovery work belongs to a faulted stream. It may return BUSY, but
         * RX cannot resume until UT certifies quiescence/rearm. Old RX budget
         * wait episodes must not leak into the later recovered stream. */
        s->phase[WB_RX_BYTE].waiting=s->phase[WB_RX_FRAME].waiting=false;
        s->phase[WB_GL_CLOSE].waiting=s->phase[WB_GL_TX].waiting=false;
    }
    publish_end(s);
    wb_reason_t why=WB_NO_FAULT;
    if (!c.available || c.fault_bits!=0) why=WB_CLOCK;
    else if (c.safety_age_cycles>c.deadline_cycles) why=WB_INTERVAL;
    else if ((uint64_t)elapsed>(uint64_t)b->policy[p].unit_cycles+b->irq_cycles) why=WB_UNIT_OVERRUN;
    else if (c.safety_age_cycles>=c.period_cycles) why=WB_RELEASE_CROSSED;
    if (why!=WB_NO_FAULT) { fail(b,p,why,c,elapsed); return false; }
    return true;
}
