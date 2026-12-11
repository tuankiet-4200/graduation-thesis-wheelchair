#include "safety_fsm.h"

#define LIVE(f) ((f)->live_bank==0u ? &(f)->live : &(f)->trial)
#define TRIAL(f) ((f)->live_bank==0u ? &(f)->trial : &(f)->live)

#if SF_ACK_DIAGNOSTICS
#include <stdatomic.h>
volatile sf_ack_diag_t g_sf_ack_diag;
static bool diag_tracking, diag_selected;
static uint32_t diag_live_neutral_at;
static uint64_t diag_live_epoch;
static bool diag_live_have_neutral;
static uint32_t ack_reject_mask(const safety_fsm_t *f, uint32_t now)
{
    const sf_core_t *c=LIVE(f);
    uint32_t mask=0;
    if (c->state!=SF_FAULT_LATCHED) mask|=SFA_NOT_FAULT;
    if (f->active_faults!=0) mask|=SFA_ACTIVE_FAULT;
    if (c->grants.epoch==0) mask|=SFA_NO_EPOCH;
    if (!c->grants.transport_ok) mask|=SFA_TRANSPORT;
    if (!c->commands.have_neutral) mask|=SFA_NO_NEUTRAL;
    else if ((uint32_t)(now-c->commands.neutral_at)>=GE_TTL_MS) mask|=SFA_NEUTRAL_STALE;
    if (!f->ack_basis_valid) mask|=SFA_NO_BASIS;
    else if ((uint32_t)(now-f->ack_basis_at)>=GE_TTL_MS) mask|=SFA_BASIS_STALE;
    if (f->batch_restricted) mask|=SFA_RESTRICTED;
    return mask;
}
static void ack_snapshot(volatile sf_ack_snapshot_t *out, const safety_fsm_t *f,
                         uint32_t now, uint32_t event, uint32_t reason,
                         uint32_t detail0, uint32_t detail1)
{
    if (out->valid || f==NULL) return;
    const sf_core_t *c=LIVE(f);
    sf_ack_snapshot_t d={.at_ms=now,.event=event,.reason=reason,.faults=f->active_faults,
        .state=(uint32_t)c->state,.phase=c->grants.phase,
        .flags=(c->commands.have_neutral?1u:0u)|(f->ack_basis_valid?2u:0u)|
            (f->batch_open?4u:0u)|(f->batch_restricted?8u:0u)|(f->prepared?16u:0u)|
            (f->blocked?32u:0u)|(f->ack_held?64u:0u)|(f->ack_pending?128u:0u)|
            (c->grants.transport_ok?256u:0u)|(f->output_inhibited?512u:0u),
        .neutral_at=c->commands.neutral_at,.basis_at=f->ack_basis_at,
        .neutral_age_ms=now-c->commands.neutral_at,.basis_age_ms=now-f->ack_basis_at,
        .epoch=c->grants.epoch,.watermark=c->commands.watermark,
        .committed=f->committed,.rollbacks=f->rollbacks,.detail0=detail0,.detail1=detail1};
    *out=d;
    atomic_thread_fence(memory_order_release);
    out->valid=1; /* Immutable once valid; debugger must check valid twice. */
}
static void ack_diag_init(void)
{
    g_sf_ack_diag=(sf_ack_diag_t){.version=1};
    diag_tracking=diag_selected=diag_live_have_neutral=false;
    diag_live_neutral_at=0;
    diag_live_epoch=0;
}
void sf_ack_diag_physical(bool pressed, bool released, uint32_t now)
{
    if (pressed) {
        ++g_sf_ack_diag.physical_presses;
        if (g_sf_ack_diag.physical_presses==1u) g_sf_ack_diag.physical_press_ms=now;
    }
    if (released) ++g_sf_ack_diag.physical_releases;
}
void sf_ack_diag_api_reject(safety_fsm_t *f, uint32_t now, uint32_t reason)
{
    ++g_sf_ack_diag.api_rejected;
    ack_snapshot(&g_sf_ack_diag.api_reject,f,now,SFA_API_REJECT,reason,0,0);
}
static void ack_diag_edge(safety_fsm_t *f, uint32_t now)
{
    ++g_sf_ack_diag.input_levels;
    if (!f->ack_held) return; /* Called only with a detected rising edge below. */
    ++g_sf_ack_diag.rising_edges;
    uint32_t reject=ack_reject_mask(f,now);
    if (reject) ++g_sf_ack_diag.rejected_edges;
    else { ++g_sf_ack_diag.eligible_edges; ++g_sf_ack_diag.candidates; }
    if (g_sf_ack_diag.rising_edges!=1u) return;
    diag_tracking=reject==0;
    ack_snapshot(&g_sf_ack_diag.edge,f,now,SFA_EDGE,reject,0,0);
    if (reject) ack_snapshot(&g_sf_ack_diag.terminal,f,now,SFA_CANCEL,reject,SFA_EDGE,0);
}
static void ack_diag_cancel(safety_fsm_t *f, uint32_t now, uint32_t reason)
{
    if (!diag_tracking) return;
    ++g_sf_ack_diag.cancelled;
    ack_snapshot(&g_sf_ack_diag.terminal,f,now,SFA_CANCEL,reason,
                 ack_reject_mask(f,now),diag_selected?1u:0u);
    diag_tracking=diag_selected=false;
}
static void ack_diag_prepare(safety_fsm_t *f, uint32_t now, bool selected)
{
    if (!diag_tracking) return;
    diag_selected=selected;
    if (selected) ++g_sf_ack_diag.prepare_selected;
    ack_snapshot(&g_sf_ack_diag.prepare,f,now,SFA_PREPARE,ack_reject_mask(f,now),
                 selected?1u:0u,(uint32_t)f->staged_count);
}
void sf_ack_diag_gate_retry(safety_fsm_t *f, uint32_t now, uint32_t reason,
                            uint32_t gate, uint32_t check)
{
    if (!diag_tracking) return;
    ++g_sf_ack_diag.retries;
    if (reason<16u) ++g_sf_ack_diag.retry_reason_counts[reason];
    ack_snapshot(&g_sf_ack_diag.retry,f,now,SFA_RETRY,reason,gate,check);
}
static void ack_diag_committed(safety_fsm_t *f, uint32_t now)
{
    const sf_core_t *c=LIVE(f);
    if (c->commands.have_neutral && (!diag_live_have_neutral ||
        c->commands.neutral_at!=diag_live_neutral_at || c->grants.epoch!=diag_live_epoch)) {
        ++g_sf_ack_diag.neutral_committed;
        g_sf_ack_diag.neutral_commit_ms=now;
        g_sf_ack_diag.neutral_issued_at=c->commands.neutral_at;
        g_sf_ack_diag.neutral_seq=c->commands.watermark;
    }
    diag_live_have_neutral=c->commands.have_neutral;
    diag_live_neutral_at=c->commands.neutral_at;
    diag_live_epoch=c->grants.epoch;
    if (!diag_tracking) return;
    if (diag_selected && c->state==SF_WAIT_NEUTRAL) {
        ++g_sf_ack_diag.recoveries_committed;
        ack_snapshot(&g_sf_ack_diag.terminal,f,now,SFA_COMMIT,0,0,0);
        diag_tracking=diag_selected=false;
    } else ack_diag_cancel(f,now,SFA_NO_RECOVERY_PUBLISH);
}
#endif

