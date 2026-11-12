#include "uart_transport.h"
#include <string.h>

static uint32_t lock(uart_transport_t *u) { return u->port.lock(u->port.context); }
static void unlock(uart_transport_t *u, uint32_t key) { u->port.unlock(u->port.context, key); }

/* All callers hold the lock or execute in the single serialized UART ISR. */
static void fault(uart_transport_t *u, uint32_t reason)
{
    u->fault = true;
    u->ready = false;
    u->stats.faults_latched |= reason;
}

static bool event_push(uart_transport_t *u, ut_event_type_t type, ut_ticket_t ticket,
                       uint32_t at, uint32_t reason, bool started)
{
    if ((uint32_t)(u->event_head - u->event_tail) == UT_TX_EVENTS) {
        ++u->stats.tx_event_overflow;
        fault(u, UT_FAULT_EVENTS);
        return false;
    }
    u->events[u->event_head % UT_TX_EVENTS] = (ut_tx_event_t){
        type, ticket, at, started ? u->started_at_ms : 0, reason, started};
    ++u->event_head;
    return true;
}

ut_result_t ut_init(uart_transport_t *u, const ut_port_t *p,
                    ut_packet_fn on_packet, void *packet_context)
{
    uint32_t key;
    if (u == NULL || p == NULL || p->lock == NULL || p->unlock == NULL ||
        p->now_ms == NULL || p->start_tx == NULL || p->arm_rx == NULL ||
        p->quiesce == NULL || p->rx_pending == NULL) return UT_ARGUMENT;
    /* Avoid a full transport-sized automatic temporary in the -O0 target. */
    memset(u, 0, sizeof *u);
    u->port = *p;
    u->on_packet = on_packet;
    u->packet_context = packet_context;
    u->rx_generation = 1;
    (void)proto_uart_parser_init(&u->parser, PROTO_STM32_FROM_BRIDGE_UART);
    key = lock(u);
    u->ready = true; /* ISR cannot run until unlock, and arm is nonblocking. */
    if (u->port.arm_rx(u->port.context) != UT_PORT_OK) {
        ++u->stats.rx_arm_errors;
        fault(u, UT_FAULT_RX_ARM);
    }
    unlock(u, key);
    return u->ready ? UT_OK : UT_NOT_READY;
}

ut_result_t ut_send(uart_transport_t *u, const proto_packet_t *p,
                    uint64_t application_generation, ut_ticket_t *ticket)
{
    size_t length;
    uint32_t key;
    if (u == NULL || p == NULL || ticket == NULL) return UT_ARGUMENT;
    key = lock(u);
    if (!u->ready || u->fault || u->offline) { unlock(u, key); return UT_NOT_READY; }
    if (u->pending_valid) { unlock(u, key); return UT_BUSY; }
    /* Every accepted slot needs one terminal event, even if a fault cancels
     * both active and pending together before the consumer drains START. */
    uint32_t reserved = u->tx_state == UT_TX_ACTIVE ? 1u : 0u;
    if ((uint32_t)(u->event_head - u->event_tail) + reserved + 1u > UT_TX_EVENTS) {
        unlock(u, key); return UT_BUSY;
    }
    if (u->next_transfer_id == UINT64_MAX) {
        fault(u, UT_FAULT_GENERATION);
        u->offline = true;
        unlock(u, key);
        return UT_NOT_READY;
    }
    unlock(u, key);
    /* Pending slot is main-owned; ISR only accesses the active tx[] buffer. */
    if (proto_uart_encode(p, u->pending, sizeof u->pending, &length) != PROTO_OK)
        return UT_CODEC_ERROR;
    key = lock(u);
    if (!u->ready || u->fault) { unlock(u, key); return UT_NOT_READY; }
    u->pending_ticket = (ut_ticket_t){++u->next_transfer_id, application_generation, p->epoch, p->seq};
    u->pending_length = length;
    u->queued_at_ms = u->port.now_ms(u->port.context);
    u->pending_valid = true;
    ++u->stats.tx_queued;
    *ticket = u->pending_ticket;
    unlock(u, key);
    return UT_OK;
}

