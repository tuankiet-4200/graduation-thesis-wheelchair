#include "grant_link.h"
#include "prefault_trace.h"
#define PFT_GL(g,event,cut) PFT_CALL(pft_state((g)->uart,event,PFT_GL_VALID| \
    ((g)->close_pending?PFT_INTENT:0u)|((g)->safety->batch_open?PFT_BATCH:0u)| \
    ((g)->safety->blocked?PFT_BLOCKED:0u),cut))
#include "uart_profile.h"
#include "rx_backlog_trace.h"
#include <stdatomic.h>

static uint32_t clock_now(grant_link_t *g)
{
    return g->uart->port.now_ms(g->uart->port.context);
}

#if STM32_M9_M2_DIAGNOSTICS
volatile m9_m2_diag_t g_m9_m2_diag;
static m9_m2_snapshot_t m2_snapshot(grant_link_t *g, m9_m2_stage_t stage,
                                   ut_rx_cut_t cut, uint32_t now)
{
    const safety_fsm_t *f=g->safety;
    const sf_core_t *c=sf_current_const(f);
    m9_m2_snapshot_t s={.at_ms=now,.stage=(uint32_t)stage,.state=(uint32_t)c->state,
        .phase=c->grants.phase,.reason=(uint32_t)c->reason,.faults=f->active_faults,
        .blocked_at=f->blocked_at,.physical_since=g->rx_backlog_since,
        .flags=(cut.bytes_pending?1u:0u)|(cut.parser_partial?2u:0u)|
            (cut.discard_partial?4u:0u)|(cut.active_fault?8u:0u)|(cut.ready?16u:0u)|
            (cut.offline?32u:0u)|(g->rx_backlog_active?64u:0u)|
            (f->blocked?128u:0u)|(f->batch_open?256u:0u)|(f->batch_restricted?512u:0u)|
            (f->prepared?1024u:0u)|(f->ack_pending?2048u:0u),
        .cursor=cut.cursor,.generation=cut.generation,.parser_used=(uint32_t)g->uart->parser.used,
        .staged=(uint32_t)f->staged_count,.committed=f->committed,.rollbacks=f->rollbacks,
        .rc_reason=(uint32_t)g->status.commit.reason,.commit_check=(uint32_t)g->commit.check,
        .last_ut=(uint32_t)g->status.last_ut,.epoch_lo=(uint32_t)c->grants.epoch,
        .epoch_hi=(uint32_t)(c->grants.epoch>>32)};
    if (f->staged_count!=0) {
        const proto_packet_t *p=&f->staged[0];
        s.candidate_epoch_lo=(uint32_t)p->epoch;
        s.candidate_epoch_hi=(uint32_t)(p->epoch>>32);
        s.candidate_seq=p->seq; s.candidate_command=p->body.report.command_id;
        s.candidate_flags=p->body.report.flags;
    }
    return s;
}
static void m2_observe(grant_link_t *g, m9_m2_stage_t stage, ut_rx_cut_t cut, uint32_t now)
{
    volatile m9_m2_diag_t *d=&g_m9_m2_diag;
    if (d->frozen || g_sf_ack_diag.recoveries_committed==0) return;
    d->version=1; d->tracking=1;
    volatile m9_m2_episode_t *e=&d->episode;
    if (!g->safety->blocked) {
        if (e->valid) {
            /* Publication has already retired the REAL M2 episode. Record
             * that successful closing attempt before retiring this trace. */
            if (stage==M9_M2_CLOSE) {
                uint32_t reason=(uint32_t)g->status.commit.reason;
                ++e->close_attempts;
                if (reason<14u) ++e->rc_reason_counts[reason];
                if (reason==RC_ACCEPTED) ++e->close_ok;
            }
            e->terminal=m2_snapshot(g,stage,cut,now);
            ++d->retired; d->last_retired_at=now; d->last_retired_stage=(uint32_t)stage;
            e->valid=0;
        }
        return;
    }
    if (!e->valid || e->blocked_at!=g->safety->blocked_at) {
        *e=(m9_m2_episode_t){.blocked_at=g->safety->blocked_at};
        e->start=m2_snapshot(g,stage,cut,now); e->valid=1; ++d->episodes;
    }
    if (stage==M9_M2_RX) {
        if (g->status.last_ut==UT_POLL_YIELD) ++e->rx_yields;
        if (cut.ready && !cut.offline && !cut.active_fault && !cut.bytes_pending &&
            !cut.parser_partial && !cut.discard_partial) {
            ++e->clean_observations; e->last_clean_ms=now;
        }
    }
    if (stage==M9_M2_POST && (cut.bytes_pending || cut.parser_partial || cut.discard_partial))
        ++e->post_dirty;
    if (stage==M9_M2_CLOSE) {
        ++e->close_attempts;
        uint32_t reason=(uint32_t)g->status.commit.reason;
        if (reason<14u) ++e->rc_reason_counts[reason];
        if (reason==RC_ACCEPTED) ++e->close_ok;
        else {
            m9_m2_snapshot_t s=m2_snapshot(g,stage,cut,now);
            if (e->close_attempts==1u) e->first_retry=s;
            e->last_retry=s;
        }
    }
    if (sf_current(g->safety)->reason==SAFE_RX_BACKLOG) {
        e->terminal=m2_snapshot(g,stage,cut,now);
        atomic_thread_fence(memory_order_release);
        d->frozen=1; /* Immutable evidence, never read by permission code. */
    }
}
#define M2_OBSERVE(g,stage,cut,now) m2_observe(g,stage,cut,now)
#else
#define M2_OBSERVE(g,stage,cut,now) ((void)0)
#endif

