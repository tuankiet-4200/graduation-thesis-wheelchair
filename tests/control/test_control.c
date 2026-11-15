#include "safety_fsm.h"
#include "uart_parser.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define COUNT(a) (sizeof(a) / sizeof((a)[0]))
#define SEED UINT64_C(0x100)
#define BRIDGE_ID UINT64_C(0xb001)
#define TX_ID UINT64_C(0xa001)
static unsigned tests;
static unsigned long checks;
#define CHECK(x) do { ++checks; if (!(x)) { \
    fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #x); exit(EXIT_FAILURE); \
} } while (0)

typedef struct { safety_fsm_t f; uint32_t now, cursor; } sim_t;
typedef struct { proto_packet_t packet; ge_token_t token; uint32_t start; } test_grant_t;

static sf_rx_cut_t clean_cut(const sim_t *s)
{
    sf_rx_cut_t cut = {0};
    cut.generation = 1;
    cut.cursor = s->cursor;
    return cut;
}

static void invariant(const sim_t *s)
{
    const sf_core_t *c = &s->f.live;
    const mock_motor_event_t *m = &s->f.motor.output;
    size_t issued = 0;
    CHECK(s->f.staged_count <= GE_SLOTS);
    for (size_t i = 0; i < GE_SLOTS; ++i)
        if (c->grants.issued[i].state == GE_ISSUED) ++issued;
    CHECK(issued <= 4);
    if (m->enabled) {
        CHECK(c->state == SF_MOVING && c->commands.have_armed);
        CHECK(c->grants.epoch != 0 && s->f.active_faults == 0);
        CHECK((uint32_t)(s->now - c->commands.armed_at) < 200);
        CHECK(m->left != 0 || m->right != 0);
    } else CHECK(m->left == 0 && m->right == 0);
    if (c->state != SF_MOVING) CHECK(!m->enabled);
}

static void trace(const sim_t *s, const char *event)
{
    printf("TRACE t=%u %-23s state=%-13s epoch=%llu wm=%u anchor=%u motor=(%d,%d,%u) reason=%s\n",
           (unsigned)s->now, event, sf_state_name(s->f.live.state),
           (unsigned long long)s->f.live.grants.epoch, (unsigned)s->f.live.commands.watermark,
           (unsigned)s->f.live.commands.armed_at, (int)s->f.motor.output.left,
           (int)s->f.motor.output.right, s->f.motor.output.enabled ? 1u : 0u,
           safe_reason_name(s->f.live.reason));
}

static void at(sim_t *s, uint32_t now)
{
    s->now = now;
    sf_tick(&s->f, now);
    invariant(s);
}

static void close_batch(sim_t *s)
{
    sf_rx_cut_t cut = clean_cut(s);
    CHECK(sf_prepare(&s->f, cut, s->now) == SF_OK);
    CHECK(sf_commit(&s->f, cut, s->now) == SF_OK);
    invariant(s);
}

static proto_packet_t hello(uint64_t bridge)
{
    proto_packet_t p = {0};
    p.version = PROTO_VERSION;
    p.type = PROTO_BRIDGE_HELLO;
    p.source = PROTO_BRIDGE;
    p.body.hello.bridge_boot_id = bridge;
    return p;
}

static proto_packet_t stop_packet(void)
{
    proto_packet_t p = {0};
    p.version = PROTO_VERSION;
    p.type = PROTO_STOP_REQUEST;
    p.source = PROTO_GESTURE;
    return p;
}

static proto_packet_t report(test_grant_t grant, uint64_t tx, uint8_t command, uint8_t flags)
{
    proto_packet_t p = {0};
    p.version = PROTO_VERSION;
    p.type = PROTO_REPORT;
    p.source = PROTO_GESTURE;
    p.epoch = grant.packet.epoch;
    p.seq = grant.packet.seq;
    p.body.report.tx_boot_id = tx;
    p.body.report.command_id = command;
    p.body.report.flags = flags;
    return p;
}

static sf_result_t send(sim_t *s, proto_packet_t p)
{
    uint8_t raw[PROTO_RAW_MAX];
    size_t n;
    sf_result_t result;
    CHECK(proto_raw_encode(&p, raw, sizeof raw, &n) == PROTO_OK);
    s->cursor += (uint32_t)n;
    result = sf_receive_raw(&s->f, raw, n, PROTO_STM32_FROM_BRIDGE_UART, s->now);
    invariant(s);
    return result;
}

static void init(sim_t *s, uint32_t start)
{
    *s = (sim_t){0};
    s->now = start;
    CHECK(sf_init(&s->f, SEED, start) == SF_OK);
    CHECK(s->f.live.state == SF_BOOT);
    invariant(s);
    CHECK(sf_boot_complete(&s->f, true, start) == SF_OK);
    CHECK(s->f.live.state == SF_WAIT_NEUTRAL);
    CHECK(send(s, hello(BRIDGE_ID)) == SF_OK);
    close_batch(s);
}

static test_grant_t offer(sim_t *s, uint32_t start, bool tc)
{
    test_grant_t g = {0};
    at(s, start);
    CHECK(sf_offer_grant(&s->f, start, &g.token, &g.packet) == GE_OK);
    CHECK(sf_tx_start(&s->f, g.token, start, GE_START_ACCEPTED) == GE_OK);
    g.start = start;
    if (tc) {
        s->now = start + 1u;
        CHECK(sf_tx_tc(&s->f, g.token, s->now) == GE_OK);
    }
    invariant(s);
    return g;
}

static test_grant_t next_grant(sim_t *s)
{
    uint32_t next = s->f.live.grants.have_create ? s->f.live.grants.last_create + 20u : s->now;
    if ((uint32_t)(s->now - next) < UINT32_C(0x80000000)) next = s->now;
    return offer(s, next, true);
}

static void arm(sim_t *s)
{
    test_grant_t g = next_grant(s);
    CHECK(g.packet.body.grant.phase == PROTO_PROBE);
    CHECK(send(s, report(g, TX_ID, PROTO_STOP, 0)) == SF_STAGED);
    close_batch(s);
    CHECK(s->f.live.state == SF_WAIT_ARM && s->f.live.commands.tx_id == TX_ID);
    g = next_grant(s);
    CHECK(g.packet.body.grant.phase == PROTO_ARM_GATE);
    CHECK(send(s, report(g, TX_ID, PROTO_STOP, PROTO_ARM_EDGE)) == SF_STAGED);
    close_batch(s);
    CHECK(s->f.live.state == SF_ARMED_IDLE && !s->f.motor.output.enabled);
}

static test_grant_t move(sim_t *s)
{
    test_grant_t g = next_grant(s);
    CHECK(g.packet.body.grant.phase == PROTO_RUN);
    CHECK(send(s, report(g, TX_ID, PROTO_FORWARD, PROTO_ENABLE_HELD)) == SF_STAGED);
    close_batch(s);
    CHECK(s->f.live.state == SF_MOVING);
    CHECK(s->f.motor.output.left == 1 && s->f.motor.output.right == 1 && s->f.motor.output.enabled);
    return g;
}

static void never_enabled(const mock_motor_t *motor, size_t first)
{
    CHECK(motor->overwritten == 0);
    for (size_t i = first; i < motor->count; ++i) CHECK(!motor->history[i].enabled);
}

static void lifecycle(void)
{
    grant_engine_t g;
    ge_token_t a, b;
    proto_packet_t p;
    ge_record_t r;
    CHECK(ge_init(&g, SEED, 0) == GE_OK);
    CHECK(ge_offer(&g, BRIDGE_ID, 0, &a, &p) == GE_OK);
    CHECK(g.created.state == GE_CREATED && g.reserved == 1 && a.seq == 0);
    CHECK(ge_check(&g, a.epoch, a.seq, 0, &r) == GE_STALE);
    CHECK(ge_tx_start(&g, a, 1, GE_START_BUSY) == GE_BUSY);
    CHECK(g.created.state == GE_CREATED && !g.have_start);
    CHECK(ge_tx_start(&g, a, 3, GE_START_ACCEPTED) == GE_OK);
    CHECK(g.issued[0].issued_at == 3 && g.issued[0].state == GE_ISSUED);
    CHECK(ge_check(&g, a.epoch, a.seq, 4, &r) == GE_NOT_READY);
    b = a; ++b.generation;
    CHECK(ge_tx_tc(&g, b, 4) == GE_STALE && g.tx_busy);
    CHECK(ge_tx_tc(&g, a, 6) == GE_OK);
    CHECK(ge_check(&g, a.epoch, a.seq, 82, &r) == GE_OK);
    CHECK(ge_check(&g, a.epoch, a.seq, 83, &r) == GE_EXPIRED_TOKEN);
    CHECK(ge_consume(&g, a.epoch, a.seq, 82, &r) == GE_OK);
    CHECK(r.issued_at == 3 && g.last_terminal.state == GE_CONSUMED);
    CHECK(ge_consume(&g, a.epoch, a.seq, 82, &r) == GE_STALE);
    CHECK(ge_offer(&g, BRIDGE_ID, 83, &b, &p) == GE_OK);
    CHECK(b.seq == 1 && b.generation != a.generation);
    CHECK(ge_tx_start(&g, b, 83, GE_START_FAILED) == GE_OK);
    CHECK(g.created.state == GE_SEND_FAILED && g.transport_ok);
    CHECK(ge_tx_start(&g, b, 84, GE_START_ACCEPTED) == GE_STALE);
    CHECK(ge_offer(&g, BRIDGE_ID, 103, &b, &p) == GE_OK);
    CHECK(ge_tick(&g, 122) == GE_OK && g.created.state == GE_CREATED);
    CHECK(ge_offer(&g, BRIDGE_ID, 123, &a, &p) == GE_OK);
    CHECK(g.last_terminal.state == GE_CANCELLED && a.seq == 3);
    CHECK(ge_tx_start(&g, b, 123, GE_START_ACCEPTED) == GE_STALE);
    printf("TRACE lifecycle CREATED -> ISSUED(start=3) -> TC(6) -> CONSUMED; no-start failure/replace cancel verified\n");
}

