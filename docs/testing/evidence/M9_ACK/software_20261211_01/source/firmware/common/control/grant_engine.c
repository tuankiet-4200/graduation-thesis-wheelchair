#include "grant_engine.h"

bool ge_token_equal(ge_token_t a, ge_token_t b)
{
    return a.epoch == b.epoch && a.seq == b.seq && a.generation == b.generation;
}

bool ge_sequence_newer(uint32_t candidate, uint32_t last)
{
    uint32_t delta = candidate - last;
    return delta != 0 && delta < UINT32_C(0x80000000);
}

static void terminal(grant_engine_t *g, ge_record_t *r, ge_state_t state)
{
    r->state = state;
    g->last_terminal = *r;
    ++g->terminal_count;
    ++g->revision;
}

static void cancel(grant_engine_t *g)
{
    if (g->created.state == GE_CREATED) terminal(g, &g->created, GE_CANCELLED);
    for (size_t i = 0; i < GE_SLOTS; ++i)
        if (g->issued[i].state == GE_ISSUED) terminal(g, &g->issued[i], GE_CANCELLED);
    /* The physical in-flight frame still owns TX until TC/failure/recovery. */
}

ge_result_t ge_init(grant_engine_t *g, uint64_t seed, uint64_t generation_base)
{
    if (g == NULL) return GE_ARGUMENT;
    *g = (grant_engine_t){0};
    g->transport_ok = true;
    g->next_generation = generation_base;
    if (seed == 0 || generation_base == UINT64_MAX) return GE_EPOCH_LIMIT;
    g->epoch = seed;
    g->epochs_used = 1;
    return GE_OK;
}

void ge_invalidate(grant_engine_t *g)
{
    if (g == NULL) return;
    cancel(g);
    g->epoch = 0;
    ++g->revision;
}

ge_result_t ge_revoke(grant_engine_t *g)
{
    if (g == NULL) return GE_ARGUMENT;
    cancel(g);
    if (g->epoch == 0 || g->epochs_used == UINT32_MAX) {
        ge_invalidate(g);
        return GE_EPOCH_LIMIT;
    }
    ++g->epoch;
    if (g->epoch == 0) g->epoch = 1;
    ++g->epochs_used;
    g->next_seq = 0;
    g->reserved = 0;
    g->phase = PROTO_PROBE;
    ++g->revision;
    return GE_OK;
}

ge_result_t ge_set_phase(grant_engine_t *g, uint8_t phase)
{
    if (g == NULL || phase > PROTO_RUN) return GE_ARGUMENT;
    if (g->phase != phase) {
        cancel(g);
        g->phase = phase;
        ++g->revision;
    }
    return GE_OK;
}

static ge_record_t *find_token(grant_engine_t *g, ge_token_t token)
{
    for (size_t i = 0; i < GE_SLOTS; ++i)
        if (g->issued[i].state != GE_EMPTY && ge_token_equal(g->issued[i].token, token))
            return &g->issued[i];
    return NULL;
}

ge_result_t ge_tick(grant_engine_t *g, uint32_t now)
{
    ge_result_t result = GE_OK;
    if (g == NULL) return GE_ARGUMENT;
    if (g->tx_busy && (uint32_t)(now - g->tx_started_at) >= GE_TX_DRAIN_MS) {
        ge_record_t *r = find_token(g, g->in_flight);
        if (r != NULL && r->state == GE_ISSUED) terminal(g, r, GE_SEND_FAILED);
        g->tx_busy = false;
        g->transport_ok = false;
        ++g->revision;
        result = GE_TX_UNCERTAIN;
    }
    if (g->created.state == GE_CREATED &&
        (uint32_t)(now - g->created.created_at) >= GE_PERIOD_MS)
        terminal(g, &g->created, GE_CANCELLED);
    for (size_t i = 0; i < GE_SLOTS; ++i)
        if (g->issued[i].state == GE_ISSUED &&
            (uint32_t)(now - g->issued[i].issued_at) >= GE_TTL_MS)
            terminal(g, &g->issued[i], GE_EXPIRED);
    return result;
}

ge_result_t ge_offer(grant_engine_t *g, uint64_t bridge_id, uint32_t now,
                     ge_token_t *token, proto_packet_t *packet)
{
    proto_packet_t p = {0};
    ge_record_t r = {0};
    if (g == NULL || token == NULL || packet == NULL || bridge_id == 0) return GE_ARGUMENT;
    if (ge_tick(g, now) == GE_TX_UNCERTAIN || !g->transport_ok) return GE_TX_UNCERTAIN;
    if (g->epoch == 0 || g->next_generation == UINT64_MAX) return GE_EPOCH_LIMIT;
    if (g->reserved >= GE_RESERVE_LIMIT) return GE_SEQUENCE_LIMIT;
    if (g->have_create && (uint32_t)(now - g->last_create) < GE_PERIOD_MS) return GE_BUSY;
    if (g->created.state == GE_CREATED) terminal(g, &g->created, GE_CANCELLED);
    r.token = (ge_token_t){g->epoch, ++g->next_generation, g->next_seq++};
    r.state = GE_CREATED;
    r.phase = g->phase;
    r.created_at = now;
    g->created = r;
    ++g->reserved;
    g->last_create = now;
    g->have_create = true;
    ++g->revision;
    p.version = PROTO_VERSION;
    p.type = PROTO_GRANT;
    p.source = PROTO_STM32;
    p.epoch = r.token.epoch;
    p.seq = r.token.seq;
    p.body.grant.phase = r.phase;
    p.body.grant.bridge_boot_id = bridge_id;
    *token = r.token;
    *packet = p;
    return GE_OK;
}

