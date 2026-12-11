#include "rx_backlog_trace.h"
#if STM32_RX_BACKLOG_TRACE
#include <stdatomic.h>
#include <string.h>

volatile rbt_status_t g_stm32_rx_trace;
static uart_transport_t *source;
static void *budget_source;
static rbt_port_t port;
static rbt_event_t wanted;
static uint32_t stage, cancel_check, cancel_since;
static bool captured, tick_valid, tick_pending, just_closed;
static rbt_record_t scratch, last_rx_record, mark_record;
static rbt_hardware_t hardware;
static rbt_admission_t admission;
static rbt_stamp_t capture_enter;

static bool live(uart_transport_t *u)
{ return u==source && source!=NULL && g_stm32_rx_trace.enabled && !g_stm32_rx_trace.frozen; }
static bool collecting(uart_transport_t *u) { return live(u) && g_stm32_rx_trace.episode_open; }
static rbt_stamp_t stamp(void) { return port.stamp!=NULL?port.stamp(port.context):(rbt_stamp_t){0}; }
static void begin(void) { ++g_stm32_rx_trace.publish_seq; atomic_thread_fence(memory_order_release); }
static void end(void) { atomic_thread_fence(memory_order_release); ++g_stm32_rx_trace.publish_seq; }
static bool clean(rbt_rx_t r)
{ return (r.flags&(RBT_READY|RBT_PENDING|RBT_PARTIAL|RBT_DISCARD|RBT_OFFLINE|RBT_FAULT))==RBT_READY; }
static void cost(rbt_stamp_t a, rbt_stamp_t b, unsigned kind)
{
    uint32_t delta=b.cycles-a.cycles;
    if(kind==2) {
        ++g_stm32_rx_trace.mark_calls;
        if(!a.cycles_valid || !b.cycles_valid) ++g_stm32_rx_trace.mark_invalid;
        else {
            g_stm32_rx_trace.mark_total_cycles+=delta;
            if(delta>g_stm32_rx_trace.mark_max_cycles) g_stm32_rx_trace.mark_max_cycles=delta;
        }
    } else if(kind==1) {
        ++g_stm32_rx_trace.admission_calls;
        if(!a.cycles_valid || !b.cycles_valid) ++g_stm32_rx_trace.admission_invalid;
        else {
            g_stm32_rx_trace.admission_total_cycles+=delta;
            if(delta>g_stm32_rx_trace.admission_max_cycles) g_stm32_rx_trace.admission_max_cycles=delta;
        }
    } else {
        ++g_stm32_rx_trace.capture_calls;
        if(!a.cycles_valid || !b.cycles_valid) ++g_stm32_rx_trace.capture_invalid;
        else {
            g_stm32_rx_trace.capture_total_cycles+=delta;
            if(delta>g_stm32_rx_trace.capture_max_cycles) g_stm32_rx_trace.capture_max_cycles=delta;
        }
    }
}
/* Called inside the main-only sequence, outside PRIMASK. Adjacent identical
 * states may be coalesced; first timestamp and latest budget remain explicit. */
static void append(const rbt_record_t *r)
{
    if(g_stm32_rx_trace.count!=0) {
        uint32_t i=(g_stm32_rx_trace.next+RBT_CAPACITY-1u)%RBT_CAPACITY;
        const volatile rbt_record_t *previous=&g_stm32_rx_trace.records[i];
        if(previous->event==r->event && previous->reason==r->reason && previous->stage==r->stage &&
           memcmp((const void *)&previous->rx,&r->rx,sizeof r->rx)==0 &&
           previous->admission.valid==r->admission.valid && previous->admission.phase==r->admission.phase &&
           previous->admission.result==r->admission.result) {
            g_stm32_rx_trace.records[i].last_at=r->at;
            g_stm32_rx_trace.records[i].admission=r->admission;
            ++g_stm32_rx_trace.records[i].repeats; ++g_stm32_rx_trace.coalesced;
            return;
        }
    }
    volatile rbt_record_t *dst=&g_stm32_rx_trace.records[g_stm32_rx_trace.next];
    *dst=*r;
    dst->serial=++g_stm32_rx_trace.serial; dst->repeats=1; dst->last_at=r->at;
    g_stm32_rx_trace.next=(g_stm32_rx_trace.next+1u)%RBT_CAPACITY;
    if(g_stm32_rx_trace.count<RBT_CAPACITY) ++g_stm32_rx_trace.count;
    else ++g_stm32_rx_trace.dropped;
}