static void bounded_table_and_cadence(void)
{
    grant_engine_t g;
    proto_packet_t p;
    ge_token_t tokens[5], spare;
    CHECK(ge_init(&g, SEED, 0) == GE_OK);
    for (uint32_t i = 0; i < 4; ++i) {
        CHECK(ge_offer(&g, BRIDGE_ID, 20u * i, &tokens[i], &p) == GE_OK);
        CHECK(ge_tx_start(&g, tokens[i], 20u * i, GE_START_ACCEPTED) == GE_OK);
        CHECK(ge_tx_tc(&g, tokens[i], 20u * i + 1u) == GE_OK);
    }
    for (size_t i = 0; i < 4; ++i) CHECK(g.issued[i].state == GE_ISSUED);
    CHECK(ge_offer(&g, BRIDGE_ID, 79, &spare, &p) == GE_BUSY);
    CHECK(ge_offer(&g, BRIDGE_ID, 80, &tokens[4], &p) == GE_OK);
    CHECK(g.issued[0].state == GE_EXPIRED);
    CHECK(ge_tx_start(&g, tokens[4], 80, GE_START_ACCEPTED) == GE_OK);
    CHECK(ge_tx_tc(&g, tokens[4], 81) == GE_OK);
    CHECK(ge_offer(&g, BRIDGE_ID, 300, &spare, &p) == GE_OK);
    CHECK(ge_offer(&g, BRIDGE_ID, 301, &spare, &p) == GE_BUSY); /* No catch-up. */
    CHECK(g.reserved == 6);
    /* Create cadence and actual TX-start cadence are independent. */
    CHECK(ge_init(&g, SEED, 0) == GE_OK);
    CHECK(ge_offer(&g, BRIDGE_ID, 0, &tokens[0], &p) == GE_OK);
    CHECK(ge_tx_start(&g, tokens[0], 19, GE_START_ACCEPTED) == GE_OK);
    CHECK(ge_tx_tc(&g, tokens[0], 20) == GE_OK);
    CHECK(ge_offer(&g, BRIDGE_ID, 20, &tokens[1], &p) == GE_OK);
    CHECK(ge_tx_start(&g, tokens[1], 20, GE_START_ACCEPTED) == GE_BUSY);
    CHECK(ge_tx_start(&g, tokens[1], 39, GE_START_ACCEPTED) == GE_OK);
    CHECK(ge_tx_tc(&g, tokens[1], 40) == GE_OK);
}

static void tc_drain_cancel_failure(void)
{
    for (unsigned mode = 0; mode < 4; ++mode) {
        grant_engine_t g;
        ge_token_t token;
        proto_packet_t p;
        ge_record_t r;
        CHECK(ge_init(&g, SEED, 0) == GE_OK);
        CHECK(ge_offer(&g, BRIDGE_ID, 0, &token, &p) == GE_OK);
        CHECK(ge_tx_start(&g, token, 0, GE_START_ACCEPTED) == GE_OK);
        if (mode == 0) {
            CHECK(ge_tick(&g, 9) == GE_OK && g.tx_busy);
            CHECK(ge_tick(&g, 10) == GE_TX_UNCERTAIN);
            CHECK(g.last_terminal.state == GE_SEND_FAILED && !g.transport_ok);
            CHECK(ge_tx_tc(&g, token, 11) == GE_STALE);
        } else if (mode == 1) {
            CHECK(ge_set_phase(&g, PROTO_ARM_GATE) == GE_OK);
            CHECK(g.tx_busy && g.issued[0].state == GE_CANCELLED);
            CHECK(ge_tx_tc(&g, token, 3) == GE_STALE && !g.tx_busy);
            CHECK(g.issued[0].state == GE_CANCELLED);
        } else if (mode == 2) {
            CHECK(ge_revoke(&g) == GE_OK);
            CHECK(ge_tx_tc(&g, token, 3) == GE_STALE);
            CHECK(g.epoch == SEED + 1 && g.issued[0].state == GE_CANCELLED);
        } else {
            CHECK(ge_tx_fail(&g, token) == GE_TX_UNCERTAIN);
            CHECK(ge_tx_tc(&g, token, 2) == GE_STALE);
            ge_transport_recovered(&g);
            CHECK(g.transport_ok && ge_check(&g, token.epoch, token.seq, 2, &r) == GE_STALE);
        }
        CHECK(ge_check(&g, token.epoch, token.seq, 12, &r) != GE_OK);
    }
    {
        sim_t s;
        init(&s, 0);
        test_grant_t g = offer(&s, 0, false);
        CHECK(sf_tx_tc(&s.f, g.token, 10) == GE_TX_UNCERTAIN);
        s.now = 10;
        CHECK(s.f.live.state == SF_FAULT_LATCHED && s.f.live.reason == SAFE_TX_UNCERTAIN);
        trace(&s, "TC at drain boundary");
    }
}

static void seq_wrap_and_order(void)
{
    CHECK(ge_sequence_newer(UINT32_MAX, UINT32_MAX - 1u));
    CHECK(ge_sequence_newer(0, UINT32_MAX));
    CHECK(ge_sequence_newer(1, 0));
    CHECK(!ge_sequence_newer(1, 1));
    CHECK(!ge_sequence_newer(0, 1));
    CHECK(!ge_sequence_newer(UINT32_C(0x80000000), 0));
    CHECK(!ge_sequence_newer(0, UINT32_C(0x80000000)));
    sim_t s;
    init(&s, 0);
    s.f.live.grants.next_seq = UINT32_C(0xfffffffe); /* Controlled near-wrap injection. */
    arm(&s);
    CHECK(s.f.live.commands.watermark == UINT32_MAX);
    test_grant_t zero = move(&s);
    CHECK(zero.packet.seq == 0);
    test_grant_t one = next_grant(&s);
    CHECK(one.packet.seq == 1);
    CHECK(send(&s, report(one, TX_ID, PROTO_RIGHT, PROTO_ENABLE_HELD)) == SF_STAGED);
    close_batch(&s);
    CHECK(s.f.live.commands.watermark == 1 && s.f.live.commands.armed_at == 60);
    CHECK(send(&s, report(zero, TX_ID, PROTO_FORWARD, PROTO_ENABLE_HELD)) == SF_REJECT_TOKEN);
    close_batch(&s);
    CHECK(s.f.live.commands.armed_at == 60);
    trace(&s, "FFFFFFFF -> 0 -> 1");
    /* Out-of-order, still outstanding grants, not only already-consumed replay. */
    test_grant_t older = next_grant(&s), newer = next_grant(&s);
    CHECK(send(&s, report(newer, TX_ID, PROTO_LEFT, PROTO_ENABLE_HELD)) == SF_STAGED);
    close_batch(&s);
    CHECK(send(&s, report(older, TX_ID, PROTO_FORWARD, PROTO_ENABLE_HELD)) == SF_REJECT_ORDER);
    close_batch(&s);
    CHECK(s.f.live.commands.armed_at == newer.start);
}