ge_result_t ge_tx_start(grant_engine_t *g, ge_token_t token, uint32_t now, ge_start_t outcome)
{
    ge_record_t *slot = NULL;
    if (g == NULL || outcome > GE_START_FAILED || outcome < GE_START_ACCEPTED) return GE_ARGUMENT;
    if (ge_tick(g, now) == GE_TX_UNCERTAIN || !g->transport_ok) return GE_TX_UNCERTAIN;
    if (g->created.state != GE_CREATED || !ge_token_equal(g->created.token, token)) return GE_STALE;
    if (outcome == GE_START_BUSY) return GE_BUSY;
    if (outcome == GE_START_FAILED) {
        terminal(g, &g->created, GE_SEND_FAILED); /* Known no-start, transport remains known. */
        return GE_OK;
    }
    if (g->tx_busy || (g->have_start && (uint32_t)(now - g->last_start) < GE_PERIOD_MS))
        return GE_BUSY;
    for (size_t i = 0; i < GE_SLOTS; ++i)
        if (g->issued[i].state != GE_ISSUED) { slot = &g->issued[i]; break; }
    if (slot == NULL) return GE_FULL;
    *slot = g->created;
    slot->state = GE_ISSUED;
    slot->issued_at = now;
    g->created.state = GE_EMPTY;
    g->tx_busy = true;
    g->in_flight = token;
    g->tx_started_at = g->last_start = now;
    g->have_start = true;
    ++g->revision;
    return GE_OK;
}

ge_result_t ge_tx_tc(grant_engine_t *g, ge_token_t token, uint32_t now)
{
    ge_record_t *r;
    if (g == NULL) return GE_ARGUMENT;
    if (!g->tx_busy || !ge_token_equal(g->in_flight, token)) return GE_STALE;
    if (ge_tick(g, now) == GE_TX_UNCERTAIN) return GE_TX_UNCERTAIN;
    g->tx_busy = false;
    ++g->revision;
    r = find_token(g, token);
    if (r == NULL || r->state != GE_ISSUED || token.epoch != g->epoch || r->phase != g->phase)
        return GE_STALE;
    r->wire_done = true;
    r->wire_done_at = now;
    return GE_OK;
}

ge_result_t ge_tx_fail(grant_engine_t *g, ge_token_t token)
{
    ge_record_t *r;
    if (g == NULL) return GE_ARGUMENT;
    if (!g->tx_busy || !ge_token_equal(g->in_flight, token)) return GE_STALE;
    r = find_token(g, token);
    if (r != NULL && r->state == GE_ISSUED) terminal(g, r, GE_SEND_FAILED);
    g->tx_busy = false;
    g->transport_ok = false;
    ++g->revision;
    return GE_TX_UNCERTAIN;
}

void ge_transport_recovered(grant_engine_t *g)
{
    if (g == NULL) return;
    /* Adapter has drained/reset the old physical TX, so old callbacks are stale. */
    g->tx_busy = false;
    g->transport_ok = true;
    ++g->revision;
}

ge_result_t ge_check(const grant_engine_t *g, uint64_t epoch, uint32_t seq,
                    uint32_t now, ge_record_t *record)
{
    if (g == NULL || record == NULL) return GE_ARGUMENT;
    if (epoch == 0 || epoch != g->epoch) return GE_STALE;
    if (!g->transport_ok) return GE_NOT_READY;
    for (size_t i = 0; i < GE_SLOTS; ++i) {
        const ge_record_t *r = &g->issued[i];
        if (r->state != GE_ISSUED || r->token.epoch != epoch || r->token.seq != seq ||
            r->phase != g->phase) continue;
        if ((uint32_t)(now - r->issued_at) >= GE_TTL_MS) return GE_EXPIRED_TOKEN;
        if (!r->wire_done) return GE_NOT_READY;
        *record = *r;
        return GE_OK;
    }
    return GE_STALE;
}

ge_result_t ge_consume(grant_engine_t *g, uint64_t epoch, uint32_t seq,
                      uint32_t now, ge_record_t *record)
{
    ge_result_t result = ge_check(g, epoch, seq, now, record);
    if (result == GE_OK) {
        ge_record_t *r = find_token(g, record->token);
        terminal(g, r, GE_CONSUMED);
    }
    return result;
}