#if STM32_M9_LOCAL_ACK
volatile m9_rx_diag_t g_m9_rx_diag;
static void m9_rx_fault(grant_link_t *g, volatile m9_rx_fault_t *d)
{
    if (d->valid) return;
    m9_rx_fault_t s={.at_ms=clock_now(g),.backlog_since_ms=g->rx_backlog_since,
        .blocked_at_ms=g->safety->blocked_at,.polls=g->status.polls,
        .state=(uint32_t)sf_current(g->safety)->state,
        .reason=(uint32_t)sf_current(g->safety)->reason,.faults=g->safety->active_faults,
        .cut=ut_rx_cut(g->uart)};
    uint32_t key=g->uart->port.lock(g->uart->port.context);
    s.head=g->uart->head; s.tail=g->uart->tail;
    s.parser_used=(uint32_t)g->uart->parser.used;
    g->uart->port.unlock(g->uart->port.context,key);
    *d=s; d->valid=1;
}
static void m9_rx_m2(grant_link_t *g)
{
    if (sf_current(g->safety)->reason==SAFE_RX_BACKLOG) {
        M2_OBSERVE(g,M9_M2_FAULT,ut_rx_cut(g->uart),clock_now(g));
        m9_rx_fault(g,&g_m9_rx_diag.m2);
    }
}
#endif

static ge_token_t token(ut_ticket_t t)
{
    return (ge_token_t){t.epoch,t.application_generation,t.seq};
}

static bool same_ticket(ut_ticket_t a, ut_ticket_t b)
{
    return a.transfer_id==b.transfer_id && ge_token_equal(token(a),token(b));
}

static void request_cancel(grant_link_t *g, gl_cancel_origin_t origin,
                           const ut_rx_cut_t *cut, ge_result_t start_result,
                           uint32_t event_at_ms)
{
    volatile gl_cancel_status_t *d=&g->cancel;
    bool timebase=(g->safety->active_faults & SF_FAULT_TIMEBASE)!=0;
    ++d->publish_seq;
    atomic_thread_fence(memory_order_release);
    ++d->count[origin];
    if (timebase) ++d->after_timebase[origin];
    else ++d->before_timebase[origin];
    if (!d->first.valid) {
        d->first=(gl_cancel_snapshot_t){.at_ms=clock_now(g),.origin=(uint32_t)origin,
            .timebase_latched=timebase?1u:0u,.fault_mask=g->safety->active_faults,
            .mapped=g->mapped?1u:0u,.started=g->started?1u:0u,
            .cancellation_requested=g->cancellation_requested?1u:0u,
            .link_generation=g->generation,.link_recoveries=g->recoveries,
            .backlog_since_ms=g->rx_backlog_since,.event_at_ms=event_at_ms,
            .start_result=start_result,.safety_epoch=sf_current(g->safety)->grants.epoch,
            .ticket=g->ticket,.cut=cut!=NULL?*cut:ut_rx_cut(g->uart),
            .last_clean=d->last_clean};
        atomic_thread_fence(memory_order_release);
        d->first.valid=1;
    }
    atomic_thread_fence(memory_order_release);
    ++d->publish_seq;
    /* Diagnostics do not coalesce, suppress or otherwise change this request. */
    PFT_CALL(pft_cancel(g->uart,cut,(uint32_t)origin,g->rx_backlog_since));
    ut_request_recovery(g->uart,UT_FAULT_CANCEL);
}

static void enforce_guard(grant_link_t *g, uint32_t faults, uint32_t now)
{
#if STM32_DEMO_RUNTIME
    /* D3.2: permission health is distinct from the immutable output inhibit.
     * Only health() retires owned session/transport conditions. */
    uint32_t guarded=faults;
    if (!g->safety->output_inhibited) guarded|=SF_FAULT_GUARD;
    if (g->safety->active_faults!=guarded)
#else
    /* Compiled-in M3.3B barrier, independent of incoming packet contents and
     * mutable diagnostics. UART/HELLO can never clear either permission fault. */
    uint32_t guarded=faults | SF_FAULT_GUARD | SF_FAULT_TRANSPORT;
    if (g->safety->active_faults!=guarded || sf_current(g->safety)->state!=SF_FAULT_LATCHED)
#endif
        sf_set_faults(g->safety,guarded,now);
    mock_motor_t *m=&g->safety->motor;
    if (m->output.enabled || m->output.left!=0 || m->output.right!=0) {
        ++g->status.guard_violations;
        mock_motor_apply(m,PROTO_STOP,false,SAFE_GUARD,now);
    }
}

