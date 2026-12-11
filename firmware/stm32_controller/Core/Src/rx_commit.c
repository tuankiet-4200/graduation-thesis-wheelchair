#include "rx_commit.h"

static uint32_t now_ms(rx_commit_t *r)
{ return r->uart->port.now_ms(r->uart->port.context); }

static sf_rx_cut_t safety_cut(ut_rx_cut_t c)
{
    /* Sticky history is NOT cleared. GL acknowledges repair only after M2
     * session revocation; current fault and identity are still checked by gate. */
    return (sf_rx_cut_t){c.generation,c.cursor,c.bytes_pending,c.parser_partial,
                         c.discard_partial,c.active_fault || c.offline || !c.ready};
}

static void observe(rx_commit_t *r)
{
    r->status->output_inhibited=r->safety->output_inhibited?1u:0u;
    r->status->state=(uint32_t)sf_current(r->safety)->state;
    r->status->fault_mask=r->safety->active_faults;
}

bool rc_init(rx_commit_t *r, safety_fsm_t *f, uart_transport_t *u, rc_status_t *status)
{
    if (r==NULL || r->initialized || f==NULL || f->prepared || u==NULL ||
        u->port.now_ms==NULL || status==NULL) return false;
    r->safety=f; r->uart=u; r->status=status; r->initialized=true;
    sf_inhibit_output(f,now_ms(r));
    sf_enable_atomic_commit(f);
    observe(r);
    return true;
}

sf_result_t rc_receive(rx_commit_t *r, const uint8_t *raw, size_t length,
                        proto_ingress_t ingress, uint32_t at_ms, uint32_t now)
{
    if (r==NULL || !r->initialized) return SF_ARGUMENT;
    sf_result_t result=sf_receive_raw_at(r->safety,raw,length,ingress,at_ms,now);
    if (result==SF_REJECT_TOKEN || result==SF_REJECT_ORDER) ++r->status->token_or_replay_rejects;
    if (result==SF_RESTRICTED && raw!=NULL && length>=PROTO_RAW_MIN && raw[1]==PROTO_STOP_REQUEST)
        ++r->status->stop_events;
    observe(r);
    return result;
}

sf_result_t rc_prepare(rx_commit_t *r)
{
    if (r==NULL || !r->initialized) return SF_ARGUMENT;
    ++r->status->attempts;
    r->prepared_cut=ut_rx_cut(r->uart);
    r->status->cut_generation=r->prepared_cut.generation;
    uint32_t now=now_ms(r);
    sf_result_t result=sf_prepare(r->safety,safety_cut(r->prepared_cut),now);
    r->pending=result==SF_OK;
    if (!r->pending) {
        ++r->status->rejected;
        r->status->reason=r->prepared_cut.active_fault || r->prepared_cut.offline ||
            !r->prepared_cut.ready ? RC_STREAM : RC_NOT_CLOSED;
        SFA_CALL(sf_ack_diag_gate_retry(r->safety,now,(uint32_t)r->status->reason,
                                       UINT32_MAX,UINT32_MAX));
    }
    observe(r);
    return result;
}

/* The ONLY two callbacks reachable inside the atomic producer lock. */
static bool validate(void *context, uint32_t now)
{
    rx_commit_t *r=context;
    r->check=sf_commit_validate(r->safety,safety_cut(r->prepared_cut),now);
    return r->check==SF_COMMIT_VALID;
}

static bool publish(void *context, uint32_t now)
{
    rx_commit_t *r=context;
    return sf_commit_publish(r->safety,now)==SF_OK;
}

sf_result_t rc_commit(rx_commit_t *r)
{
    if (r==NULL || !r->initialized || !r->pending) return SF_ARGUMENT;
    r->check=SF_COMMIT_CHANGED;
    ut_gate_observation_t o=ut_commit_gate(r->uart,r->prepared_cut,validate,publish,r);
    r->pending=false;
    rc_status_t *s=r->status;
    s->cut_generation=o.generation;
    s->decision_ms=o.at_ms;
    s->last_body_cycles=o.body_cycles;
    s->last_bracket_cycles=o.bracket_cycles;
    s->timing_valid=o.timing_valid?1u:0u;
    if (o.timing_valid && o.body_cycles>s->max_body_cycles) s->max_body_cycles=o.body_cycles;
    if (o.timing_valid && o.bracket_cycles>s->max_bracket_cycles) s->max_bracket_cycles=o.bracket_cycles;
    uint32_t now=now_ms(r);
    if (o.result==UT_GATE_OK) {
        sf_commit_finish(r->safety,o.at_ms); /* Output/history work AFTER unlock. */
        ++s->accepted; s->reason=RC_ACCEPTED;
        observe(r); return SF_OK;
    }
    ++s->rejected;
    switch (o.result) {
    case UT_GATE_STREAM: s->reason=RC_STREAM; ++s->transport_races; break;
    case UT_GATE_GENERATION: s->reason=RC_GENERATION; ++s->transport_races; break;
    case UT_GATE_RX_CHANGED: s->reason=RC_RX_CHANGED; break;
    case UT_GATE_NOT_CLOSED: s->reason=RC_NOT_CLOSED; break;
    case UT_GATE_TX_EVENTS: s->reason=RC_TX_EVENTS; break;
    case UT_GATE_CLOCK_RETRY: s->reason=RC_CLOCK_RETRY; break;
    case UT_GATE_CLOCK_FAULT: s->reason=RC_TIMEBASE; break;
    case UT_GATE_CONTEXT: s->reason=RC_CONTEXT; break;
    case UT_GATE_DISABLED: s->reason=RC_NOT_CONFIGURED; break;
    default:
        s->reason=r->check==SF_COMMIT_DEADLINE ? RC_DEADLINE :
            r->check==SF_COMMIT_CLOCK ? RC_TIMEBASE :
            r->check==SF_COMMIT_MODE ? RC_MODE : RC_PREPARED_CHANGED;
        if (r->check==SF_COMMIT_DEADLINE) ++s->deadline_rejects;
        break;
    }
    if (s->reason==RC_STREAM || s->reason==RC_GENERATION)
        sf_set_faults(r->safety,r->safety->active_faults | SF_FAULT_RX_STREAM,now);
    if (s->reason==RC_TIMEBASE)
        sf_set_faults(r->safety,r->safety->active_faults | SF_FAULT_TIMEBASE,now);
    SFA_CALL(sf_ack_diag_gate_retry(r->safety,now,(uint32_t)s->reason,
                                   (uint32_t)o.result,(uint32_t)r->check));
    if (s->reason==RC_CONTEXT) sf_commit_cancel(r->safety);
    else sf_commit_abort(r->safety,now);
    observe(r);
    return SF_RETRY;
}