static bool armed(sf_state_t state)
{
    return state == SF_ARMED_IDLE || state == SF_MOVING;
}

static void apply_output(safety_fsm_t *f, uint8_t command, bool permit,
                         safe_reason_t reason, uint32_t now)
{
    mock_motor_apply(&f->motor,command,permit && !f->output_inhibited,reason,now);
}

void sf_inhibit_output(safety_fsm_t *f, uint32_t now)
{
    if (f==NULL) return;
    f->output_inhibited=true;
    if (f->motor.output.enabled || f->motor.output.left!=0 || f->motor.output.right!=0)
        apply_output(f,PROTO_STOP,false,SAFE_GUARD,now);
}

void sf_enable_atomic_commit(safety_fsm_t *f)
{
    if (f!=NULL) f->atomic_commit=true;
}

static void clear_candidates(safety_fsm_t *f)
{
    f->staged_count = 0;
    f->ack_pending = false;
    f->prepared = false;
    f->commit_validated = false;
}

static void begin_batch(safety_fsm_t *f)
{
    if (!f->batch_open) {
        f->batch_open = true;
        f->batch_restricted = false;
        f->ack_basis_valid = LIVE(f)->commands.have_neutral;
        f->ack_basis_at = LIVE(f)->commands.neutral_at;
    }
}

static bool rotate(sf_core_t *c)
{
    cm_revoke(&c->commands);
    c->command = PROTO_STOP;
    if (ge_revoke(&c->grants) == GE_OK) return true;
    c->state = SF_FAULT_LATCHED;
    c->reason = SAFE_EPOCH;
    return false;
}

static void restrict_to_wait(safety_fsm_t *f, safe_reason_t reason, uint32_t now)
{
    SFA_CALL(ack_diag_cancel(f,now,SFA_RESTRICTED_TRANSITION));
    apply_output(f, PROTO_STOP, false, reason, now);
    LIVE(f)->command = PROTO_STOP;
    LIVE(f)->state = SF_WAIT_NEUTRAL;
    LIVE(f)->reason = reason;
    LIVE(f)->stop_in_wait = reason == SAFE_STOP;
    (void)rotate(LIVE(f));
    clear_candidates(f);
    f->batch_restricted = true;
    ++f->revision;
}