bool ut_rx_isr(uart_transport_t *u, uint8_t byte, uint32_t at_ms)
{
    uint32_t used;
    if (u == NULL || !u->ready || u->fault) return false;
    used = u->head - u->tail;
    if (used == UT_RX_CAPACITY) {
        ++u->stats.rx_overflow;
        fault(u, UT_FAULT_RX_OVERFLOW);
        return false;
    }
    if (u->head == UINT32_MAX && u->rx_generation == UINT32_MAX) {
        fault(u, UT_FAULT_GENERATION);
        u->offline = true;
        return false;
    }
    u->rx[u->head % UT_RX_CAPACITY] = (ut_rx_byte_t){at_ms, byte};
    if (++u->head == 0) ++u->rx_generation;
    ++u->stats.rx_bytes;
    if (used + 1u > u->stats.rx_high_water) u->stats.rx_high_water = used + 1u;
    return true;
}

void ut_tx_tc_isr(uart_transport_t *u, uint64_t id, uint32_t at_ms)
{
    if (u == NULL) return;
    if (id == 0 || u->tx_state != UT_TX_ACTIVE || id != u->active_ticket.transfer_id || u->fault) {
        ++u->stats.stale_callbacks;
        return;
    }
    if ((uint32_t)(at_ms - u->started_at_ms) >= UT_TX_DEADLINE_MS) {
        fault(u, UT_FAULT_TX_TIMEOUT);
        return;
    }
    ++u->stats.tx_tc;
    (void)event_push(u, UT_EVENT_TC, u->active_ticket, at_ms, 0, true);
    u->tx_state = UT_TX_TERMINAL; /* Physical TC done; buffer released by main. */
}

void ut_error_isr(uart_transport_t *u, uint32_t hal_error)
{
    if (u == NULL) return;
    ++u->stats.hal_errors;
    u->stats.last_hal_error = hal_error;
    fault(u, UT_FAULT_RX_HW);
}

void ut_rx_arm_failed_isr(uart_transport_t *u)
{
    if (u == NULL) return;
    ++u->stats.rx_arm_errors;
    fault(u, UT_FAULT_RX_ARM);
}

void ut_request_recovery(uart_transport_t *u, uint32_t reason)
{
    uint32_t key;
    if (u == NULL) return;
    key = lock(u);
    fault(u, reason);
    /* Retry an offline port only by explicit request, never reuse a quarantined
     * buffer until quiesce actually certifies completion. Generation never resets. */
    if ((u->stats.faults_latched & UT_FAULT_GENERATION) == 0) {
        u->offline = false;
        u->recovering = false;
    }
    unlock(u, key);
}

static void recover(uart_transport_t *u, uint32_t now)
{
    ut_port_result_t result;
    uint32_t key = lock(u);
    if (!u->recovering) {
        u->recovering = true;
        u->recovery_at_ms = now;
        if (u->tx_state == UT_TX_ACTIVE && !u->tx_failure_reported) {
            ++u->stats.tx_fail;
            (void)event_push(u, UT_EVENT_FAIL, u->active_ticket, now, u->stats.faults_latched, true);
            u->tx_failure_reported = true;
            u->tx_state = UT_TX_QUARANTINED;
        }
        if (u->pending_valid) {
            ++u->stats.tx_fail;
            (void)event_push(u, UT_EVENT_FAIL, u->pending_ticket, now, u->stats.faults_latched, false);
            u->pending_valid = false;
        }
    }
    /* Even an unrecoverable generation fault must retire accepted tickets.
     * Offline forbids reuse/quiesce, not terminal FAIL publication. */
    if (u->offline) { unlock(u, key); return; }
    /* HAL abort/init must not run with all interrupts masked. fault/ready and
     * quarantine already prevent new RX/TX publication; port excludes UART IRQ
     * until arm_rx below. Other interrupts (including tick) remain serviceable. */
    unlock(u, key);
    result = u->port.quiesce(u->port.context);
    key = lock(u);
    /* Tick may have advanced while HAL ran with interrupts enabled. */
    uint32_t elapsed=u->port.now_ms(u->port.context)-u->recovery_at_ms;
    if (result == UT_PORT_BUSY && elapsed < UT_RECOVERY_DEADLINE_MS) {
        unlock(u, key); return;
    }
    if (result != UT_PORT_OK || elapsed >= UT_RECOVERY_DEADLINE_MS || u->rx_generation == UINT32_MAX) {
        ++u->stats.recovery_failures;
        u->offline = true;
        unlock(u, key); return;
    }
    /* Quiescence is the only alternative to TC that releases active storage. */
    u->tx_state = UT_TX_IDLE;
    u->tx_failure_reported = false;
    u->tail = u->head;
    ++u->rx_generation;
    u->have_rx_time = u->discard_partial = false;
    proto_uart_parser_restart(&u->parser);
    u->fault = false;
    u->ready = true;
    if (u->port.arm_rx(u->port.context) != UT_PORT_OK) {
        ++u->stats.rx_arm_errors;
        fault(u, UT_FAULT_RX_ARM);
        ++u->stats.recovery_failures;
        u->offline = true;
    } else ++u->stats.recoveries;
    u->recovering = false;
    unlock(u, key);
}