static void drain_events(grant_link_t *g)
{
    ut_tx_event_t e;
    for (size_t i=0;i<UT_TX_EVENTS && ut_take_tx_event(g->uart,&e);++i) {
        if (!g->mapped || !same_ticket(g->ticket,e.ticket)) {
            ++g->status.stale_events; continue;
        }
        ge_result_t result;
        g->status.last_event_at_ms=e.at_ms;
        if (e.type==UT_EVENT_START) {
            if (g->started) { ++g->status.stale_events; continue; }
            result=sf_tx_start(g->safety,token(e.ticket),e.at_ms,GE_START_ACCEPTED);
            g->started=true;
            ++g->status.starts;
            if (result!=GE_OK) {
                ++g->status.dispatch_errors;
                request_cancel(g,GL_CANCEL_START_REJECTED,NULL,result,e.at_ms);
            }
        } else {
            if (e.type==UT_EVENT_TC) {
                result=sf_tx_tc(g->safety,token(e.ticket),e.at_ms);
                ++g->status.completions;
            } else {
                result=e.started ? sf_tx_fail(g->safety,token(e.ticket),e.at_ms) :
                    sf_tx_start(g->safety,token(e.ticket),e.at_ms,GE_START_FAILED);
                ++g->status.failures;
            }
            g->mapped=false;
            g->cancellation_requested=false;
        }
        g->status.last_tx=result;
    }
}

static bool mapping_live(const grant_link_t *g)
{
    const grant_engine_t *e=&sf_current(g->safety)->grants;
    if (!g->started)
        return e->created.state==GE_CREATED && ge_token_equal(e->created.token,token(g->ticket));
    if (!e->tx_busy || e->epoch!=g->ticket.epoch) return false;
    for (size_t i=0;i<GE_SLOTS;++i)
        if (e->issued[i].state==GE_ISSUED && e->issued[i].phase==e->phase &&
            ge_token_equal(e->issued[i].token,token(g->ticket))) return true;
    return false;
}

static ut_rx_cut_t health(grant_link_t *g, uint32_t extra)
{
    ut_rx_cut_t cut=ut_rx_cut(g->uart);
    uint32_t now=clock_now(g); /* Never tick M2 with a timestamp older than TX history. */
    uint32_t faults=g->safety->active_faults | extra;
    if (cut.recoveries!=g->recoveries) {
        /* This counter certifies abort/quiescence, flush and successful RX arm.
         * Clear only the repaired physical-stream condition, never the latch
         * or peer-readiness fault. Sticky UT history remains visible. */
        sf_transport_recovered(g->safety,now);
        if (g->mapped) { ++g->status.dispatch_errors; g->mapped=false; }
        g->cancellation_requested=false;
        g->recoveries=cut.recoveries;
        g->have_hello=false;
        g->rx_backlog_active=false; /* Certified flush retires the old RX episode. */
        g->close_pending=false; /* Recovery discarded the old RX transaction. */
        g->post_pending=false; /* Drop its hint, not the outstanding WB wait. */
        PFT_GL(g,PFT_INVALIDATE,&cut);
        faults&=~(uint32_t)SF_FAULT_RX_STREAM;
#if STM32_DEMO_RUNTIME
        /* Quiescence/rearm, not ready/HELLO, repairs uncertain physical TX.
         * Session GUARD remains until a new validated HELLO and clean cut. */
        faults&=~(uint32_t)SF_FAULT_TRANSPORT;
        g->demo_session_ready=false;
#endif
        ++g->status.recovery_sessions;
    } else if (cut.generation!=g->generation) {
        /* Cursor wrap is not a certificate of TX quiescence. Fail closed and
         * establish an explicit recovered session before accepting more RX. */
        request_cancel(g,GL_CANCEL_GENERATION_MISMATCH,&cut,GE_OK,0);
        g->close_pending=false;
        g->post_pending=false;
        cut.active_fault=true; cut.ready=false;
        PFT_GL(g,PFT_INVALIDATE,&cut);
    }
    g->generation=cut.generation;
    if (g->observed_epoch!=sf_current(g->safety)->grants.epoch) g->have_hello=false;
    g->observed_epoch=sf_current(g->safety)->grants.epoch;
    if (cut.active_fault || cut.offline || !cut.ready) faults|=SF_FAULT_RX_STREAM;
#if STM32_DEMO_RUNTIME
    const grant_engine_t *engine=&sf_current(g->safety)->grants;
    if (cut.active_fault || cut.offline || !cut.ready || !engine->transport_ok)
        g->demo_session_ready=false;
    if (!engine->transport_ok) faults|=SF_FAULT_TRANSPORT;
    if (!g->demo_session_ready || engine->epoch==0 || !g->safety->output_inhibited)
        faults|=SF_FAULT_GUARD;
    else if (cut.ready && !cut.active_fault && !cut.offline &&
             !cut.bytes_pending && !cut.parser_partial && !cut.discard_partial &&
             engine->transport_ok)
        faults&=~(uint32_t)SF_FAULT_GUARD;
    /* Ordinary partial RX never reasserts session GUARD after it was cleared.
     * ESTOP/RNG/TIMEBASE and all unrelated conditions remain untouched. */
#endif
    enforce_guard(g,faults,now);
    if (g->mapped && !mapping_live(g) && !g->cancellation_requested) {
        request_cancel(g,GL_CANCEL_TICKET_NOT_LIVE,&cut,GE_OK,0);
        g->cancellation_requested=true;
        ++g->status.cancelled;
        cut=ut_rx_cut(g->uart);
        enforce_guard(g,g->safety->active_faults | SF_FAULT_RX_STREAM,now);
    }
    return cut;
}