static void epoch_seed_limits(void)
{
    grant_engine_t g;
    ge_token_t token;
    proto_packet_t p;
    CHECK(ge_init(&g, 0, 0) == GE_EPOCH_LIMIT && g.epoch == 0);
    CHECK(ge_init(&g, UINT64_MAX - 1u, 0) == GE_OK);
    CHECK(ge_revoke(&g) == GE_OK && g.epoch == UINT64_MAX);
    CHECK(ge_revoke(&g) == GE_OK && g.epoch == 1);
    CHECK(ge_revoke(&g) == GE_OK && g.epoch == 2);
    g.epochs_used = UINT32_MAX - 1u;
    CHECK(ge_revoke(&g) == GE_OK && g.epochs_used == UINT32_MAX);
    CHECK(ge_revoke(&g) == GE_EPOCH_LIMIT && g.epoch == 0);
    CHECK(ge_offer(&g, BRIDGE_ID, 0, &token, &p) == GE_EPOCH_LIMIT);
    CHECK(ge_init(&g, SEED, 0) == GE_OK);
    g.reserved = GE_RESERVE_LIMIT - 1u;
    CHECK(ge_offer(&g, BRIDGE_ID, 0, &token, &p) == GE_OK);
    CHECK(g.reserved == GE_RESERVE_LIMIT);
    CHECK(ge_offer(&g, BRIDGE_ID, 20, &token, &p) == GE_SEQUENCE_LIMIT);
    sim_t s;
    init(&s, 0); arm(&s); (void)move(&s);
    s.f.live.grants.reserved = GE_RESERVE_LIMIT;
    at(&s, 60);
    CHECK(sf_offer_grant(&s.f, s.now, &token, &p) == GE_SEQUENCE_LIMIT);
    CHECK(s.f.live.state == SF_WAIT_NEUTRAL && !s.f.motor.output.enabled);
    CHECK(s.f.live.grants.epoch == SEED + 1 && !s.f.live.commands.have_watermark);
    trace(&s, "sequence exhaustion");
    s.f.live.grants.epochs_used = UINT32_MAX;
    CHECK(send(&s, stop_packet()) == SF_RESTRICTED);
    CHECK(s.f.live.state == SF_FAULT_LATCHED && s.f.live.grants.epoch == 0);
    close_batch(&s);
    CHECK(sf_init(&s.f, 0, 0) == SF_NOT_READY);
    CHECK(s.f.live.reason == SAFE_RNG && s.f.live.grants.epoch == 0);
}

static void ttl_boundaries_and_staged_expiry(void)
{
    for (uint32_t age = 79; age <= 80; ++age) {
        sim_t s;
        init(&s, 0); arm(&s);
        test_grant_t g = next_grant(&s);
        at(&s, g.start + age);
        CHECK(send(&s, report(g, TX_ID, PROTO_FORWARD, PROTO_ENABLE_HELD)) ==
              (age == 79 ? SF_STAGED : SF_REJECT_TOKEN));
        close_batch(&s);
        CHECK(s.f.live.state == (age == 79 ? SF_MOVING : SF_ARMED_IDLE));
        CHECK(s.f.motor.output.enabled == (age == 79));
        CHECK(s.f.live.commands.armed_at == (age == 79 ? 40u : 20u));
        trace(&s, age == 79 ? "RUN age 79" : "RUN age 80");
    }
    sim_t s;
    init(&s, 0); arm(&s);
    test_grant_t g = next_grant(&s);
    at(&s, 119);
    CHECK(send(&s, report(g, TX_ID, PROTO_FORWARD, PROTO_ENABLE_HELD)) == SF_STAGED);
    sf_rx_cut_t cut = clean_cut(&s);
    CHECK(sf_prepare(&s.f, cut, 119) == SF_OK);
    s.now = 120;
    CHECK(sf_commit(&s.f, cut, 120) == SF_RETRY);
    CHECK(s.f.live.state == SF_ARMED_IDLE && s.f.live.commands.armed_at == 20);
    never_enabled(&s.f.motor, 0);
}

static void timeout_invalid_traffic_and_wrap(void)
{
    const uint32_t bases[] = {0, UINT32_MAX - 100u};
    for (size_t i = 0; i < COUNT(bases); ++i) {
        sim_t s;
        init(&s, bases[i]); arm(&s);
        test_grant_t accepted = move(&s);
        uint32_t anchor = accepted.start;
        for (uint32_t age = 2; age < 200; ++age) {
            uint8_t bad[18] = {0};
            at(&s, anchor + age);
            s.cursor += (uint32_t)sizeof bad;
            CHECK(sf_receive_raw(&s.f, bad, sizeof bad, PROTO_STM32_FROM_BRIDGE_UART, s.now) == SF_REJECT_WIRE);
            CHECK(send(&s, hello(BRIDGE_ID)) == SF_OK);
            CHECK(send(&s, report(accepted, TX_ID, PROTO_FORWARD, PROTO_ENABLE_HELD)) == SF_REJECT_TOKEN);
            close_batch(&s);
            CHECK(s.f.live.commands.armed_at == anchor && s.f.motor.output.enabled);
        }
        trace(&s, "timeout age 199");
        at(&s, anchor + 200u);
        CHECK(s.f.live.state == SF_FAULT_LATCHED && s.f.live.reason == SAFE_LINK_TIMEOUT);
        CHECK(!s.f.motor.output.enabled);
        CHECK(send(&s, stop_packet()) == SF_RESTRICTED);
        CHECK(s.f.live.reason == SAFE_LINK_TIMEOUT); /* Deadline wins STOP. */
        close_batch(&s);
        trace(&s, "timeout age 200");
    }
}

static void stop_batches_and_replay(void)
{
    for (unsigned moving = 0; moving <= 1; ++moving) {
        for (unsigned stop_first = 0; stop_first <= 1; ++stop_first) {
            sim_t s;
            init(&s, 0); arm(&s);
            if (moving) (void)move(&s);
            size_t first = s.f.motor.count;
            test_grant_t g = next_grant(&s);
            proto_packet_t direction = report(g, TX_ID, PROTO_RIGHT, PROTO_ENABLE_HELD);
            if (stop_first) {
                CHECK(send(&s, stop_packet()) == SF_RESTRICTED);
                CHECK(send(&s, direction) != SF_STAGED);
            } else {
                CHECK(send(&s, direction) == SF_STAGED);
                CHECK(send(&s, stop_packet()) == SF_RESTRICTED);
            }
            CHECK(s.f.live.state == SF_WAIT_NEUTRAL);
            uint64_t epoch = s.f.live.grants.epoch;
            CHECK(epoch == SEED + 1);
            close_batch(&s);
            never_enabled(&s.f.motor, first);
            for (unsigned repeat = 0; repeat < 3; ++repeat) {
                CHECK(send(&s, stop_packet()) == SF_RESTRICTED);
                close_batch(&s);
                CHECK(s.f.live.grants.epoch == epoch);
            }
            arm(&s);
            CHECK(send(&s, direction) == SF_REJECT_TOKEN);
            close_batch(&s);
            CHECK(s.f.live.state == SF_ARMED_IDLE);
            CHECK(send(&s, stop_packet()) == SF_RESTRICTED); /* Old valid STOP still applies. */
            close_batch(&s);
            CHECK(s.f.live.state == SF_WAIT_NEUTRAL && s.f.live.grants.epoch == epoch + 1);
            trace(&s, stop_first ? "STOP before REPORT" : "REPORT before STOP");
        }
    }
}

static void neutral_arm_batch_priority(void)
{
    for (unsigned first_neutral = 0; first_neutral <= 1; ++first_neutral) {
        sim_t s;
        init(&s, 0); arm(&s); (void)move(&s);
        size_t history = s.f.motor.count;
        test_grant_t a = next_grant(&s), b = next_grant(&s);
        proto_packet_t n = report(a, TX_ID, PROTO_STOP, 0);
        proto_packet_t d = report(b, TX_ID, PROTO_RIGHT, PROTO_ENABLE_HELD);
        (void)send(&s, first_neutral ? n : d);
        (void)send(&s, first_neutral ? d : n);
        close_batch(&s);
        CHECK(s.f.live.state == SF_WAIT_NEUTRAL && s.f.live.reason == SAFE_NEUTRAL);
        never_enabled(&s.f.motor, history);
    }
    for (unsigned first_arm = 0; first_arm <= 1; ++first_arm) {
        sim_t s;
        init(&s, 0);
        test_grant_t p = next_grant(&s);
        CHECK(send(&s, report(p, TX_ID, PROTO_STOP, 0)) == SF_STAGED);
        close_batch(&s);
        test_grant_t a = next_grant(&s), b = next_grant(&s);
        proto_packet_t ar = report(a, TX_ID, PROTO_STOP, PROTO_ARM_EDGE);
        proto_packet_t d = report(b, TX_ID, PROTO_RIGHT, PROTO_ENABLE_HELD);
        (void)send(&s, first_arm ? ar : d);
        (void)send(&s, first_arm ? d : ar);
        close_batch(&s);
        CHECK(s.f.live.state == SF_WAIT_NEUTRAL);
        never_enabled(&s.f.motor, 0);
    }
    /* Initially idle, trailing neutral must cancel a staged direction without
     * transient enable or an unnecessary change to WAIT_NEUTRAL. */
    sim_t s;
    init(&s, 0); arm(&s);
    test_grant_t a = next_grant(&s), b = next_grant(&s);
    CHECK(send(&s, report(a, TX_ID, PROTO_FORWARD, PROTO_ENABLE_HELD)) == SF_STAGED);
    CHECK(send(&s, report(b, TX_ID, PROTO_STOP, 0)) == SF_STAGED);
    close_batch(&s);
    CHECK(s.f.live.state == SF_ARMED_IDLE && s.f.live.commands.armed_at == b.start);
    never_enabled(&s.f.motor, 0);
}