static void latch(safety_fsm_t *f, safe_reason_t reason, uint32_t now)
{
    SFA_CALL(ack_diag_cancel(f,now,SFA_FAULT));
    bool first = LIVE(f)->state != SF_FAULT_LATCHED;
    if (first) LIVE(f)->reason = reason;
    apply_output(f, PROTO_STOP, false, LIVE(f)->reason, now);
    LIVE(f)->command = PROTO_STOP;
    LIVE(f)->state = SF_FAULT_LATCHED;
    if (first || reason == SAFE_EPOCH || reason == SAFE_RNG || reason == SAFE_TIMEBASE) {
        if (reason == SAFE_RNG || reason == SAFE_TIMEBASE || reason == SAFE_EPOCH) {
            cm_revoke(&LIVE(f)->commands);
            ge_invalidate(&LIVE(f)->grants);
        } else {
            (void)rotate(LIVE(f));
        }
    }
    clear_candidates(f);
    f->batch_restricted = true;
    ++f->revision;
}

static safe_reason_t fault_reason(uint32_t faults)
{
    /* Deterministic tie break for simultaneously asserted external faults. */
    if ((faults & SF_FAULT_TIMEBASE) != 0) return SAFE_TIMEBASE;
    if ((faults & SF_FAULT_RNG) != 0) return SAFE_RNG;
    if ((faults & SF_FAULT_ESTOP) != 0) return SAFE_ESTOP;
    if ((faults & SF_FAULT_RX_STREAM) != 0) return SAFE_RX_STREAM;
    if ((faults & SF_FAULT_TRANSPORT) != 0) return SAFE_TX_UNCERTAIN;
    return SAFE_GUARD;
}

void sf_tick(safety_fsm_t *f, uint32_t now)
{
    uint64_t old_revision;
    if (f == NULL) return;
    switch (LIVE(f)->state) {
    case SF_BOOT: case SF_WAIT_NEUTRAL: case SF_WAIT_ARM: case SF_ARMED_IDLE:
    case SF_MOVING: case SF_FAULT_LATCHED: break;
    default: latch(f, SAFE_INIT, now); break;
    }
    if (f->active_faults != 0) {
        if ((f->active_faults & (SF_FAULT_RNG | SF_FAULT_TIMEBASE)) != 0 &&
            LIVE(f)->state == SF_FAULT_LATCHED && LIVE(f)->grants.epoch != 0) {
            ge_invalidate(&LIVE(f)->grants);
            cm_revoke(&LIVE(f)->commands);
        }
        if (LIVE(f)->state != SF_FAULT_LATCHED ||
            (f->active_faults & ~f->observed_faults) != 0)
            latch(f, fault_reason(f->active_faults), now);
    }
    f->observed_faults = f->active_faults;
    old_revision = LIVE(f)->grants.revision;
    if (ge_tick(&LIVE(f)->grants, now) == GE_TX_UNCERTAIN)
        latch(f, SAFE_TX_UNCERTAIN, now);
    if (old_revision != LIVE(f)->grants.revision) ++f->revision;
    if (LIVE(f)->state == SF_BOOT) return;
    if (armed(LIVE(f)->state) && (!LIVE(f)->commands.have_armed ||
        (uint32_t)(now - LIVE(f)->commands.armed_at) >= SF_LINK_TIMEOUT_MS))
        latch(f, SAFE_LINK_TIMEOUT, now);
    else if (LIVE(f)->state == SF_WAIT_ARM && (!LIVE(f)->commands.have_neutral ||
             (uint32_t)(now - LIVE(f)->commands.neutral_at) >= SF_LINK_TIMEOUT_MS))
        restrict_to_wait(f, SAFE_NEUTRAL_LOST, now);
    if (f->blocked && (uint32_t)(now - f->blocked_at) >= SF_BACKLOG_MS &&
        LIVE(f)->state != SF_FAULT_LATCHED)
        latch(f, SAFE_RX_BACKLOG, now);
}

sf_result_t sf_init(safety_fsm_t *f, uint64_t epoch_seed, uint32_t now)
{
    if (f == NULL) return SF_ARGUMENT;
    SFA_CALL(ack_diag_init());
    *f = (safety_fsm_t){0};
    LIVE(f)->state = SF_BOOT;
    LIVE(f)->reason = SAFE_BOOT;
    mock_motor_init(&f->motor, now);
    if (ge_init(&LIVE(f)->grants, epoch_seed, 0) != GE_OK) {
        latch(f, SAFE_RNG, now);
        return SF_NOT_READY;
    }
    return SF_OK;
}

sf_result_t sf_reset(safety_fsm_t *f, uint64_t seed, uint32_t now)
{
    uint64_t generation;
    mock_motor_t motor;
    uint32_t faults;
    bool inhibit, atomic;
    if (f == NULL) return SF_ARGUMENT;
    SFA_CALL(ack_diag_cancel(f,now,SFA_RESET));
    /* Publish safe before clearing any other state. */
    apply_output(f, PROTO_STOP, false, SAFE_BOOT, now);
    generation = LIVE(f)->grants.next_generation;
    motor = f->motor;
    faults = f->active_faults;
    inhibit=f->output_inhibited; atomic=f->atomic_commit;
    *f = (safety_fsm_t){0};
    f->motor = motor;
    f->output_inhibited=inhibit; f->atomic_commit=atomic;
    f->active_faults = faults;
    LIVE(f)->state = SF_BOOT;
    LIVE(f)->reason = SAFE_BOOT;
    if (ge_init(&LIVE(f)->grants, seed, generation) != GE_OK) {
        latch(f, seed == 0 ? SAFE_RNG : SAFE_EPOCH, now);
        return SF_NOT_READY;
    }
    return SF_OK;
}

