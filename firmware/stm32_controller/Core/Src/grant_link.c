#include "grant_link.h"

static uint32_t clock_now(grant_link_t *g)
{
    return g->uart->port.now_ms(g->uart->port.context);
}

static ge_token_t token(ut_ticket_t t)
{
    return (ge_token_t){t.epoch,t.application_generation,t.seq};
}

static bool same_ticket(ut_ticket_t a, ut_ticket_t b)
{
    return a.transfer_id==b.transfer_id && ge_token_equal(token(a),token(b));
}

static void enforce_guard(grant_link_t *g, uint32_t faults, uint32_t now)
{
    /* Compiled-in M3.3B barrier, independent of incoming packet contents and
     * mutable diagnostics. UART/HELLO can never clear either permission fault. */
    uint32_t guarded=faults | SF_FAULT_GUARD | SF_FAULT_TRANSPORT;
    if (g->safety->active_faults!=guarded || sf_current(g->safety)->state!=SF_FAULT_LATCHED)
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
                ut_request_recovery(g->uart,UT_FAULT_CANCEL);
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
        faults&=~(uint32_t)SF_FAULT_RX_STREAM;
        ++g->status.recovery_sessions;
    } else if (cut.generation!=g->generation) {
        /* Cursor wrap is not a certificate of TX quiescence. Fail closed and
         * establish an explicit recovered session before accepting more RX. */
        ut_request_recovery(g->uart,UT_FAULT_CANCEL);
        cut.active_fault=true; cut.ready=false;
    }
    g->generation=cut.generation;
    if (g->observed_epoch!=sf_current(g->safety)->grants.epoch) g->have_hello=false;
    g->observed_epoch=sf_current(g->safety)->grants.epoch;
    if (cut.active_fault || cut.offline || !cut.ready) faults|=SF_FAULT_RX_STREAM;
    enforce_guard(g,faults,now);
    if (g->mapped && !mapping_live(g) && !g->cancellation_requested) {
        ut_request_recovery(g->uart,UT_FAULT_CANCEL);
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
        ++g->status.rx_hello;
        g->have_hello=true;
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
}

void gl_poll(grant_link_t *g)
{
    if (g==NULL || !g->initialized) return;
    ++g->status.polls;
    drain_events(g);
    (void)health(g,0);
    ut_poll(g->uart,clock_now(g),UT_RX_BUDGET);
    drain_events(g);
    ut_rx_cut_t cut=health(g,0);
    uint32_t now=clock_now(g);
    bool was_blocked=g->safety->blocked;
    uint32_t blocked_at=g->safety->blocked_at;
    size_t discarded=g->safety->staged_count;
    sf_rx_cut_t c=safety_cut(cut);
    bool needs_close=g->safety->batch_open || g->safety->blocked || c.bytes_pending ||
        c.parser_partial || c.discard_partial || c.error_pending;
    sf_result_t closed=SF_OK;
    if (needs_close) {
        closed=rc_prepare(&g->commit);
        if (closed==SF_OK) closed=rc_commit(&g->commit);
        /* ISR may run immediately on gate unlock. Apply newly published
         * faults/TX events before diagnostics or any next Grant offer. */
        drain_events(g);
        cut=health(g,0);
        now=clock_now(g);
    }
    if (closed==SF_OK && discarded!=0 && (g->safety->active_faults&SF_FAULT_TRANSPORT)!=0) ++g->status.batches_discarded;
    if (was_blocked && (uint32_t)(now-blocked_at)>=SF_BACKLOG_MS &&
        closed!=SF_OK && !cut.active_fault) {
        ++g->status.backlog_events;
        ut_request_recovery(g->uart,UT_FAULT_CANCEL);
        enforce_guard(g,g->safety->active_faults | SF_FAULT_RX_STREAM,now);
    }
    const grant_engine_t *e=&sf_current(g->safety)->grants;
    /* One accepted ticket at a time: no independent queue or cadence. M2 owns
     * the 20ms creation/start limits and 80ms TTL; no catch-up or retry token. */
    if (closed==SF_OK && g->have_hello && !g->mapped && cut.ready &&
        !cut.active_fault && !cut.offline && !e->tx_busy &&
        (!e->have_create || (uint32_t)(now-e->last_create)>=GE_PERIOD_MS) &&
        (!e->have_start || (uint32_t)(now-e->last_start)>=GE_PERIOD_MS)) {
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
    }
    g->status.commit.output_inhibited=g->safety->output_inhibited?1u:0u;
    g->status.commit.state=(uint32_t)sf_current(g->safety)->state;
    g->status.commit.fault_mask=g->safety->active_faults;
    g->status.no_motion_guard=1;
    g->status.hello_seen=g->have_hello?1u:0u;
    g->status.physical_ready=cut.ready && !cut.active_fault && !cut.offline?1u:0u;
    g->status.rx_generation=cut.generation;
    g->status.ticket_pending=g->mapped?1u:0u;
    g->status.epoch=e->epoch;
    g->status.bridge_id=sf_current(g->safety)->commands.bridge_id;
}