static void resets_and_binding(void)
{
    for (unsigned kind = 0; kind < 3; ++kind) {
        sim_t s;
        init(&s, 0); arm(&s);
        proto_packet_t replay = report(move(&s), TX_ID, PROTO_FORWARD, PROTO_ENABLE_HELD);
        if (kind == 0) {
            test_grant_t g = next_grant(&s);
            CHECK(send(&s, report(g, TX_ID + 1, PROTO_FORWARD, PROTO_ENABLE_HELD)) == SF_RESTRICTED);
            CHECK(s.f.live.state == SF_FAULT_LATCHED && s.f.live.reason == SAFE_TX_RESET);
        } else if (kind == 1) {
            CHECK(send(&s, hello(BRIDGE_ID + 1)) == SF_OK);
            CHECK(s.f.live.state == SF_FAULT_LATCHED && s.f.live.reason == SAFE_BRIDGE_RESET);
            CHECK(s.f.live.commands.bridge_id == BRIDGE_ID + 1);
            CHECK(send(&s, hello(BRIDGE_ID)) == SF_OK); /* Late HELLO cannot recover. */
            CHECK(s.f.live.state == SF_FAULT_LATCHED && s.f.live.commands.bridge_id == BRIDGE_ID);
        } else {
            CHECK(sf_reset(&s.f, SEED + 500, s.now) == SF_OK);
            CHECK(s.f.live.state == SF_BOOT && s.f.live.commands.bridge_id == 0);
            CHECK(sf_boot_complete(&s.f, true, s.now) == SF_OK);
            CHECK(send(&s, hello(BRIDGE_ID)) == SF_OK);
            CHECK(s.f.live.state == SF_WAIT_NEUTRAL);
        }
        CHECK(!s.f.motor.output.enabled);
        CHECK(send(&s, replay) == SF_REJECT_TOKEN);
        close_batch(&s);
        trace(&s, kind == 0 ? "TX reset" : kind == 1 ? "Bridge reset + replay" : "STM32 reset");
    }
    /* BOOT seed may repeat across resets: document finite RNG protection. Local
     * callback generation must still differ even when wire epoch/seq repeat. */
    sim_t s;
    init(&s, 0);
    test_grant_t old = offer(&s, 0, false);
    CHECK(sf_reset(&s.f, SEED, 1) == SF_OK);
    s.now = 1;
    CHECK(sf_boot_complete(&s.f, true, 1) == SF_OK);
    CHECK(send(&s, hello(BRIDGE_ID)) == SF_OK); close_batch(&s);
    test_grant_t fresh = offer(&s, 1, false);
    CHECK(old.token.epoch == fresh.token.epoch && old.token.seq == fresh.token.seq);
    CHECK(old.token.generation != fresh.token.generation);
    CHECK(sf_tx_tc(&s.f, old.token, 2) == GE_STALE && s.f.live.grants.tx_busy);
    CHECK(sf_tx_tc(&s.f, fresh.token, 2) == GE_OK);
    printf("TRACE repeated seed: same wire epoch/seq, distinct local generations; cross-boot wire collision remains a documented limit\n");
}

static void fault_ack_recovery(void)
{
    sim_t s;
    init(&s, 0); arm(&s); (void)move(&s);
    sf_set_faults(&s.f, SF_FAULT_ESTOP, s.now);
    CHECK(s.f.live.state == SF_FAULT_LATCHED && s.f.live.reason == SAFE_ESTOP);
    close_batch(&s);
    sf_ack_input(&s.f, true, s.now); close_batch(&s); /* Early edge must be discarded. */
    sf_set_faults(&s.f, 0, s.now);
    CHECK(s.f.live.state == SF_FAULT_LATCHED);
    test_grant_t probe = next_grant(&s);
    CHECK(send(&s, report(probe, TX_ID, PROTO_STOP, 0)) == SF_STAGED);
    sf_ack_input(&s.f, true, s.now); /* Held early ACK, also same neutral batch. */
    close_batch(&s);
    CHECK(s.f.live.state == SF_FAULT_LATCHED && s.f.live.commands.have_neutral);
    sf_ack_input(&s.f, true, s.now); close_batch(&s);
    CHECK(s.f.live.state == SF_FAULT_LATCHED);
    sf_ack_input(&s.f, false, s.now); close_batch(&s);
    uint64_t epoch = s.f.live.grants.epoch;
    sf_ack_input(&s.f, true, s.now); close_batch(&s);
    CHECK(s.f.live.state == SF_WAIT_NEUTRAL && s.f.live.grants.epoch == epoch + 1);
    CHECK(!s.f.live.commands.have_neutral && s.f.live.commands.tx_id == 0);
    CHECK(send(&s, report(probe, TX_ID, PROTO_STOP, PROTO_ARM_EDGE)) == SF_REJECT_TOKEN);
    close_batch(&s);
    CHECK(s.f.live.state == SF_WAIT_NEUTRAL);
    trace(&s, "ACK -> WAIT_NEUTRAL");
    arm(&s);
    CHECK(!s.f.motor.output.enabled);
    (void)move(&s);
    trace(&s, "new ARM + RUN");
    CHECK(s.f.motor.overwritten == 0);
    for (size_t i = 0; i < s.f.motor.count; ++i) {
        const mock_motor_event_t *e = &s.f.motor.history[i];
        printf("OUTPUT recovery[%zu] t=%u left=%d right=%d enable=%u reason=%s\n",
               i, (unsigned)e->tick, (int)e->left, (int)e->right,
               e->enabled ? 1u : 0u, safe_reason_name(e->reason));
    }
}

static void ack_edges_ttl_and_stop(void)
{
    for (unsigned mode = 0; mode < 4; ++mode) {
        sim_t s;
        init(&s, 0);
        sf_set_faults(&s.f, SF_FAULT_GUARD, 0);
        close_batch(&s);
        sf_set_faults(&s.f, 0, 0);
        test_grant_t g = next_grant(&s);
        CHECK(send(&s, report(g, TX_ID, PROTO_STOP, 0)) == SF_STAGED);
        if (mode == 0) sf_ack_input(&s.f, true, s.now); /* Neutral not established before batch. */
        close_batch(&s);
        if (mode == 0) {
            CHECK(s.f.live.state == SF_FAULT_LATCHED);
            sf_ack_input(&s.f, true, s.now); close_batch(&s);
            CHECK(s.f.live.state == SF_FAULT_LATCHED);
        } else if (mode == 1) {
            at(&s, g.start + 80);
            sf_ack_input(&s.f, true, s.now); close_batch(&s);
            CHECK(s.f.live.state == SF_FAULT_LATCHED);
        } else if (mode == 2) {
            sf_ack_input(&s.f, true, s.now);
            CHECK(send(&s, stop_packet()) == SF_RESTRICTED);
            close_batch(&s);
            CHECK(s.f.live.state == SF_FAULT_LATCHED && !s.f.live.commands.have_neutral);
        } else {
            at(&s, g.start + 79);
            sf_ack_input(&s.f, true, s.now);
            sf_rx_cut_t cut = clean_cut(&s);
            CHECK(sf_prepare(&s.f, cut, s.now) == SF_OK);
            s.now = g.start + 80;
            CHECK(sf_commit(&s.f, cut, s.now) == SF_RETRY);
            CHECK(s.f.live.state == SF_FAULT_LATCHED);
        }
        never_enabled(&s.f.motor, 0);
    }
}

static void phase_policy_and_tc_order(void)
{
    sim_t s;
    init(&s, 0);
    test_grant_t probe = offer(&s, 0, false);
    CHECK(send(&s, report(probe, TX_ID, PROTO_STOP, 0)) == SF_REJECT_TOKEN);
    close_batch(&s);
    s.now = 1;
    CHECK(sf_tx_tc(&s.f, probe.token, 1) == GE_OK);
    CHECK(send(&s, report(probe, TX_ID, PROTO_FORWARD, PROTO_ENABLE_HELD)) == SF_STAGED);
    close_batch(&s);
    CHECK(s.f.live.state == SF_WAIT_NEUTRAL && s.f.live.commands.tx_id == 0);
    CHECK(s.f.live.commands.have_watermark && s.f.live.commands.watermark == 0);
    CHECK(s.f.live.grants.last_terminal.state == GE_CONSUMED);
    CHECK(send(&s, report(probe, TX_ID, PROTO_STOP, 0)) == SF_REJECT_TOKEN);
    close_batch(&s);
    arm(&s);
    uint32_t anchor = s.f.live.commands.armed_at;
    test_grant_t run = next_grant(&s);
    CHECK(send(&s, report(run, TX_ID, PROTO_STOP, PROTO_ARM_EDGE)) == SF_STAGED);
    close_batch(&s);
    CHECK(s.f.live.state == SF_ARMED_IDLE && s.f.live.commands.armed_at == anchor);
    CHECK(s.f.policy_rejects >= 2);
    never_enabled(&s.f.motor, 0);
    /* A physical TC whose callback has not yet been delivered is NOT eligible. */
    run = offer(&s, s.f.live.grants.last_create + 20u, false);
    CHECK(send(&s, report(run, TX_ID, PROTO_FORWARD, PROTO_ENABLE_HELD)) == SF_REJECT_TOKEN);
    close_batch(&s);
    CHECK(s.f.live.state == SF_ARMED_IDLE);
    s.now = run.start + 1;
    CHECK(sf_tx_tc(&s.f, run.token, s.now) == GE_OK);
    CHECK(send(&s, report(run, TX_ID, PROTO_FORWARD, PROTO_ENABLE_HELD)) == SF_STAGED);
    close_batch(&s);
    CHECK(s.f.live.state == SF_MOVING);
}