sf_result_t sf_boot_complete(safety_fsm_t *f, bool initialized, uint32_t now)
{
    if (f == NULL) return SF_ARGUMENT;
    sf_tick(f, now);
    if (LIVE(f)->state != SF_BOOT) return SF_NOT_READY;
    if (!initialized) { latch(f, SAFE_INIT, now); return SF_NOT_READY; }
    LIVE(f)->state = SF_WAIT_NEUTRAL;
    LIVE(f)->reason = SAFE_NONE;
    f->batch_restricted = false;
    ++f->revision;
    return SF_OK;
}

void sf_set_faults(safety_fsm_t *f, uint32_t active_faults, uint32_t now)
{
    if (f == NULL) return;
    if (f->active_faults != active_faults) ++f->revision;
    f->active_faults = active_faults;
    sf_tick(f, now);
}

void sf_transport_recovered(safety_fsm_t *f, uint32_t now)
{
    if (f == NULL) return;
    SFA_CALL(ack_diag_cancel(f,now,SFA_SESSION));
    ge_transport_recovered(&LIVE(f)->grants);
    /* Quiescence retires the entire old stream, including TC-completed grants.
     * Retain the fault latch and Bridge identity, never old neutral/freshness. */
    if (LIVE(f)->grants.epoch != 0) (void)rotate(LIVE(f));
    else cm_revoke(&LIVE(f)->commands);
    clear_candidates(f);
    f->batch_restricted = true;
    ++f->revision;
    sf_tick(f, now);
}

ge_result_t sf_offer_grant(safety_fsm_t *f, uint32_t now,
                           ge_token_t *token, proto_packet_t *packet)
{
    ge_result_t result;
    uint8_t phase;
    if (f == NULL || token == NULL || packet == NULL) return GE_ARGUMENT;
    sf_tick(f, now);
    if (f->batch_open || LIVE(f)->state == SF_BOOT || LIVE(f)->commands.bridge_id == 0 ||
        LIVE(f)->grants.epoch == 0 || !LIVE(f)->grants.transport_ok ||
        ((f->active_faults & SF_FAULT_TRANSPORT) != 0 && LIVE(f)->state != SF_FAULT_LATCHED) ||
        (f->active_faults & (SF_FAULT_RNG | SF_FAULT_TIMEBASE |
                             SF_FAULT_RX_STREAM)) != 0) return GE_BUSY;
    phase = LIVE(f)->state == SF_WAIT_ARM ? PROTO_ARM_GATE :
            armed(LIVE(f)->state) ? PROTO_RUN : PROTO_PROBE;
    (void)ge_set_phase(&LIVE(f)->grants, phase);
    result = ge_offer(&LIVE(f)->grants, LIVE(f)->commands.bridge_id, now, token, packet);
    ++f->revision;
    if (result == GE_SEQUENCE_LIMIT) {
        if (LIVE(f)->state == SF_FAULT_LATCHED) {
            apply_output(f, PROTO_STOP, false, LIVE(f)->reason, now);
            (void)rotate(LIVE(f));
        } else restrict_to_wait(f, SAFE_SEQUENCE_LIMIT, now);
    } else if (result == GE_EPOCH_LIMIT) latch(f, SAFE_EPOCH, now);
    return result;
}

ge_result_t sf_tx_start(safety_fsm_t *f, ge_token_t token, uint32_t now, ge_start_t outcome)
{
    ge_result_t result;
    if (f == NULL) return GE_ARGUMENT;
    sf_tick(f, now);
    result = ge_tx_start(&LIVE(f)->grants, token, now, outcome);
    ++f->revision;
    if (result == GE_TX_UNCERTAIN) latch(f, SAFE_TX_UNCERTAIN, now);
    return result;
}

ge_result_t sf_tx_tc(safety_fsm_t *f, ge_token_t token, uint32_t now)
{
    ge_result_t result;
    if (f == NULL) return GE_ARGUMENT;
    result = ge_tx_tc(&LIVE(f)->grants, token, now);
    ++f->revision;
    if (result == GE_TX_UNCERTAIN) latch(f, SAFE_TX_UNCERTAIN, now);
    sf_tick(f, now);
    return result;
}

ge_result_t sf_tx_fail(safety_fsm_t *f, ge_token_t token, uint32_t now)
{
    ge_result_t result;
    if (f == NULL) return GE_ARGUMENT;
    sf_tick(f, now);
    result = ge_tx_fail(&LIVE(f)->grants, token);
    ++f->revision;
    if (result == GE_TX_UNCERTAIN) latch(f, SAFE_TX_UNCERTAIN, now);
    return result;
}