static void start_pending(uart_transport_t *u)
{
    ut_port_result_t result;
    uint32_t key = lock(u);
    uint32_t now = u->port.now_ms(u->port.context);
    if (!u->ready || u->fault || u->tx_state != UT_TX_IDLE || !u->pending_valid) {
        unlock(u, key); return;
    }
    /* Reserve room for START and one terminal event before touching hardware. */
    if ((uint32_t)(u->event_head - u->event_tail) > UT_TX_EVENTS - 2u) {
        unlock(u, key); return;
    }
    if ((uint32_t)(now - u->queued_at_ms) >= UT_QUEUE_DEADLINE_MS) {
        ++u->stats.tx_fail;
        (void)event_push(u, UT_EVENT_FAIL, u->pending_ticket, now, UT_FAULT_CANCEL, false);
        u->pending_valid = false;
        unlock(u, key); return;
    }
    memcpy(u->tx, u->pending, u->pending_length);
    u->tx_length = u->pending_length;
    u->active_ticket = u->pending_ticket;
    u->started_at_ms = now;
    result = u->port.start_tx(u->port.context, u->tx, u->tx_length, u->active_ticket.transfer_id);
    if (result == UT_PORT_OK) {
        u->pending_valid = false;
        u->tx_state = UT_TX_ACTIVE;
        u->tx_failure_reported = false;
        ++u->stats.tx_start;
        (void)event_push(u, UT_EVENT_START, u->active_ticket, now, 0, true);
    } else if (result == UT_PORT_BUSY) {
        ++u->stats.tx_busy;
    } else {
        u->pending_valid = false;
        ++u->stats.tx_fail;
        (void)event_push(u, UT_EVENT_FAIL, u->active_ticket, now, UT_FAULT_TX_START, false);
        u->tx_state = UT_TX_QUARANTINED;
        u->tx_failure_reported = true;
        fault(u, UT_FAULT_TX_START);
    }
    unlock(u, key);
}