static void rx_slices_atomic_rollback(void)
{
    for (unsigned hazard = 0; hazard < 7; ++hazard) {
        sim_t s;
        init(&s, 0); arm(&s);
        test_grant_t g = next_grant(&s);
        CHECK(send(&s, report(g, TX_ID, PROTO_FORWARD, PROTO_ENABLE_HELD)) == SF_STAGED);
        sf_rx_cut_t cut = clean_cut(&s), changed = cut;
        CHECK(sf_prepare(&s.f, cut, s.now) == SF_OK);
        CHECK(s.f.live.state == SF_ARMED_IDLE && s.f.live.commands.armed_at == 20);
        CHECK(s.f.trial.state == SF_MOVING); /* Trial must not leak output. */
        if (hazard == 0) ++changed.cursor;
        if (hazard == 1) ++changed.generation;
        if (hazard == 2) changed.bytes_pending = true;
        if (hazard == 3) changed.parser_partial = true;
        if (hazard == 4) changed.discard_partial = true;
        if (hazard == 5) changed.error_pending = true;
        if (hazard == 6) sf_set_faults(&s.f, SF_FAULT_GUARD, s.now);
        CHECK(sf_commit(&s.f, changed, s.now) == SF_RETRY);
        CHECK(!s.f.motor.output.enabled);
        if (hazard < 5) {
            CHECK(s.f.live.commands.armed_at == 20 && s.f.live.commands.watermark == 1);
            CHECK(send(&s, stop_packet()) == SF_RESTRICTED);
            close_batch(&s);
            CHECK(s.f.live.state == SF_WAIT_NEUTRAL);
        } else CHECK(s.f.live.state == SF_FAULT_LATCHED);
        never_enabled(&s.f.motor, 0);
    }
    /* STOP after the first RX slice or after prepare still wins. */
    sim_t s;
    init(&s, 0); arm(&s);
    test_grant_t g = next_grant(&s);
    CHECK(send(&s, report(g, TX_ID, PROTO_FORWARD, PROTO_ENABLE_HELD)) == SF_STAGED);
    sf_rx_cut_t partial = clean_cut(&s);
    partial.parser_partial = true;
    CHECK(sf_prepare(&s.f, partial, s.now) == SF_NOT_CLOSED);
    at(&s, s.now + 4);
    CHECK(send(&s, stop_packet()) == SF_RESTRICTED);
    close_batch(&s);
    CHECK(s.f.live.state == SF_WAIT_NEUTRAL);
    never_enabled(&s.f.motor, 0);
    trace(&s, "STOP after RX slice");
}

static void backlog_and_old_deadline(void)
{
    for (unsigned moving = 0; moving <= 1; ++moving) {
        sim_t s;
        init(&s, 0); arm(&s);
        if (moving) (void)move(&s);
        test_grant_t g = next_grant(&s);
        uint32_t old_anchor = s.f.live.commands.armed_at;
        CHECK(send(&s, report(g, TX_ID, PROTO_FORWARD, PROTO_ENABLE_HELD)) == SF_STAGED);
        sf_rx_cut_t busy = clean_cut(&s);
        busy.bytes_pending = true;
        uint32_t blocked_at = s.now;
        CHECK(sf_prepare(&s.f, busy, s.now) == SF_NOT_CLOSED);
        for (uint32_t delta = 1; delta <= 9; ++delta) {
            at(&s, blocked_at + delta);
            CHECK(sf_prepare(&s.f, busy, s.now) == SF_NOT_CLOSED);
            CHECK(s.f.live.commands.armed_at == old_anchor);
            CHECK(s.f.motor.output.enabled == (moving != 0));
        }
        at(&s, blocked_at + 10);
        CHECK(s.f.live.state == SF_FAULT_LATCHED && s.f.live.reason == SAFE_RX_BACKLOG);
        close_batch(&s);
        CHECK(!s.f.motor.output.enabled);
        trace(&s, "backlog at 10 ms");
    }
    /* Link deadline is checked even when backlog started only one ms ago. */
    sim_t s;
    init(&s, 0); arm(&s); test_grant_t moving = move(&s);
    at(&s, moving.start + 199u);
    sf_rx_cut_t busy = clean_cut(&s); busy.bytes_pending = true;
    CHECK(sf_prepare(&s.f, busy, s.now) == SF_NOT_CLOSED);
    at(&s, moving.start + 200u);
    CHECK(s.f.live.reason == SAFE_LINK_TIMEOUT && !s.f.motor.output.enabled);
}

static void uart_parser_to_safety(void)
{
    sim_t s;
    init(&s, 0); arm(&s);
    test_grant_t g = next_grant(&s);
    CHECK(send(&s, report(g, TX_ID, PROTO_FORWARD, PROTO_ENABLE_HELD)) == SF_STAGED);
    uint8_t uart[PROTO_UART_MAX];
    size_t n;
    proto_packet_t stop = stop_packet(), parsed;
    proto_uart_parser_t parser;
    CHECK(proto_uart_encode(&stop, uart, sizeof uart, &n) == PROTO_OK);
    CHECK(proto_uart_parser_init(&parser, PROTO_STM32_FROM_BRIDGE_UART) == PROTO_OK);
    for (size_t i = 0; i < n - 1; ++i)
        CHECK(proto_uart_parser_feed(&parser, uart[i], s.now, &parsed) == PROTO_UART_NONE);
    sf_rx_cut_t partial = clean_cut(&s); partial.parser_partial = parser.used != 0;
    CHECK(sf_prepare(&s.f, partial, s.now) == SF_NOT_CLOSED);
    CHECK(!s.f.motor.output.enabled);
    CHECK(proto_uart_parser_feed(&parser, 0, s.now + 1u, &parsed) == PROTO_UART_PACKET);
    at(&s, s.now + 1u);
    CHECK(send(&s, parsed) == SF_RESTRICTED);
    close_batch(&s);
    CHECK(s.f.live.state == SF_WAIT_NEUTRAL);
    never_enabled(&s.f.motor, 0);
    proto_uart_parser_stream_error(&parser);
    sf_set_faults(&s.f, SF_FAULT_RX_STREAM, s.now);
    CHECK(s.f.live.state == SF_FAULT_LATCHED && s.f.live.reason == SAFE_RX_STREAM);
    proto_uart_parser_restart(&parser);
    sf_set_faults(&s.f, 0, s.now);
    CHECK(s.f.live.state == SF_FAULT_LATCHED);
}

/* Test-only source model. Expected input/output steps below are literal test
 * cases. This is not ESP32 firmware or a substitute for M5 verification. */
typedef struct {
    uint64_t epoch;
    uint32_t seq;
    uint8_t phase;
    bool initialized, released, previous_arm, arm_sent, locked, motion_sent;
} fake_hand_t;

static bool hand_sample(fake_hand_t *h, test_grant_t g, uint8_t command, bool enable,
                         bool arm_held, bool stop_pressed, proto_packet_t *out, bool *stop_out)
{
    bool edge;
    *stop_out = false;
    if (stop_pressed || (h->motion_sent && (!enable || command == PROTO_STOP))) {
        h->locked = true; h->motion_sent = false; *stop_out = true;
        return false;
    }
    if (!h->initialized || h->epoch != g.packet.epoch) {
        if (g.packet.body.grant.phase != PROTO_PROBE) return false;
        *h = (fake_hand_t){0}; h->initialized = true; h->locked = true;
        h->epoch = g.packet.epoch; h->phase = PROTO_PROBE;
    } else {
        if (!ge_sequence_newer(g.packet.seq, h->seq)) return false;
        uint8_t phase = g.packet.body.grant.phase;
        if (phase < h->phase || phase > h->phase + 1u) return false;
        if (phase != h->phase) {
            h->released = false;
            h->phase = phase;
            if (phase == PROTO_RUN && h->arm_sent) h->locked = false;
        }
    }
    h->seq = g.packet.seq;
    edge = arm_held && !h->previous_arm;
    h->previous_arm = arm_held;
    if (h->phase == PROTO_ARM_GATE && !arm_held && !enable && command == PROTO_STOP)
        h->released = true;
    if (h->phase == PROTO_ARM_GATE && h->released && edge && !enable && command == PROTO_STOP) {
        h->arm_sent = true;
        *out = report(g, TX_ID, PROTO_STOP, PROTO_ARM_EDGE);
        return true;
    }
    if (command != PROTO_STOP) {
        if (h->phase != PROTO_RUN || h->locked || !enable) return false;
        h->motion_sent = true;
        *out = report(g, TX_ID, command, PROTO_ENABLE_HELD);
        return true;
    }
    if (enable) return false;
    *out = report(g, TX_ID, PROTO_STOP, 0);
    return true;
}