static bool neutral(const proto_packet_t *p)
{
    return p->body.report.command_id == PROTO_STOP && p->body.report.flags == 0;
}

static void stop(safety_fsm_t *f, uint32_t now)
{
    SFA_CALL(ack_diag_cancel(f,now,SFA_STOP));
    if (LIVE(f)->state == SF_FAULT_LATCHED) {
        apply_output(f, PROTO_STOP, false, LIVE(f)->reason, now);
        LIVE(f)->commands.have_neutral = false;
        clear_candidates(f);
        f->batch_restricted = true;
    } else if (LIVE(f)->state == SF_WAIT_NEUTRAL && LIVE(f)->stop_in_wait) {
        apply_output(f, PROTO_STOP, false, SAFE_STOP, now);
        clear_candidates(f);
        f->batch_restricted = true;
    } else if (LIVE(f)->state != SF_BOOT) restrict_to_wait(f, SAFE_STOP, now);
    ++f->revision;
}

static sf_result_t receive_raw(safety_fsm_t *f, const uint8_t *raw, size_t length,
                               proto_ingress_t ingress, uint32_t received_at,
                               uint32_t now, bool timestamped)
{
    proto_packet_t p;
    ge_record_t record;
    cm_result_t check;
    if (f == NULL) return SF_ARGUMENT;
    sf_tick(f, now);
    begin_batch(f);
    ++f->revision; /* Even a bad frame arriving between prepare/commit invalidates cut. */
    if (proto_raw_decode(raw, length, &p) != PROTO_OK ||
        ingress != PROTO_STM32_FROM_BRIDGE_UART || proto_validate_ingress(&p, ingress) != PROTO_OK) {
        ++f->wire_rejects;
        return SF_REJECT_WIRE;
    }
    if (p.type == PROTO_STOP_REQUEST) { stop(f, now); return SF_RESTRICTED; }
    if (LIVE(f)->state == SF_BOOT) return SF_NOT_READY;
    if (p.type == PROTO_BRIDGE_HELLO) {
        if (cm_observe_bridge(&LIVE(f)->commands, &p) == CM_BRIDGE_CHANGED) {
            SFA_CALL(ack_diag_cancel(f,now,SFA_SESSION));
            if (armed(LIVE(f)->state)) latch(f, SAFE_BRIDGE_RESET, now);
            else if (LIVE(f)->state == SF_FAULT_LATCHED) {
                apply_output(f, PROTO_STOP, false, LIVE(f)->reason, now);
                (void)rotate(LIVE(f));
                clear_candidates(f);
                f->batch_restricted = true;
            } else restrict_to_wait(f, SAFE_BRIDGE_RESET, now);
        }
        return SF_OK;
    }
    check = cm_check(&LIVE(f)->commands, &LIVE(f)->grants, &p, now, &record);
    if (check != CM_OK) {
        if (check == CM_ORDER) { ++f->order_rejects; return SF_REJECT_ORDER; }
        ++f->token_rejects;
        return SF_REJECT_TOKEN;
    }
    if (timestamped && ((uint32_t)(now-received_at)>=UINT32_C(0x80000000) ||
        received_at==record.wire_done_at ||
        (uint32_t)(received_at-record.wire_done_at)>=UINT32_C(0x80000000))) {
        ++f->token_rejects;
        return SF_REJECT_TOKEN;
    }
    if (cm_source(&LIVE(f)->commands, &p, &record) == CM_SOURCE_RESET) {
        SFA_CALL(ack_diag_cancel(f,now,SFA_SESSION));
        if (armed(LIVE(f)->state)) latch(f, SAFE_TX_RESET, now);
        else if (LIVE(f)->state == SF_FAULT_LATCHED) {
            apply_output(f, PROTO_STOP, false, LIVE(f)->reason, now);
            (void)rotate(LIVE(f));
            clear_candidates(f);
            f->batch_restricted = true;
        } else restrict_to_wait(f, SAFE_TX_RESET, now);
        return SF_RESTRICTED;
    }
    if (LIVE(f)->state == SF_MOVING && neutral(&p)) {
        restrict_to_wait(f, SAFE_NEUTRAL, now);
        return SF_RESTRICTED;
    }
    if (LIVE(f)->state == SF_WAIT_ARM && p.body.report.command_id != PROTO_STOP) {
        restrict_to_wait(f, SAFE_NEUTRAL_LOST, now);
        return SF_RESTRICTED;
    }
    if (f->batch_restricted) return SF_RESTRICTED;
    /* One ordinary snapshot per grant. Restrictive events above always win. */
    for (size_t i = 0; i < f->staged_count; ++i)
        if (f->staged[i].epoch == p.epoch && f->staged[i].seq == p.seq) {
            ++f->order_rejects;
            return SF_REJECT_ORDER;
        }
#if SF_ACK_DIAGNOSTICS
    uint32_t incoming_issued_at=record.issued_at;
#endif
    /* Prune candidates whose tokens expired between slices. */
    for (size_t i = 0; i < f->staged_count;) {
        if (cm_check(&LIVE(f)->commands, &LIVE(f)->grants, &f->staged[i], now, &record) != CM_OK) {
            for (size_t j = i + 1; j < f->staged_count; ++j) f->staged[j - 1] = f->staged[j];
            --f->staged_count;
        } else ++i;
    }
    if (f->staged_count == GE_SLOTS) {
        latch(f, SAFE_RX_STREAM, now);
        return SF_RESTRICTED;
    }
#if SF_ACK_DIAGNOSTICS
    if (neutral(&p)) {
        ++g_sf_ack_diag.neutral_staged;
        g_sf_ack_diag.staged_at=now;
        g_sf_ack_diag.staged_issued_at=incoming_issued_at;
    }
#endif
    f->staged[f->staged_count++] = p;
    return SF_STAGED;
}