static sf_rx_cut_t safety_cut(ut_rx_cut_t c)
{
    /* Historical stream_fault is acknowledged only by the recovery counter in
     * health(), after M2 epoch revocation. No atomic motion gate is claimed. */
    return (sf_rx_cut_t){c.generation,c.cursor,c.bytes_pending,c.parser_partial,
                         c.discard_partial,c.active_fault || c.offline || !c.ready};
}

static void observe_rx_backlog(grant_link_t *g, ut_rx_cut_t cut, uint32_t now)
{
    bool obstructed=cut.ready && !cut.offline && !cut.active_fault &&
        (cut.bytes_pending || cut.parser_partial || cut.discard_partial);
    if (!obstructed) {
        RBT_CALL(rbt_closed(g->uart));
        g->rx_backlog_active=false;
    }
    else if (!g->rx_backlog_active) {
        g->rx_backlog_active=true;
        g->rx_backlog_since=now;
        RBT_CALL(rbt_arm(g->uart,now));
    }
}

static bool clean_rx_cut(ut_rx_cut_t cut)
{
    return cut.ready && !cut.offline && !cut.active_fault && !cut.bytes_pending &&
        !cut.parser_partial && !cut.discard_partial;
}

static bool observe_clean_before_post(grant_link_t *g, ut_rx_cut_t final_cut)
{
    /* UT's final locked sample can prove an OLD episode ended even if an IRQ
     * arrives before this fresh sample. Both observations must belong to the
     * reconciled generation/recovery; current faults are never acknowledged
     * by this bookkeeping. DONE alone (e.g. recovery) is not a certificate. */
    RBT_CALL(rbt_expect_cut(g->uart,RBT_GL_FRESH));
    ut_rx_cut_t cut=ut_rx_cut(g->uart);
    if (!cut.ready || cut.offline || cut.active_fault || cut.generation!=g->generation ||
        cut.recoveries!=g->recoveries) {
        RBT_CALL(rbt_gl_fresh_result(g->uart,false));
        return false;
    }
    bool certified=clean_rx_cut(final_cut) && final_cut.generation==cut.generation &&
        final_cut.recoveries==cut.recoveries;
    bool fresh_clean=clean_rx_cut(cut);
    RBT_CALL(rbt_gl_fresh_result(g->uart,fresh_clean));
    if (!certified && !fresh_clean) return false;
    ut_rx_cut_t boundary=certified?final_cut:cut;
    uint32_t now=clock_now(g);
    /* Retire ONLY the physical episode. A dirty current cut starts its own
     * timer immediately, even if POST admission defers. M2 blocked/batch,
     * faults and all fresh health/prepare/gate/offer checks stay untouched. */
    g->rx_backlog_active=false;
    if (!fresh_clean) {
        RBT_CALL(rbt_closed(g->uart));
        observe_rx_backlog(g,cut,now);
    }
    volatile gl_cancel_status_t *d=&g->cancel;
    ++d->publish_seq;
    atomic_thread_fence(memory_order_release);
    ++d->clean_before_post;
    d->last_clean=(gl_clean_observation_t){1,now,boundary.generation,boundary.cursor,boundary.recoveries};
    atomic_thread_fence(memory_order_release);
    ++d->publish_seq;
    return true;
}

static void receive_frame(void *context, const ut_frame_t *frame)
{
    grant_link_t *g=context;
    drain_events(g); /* Timely TC already queued must precede REPORT eligibility. */
    ut_rx_cut_t cut=health(g,0);
    if (cut.active_fault || cut.offline || !cut.ready || frame->rx_generation!=cut.generation) {
        ++g->status.rx_dropped; return;
    }
    uint32_t now=clock_now(g);
    sf_result_t result=rc_receive(&g->commit,frame->raw,frame->length,frame->ingress,frame->at_ms,now);
    g->status.last_rx=result;
    g->status.rx_at_ms=frame->at_ms;
    g->status.decision_at_ms=now;
    uint32_t age=now-frame->at_ms;
    if (age>g->status.max_rx_age_ms) g->status.max_rx_age_ms=age;
    /* Type access follows successful schema validation, never an untrusted
     * hint used to bypass the M1/M2 ingress validation above. */
    if (result==SF_OK && frame->raw[1]==PROTO_BRIDGE_HELLO) {
        UP_CALL(up_hello(sf_current(g->safety)->commands.bridge_id));
        ++g->status.rx_hello;
        g->have_hello=true;
#if STM32_DEMO_RUNTIME
        g->demo_session_ready=true;
#endif
        g->observed_epoch=sf_current(g->safety)->grants.epoch;
    } else if (result==SF_RESTRICTED && frame->raw[1]==PROTO_STOP_REQUEST) ++g->status.rx_stop;
    else if (frame->length>=PROTO_RAW_MIN && frame->raw[1]==PROTO_REPORT) {
        if (result==SF_STAGED) ++g->status.reports_staged;
        else ++g->status.reports_rejected;
    }
    (void)health(g,0); /* Revocation during classification cancels pending UT TX. */
}