void ut_poll(uart_transport_t *u, uint32_t now, size_t rx_budget)
{
    uint32_t key;
    if (u == NULL) return;
    if (rx_budget > UT_RX_BUDGET) rx_budget = UT_RX_BUDGET;
    key = lock(u);
    if (u->tx_state == UT_TX_ACTIVE &&
        (uint32_t)(now - u->started_at_ms) >= UT_TX_DEADLINE_MS) fault(u, UT_FAULT_TX_TIMEOUT);
    if (u->tx_state == UT_TX_TERMINAL) u->tx_state = UT_TX_IDLE;
    bool needs_recovery = u->fault;
    unlock(u, key);
    if (needs_recovery) { recover(u, now); return; }

    for (size_t i = 0; i < rx_budget; ++i) {
        ut_rx_byte_t byte;
        proto_packet_t packet;
        key = lock(u);
        if (u->fault || u->head == u->tail) { unlock(u, key); break; }
        byte = u->rx[u->tail % UT_RX_CAPACITY];
        ++u->tail;
        unlock(u, key);
        u->last_rx_ms = byte.at_ms;
        u->have_rx_time = true;
        proto_uart_event_t event = proto_uart_parser_feed(&u->parser, byte.byte, byte.at_ms, &packet);
        if (byte.byte == 0) u->discard_partial = false;
        if (event == PROTO_UART_REJECTED) {
            ++u->stats.rx_rejected;
            u->discard_partial = u->parser.last_error == PROTO_ERR_OVERSIZE;
        }
        /* Recheck integrity after parsing: an error ISR may have run meanwhile. */
        key = lock(u);
        bool publish = !u->fault && event == PROTO_UART_PACKET;
        uint32_t generation = u->rx_generation;
        if (publish) ++u->stats.rx_packets;
        unlock(u, key);
        if (publish && u->on_frame != NULL) {
            ut_frame_t frame = {u->parser.decoded_raw, u->parser.decoded_length,
                               u->parser.ingress, byte.at_ms, generation};
            u->on_frame(u->frame_context, &frame);
        } else if (publish && u->on_packet != NULL) u->on_packet(u->packet_context, &packet);
    }
    key = lock(u);
    if (!u->fault && u->head == u->tail && !u->port.rx_pending(u->port.context)) {
        /* RX ISR can timestamp a byte after the caller captured now. Sample
         * again under the RX lock; never expire against an older timestamp. */
        uint32_t idle_now=u->port.now_ms(u->port.context);
        if (proto_uart_parser_expire(&u->parser, idle_now) == PROTO_UART_REJECTED)
            ++u->stats.rx_rejected;
        if (u->have_rx_time && (uint32_t)(idle_now - u->last_rx_ms) >= PROTO_UART_GAP_MS)
            u->discard_partial = false;
    }
    unlock(u, key);
    start_pending(u);
}

bool ut_take_tx_event(uart_transport_t *u, ut_tx_event_t *event)
{
    uint32_t key;
    if (u == NULL || event == NULL) return false;
    key = lock(u);
    if (u->event_tail == u->event_head) { unlock(u, key); return false; }
    *event = u->events[u->event_tail % UT_TX_EVENTS];
    ++u->event_tail;
    unlock(u, key);
    return true;
}

ut_rx_cut_t ut_rx_cut(uart_transport_t *u)
{
    ut_rx_cut_t cut = {0};
    if (u == NULL) { cut.stream_fault = true; return cut; }
    uint32_t key = lock(u);
    cut.generation = u->rx_generation;
    cut.cursor = u->head;
    cut.bytes_pending = u->head != u->tail || u->port.rx_pending(u->port.context);
    cut.parser_partial = u->parser.used != 0;
    cut.discard_partial = u->discard_partial;
    cut.stream_fault = u->fault || u->offline || u->stats.faults_latched != 0;
    cut.ready = u->ready;
    cut.offline = u->offline;
    cut.active_fault = u->fault;
    cut.recoveries = u->stats.recoveries;
    unlock(u, key);
    return cut;
}

void ut_configure_commit_clock(uart_transport_t *u, ut_commit_clock_fn clock, ut_cycles_fn cycles)
{
    if (u==NULL) return;
    u->commit_clock=clock; u->commit_cycles=cycles;
}

/* Caller holds producer lock. No port-pending read here: gate controls the
 * ordering of the hardware observations around its clock linearization point. */
static ut_gate_result_t gate_check(uart_transport_t *u, ut_rx_cut_t e)
{
    if (u->fault || u->offline || !u->ready) return UT_GATE_STREAM;
    if (u->rx_generation!=e.generation || u->stats.recoveries!=e.recoveries)
        return UT_GATE_GENERATION;
    if (u->head!=e.cursor || u->head!=u->tail) return UT_GATE_RX_CHANGED;
    if (u->parser.used!=0 || u->discard_partial || e.bytes_pending ||
        e.parser_partial || e.discard_partial) return UT_GATE_NOT_CLOSED;
    if (u->event_head!=u->event_tail) return UT_GATE_TX_EVENTS;
    return UT_GATE_OK;
}