sf_result_t sf_receive_raw(safety_fsm_t *f, const uint8_t *raw, size_t length,
                           proto_ingress_t ingress, uint32_t now)
{
    /* Serialized legacy caller supplies ordering; retain M2 same-tick behavior. */
    return receive_raw(f,raw,length,ingress,now,now,false);
}

sf_result_t sf_receive_raw_at(safety_fsm_t *f, const uint8_t *raw, size_t length,
                              proto_ingress_t ingress, uint32_t received_at, uint32_t now)
{
    return receive_raw(f,raw,length,ingress,received_at,now,true);
}

static bool recovery_ready(const safety_fsm_t *f, uint32_t now)
{
    return LIVE(f)->state == SF_FAULT_LATCHED && f->active_faults == 0 &&
           LIVE(f)->grants.epoch != 0 && LIVE(f)->grants.transport_ok &&
           LIVE(f)->commands.have_neutral &&
           (uint32_t)(now - LIVE(f)->commands.neutral_at) < GE_TTL_MS;
}

void sf_ack_input(safety_fsm_t *f, bool held, uint32_t now)
{
    bool edge;
    if (f == NULL) return;
    sf_tick(f, now);
    begin_batch(f);
    edge = held && !f->ack_held;
    f->ack_held = held;
    SFA_CALL(if (edge) ack_diag_edge(f,now); else ++g_sf_ack_diag.input_levels);
    ++f->revision;
    if (edge && !f->batch_restricted && f->ack_basis_valid &&
        (uint32_t)(now - f->ack_basis_at) < GE_TTL_MS && recovery_ready(f, now))
        f->ack_pending = true;
}

static bool cut_clean(sf_rx_cut_t cut)
{
    return !cut.bytes_pending && !cut.parser_partial && !cut.discard_partial && !cut.error_pending;
}

static void blocked(safety_fsm_t *f, uint32_t now)
{
    if (!f->blocked) { f->blocked = true; f->blocked_at = now; }
    sf_tick(f, now);
}

sf_result_t sf_discard_rx(safety_fsm_t *f, sf_rx_cut_t cut, uint32_t now)
{
    if (f == NULL) return SF_ARGUMENT;
    sf_tick(f, now);
    if (cut.error_pending) latch(f, SAFE_RX_STREAM, now);
    if (!cut_clean(cut)) { blocked(f, now); return SF_NOT_CLOSED; }
    SFA_CALL(ack_diag_cancel(f,now,SFA_DISCARD));
    clear_candidates(f);
    f->batch_open = f->batch_restricted = f->blocked = false;
    ++f->revision;
    return SF_RESTRICTED;
}

static void ordinary(sf_core_t *c, const proto_packet_t *p, uint32_t now,
                     sf_state_t original_state, uint32_t *policy_rejects)
{
    ge_record_t r;
    command_manager_t *cm = &c->commands;
    if (cm_consume(cm, &c->grants, p, now, &r) != CM_OK) return;
    if (cm->tx_id == 0) {
        if (!cm_bind_neutral(cm, p, &r)) { ++*policy_rejects; return; }
    }
    if (cm->tx_id != p->body.report.tx_boot_id) { ++*policy_rejects; return; }
    switch (c->state) {
    case SF_WAIT_NEUTRAL:
    case SF_FAULT_LATCHED:
        if (!neutral(p) || r.phase != PROTO_PROBE) { ++*policy_rejects; break; }
        cm->have_neutral = true;
        cm->neutral_at = r.issued_at;
        if (c->state == SF_WAIT_NEUTRAL) {
            c->state = SF_WAIT_ARM;
            c->stop_in_wait = false;
            (void)ge_set_phase(&c->grants, PROTO_ARM_GATE);
        }
        break;
    case SF_WAIT_ARM:
        if (neutral(p)) {
            cm->have_neutral = true;
            cm->neutral_at = r.issued_at;
        } else if (p->body.report.flags == PROTO_ARM_EDGE && cm->have_neutral &&
                   (uint32_t)(now - cm->neutral_at) < SF_LINK_TIMEOUT_MS) {
            c->state = SF_ARMED_IDLE;
            cm->have_armed = true;
            cm->armed_at = r.issued_at;
            c->reason = SAFE_NONE;
            (void)ge_set_phase(&c->grants, PROTO_RUN);
        } else ++*policy_rejects;
        break;
    case SF_ARMED_IDLE:
    case SF_MOVING:
        if (p->body.report.flags == PROTO_ARM_EDGE) { ++*policy_rejects; break; }
        cm->have_armed = true;
        cm->armed_at = r.issued_at;
        if (neutral(p)) {
            /* No output has yet been published from an idle batch. A trailing
             * neutral cancels its staged direction without forcing re-arm. */
            if (original_state == SF_ARMED_IDLE) {
                c->state = SF_ARMED_IDLE;
                c->command = PROTO_STOP;
            }
        } else {
            c->state = SF_MOVING;
            c->command = p->body.report.command_id;
        }
        break;
    default: ++*policy_rejects; break;
    }
}