static void held_inputs_and_lost_stop(void)
{
    sim_t s;
    fake_hand_t hand = {0};
    proto_packet_t p;
    bool stop;
    init(&s, 0);
    test_grant_t g = next_grant(&s);
    CHECK(!hand_sample(&hand, g, PROTO_FORWARD, true, true, false, &p, &stop));
    CHECK(!stop && s.f.live.state == SF_WAIT_NEUTRAL);
    g = next_grant(&s);
    CHECK(hand_sample(&hand, g, PROTO_STOP, false, true, false, &p, &stop));
    CHECK(send(&s, p) == SF_STAGED); close_batch(&s);
    CHECK(s.f.live.state == SF_WAIT_ARM);
    g = next_grant(&s);
    CHECK(hand_sample(&hand, g, PROTO_STOP, false, true, false, &p, &stop));
    CHECK(p.body.report.flags == 0); /* ARM held across the gate is not an edge. */
    CHECK(send(&s, p) == SF_STAGED); close_batch(&s);
    CHECK(s.f.live.state == SF_WAIT_ARM);
    g = next_grant(&s);
    CHECK(hand_sample(&hand, g, PROTO_STOP, false, false, false, &p, &stop));
    CHECK(send(&s, p) == SF_STAGED); close_batch(&s);
    g = next_grant(&s);
    CHECK(hand_sample(&hand, g, PROTO_STOP, false, true, false, &p, &stop));
    CHECK(p.body.report.flags == PROTO_ARM_EDGE);
    CHECK(send(&s, p) == SF_STAGED); close_batch(&s);
    CHECK(s.f.live.state == SF_ARMED_IDLE);
    g = next_grant(&s);
    CHECK(hand_sample(&hand, g, PROTO_FORWARD, true, true, false, &p, &stop));
    CHECK(send(&s, p) == SF_STAGED); close_batch(&s);
    CHECK(s.f.live.state == SF_MOVING);
    uint32_t anchor = g.start;
    CHECK(!hand_sample(&hand, g, PROTO_FORWARD, true, true, true, &p, &stop) && stop);
    /* Intentionally drop STOP; a held direction must no longer produce REPORT. */
    for (unsigned i = 0; i < 3; ++i) {
        g = next_grant(&s);
        CHECK(!hand_sample(&hand, g, PROTO_FORWARD, true, true, false, &p, &stop));
        CHECK(!stop && s.f.live.commands.armed_at == anchor);
    }
    at(&s, anchor + 200u);
    CHECK(s.f.live.state == SF_FAULT_LATCHED && s.f.live.reason == SAFE_LINK_TIMEOUT);
    trace(&s, "dropped STOP fallback");
    g = next_grant(&s);
    CHECK(hand_sample(&hand, g, PROTO_STOP, false, true, false, &p, &stop));
    CHECK(send(&s, p) == SF_STAGED); close_batch(&s);
    sf_ack_input(&s.f, true, s.now); close_batch(&s);
    CHECK(s.f.live.state == SF_WAIT_NEUTRAL);
    g = next_grant(&s);
    CHECK(hand_sample(&hand, g, PROTO_STOP, false, true, false, &p, &stop));
    CHECK(send(&s, p) == SF_STAGED); close_batch(&s);
    g = next_grant(&s);
    CHECK(hand_sample(&hand, g, PROTO_STOP, false, true, false, &p, &stop));
    CHECK(p.body.report.flags == 0);
    CHECK(send(&s, p) == SF_STAGED); close_batch(&s);
    CHECK(s.f.live.state == SF_WAIT_ARM && !s.f.motor.output.enabled);
    trace(&s, "ARM held after recovery");
}

static void input_validation_and_mock_history(void)
{
    sim_t s;
    init(&s, 0); arm(&s); (void)move(&s);
    uint8_t raw[PROTO_RAW_MAX]; size_t n;
    proto_packet_t stop = stop_packet();
    CHECK(proto_raw_encode(&stop, raw, sizeof raw, &n) == PROTO_OK);
    CHECK(sf_receive_raw(&s.f, raw, n, PROTO_BRIDGE_FROM_HAND_RF, s.now) == SF_REJECT_WIRE);
    CHECK(s.f.live.state == SF_MOVING);
    raw[n - 1] ^= 1;
    CHECK(sf_receive_raw(&s.f, raw, n, PROTO_STM32_FROM_BRIDGE_UART, s.now) == SF_REJECT_WIRE);
    raw[2] = PROTO_BRIDGE; /* Wrong STOP source with a valid recomputed CRC. */
    uint16_t crc;
    CHECK(proto_crc16(raw, n - 2, &crc) == PROTO_OK);
    raw[n - 2] = (uint8_t)crc; raw[n - 1] = (uint8_t)(crc >> 8);
    CHECK(sf_receive_raw(&s.f, raw, n, PROTO_STM32_FROM_BRIDGE_UART, s.now) == SF_REJECT_WIRE);
    close_batch(&s);
    CHECK(s.f.live.state == SF_MOVING);
    sf_set_faults(&s.f, SF_FAULT_GUARD, s.now);
    CHECK(send(&s, stop_packet()) == SF_RESTRICTED);
    close_batch(&s);
    CHECK(s.f.live.state == SF_FAULT_LATCHED && s.f.live.reason == SAFE_GUARD);
    mock_motor_t m;
    mock_motor_init(&m, 0);
    const uint8_t commands[] = {PROTO_FORWARD, PROTO_REVERSE, PROTO_LEFT, PROTO_RIGHT};
    const int left[] = {1, -1, 0, 1}, right[] = {1, -1, 1, 0};
    for (size_t i = 0; i < COUNT(commands); ++i) {
        mock_motor_apply(&m, commands[i], true, SAFE_NONE, 1);
        CHECK(m.output.left == left[i] && m.output.right == right[i] && m.output.enabled);
        mock_motor_apply(&m, commands[i], false, SAFE_STOP, 2);
        CHECK(!m.output.enabled && m.output.left == 0 && m.output.right == 0);
    }
    for (unsigned i = 0; i < 200; ++i) mock_motor_apply(&m, 255, true, SAFE_STOP, i);
    CHECK(m.count == MOCK_MOTOR_HISTORY && m.overwritten == 81 && m.writes == 209);
    CHECK(!m.output.enabled);
}

static void init_faults_and_wait_arm_timeout(void)
{
    sim_t s;
    s = (sim_t){0};
    CHECK(sf_init(&s.f, SEED, 0) == SF_OK);
    CHECK(sf_boot_complete(&s.f, false, 0) == SF_NOT_READY);
    CHECK(s.f.live.state == SF_FAULT_LATCHED && s.f.live.reason == SAFE_INIT);
    CHECK(sf_init(&s.f, 0, 0) == SF_NOT_READY);
    sf_set_faults(&s.f, 0, 0);
    sf_ack_input(&s.f, true, 0); close_batch(&s);
    CHECK(s.f.live.state == SF_FAULT_LATCHED && s.f.live.grants.epoch == 0);
    init(&s, 0);
    test_grant_t g = next_grant(&s);
    CHECK(send(&s, report(g, TX_ID, PROTO_STOP, 0)) == SF_STAGED); close_batch(&s);
    at(&s, 199); CHECK(s.f.live.state == SF_WAIT_ARM);
    at(&s, 200); CHECK(s.f.live.state == SF_WAIT_NEUTRAL);
    CHECK(s.f.live.reason == SAFE_NEUTRAL_LOST);
    sf_set_faults(&s.f, SF_FAULT_TIMEBASE, 200);
    CHECK(s.f.live.state == SF_FAULT_LATCHED && s.f.live.grants.epoch == 0);
    sf_set_faults(&s.f, 0, 200);
    CHECK(s.f.live.grants.epoch == 0); /* Requires a new initialized clock/seed at reset. */
    never_enabled(&s.f.motor, 0);
    init(&s, 0); arm(&s); (void)move(&s);
    s.f.live.state = (sf_state_t)99; /* Unexpected-state fail-closed injection. */
    sf_tick(&s.f, s.now);
    CHECK(s.f.live.state == SF_FAULT_LATCHED && s.f.live.reason == SAFE_INIT);
    CHECK(!s.f.motor.output.enabled);
}