void rbt_reset(void)
{
    source=NULL; budget_source=NULL; port=(rbt_port_t){0}; wanted=0; stage=0;
    captured=tick_valid=tick_pending=just_closed=false;
    scratch=(rbt_record_t){0}; last_rx_record=(rbt_record_t){0}; admission=(rbt_admission_t){0};
    memset((void *)&g_stm32_rx_trace,0,sizeof g_stm32_rx_trace);
    g_stm32_rx_trace.version=1; g_stm32_rx_trace.capacity=RBT_CAPACITY;
}
void rbt_init(uart_transport_t *u, void *work, rbt_port_t p)
{
    /* Binding stays after valid UART/hooks; bulk reset precedes rt_start. */
    source=u; budget_source=work; port=p;
    g_stm32_rx_trace.enabled=u!=NULL?1u:0u;
}
void rbt_arm(uart_transport_t *u, uint32_t since)
{
    if(!live(u)) return;
    begin();
    ++g_stm32_rx_trace.window;
    g_stm32_rx_trace.previous_clean=g_stm32_rx_trace.last_clean;
    g_stm32_rx_trace.count=g_stm32_rx_trace.next=g_stm32_rx_trace.serial=0;
    g_stm32_rx_trace.dropped=g_stm32_rx_trace.coalesced=0;
    g_stm32_rx_trace.clean_observations=g_stm32_rx_trace.gl_fresh_rejected=0;
    for(unsigned i=0;i<RBT_EXITS;++i) g_stm32_rx_trace.exits[i]=0;
    g_stm32_rx_trace.first_clean.valid=0;
    g_stm32_rx_trace.first_frame_defer_valid=0;
    g_stm32_rx_trace.episode_open=1; just_closed=false;
    cancel_since=since;
    admission.valid=0;
    end();
    rbt_sample(u,RBT_ARM);
}
void rbt_stage(uart_transport_t *u, rbt_stage_t s)
{
    if(!live(u)) return;
    stage=(uint32_t)s;
    if(s==RBT_GL_ENTRY) just_closed=false;
}
void rbt_systick_pending(bool pending)
{
    if(source==NULL || g_stm32_rx_trace.frozen) return;
    tick_valid=true; tick_pending=pending;
}
void rbt_admission(void *work, wb_phase_t phase, wb_result_t result,
                   uint32_t ms, uint32_t cycles, uint32_t age,
                   uint32_t required, uint32_t remaining, bool due)
{
    if(work!=budget_source || !live(source) ||
       (!g_stm32_rx_trace.episode_open && !just_closed) ||
       (result==WB_ALLOW && phase!=WB_RX_FRAME)) return;
    rbt_stamp_t a=stamp();
    admission=(rbt_admission_t){1,(uint32_t)phase,(uint32_t)result,ms,cycles,age,
        required,remaining,due?1u:0u,tick_valid?1u:0u,tick_pending?1u:0u};
    begin(); cost(a,stamp(),1); end();
}
void rbt_expect_cut(uart_transport_t *u, rbt_event_t point)
{
    if(!collecting(u)) return;
    wanted=point; captured=false; capture_enter=stamp();
}
/* Existing RX cut lock is held. Only bounded scalar reads/peek and clock;
 * never append records, parse, allocate, call HAL drivers, or read UART DR.
 * The configured clock may perform the bounded HAL tick read. */