static void limit_budget(safety_fsm_t *f, uint32_t at, uint32_t duration, uint32_t now)
{
    uint32_t age=now-at;
    uint32_t remaining=age>=duration ? 0u : duration-age;
    if (remaining<f->commit_budget_ms) f->commit_budget_ms=remaining;
}

static void prepare_budget(safety_fsm_t *f, uint32_t now)
{
    const sf_core_t *c=LIVE(f), *t=TRIAL(f);
    f->prepared_at=now;
    f->prepared_faults=f->active_faults;
    f->commit_budget_ms=UINT32_C(0x7fffffff);
    if (c->grants.tx_busy) limit_budget(f,c->grants.tx_started_at,GE_TX_DRAIN_MS,now);
    if (c->grants.created.state==GE_CREATED)
        limit_budget(f,c->grants.created.created_at,GE_PERIOD_MS,now);
    for (size_t i=0;i<GE_SLOTS;++i)
        if (c->grants.issued[i].state==GE_ISSUED && t->grants.issued[i].state==GE_CONSUMED)
            limit_budget(f,c->grants.issued[i].issued_at,GE_TTL_MS,now);
    /* Existing authority's timeout wins even if the trial would refresh it. */
    if (armed(c->state)) limit_budget(f,c->commands.armed_at,SF_LINK_TIMEOUT_MS,now);
    if (c->state==SF_WAIT_ARM) limit_budget(f,c->commands.neutral_at,SF_LINK_TIMEOUT_MS,now);
    if (armed(t->state)) limit_budget(f,t->commands.armed_at,SF_LINK_TIMEOUT_MS,now);
    if (f->ack_pending && t->state==SF_WAIT_NEUTRAL)
        limit_budget(f,f->ack_basis_at,GE_TTL_MS,now);
    if (f->blocked && c->state!=SF_FAULT_LATCHED)
        limit_budget(f,f->blocked_at,SF_BACKLOG_MS,now);
}

sf_result_t sf_prepare(safety_fsm_t *f, sf_rx_cut_t cut, uint32_t now)
{
    if (f == NULL) return SF_ARGUMENT;
    sf_tick(f, now);
    begin_batch(f);
    f->prepared = false;
    f->commit_validated = false;
    if (cut.error_pending) latch(f, SAFE_RX_STREAM, now);
    if (!cut_clean(cut)) { blocked(f, now); return SF_NOT_CLOSED; }
    *TRIAL(f) = *LIVE(f);
    if (!f->batch_restricted && (f->active_faults == 0 ||
        (LIVE(f)->state == SF_FAULT_LATCHED && LIVE(f)->grants.epoch != 0 &&
         LIVE(f)->grants.transport_ok &&
         (f->active_faults & (SF_FAULT_RNG | SF_FAULT_TIMEBASE | SF_FAULT_TRANSPORT |
                              SF_FAULT_RX_STREAM)) == 0))) {
        if (f->ack_pending && recovery_ready(f, now) && f->ack_basis_valid &&
            (uint32_t)(now - f->ack_basis_at) < GE_TTL_MS) {
            TRIAL(f)->state = SF_WAIT_NEUTRAL;
            TRIAL(f)->reason = SAFE_NONE;
            TRIAL(f)->stop_in_wait = false;
            (void)rotate(TRIAL(f));
        }
        for (size_t i = 0; i < f->staged_count; ++i)
            ordinary(TRIAL(f), &f->staged[i], now, LIVE(f)->state, &f->policy_rejects);
    }
    SFA_CALL(ack_diag_prepare(f,now,f->ack_pending && TRIAL(f)->state==SF_WAIT_NEUTRAL));
    f->prepared_cut = cut;
    f->prepared_revision = f->revision;
    f->prepared = true;
    prepare_budget(f,now);
    return SF_OK;
}