bool gl_init(grant_link_t *g, safety_fsm_t *f, uart_transport_t *u)
{
    if (g==NULL || f==NULL || u==NULL || g->initialized || u->port.now_ms==NULL ||
        u->parser.ingress!=PROTO_STM32_FROM_BRIDGE_UART) return false;
    *g=(grant_link_t){0};
    g->cancel.version=2;
    g->safety=f; g->uart=u; g->initialized=true;
    if (!rc_init(&g->commit,f,u,&g->status.commit)) { g->initialized=false; return false; }
    ut_rx_cut_t c=ut_rx_cut(u);
    g->generation=c.generation; g->recoveries=c.recoveries;
    g->observed_epoch=sf_current(f)->grants.epoch;
    ut_set_frame_handler(u,receive_frame,g);
    (void)health(g,0);
    return true;
}

void gl_safety_tick(grant_link_t *g, uint32_t additional_faults)
{
    if (g==NULL || !g->initialized) return;
    ++g->status.safety_ticks;
    /* A newly detected time/RNG fault wins immediately over queued history. */
    if (additional_faults!=0)
        enforce_guard(g,g->safety->active_faults | additional_faults,clock_now(g));
    drain_events(g);
    (void)health(g,additional_faults);
    sf_tick(g->safety,clock_now(g));
#if STM32_M9_LOCAL_ACK
    m9_rx_m2(g);
#endif
}

static void offer_packet(grant_link_t *g, uint32_t now)
{
    proto_packet_t packet;
    ge_token_t offered;
    ge_result_t result=sf_offer_grant(g->safety,now,&offered,&packet);
    g->status.last_offer=result;
    if (result==GE_OK) {
        ++g->status.offers;
        g->status.last_token=offered;
        ut_result_t sent=ut_send(g->uart,&packet,offered.generation,&g->ticket);
        if (sent==UT_OK) {
            g->mapped=true; g->started=false; g->cancellation_requested=false;
            ++g->status.queued;
            g->status.last_transfer_id=g->ticket.transfer_id;
        } else {
            if (sent==UT_BUSY) ++g->status.busy;
            else ++g->status.dispatch_errors;
            /* No accepted UT ticket exists: terminate the reserved token. */
            (void)sf_tx_start(g->safety,offered,now,GE_START_FAILED);
        }
    }
    g->status.ticket_pending=g->mapped?1u:0u;
}

#if !STM32_DEMO_RUNTIME
static wb_result_t admit_result(grant_link_t *g, wb_phase_t p)
{
    wb_result_t r=work_begin(&g->uart->work,p);
    if (r==WB_DEFER) ++g->status.work_defers;
    if (r==WB_FAULT) ++g->status.work_faults;
    RBT_CALL(rbt_gl_defer(g->uart,p,r));
    return r;
}
static bool admit(grant_link_t *g, wb_phase_t p) { return admit_result(g,p)==WB_ALLOW; }
static bool finish(grant_link_t *g, wb_phase_t p)
{
    if (work_end(&g->uart->work,p)) return true;
    ++g->status.work_faults; return false;
}
#endif

static void backlog(grant_link_t *g, ut_rx_cut_t cut, uint32_t now)
{
    observe_rx_backlog(g,cut,now);
    if (g->rx_backlog_active && (uint32_t)(now-g->rx_backlog_since)>=SF_BACKLOG_MS) {
#if STM32_M9_LOCAL_ACK
        m9_rx_fault(g,&g_m9_rx_diag.physical);
#endif
        ++g->status.backlog_events;
        RBT_CALL(rbt_freeze(g->uart,now,g->rx_backlog_since));
        request_cancel(g,GL_CANCEL_RX_BACKLOG,&cut,GE_OK,0);
        g->rx_backlog_active=false;
        enforce_guard(g,g->safety->active_faults | SF_FAULT_RX_STREAM,now);
    }
}
static void note_obstruction(grant_link_t *g, ut_rx_cut_t cut, uint32_t now)
{
    if (cut.ready && !cut.active_fault && !cut.offline &&
        (cut.bytes_pending || cut.parser_partial || cut.discard_partial))
        /* Existing API marks M2 blocked without a trial or authority update.
         * On a NON-clean cut it retains ordinary candidates; clean cuts are
         * never passed here. M2's old-deadline/backlog guard stays effective. */
        (void)sf_discard_rx(g->safety,safety_cut(cut),now);
}

static void publish_observation(grant_link_t *g, ut_rx_cut_t cut)
{
    const grant_engine_t *snapshot=&sf_current(g->safety)->grants;
    g->status.commit.output_inhibited=g->safety->output_inhibited?1u:0u;
    g->status.commit.state=(uint32_t)sf_current(g->safety)->state;
    g->status.commit.fault_mask=g->safety->active_faults;
    g->status.no_motion_guard=1;
    g->status.hello_seen=g->have_hello?1u:0u;
    g->status.physical_ready=cut.ready && !cut.active_fault && !cut.offline?1u:0u;
    g->status.rx_generation=cut.generation;
    g->status.ticket_pending=g->mapped?1u:0u;
    g->status.epoch=snapshot->epoch;
    g->status.bridge_id=sf_current(g->safety)->commands.bridge_id;
}

