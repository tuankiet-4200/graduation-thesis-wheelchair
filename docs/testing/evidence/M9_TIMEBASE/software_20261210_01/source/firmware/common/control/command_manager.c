#include "command_manager.h"

void cm_init(command_manager_t *c)
{
    if (c != NULL) *c = (command_manager_t){0};
}

void cm_revoke(command_manager_t *c)
{
    if (c != NULL) {
        uint64_t bridge = c->bridge_id;
        cm_init(c);
        c->bridge_id = bridge;
    }
}

cm_bridge_t cm_observe_bridge(command_manager_t *c, const proto_packet_t *p)
{
    cm_bridge_t result;
    if (c == NULL || p == NULL || p->type != PROTO_BRIDGE_HELLO ||
        proto_packet_validate(p) != PROTO_OK) return CM_BRIDGE_INVALID;
    result = c->bridge_id == 0 ? CM_BRIDGE_FIRST :
             c->bridge_id == p->body.hello.bridge_boot_id ? CM_BRIDGE_SAME : CM_BRIDGE_CHANGED;
    c->bridge_id = p->body.hello.bridge_boot_id;
    return result;
}

cm_source_t cm_source(const command_manager_t *c, const proto_packet_t *p,
                      const ge_record_t *record)
{
    if (c == NULL || p == NULL || record == NULL || p->type != PROTO_REPORT ||
        proto_packet_validate(p) != PROTO_OK || record->state != GE_ISSUED ||
        !record->wire_done || record->token.epoch != p->epoch || record->token.seq != p->seq)
        return CM_SOURCE_INVALID;
    if (c->tx_id != 0)
        return c->tx_id == p->body.report.tx_boot_id ? CM_SOURCE_MATCH : CM_SOURCE_RESET;
    return record->phase == PROTO_PROBE && p->body.report.command_id == PROTO_STOP &&
           p->body.report.flags == 0 ? CM_SOURCE_BIND_NEUTRAL : CM_SOURCE_UNBOUND;
}

bool cm_bind_neutral(command_manager_t *c, const proto_packet_t *p, const ge_record_t *record)
{
    if (cm_source(c, p, record) != CM_SOURCE_BIND_NEUTRAL) return false;
    c->tx_id = p->body.report.tx_boot_id;
    return true;
}

cm_result_t cm_check(const command_manager_t *c, const grant_engine_t *g,
                     const proto_packet_t *p, uint32_t now, ge_record_t *record)
{
    if (c == NULL || g == NULL || p == NULL || record == NULL) return CM_ARGUMENT;
    if (proto_validate_ingress(p, PROTO_STM32_FROM_BRIDGE_UART) != PROTO_OK ||
        p->type != PROTO_REPORT) return CM_WIRE;
    if (c->bridge_id == 0 || ge_check(g, p->epoch, p->seq, now, record) != GE_OK) return CM_TOKEN;
    if (c->have_watermark && !ge_sequence_newer(p->seq, c->watermark)) return CM_ORDER;
    return CM_OK;
}

cm_result_t cm_consume(command_manager_t *c, grant_engine_t *g,
                       const proto_packet_t *p, uint32_t now, ge_record_t *record)
{
    cm_result_t result = cm_check(c, g, p, now, record);
    if (result != CM_OK) return result;
    if (ge_consume(g, p->epoch, p->seq, now, record) != GE_OK) return CM_TOKEN;
    c->watermark = p->seq;
    c->have_watermark = true;
    return CM_OK;
}