static void wrapped_grant_boundaries_and_ambiguous_seq(void)
{
    grant_engine_t g;
    command_manager_t c;
    proto_packet_t packet;
    ge_token_t token;
    ge_record_t r;
    uint32_t start = UINT32_MAX - 3u;
    CHECK(ge_init(&g, SEED, 0) == GE_OK);
    CHECK(ge_offer(&g, BRIDGE_ID, start, &token, &packet) == GE_OK);
    CHECK(ge_tx_start(&g, token, start, GE_START_ACCEPTED) == GE_OK);
    CHECK(ge_tx_tc(&g, token, start + 9u) == GE_OK);
    CHECK(ge_check(&g, token.epoch, token.seq, start + 79u, &r) == GE_OK);
    CHECK(ge_check(&g, token.epoch, token.seq, start + 80u, &r) == GE_EXPIRED_TOKEN);
    CHECK(ge_init(&g, SEED, 0) == GE_OK);
    CHECK(ge_offer(&g, BRIDGE_ID, start, &token, &packet) == GE_OK);
    CHECK(ge_tx_start(&g, token, start, GE_START_ACCEPTED) == GE_OK);
    CHECK(ge_tx_tc(&g, token, start + 10u) == GE_TX_UNCERTAIN);
    CHECK(ge_init(&g, SEED, 0) == GE_OK);
    CHECK(ge_offer(&g, BRIDGE_ID, start, &token, &packet) == GE_OK);
    CHECK(ge_tick(&g, start + 19u) == GE_OK && g.created.state == GE_CREATED);
    CHECK(ge_tick(&g, start + 20u) == GE_OK && g.created.state == GE_CANCELLED);
    cm_init(&c);
    proto_packet_t h = hello(BRIDGE_ID);
    CHECK(cm_observe_bridge(&c, &h) == CM_BRIDGE_FIRST);
    CHECK(cm_observe_bridge(&c, &h) == CM_BRIDGE_SAME);
    CHECK(ge_init(&g, SEED, 0) == GE_OK);
    CHECK(ge_offer(&g, BRIDGE_ID, 0, &token, &packet) == GE_OK);
    CHECK(ge_tx_start(&g, token, 0, GE_START_ACCEPTED) == GE_OK);
    CHECK(ge_tx_tc(&g, token, 1) == GE_OK);
    test_grant_t fixture = {packet, token, 0};
    proto_packet_t p = report(fixture, TX_ID, PROTO_STOP, 0);
    CHECK(cm_check(&c, &g, &p, 1, &r) == CM_OK);
    CHECK(cm_source(&c, &p, &r) == CM_SOURCE_BIND_NEUTRAL);
    CHECK(cm_bind_neutral(&c, &p, &r));
    CHECK(cm_consume(&c, &g, &p, 1, &r) == CM_OK);
    g.next_seq = UINT32_C(0x80000000);
    CHECK(ge_offer(&g, BRIDGE_ID, 20, &token, &packet) == GE_OK);
    CHECK(ge_tx_start(&g, token, 20, GE_START_ACCEPTED) == GE_OK);
    CHECK(ge_tx_tc(&g, token, 21) == GE_OK);
    fixture.packet = packet;
    p = report(fixture, TX_ID, PROTO_STOP, 0);
    CHECK(cm_check(&c, &g, &p, 21, &r) == CM_ORDER);
    CHECK(c.watermark == 0);
    printf("TRACE wrapped clock: grant age 79 accepted, 80 rejected; TC 9 accepted, 10 failed; delta=80000000 rejected\n");
}

static void tx_fault_recovery_and_late_tc(void)
{
    sim_t s;
    init(&s, 0); arm(&s); (void)move(&s);
    test_grant_t pending = offer(&s, 60, false);
    CHECK(send(&s, stop_packet()) == SF_RESTRICTED);
    CHECK(!s.f.motor.output.enabled && s.f.live.grants.tx_busy);
    s.now = 63;
    CHECK(sf_tx_tc(&s.f, pending.token, 63) == GE_STALE);
    CHECK(!s.f.live.grants.tx_busy);
    CHECK(send(&s, report(pending, TX_ID, PROTO_FORWARD, PROTO_ENABLE_HELD)) == SF_REJECT_TOKEN);
    close_batch(&s);
    CHECK(s.f.live.state == SF_WAIT_NEUTRAL);
    arm(&s);
    pending = offer(&s, s.f.live.grants.last_create + 20u, false);
    CHECK(sf_tx_fail(&s.f, pending.token, s.now) == GE_TX_UNCERTAIN);
    CHECK(s.f.live.state == SF_FAULT_LATCHED && !s.f.live.grants.transport_ok);
    close_batch(&s);
    ge_token_t unused; proto_packet_t unused_packet;
    CHECK(sf_offer_grant(&s.f, s.now, &unused, &unused_packet) == GE_BUSY);
    sf_transport_recovered(&s.f, s.now);
    CHECK(s.f.live.state == SF_FAULT_LATCHED && s.f.live.grants.transport_ok);
    CHECK(sf_tx_tc(&s.f, pending.token, s.now) == GE_STALE);
    test_grant_t probe = next_grant(&s);
    CHECK(send(&s, report(probe, TX_ID, PROTO_STOP, 0)) == SF_STAGED); close_batch(&s);
    sf_ack_input(&s.f, true, s.now); close_batch(&s);
    CHECK(s.f.live.state == SF_WAIT_NEUTRAL && !s.f.motor.output.enabled);
    trace(&s, "TX repaired + ACK");
    init(&s, 0);
    CHECK(sf_offer_grant(&s.f, 0, &pending.token, &pending.packet) == GE_OK);
    CHECK(sf_tx_start(&s.f, pending.token, 0, GE_START_FAILED) == GE_OK);
    CHECK(s.f.live.state == SF_WAIT_NEUTRAL && s.f.live.grants.created.state == GE_SEND_FAILED);
}

static void unarmed_and_fault_binding_changes(void)
{
    sim_t s;
    init(&s, 0);
    CHECK(send(&s, stop_packet()) == SF_RESTRICTED); /* No grant or TX binding required. */
    close_batch(&s);
    CHECK(s.f.live.grants.epoch == SEED + 1 && s.f.live.state == SF_WAIT_NEUTRAL);
    test_grant_t probe = next_grant(&s);
    CHECK(send(&s, report(probe, TX_ID, PROTO_STOP, 0)) == SF_STAGED); close_batch(&s);
    test_grant_t gate = next_grant(&s);
    CHECK(send(&s, report(gate, TX_ID + 1, PROTO_STOP, PROTO_ARM_EDGE)) == SF_RESTRICTED);
    close_batch(&s);
    CHECK(s.f.live.state == SF_WAIT_NEUTRAL && s.f.live.commands.tx_id == 0);
    CHECK(send(&s, hello(BRIDGE_ID + 1)) == SF_OK); close_batch(&s);
    CHECK(s.f.live.state == SF_WAIT_NEUTRAL && s.f.live.commands.bridge_id == BRIDGE_ID + 1);
    sf_set_faults(&s.f, SF_FAULT_ESTOP, s.now); close_batch(&s);
    probe = next_grant(&s);
    CHECK(send(&s, report(probe, TX_ID, PROTO_STOP, 0)) == SF_STAGED); close_batch(&s);
    CHECK(s.f.live.commands.have_neutral && s.f.live.state == SF_FAULT_LATCHED);
    sf_ack_input(&s.f, true, s.now); close_batch(&s);
    CHECK(s.f.live.state == SF_FAULT_LATCHED); /* Active E-stop cannot ACK. */
    sf_set_faults(&s.f, 0, s.now);
    probe = next_grant(&s);
    uint64_t epoch = s.f.live.grants.epoch;
    CHECK(send(&s, report(probe, TX_ID + 1, PROTO_STOP, 0)) == SF_RESTRICTED);
    close_batch(&s);
    CHECK(s.f.live.state == SF_FAULT_LATCHED && !s.f.live.commands.have_neutral);
    CHECK(s.f.live.grants.epoch == epoch + 1);
    CHECK(send(&s, hello(BRIDGE_ID + 2)) == SF_OK); close_batch(&s);
    CHECK(s.f.live.state == SF_FAULT_LATCHED && s.f.live.grants.epoch == epoch + 2);
    never_enabled(&s.f.motor, 0);
}