#if !STM32_DEMO_RUNTIME
void gl_poll(grant_link_t *g)
{
    if (g==NULL || !g->initialized) return;
    bool clean_observed=false;
    ut_rx_cut_t cut, final_cut;
    uint32_t now;
    sf_result_t closed=SF_OK;
    UP_CALL(up_span_begin(UP_GL));
    ++g->status.polls;
    RBT_CALL(rbt_stage(g->uart,RBT_GL_ENTRY));
    /* Scheduling hint only. No prepared bank/cut survives yield. New RX,
     * pending TX events, active TX, error or recovery require normal service. */
    if (g->close_pending && (g->safety->batch_open || g->safety->blocked) && ut_idle(g->uart)) {
        PFT_GL(g,PFT_EARLY,NULL);
        g->post_pending=false;
        goto close;
    }
#if STM32_PREFAULT_TRACE
    if (g->close_pending) { PFT_GL(g,PFT_SKIP,NULL); }
    if (g->close_pending && !g->safety->batch_open && !g->safety->blocked) {
        PFT_GL(g,PFT_INVALIDATE,NULL);
    }
#endif
    if (!g->safety->batch_open && !g->safety->blocked) g->close_pending=false;
    /* Give a deferred POST an early admission opportunity. Replaying PRE/UT
     * can consume the same window on every release. Never skip RX, terminal
     * TX, queued TX, or recovery work: idle is sampled under the UT lock.
     * This hint carries no old cut/raw pointer/prepared bank across polls. */
    if (g->post_pending && ut_idle(g->uart)) goto post;
    /* Non-idle RX/TX must be serviced, but does not retire an outstanding
     * closure POST intention. No RX cut/trial bank survives this hint. */
    if (!g->safety->batch_open && !g->safety->blocked) g->post_pending=false;
    if (!admit(g,WB_GL_PRE)) goto done;
    drain_events(g);
    cut=health(g,0);
    now=clock_now(g);
    observe_rx_backlog(g,cut,now); /* Retain episode; let M1 expire idle partials first. */
    note_obstruction(g,cut,now);
    if (!finish(g,WB_GL_PRE)) goto done;
    g->status.last_ut=ut_poll_with_final_cut(g->uart,clock_now(g),UT_RX_BUDGET,&final_cut);
    if (g->status.last_ut!=UT_POLL_DONE) {
        ++g->status.yields;
        RBT_CALL(rbt_stage(g->uart,RBT_GL_RECONCILE));
        RBT_CALL(rbt_sample(g->uart,RBT_RECONCILE_ENTER));
        /* Terminal TX/fault reconciliation is independent of RX commit.
         * If budget is exhausted, main's Safety service handles it next. */
        if (admit(g,WB_GL_PRE)) {
            drain_events(g);
            cut=health(g,0); now=clock_now(g);
            note_obstruction(g,cut,now); backlog(g,cut,now);
            (void)finish(g,WB_GL_PRE);
            RBT_CALL(rbt_sample(g->uart,RBT_RECONCILE_EXIT));
        }
        goto done; /* NEVER prepare, commit or offer on an unfinished cut. */
    }
    clean_observed=observe_clean_before_post(g,final_cut);
    /* Mandatory transport service won over the early hint. Once it returns
     * DONE, retry the still-open closure before replaying POST. The unit below
     * takes a NEW health/cut and the unchanged atomic gate; final_cut is never
     * used as permission. ALLOW can still be refused on fresh RX/error state. */
    if (g->close_pending && (g->safety->batch_open || g->safety->blocked)) goto close;
post:
    RBT_CALL(rbt_stage(g->uart,RBT_GL_POST));
    /* Classify from current main-owned M2 state, never from an old cut, TX
     * progress, or the scheduling hint. Independent maintenance cannot inherit
     * a closure wait; neither phase clears the other's wait history. */
    wb_phase_t post_phase=g->safety->batch_open || g->safety->blocked ?
        WB_GL_POST : WB_GL_POST_MAINTENANCE;
    wb_result_t post=admit_result(g,post_phase);
    g->post_pending=post==WB_DEFER;
    if (post!=WB_ALLOW) {
        if (post==WB_DEFER && clean_observed) {
            ++g->cancel.publish_seq;
            atomic_thread_fence(memory_order_release);
            ++g->cancel.post_defer_after_clean;
            atomic_thread_fence(memory_order_release);
            ++g->cancel.publish_seq;
        }
        goto done;
    }
    drain_events(g);
    cut=health(g,0); now=clock_now(g);
    note_obstruction(g,cut,now); backlog(g,cut,now);
    publish_observation(g,cut);
    bool dirty=cut.bytes_pending || cut.parser_partial || cut.discard_partial || cut.active_fault || cut.offline || !cut.ready;
    bool needs_close=g->safety->batch_open || g->safety->blocked;
    if (!finish(g,post_phase)) goto done;
    if (dirty) { ++g->status.yields; goto done; }
    if (needs_close) {
close:
        PFT_GL(g,PFT_CLOSE_TRY,NULL);
        RBT_CALL(rbt_stage(g->uart,RBT_GL_CLOSE));
        wb_result_t closure=admit_result(g,WB_GL_CLOSE);
        /* ALLOW is an execution opportunity, not proof of successful closure:
         * a fresh cut/atomic gate can still reject an intervening IRQ. */
        g->close_pending=closure!=WB_FAULT;
        if (closure!=WB_ALLOW) goto done;
        drain_events(g); cut=health(g,0); now=clock_now(g);
        /* idle was merely a hint. IRQ/error/generation/TX changes after that
         * observation must not prepare or offer from a stale clean boundary. */
        note_obstruction(g,cut,now); backlog(g,cut,now);
        if (!clean_rx_cut(cut)) {
            publish_observation(g,cut);
            if (!finish(g,WB_GL_CLOSE)) g->close_pending=false;
            goto done;
        }
        size_t discarded=g->safety->staged_count;
        UP_CALL(up_span_begin(UP_PREPARE));
        closed=rc_prepare(&g->commit);
        UP_CALL((void)up_span_end(UP_PREPARE));
        if (closed==SF_OK) {
            UP_CALL(up_span_begin(UP_COMMIT));
            closed=rc_commit(&g->commit);
            UP_CALL((void)up_span_end(UP_COMMIT));
        }
        /* No checkpoint/admission/yield from prepare through finish/abort and
         * the immediate post-unlock health reconciliation. */
        drain_events(g); cut=health(g,0); now=clock_now(g);
        if (closed==SF_OK && discarded!=0 && (g->safety->active_faults&SF_FAULT_TRANSPORT)!=0) ++g->status.batches_discarded;
        backlog(g,cut,now);
        publish_observation(g,cut);
        if (closed==SF_OK) { g->close_pending=false; g->post_pending=false; }
        PFT_GL(g,closed==SF_OK?PFT_CLOSE_DONE:PFT_RETRY,&cut);
        if (!finish(g,WB_GL_CLOSE)) { g->close_pending=false; goto done; }
    }
    const grant_engine_t *e=&sf_current(g->safety)->grants;
    /* One accepted ticket at a time: no independent queue or cadence. M2 owns
     * the 20ms creation/start limits and 80ms TTL; no catch-up or retry token. */
    if (closed==SF_OK && !cut.bytes_pending && !cut.parser_partial && !cut.discard_partial && g->have_hello && !g->mapped && cut.ready &&
        !cut.active_fault && !cut.offline && !e->tx_busy &&
        (!e->have_create || (uint32_t)(now-e->last_create)>=GE_PERIOD_MS) &&
        (!e->have_start || (uint32_t)(now-e->last_start)>=GE_PERIOD_MS)) {
        RBT_CALL(rbt_stage(g->uart,RBT_GL_TX));
        if (!admit(g,WB_GL_TX)) goto done;
        now=clock_now(g);
        cut=health(g,0);
        if (cut.bytes_pending || cut.parser_partial || cut.discard_partial || cut.active_fault || cut.offline || !cut.ready) {
            (void)finish(g,WB_GL_TX); goto done;
        }
        offer_packet(g,now);
        if (!finish(g,WB_GL_TX)) goto done;
    }
done:
    UP_CALL((void)up_span_end(UP_GL));
}
#else
#if STM32_M9_RX_CHECKPOINTS
typedef struct { grant_link_t *link; void (*service)(void); } rx_service_t;
static void service_rx(void *context)
{
    rx_service_t *s=context;
    g_m9_rx_diag.timing_phase=M9_PHASE_RX_SERVICE;
    g_m9_rx_diag.rx_checkpoint_bytes=s->link->uart->slice.last_bytes;
    ++g_m9_rx_diag.rx_checkpoints;
    s->service(); /* No RX borrow or prepared bank exists at this boundary. */
    g_m9_rx_diag.timing_phase=M9_PHASE_RX_WORK;
}
#endif