sf_commit_check_t sf_commit_validate(safety_fsm_t *f, sf_rx_cut_t cut, uint32_t now)
{
    if (f==NULL) return SF_COMMIT_MODE;
    f->commit_validated=false;
    if (!f->atomic_commit || f->live_bank>1u) return SF_COMMIT_MODE;
    if (!f->prepared || f->prepared_revision!=f->revision || f->prepared_faults!=f->active_faults)
        return SF_COMMIT_CHANGED;
    if (!cut_clean(cut) || cut.cursor!=f->prepared_cut.cursor ||
        cut.generation!=f->prepared_cut.generation) return SF_COMMIT_CUT;
    uint32_t delta=now-f->prepared_at;
    if (delta>=UINT32_C(0x80000000)) return SF_COMMIT_CLOCK;
    if (delta>=f->commit_budget_ms) return SF_COMMIT_DEADLINE;
    f->validated_at=now;
    f->commit_validated=true;
    return SF_COMMIT_VALID;
}

sf_result_t sf_commit_publish(safety_fsm_t *f, uint32_t now)
{
    if (f==NULL) return SF_ARGUMENT;
    if (!f->atomic_commit || f->live_bank>1u || !f->prepared || !f->commit_validated ||
        f->validated_at!=now || f->prepared_revision!=f->revision ||
        f->prepared_faults!=f->active_faults) return SF_RETRY;
    f->live_bank^=1u; /* Scalar activation of the SAME two pre-existing banks. */
    ++f->committed;
    ++f->revision;
    clear_candidates(f);
    f->batch_open=f->batch_restricted=f->blocked=false;
    f->finish_pending=true;
    return SF_OK;
}

void sf_commit_finish(safety_fsm_t *f, uint32_t now)
{
    if (f==NULL || !f->finish_pending) return;
    f->finish_pending=false;
    const sf_core_t *c=LIVE(f);
    apply_output(f,c->command,c->state==SF_MOVING,c->reason,now);
    SFA_CALL(ack_diag_committed(f,now));
}

void sf_commit_cancel(safety_fsm_t *f)
{
    if (f==NULL) return;
    f->prepared=f->commit_validated=false;
    ++f->rollbacks;
}

void sf_commit_abort(safety_fsm_t *f, uint32_t now)
{
    if (f==NULL) return;
    sf_commit_cancel(f);
    blocked(f,now); /* Includes timeout/fault force-safe, OUTSIDE atomic gate. */
}

sf_result_t sf_commit(safety_fsm_t *f, sf_rx_cut_t cut, uint32_t now)
{
    if (f == NULL) return SF_ARGUMENT;
    if (f->atomic_commit) {
        if (sf_commit_validate(f,cut,now)!=SF_COMMIT_VALID) {
            sf_commit_abort(f,now); return SF_RETRY;
        }
        sf_result_t result=sf_commit_publish(f,now);
        if (result==SF_OK) sf_commit_finish(f,now);
        return result;
    }
    sf_tick(f, now);
    if (cut.error_pending) latch(f, SAFE_RX_STREAM, now);
    if (!f->prepared || f->prepared_revision != f->revision || !cut_clean(cut) ||
        cut.cursor != f->prepared_cut.cursor || cut.generation != f->prepared_cut.generation) {
        f->prepared = false;
        ++f->rollbacks;
        blocked(f, now);
        return SF_RETRY;
    }
    /* Bounded final timestamp checks; no parsing, allocation, HAL or waiting. */
    for (size_t i = 0; i < GE_SLOTS; ++i) {
        const ge_record_t *before = &LIVE(f)->grants.issued[i];
        const ge_record_t *after = &TRIAL(f)->grants.issued[i];
        if (before->state == GE_ISSUED && after->state == GE_CONSUMED &&
            (uint32_t)(now - before->issued_at) >= GE_TTL_MS) {
            f->prepared = false;
            ++f->rollbacks;
            blocked(f, now);
            return SF_RETRY;
        }
    }
    if ((armed(TRIAL(f)->state) && (!TRIAL(f)->commands.have_armed ||
         (uint32_t)(now - TRIAL(f)->commands.armed_at) >= SF_LINK_TIMEOUT_MS)) ||
        (f->ack_pending && TRIAL(f)->state == SF_WAIT_NEUTRAL &&
         (uint32_t)(now - f->ack_basis_at) >= GE_TTL_MS)) {
        f->prepared = false;
        ++f->rollbacks;
        blocked(f, now);
        return SF_RETRY;
    }
    *LIVE(f) = *TRIAL(f);
    SFA_CALL(ack_diag_committed(f,now));
    apply_output(f, LIVE(f)->command, LIVE(f)->state == SF_MOVING,
                     LIVE(f)->reason, now);
    ++f->committed;
    ++f->revision;
    clear_candidates(f);
    f->batch_open = f->batch_restricted = f->blocked = false;
    return SF_OK;
}

const char *sf_state_name(sf_state_t state)
{
    switch (state) {
    case SF_BOOT: return "BOOT";
    case SF_WAIT_NEUTRAL: return "WAIT_NEUTRAL";
    case SF_WAIT_ARM: return "WAIT_ARM";
    case SF_ARMED_IDLE: return "ARMED_IDLE";
    case SF_MOVING: return "MOVING";
    case SF_FAULT_LATCHED: return "FAULT_LATCHED";
    default: return "UNKNOWN";
    }
}