static void staged_conflicts_and_generation_exhaustion(void)
{
    sim_t s;
    init(&s, 0); arm(&s);
    test_grant_t g = next_grant(&s);
    CHECK(send(&s, report(g, TX_ID, PROTO_LEFT, PROTO_ENABLE_HELD)) == SF_STAGED);
    CHECK(send(&s, report(g, TX_ID, PROTO_RIGHT, PROTO_ENABLE_HELD)) == SF_REJECT_ORDER);
    close_batch(&s);
    CHECK(s.f.motor.output.left == 0 && s.f.motor.output.right == 1);
    g = next_grant(&s);
    CHECK(send(&s, report(g, TX_ID, PROTO_RIGHT, PROTO_ENABLE_HELD)) == SF_STAGED);
    CHECK(send(&s, report(g, TX_ID, PROTO_STOP, 0)) == SF_RESTRICTED);
    close_batch(&s);
    CHECK(s.f.live.state == SF_WAIT_NEUTRAL && !s.f.motor.output.enabled);
    s.f.live.grants.next_generation = UINT64_MAX;
    ge_token_t token; proto_packet_t packet;
    CHECK(sf_offer_grant(&s.f, s.now, &token, &packet) == GE_EPOCH_LIMIT);
    CHECK(s.f.live.state == SF_FAULT_LATCHED && s.f.live.grants.epoch == 0);
    trace(&s, "generation exhaustion");
}

static void invalid_arguments(void)
{
    grant_engine_t g;
    command_manager_t c;
    ge_record_t r;
    ge_token_t token = {0};
    proto_packet_t p = {0};
    sf_rx_cut_t cut = {0};
    CHECK(ge_init(NULL, 1, 0) == GE_ARGUMENT);
    CHECK(ge_init(&g, 1, 0) == GE_OK);
    CHECK(ge_offer(&g, 0, 0, &token, &p) == GE_ARGUMENT);
    CHECK(ge_offer(NULL, 1, 0, &token, &p) == GE_ARGUMENT);
    CHECK(ge_check(&g, 0, 0, 0, NULL) == GE_ARGUMENT);
    CHECK(ge_set_phase(&g, 3) == GE_ARGUMENT);
    CHECK(ge_tx_start(&g, token, 0, (ge_start_t)99) == GE_ARGUMENT);
    CHECK(ge_tx_start(NULL, token, 0, GE_START_ACCEPTED) == GE_ARGUMENT);
    CHECK(ge_tx_tc(NULL, token, 0) == GE_ARGUMENT);
    CHECK(ge_tx_fail(NULL, token) == GE_ARGUMENT);
    CHECK(ge_tick(NULL, 0) == GE_ARGUMENT);
    CHECK(ge_revoke(NULL) == GE_ARGUMENT);
    ge_invalidate(NULL); ge_transport_recovered(NULL); cm_init(NULL); cm_revoke(NULL);
    cm_init(&c);
    CHECK(cm_check(NULL, &g, &p, 0, &r) == CM_ARGUMENT);
    CHECK(cm_check(&c, &g, &p, 0, &r) == CM_WIRE);
    CHECK(cm_observe_bridge(NULL, &p) == CM_BRIDGE_INVALID);
    CHECK(cm_source(NULL, &p, &r) == CM_SOURCE_INVALID);
    CHECK(!cm_bind_neutral(NULL, &p, &r));
    CHECK(sf_init(NULL, 1, 0) == SF_ARGUMENT);
    CHECK(sf_reset(NULL, 1, 0) == SF_ARGUMENT);
    CHECK(sf_boot_complete(NULL, true, 0) == SF_ARGUMENT);
    CHECK(sf_receive_raw(NULL, NULL, 0, PROTO_STM32_FROM_BRIDGE_UART, 0) == SF_ARGUMENT);
    CHECK(sf_offer_grant(NULL, 0, &token, &p) == GE_ARGUMENT);
    CHECK(sf_tx_start(NULL, token, 0, GE_START_ACCEPTED) == GE_ARGUMENT);
    CHECK(sf_tx_tc(NULL, token, 0) == GE_ARGUMENT);
    CHECK(sf_tx_fail(NULL, token, 0) == GE_ARGUMENT);
    CHECK(sf_prepare(NULL, cut, 0) == SF_ARGUMENT);
    CHECK(sf_commit(NULL, cut, 0) == SF_ARGUMENT);
    sf_tick(NULL, 0); sf_set_faults(NULL, 0, 0); sf_transport_recovered(NULL, 0);
    sf_ack_input(NULL, false, 0); mock_motor_init(NULL, 0);
    mock_motor_apply(NULL, 0, false, SAFE_NONE, 0);
}

static void cadence4_and5_timestamp_semantics(void)
{
    for (uint32_t cadence=4;cadence<=5;++cadence) {
        for (unsigned wrap=0;wrap<2;++wrap) {
            uint32_t origin=wrap ? UINT32_MAX-50u : 0u;
            sim_t s; init(&s,origin); arm(&s);
            test_grant_t g=move(&s);
            uint32_t anchor=s.f.live.commands.armed_at;
            CHECK(anchor==g.start);
            for (uint32_t age=cadence;age<200;age+=cadence) {
                at(&s,anchor+age);
                CHECK(s.f.live.state==SF_MOVING && s.f.live.commands.armed_at==anchor);
            }
            at(&s,anchor+199u); CHECK(s.f.motor.output.enabled);
            at(&s,anchor+200u);
            CHECK(s.f.live.state==SF_FAULT_LATCHED && s.f.live.reason==SAFE_LINK_TIMEOUT);
            CHECK(!s.f.motor.output.enabled);
            for (uint32_t ttl=79;ttl<=80;++ttl) {
                init(&s,origin); arm(&s); g=next_grant(&s);
                for (uint32_t age=cadence;age<ttl;age+=cadence) at(&s,g.start+age);
                at(&s,g.start+ttl);
                CHECK(send(&s,report(g,TX_ID,PROTO_FORWARD,PROTO_ENABLE_HELD))==
                      (ttl==79 ? SF_STAGED : SF_REJECT_TOKEN));
                close_batch(&s);
                CHECK(s.f.motor.output.enabled==(ttl==79));
                CHECK(s.f.live.commands.armed_at==(ttl==79 ? g.start : origin+20u));
            }
        }
    }
    puts("TRACE cadence4/cadence5 + tick wrap: TTL79 accepted/80 rejected; issued_at unchanged; timeout199 moving/200 latched");
}

static void run(const char *name, void (*fn)(void))
{
    fn(); ++tests; printf("PASS %s\n", name);
}

int main(void)
{
    puts("M2 deterministic host simulation / Task 01 Revision 2");
    run("UT-04 lifecycle/BUSY/replace/START/TC/known failure", lifecycle);
    run("UT-04 bounded grant table, cadence and no catch-up", bounded_table_and_cadence);
    run("UT-04/05 drain 9/10 ms, delayed TC after cancellation/failure", tc_drain_cancel_failure);
    run("SW-04 seq wrap, duplicate/stale/ambiguous ordering", seq_wrap_and_order);
    run("UT-05/12 seed/epoch/seq exhaustion, zero and wrap", epoch_seed_limits);
    run("SW-05 grant TTL 79/80 ms and expiry between prepare/commit", ttl_boundaries_and_staged_expiry);
    run("SW-06 timeout 199/200, malformed/HELLO/replay traffic, tick wrap", timeout_invalid_traffic_and_wrap);
    run("SW-08 STOP vs REPORT both orders, repeated/replayed STOP", stop_batches_and_replay);
    run("UT-09 neutral vs motion, direction vs ARM, trailing idle neutral", neutral_arm_batch_priority);
    run("SW-10/UT-10/12 TX/bridge/STM32 reset and repeated seed", resets_and_binding);
    run("SW-09/UT-11 early/held ACK, valid recovery, new re-arm", fault_ack_recovery);
    run("UT-11 ACK same neutral batch/expired/STOP/commit expiry", ack_edges_ttl_and_stop);
    run("SW-10/UT-06 phase policy, consume rejected policy, TC callback ordering", phase_policy_and_tc_order);
    run("UT-08/09 multi-slice RX, atomic gate rollback and late STOP", rx_slices_atomic_rollback);
    run("UT-08 backlog 9/10 ms and independent old deadline", backlog_and_old_deadline);
    run("UT-07/08 M1 parser partial STOP and stream fault integration", uart_parser_to_safety);
    run("SW-07/08/UT-07/10 held inputs, fake Hand interlock, dropped STOP", held_inputs_and_lost_stop);
    run("UT-07 wrong ingress/CRC, fault priority and bounded mock history", input_validation_and_mock_history);
    run("UT-10/12 init/RNG/timebase faults and WAIT_ARM deadline", init_faults_and_wait_arm_timeout);
    run("UT-05/12 grant/TC/queue tick wrap and ambiguous seq delta", wrapped_grant_boundaries_and_ambiguous_seq);
    run("UT-04/06/09 late TC after STOP, TX fault/recovery, known start failure", tx_fault_recovery_and_late_tc);
    run("UT-07/10/11 unarmed/fault binding changes and active E-stop probe", unarmed_and_fault_binding_changes);
    run("UT-06/09/12 conflicting token contents and generation exhaustion", staged_conflicts_and_generation_exhaustion);
    run("invalid API arguments", invalid_arguments);
    run("cadence4/5 preserve real-time TTL/freshness/timeout across wrap",cadence4_and5_timestamp_semantics);
    printf("RESULT: %u tests passed, 0 failed, %lu checks\n", tests, checks);
    return EXIT_SUCCESS;
}