bool gl_demo_ack_input(grant_link_t *g, bool held)
{
    if (g==NULL || !g->initialized || g->commit.pending || g->safety->prepared)
    {
        if (g!=NULL && g->initialized)
            SFA_CALL(sf_ack_diag_api_reject(g->safety,clock_now(g),
                g->commit.pending?SFA_API_PENDING:SFA_API_PREPARED));
        return false;
    }
    drain_events(g);
    (void)health(g,0);
    /* Synchronous local LEVEL, never a queued ACK. M2 rejects early/held/stale
     * edges. Subsequent STOP/fault/generation changes cancel the candidate;
     * only the existing fresh atomic closure can publish recovery. */
    sf_ack_input(g->safety,held,clock_now(g));
    return true;
}

void gl_demo_poll(grant_link_t *g, void (*checkpoint)(void))
{
    if (g==NULL || !g->initialized) return;
    /* Reject a misbinding before optional diagnostics call any port clock. */
    if (checkpoint==NULL || g->uart->rx_policy!=UT_RX_BOUNDED ||
        g->uart->work.begin!=NULL || g->uart->work.end!=NULL) {
        enforce_guard(g,g->safety->active_faults | SF_FAULT_TIMEBASE,clock_now(g));
        ++g->status.dispatch_errors;
        return;
    }
#if STM32_M9_LOCAL_ACK
    uint32_t diag_ms=clock_now(g);
    bool diag_clock=g->uart->commit_cycles!=NULL;
    uint32_t diag_cycles=diag_clock?g->uart->commit_cycles(g->uart->port.context):0;
    if (g_m9_rx_diag.polls) {
        uint32_t gap=diag_ms-g_m9_rx_diag.last_ms;
        if (gap>g_m9_rx_diag.max_gap_ms) g_m9_rx_diag.max_gap_ms=gap;
        if (diag_clock) {
            gap=diag_cycles-g_m9_rx_diag.last_cycles;
            if (gap>g_m9_rx_diag.max_gap_cycles) g_m9_rx_diag.max_gap_cycles=gap;
        }
    }
    g_m9_rx_diag.version=1; ++g_m9_rx_diag.polls;
    g_m9_rx_diag.last_ms=diag_ms; g_m9_rx_diag.last_cycles=diag_cycles;
    uint32_t key=g->uart->port.lock(g->uart->port.context);
    uint32_t pending=g->uart->head-g->uart->tail;
    g->uart->port.unlock(g->uart->port.context,key);
    if (pending>g_m9_rx_diag.max_pending) g_m9_rx_diag.max_pending=pending;
#endif
    ++g->status.polls;
#if STM32_M9_RX_CHECKPOINTS
    g_m9_rx_diag.timing_phase=M9_PHASE_GL_PREFIX;
#endif
    drain_events(g);
    ut_rx_cut_t cut=health(g,0), final_cut;
    uint32_t now=clock_now(g);
    observe_rx_backlog(g,cut,now);
    note_obstruction(g,cut,now);
    M2_OBSERVE(g,M9_M2_PREFIX,cut,now);
#if STM32_M9_RX_CHECKPOINTS
    rx_service_t service={g,checkpoint};
    g_m9_rx_diag.timing_phase=M9_PHASE_RX_WORK;
    g->status.last_ut=ut_poll_with_checkpoints(g->uart,now,UT_RX_SLICE_BYTES,&final_cut,service_rx,&service);
#else
    g->status.last_ut=ut_poll_with_final_cut(g->uart,now,UT_RX_SLICE_BYTES,&final_cut);
#endif
    M2_OBSERVE(g,M9_M2_RX,final_cut,clock_now(g));
#if STM32_M9_LOCAL_ACK
    uint32_t duration=diag_clock?g->uart->commit_cycles(g->uart->port.context)-diag_cycles:0;
    if (duration>g_m9_rx_diag.max_poll_cycles) g_m9_rx_diag.max_poll_cycles=duration;
    m9_rx_m2(g);
#endif
    /* Recoveries and terminal TX must reconcile even on unfinished RX. */
    drain_events(g); (void)health(g,0);
    if (g->status.last_ut==UT_POLL_DONE) (void)observe_clean_before_post(g,final_cut);
    else ++g->status.yields;
#if STM32_M9_RX_CHECKPOINTS
    g_m9_rx_diag.timing_phase=M9_PHASE_AFTER_RX;
#endif
    checkpoint(); /* No borrowed frame or prepared bank exists here. */
    drain_events(g); cut=health(g,0); now=clock_now(g);
    note_obstruction(g,cut,now); backlog(g,cut,now);
    M2_OBSERVE(g,M9_M2_POST,cut,now);
    publish_observation(g,cut);
    if (g->status.last_ut!=UT_POLL_DONE || !clean_rx_cut(cut)) return;
    sf_result_t closed=SF_OK;
    if (g->safety->batch_open || g->safety->blocked) {
        size_t discarded=g->safety->staged_count;
#if STM32_M9_RX_CHECKPOINTS
        g_m9_rx_diag.timing_phase=M9_PHASE_ATOMIC_CLOSE;
#endif
        closed=rc_prepare(&g->commit);
        if (closed==SF_OK) closed=rc_commit(&g->commit);
        M2_OBSERVE(g,M9_M2_CLOSE,ut_rx_cut(g->uart),clock_now(g));
#if STM32_M9_LOCAL_ACK
        if (closed==SF_OK) ++g_m9_rx_diag.closure_ok;
        else ++g_m9_rx_diag.closure_retry;
        m9_rx_m2(g);
#endif
        /* No checkpoint/yield between prepare and finish/abort. */
        drain_events(g); cut=health(g,0); now=clock_now(g);
        if (closed==SF_OK && discarded!=0 && (g->safety->active_faults&SF_FAULT_TRANSPORT)!=0)
            ++g->status.batches_discarded;
        backlog(g,cut,now); publish_observation(g,cut);
    }
    const grant_engine_t *e=&sf_current(g->safety)->grants;
    if (closed==SF_OK && clean_rx_cut(cut) && g->have_hello && !g->mapped && !e->tx_busy &&
        (!e->have_create || (uint32_t)(now-e->last_create)>=GE_PERIOD_MS) &&
        (!e->have_start || (uint32_t)(now-e->last_start)>=GE_PERIOD_MS)) {
        /* Recheck after all closure/reconciliation work, never use final_cut. */
#if STM32_M9_RX_CHECKPOINTS
        g_m9_rx_diag.timing_phase=M9_PHASE_OFFER;
#endif
        cut=health(g,0); now=clock_now(g);
        if (clean_rx_cut(cut)) offer_packet(g,now);
    }
}
#endif