ut_gate_observation_t ut_commit_gate(uart_transport_t *u, ut_rx_cut_t expected,
                                    ut_commit_validate_fn validate,
                                    ut_commit_publish_fn publish, void *context)
{
    ut_gate_observation_t o={.result=UT_GATE_DISABLED};
    if (u==NULL || validate==NULL || publish==NULL || u->commit_clock==NULL ||
        u->commit_cycles==NULL) return o;
    uint32_t outer=u->commit_cycles(u->port.context);
    uint32_t key=lock(u);
    uint32_t body=u->commit_cycles(u->port.context);
    o.generation=u->rx_generation;
    o.at_ms=u->port.now_ms(u->port.context);
    o.result=key==0 ? gate_check(u,expected) : UT_GATE_CONTEXT;
    if (o.result==UT_GATE_OK && u->port.rx_pending(u->port.context)) o.result=UT_GATE_NOT_CLOSED;
    ut_clock_state_t clock=UT_CLOCK_RETRY;
    if (o.result==UT_GATE_OK) {
        clock=u->commit_clock(u->port.context,o.at_ms);
        if (clock!=UT_CLOCK_VALID)
            o.result=clock==UT_CLOCK_FAULT ? UT_GATE_CLOCK_FAULT : UT_GATE_CLOCK_RETRY;
    }
    if (o.result==UT_GATE_OK && !validate(context,o.at_ms)) o.result=UT_GATE_DECISION;
    if (o.result==UT_GATE_OK && u->port.rx_pending(u->port.context)) o.result=UT_GATE_NOT_CLOSED;
    if (o.result==UT_GATE_OK) {
        /* Final time observation, bracketed by RXNE/error/NVIC checks. UART
         * flags cannot be cleared by ISR/HAL during the mask (IT only/no DMA).
         * No ordinary state/output has been activated at this point. */
        clock=u->commit_clock(u->port.context,o.at_ms);
        if (clock!=UT_CLOCK_VALID)
            o.result=clock==UT_CLOCK_FAULT ? UT_GATE_CLOCK_FAULT : UT_GATE_CLOCK_RETRY;
        else if (u->port.now_ms(u->port.context)!=o.at_ms) o.result=UT_GATE_CLOCK_RETRY;
        else if (u->port.rx_pending(u->port.context)) o.result=UT_GATE_NOT_CLOSED;
        else o.result=gate_check(u,expected);
    }
    if (o.result==UT_GATE_OK && !publish(context,o.at_ms)) o.result=UT_GATE_DECISION;
    o.body_cycles=u->commit_cycles(u->port.context)-body;
    o.timing_valid=clock==UT_CLOCK_VALID;
    unlock(u,key);
    o.bracket_cycles=u->commit_cycles(u->port.context)-outer;
    return o;
}

void ut_snapshot(uart_transport_t *u, ut_stats_t *stats)
{
    if (u == NULL || stats == NULL) return;
    uint32_t key = lock(u);
    *stats = u->stats;
    unlock(u, key);
}

bool ut_idle(uart_transport_t *u)
{
    if (u == NULL) return false;
    uint32_t key = lock(u);
    bool idle = u->ready && !u->fault && !u->offline && !u->pending_valid &&
                u->tx_state == UT_TX_IDLE && u->head == u->tail &&
                u->event_head == u->event_tail &&
                !u->port.rx_pending(u->port.context) && u->parser.used == 0 && !u->discard_partial;
    unlock(u, key);
    return idle;
}

ut_result_t ut_set_ingress(uart_transport_t *u, proto_ingress_t ingress)
{
    if (u == NULL) return UT_ARGUMENT;
    if (!ut_idle(u)) return UT_BUSY;
    return proto_uart_parser_init(&u->parser, ingress) == PROTO_OK ? UT_OK : UT_ARGUMENT;
}

void ut_set_frame_handler(uart_transport_t *u, ut_frame_fn handler, void *context)
{
    if (u == NULL) return;
    u->on_frame = handler;
    u->frame_context = context;
}