void rbt_cut_locked(uart_transport_t *u, const ut_rx_cut_t *c)
{
    if(wanted==0 || !collecting(u)) return;
    uint32_t flags=(c->bytes_pending?RBT_PENDING:0u)|(c->parser_partial?RBT_PARTIAL:0u)|
        (c->discard_partial?RBT_DISCARD:0u)|(c->ready?RBT_READY:0u)|
        (c->offline?RBT_OFFLINE:0u)|(c->active_fault?RBT_FAULT:0u)|
        (c->stream_fault?RBT_STREAM_HISTORY:0u);
    scratch.rx=(rbt_rx_t){c->generation,u->head,u->tail,(uint32_t)u->parser.used,
        (uint32_t)u->parser.state,c->recoveries,flags,0,0,u->last_rx_ms};
    if(u->head!=u->tail && (uint32_t)(u->head-u->tail)<=UT_RX_CAPACITY) {
        scratch.rx.next_byte=u->rx[u->tail%UT_RX_CAPACITY].byte;
        scratch.rx.next_at_ms=u->rx[u->tail%UT_RX_CAPACITY].at_ms;
        scratch.rx.flags|=RBT_NEXT_VALID;
    }
    if(clean(scratch.rx)) scratch.rx.flags|=RBT_CLEAN;
    scratch.at=stamp(); scratch.rx_at=scratch.at;
    if(wanted==RBT_CANCEL) {
        hardware=(rbt_hardware_t){0};
        if(port.hardware!=NULL) port.hardware(port.context,&hardware);
    }
    captured=true;
}
void rbt_cut_finished(uart_transport_t *u)
{
    if(wanted==0 || !captured || !collecting(u)) return;
    rbt_event_t point=wanted; wanted=0; captured=false;
    scratch.event=(uint32_t)point; scratch.reason=0; scratch.stage=stage;
    scratch.admission=admission;
    begin();
    /* CANCEL is sampled AFTER GL decided to cancel. A line becoming clean at
     * that later instant must not masquerade as a missed pre-decision clean. */
    if(point!=RBT_CANCEL && (scratch.rx.flags&RBT_CLEAN)!=0) {
        ++g_stm32_rx_trace.clean_observations;
        g_stm32_rx_trace.last_clean.at=scratch.at;
        g_stm32_rx_trace.last_clean.rx=scratch.rx;
        g_stm32_rx_trace.last_clean.valid=1;
        if(!g_stm32_rx_trace.first_clean.valid)
            g_stm32_rx_trace.first_clean=g_stm32_rx_trace.last_clean;
    }
    append(&scratch);
    scratch.serial=g_stm32_rx_trace.serial; scratch.repeats=1; scratch.last_at=scratch.at;
    last_rx_record=scratch;
    if(point==RBT_CANCEL) {
        g_stm32_rx_trace.cancel.check_at_ms=cancel_check;
        g_stm32_rx_trace.cancel.backlog_since_ms=cancel_since;
        g_stm32_rx_trace.cancel.record=scratch;
        g_stm32_rx_trace.cancel.hardware=hardware;
        g_stm32_rx_trace.cancel.valid=1;
        cost(capture_enter,stamp(),0);
        end(); atomic_thread_fence(memory_order_release);
        g_stm32_rx_trace.frozen=1; /* Last publication: frozen implies stable even sequence. */
    } else { cost(capture_enter,stamp(),0); end(); }
}
void rbt_sample(uart_transport_t *u, rbt_event_t point)
{
    if(!collecting(u)) return;
    rbt_expect_cut(u,point); (void)ut_rx_cut(u);
}
void rbt_after_unit(uart_transport_t *u)
{
    if(!collecting(u) || u->parser.used!=0 || u->discard_partial || u->head!=u->tail) return;
    rbt_sample(u,RBT_AFTER_UNIT); /* After callback AND work_end, never mid-frame loan. */
}
static void mark(uart_transport_t *u, rbt_event_t event, uint32_t reason)
{
    if(!live(u) || (!g_stm32_rx_trace.episode_open && !just_closed)) return;
    rbt_stamp_t a=stamp();
    mark_record=last_rx_record; mark_record.event=(uint32_t)event; mark_record.reason=reason;
    mark_record.stage=stage; mark_record.at=stamp(); mark_record.admission=admission;
    begin(); append(&mark_record); cost(a,stamp(),2); end();
}
void rbt_exit(uart_transport_t *u, rbt_exit_t reason, ut_poll_result_t result)
{
    if(!collecting(u)) return;
    if(reason==RBT_EXIT_FAULT) admission.valid=0; /* End-monitor fault is not a new admission decision. */
    /* DONE uses the exact existing UT_FINAL sample; recovery DONE has no such
     * certificate. Other exits sample now, after callback lifetime has ended. */
    if(reason!=RBT_EXIT_DONE) rbt_sample(u,RBT_EXIT_SAMPLE);
    begin(); ++g_stm32_rx_trace.exits[reason]; end();
    mark(u,RBT_UT_EXIT,(uint32_t)reason);
    if(reason==RBT_EXIT_RX_FRAME_DEFER && !g_stm32_rx_trace.first_frame_defer_valid) {
        begin(); g_stm32_rx_trace.first_frame_defer=last_rx_record;
        g_stm32_rx_trace.first_frame_defer.event=RBT_UT_EXIT;
        g_stm32_rx_trace.first_frame_defer.reason=(uint32_t)reason;
        g_stm32_rx_trace.first_frame_defer_valid=1; end();
    }
    (void)result;
}
void rbt_gl_defer(uart_transport_t *u, wb_phase_t phase, wb_result_t result)
{
    if(result==WB_FAULT && live(u)) admission.valid=0;
    if(result!=WB_ALLOW) mark(u,RBT_GL_DEFER,((uint32_t)phase<<8)|(uint32_t)result);
}
void rbt_gl_fresh_result(uart_transport_t *u, bool accepted)
{
    if(!collecting(u)) return;
    if(!accepted) { begin(); ++g_stm32_rx_trace.gl_fresh_rejected; end(); }
    mark(u,RBT_GL_FRESH_RESULT,accepted?1u:0u);
    if(accepted) rbt_closed(u);
}
void rbt_closed(uart_transport_t *u)
{
    if(!collecting(u)) return;
    mark(u,RBT_GL_CLOSED,0);
    begin(); g_stm32_rx_trace.episode_open=0; just_closed=true; end();
}
void rbt_freeze(uart_transport_t *u, uint32_t checked_at, uint32_t since)
{
    if(!collecting(u)) return;
    cancel_check=checked_at; cancel_since=since;
    rbt_sample(u,RBT_CANCEL);
}
#else
typedef int rbt_disabled_translation_unit;
#endif
