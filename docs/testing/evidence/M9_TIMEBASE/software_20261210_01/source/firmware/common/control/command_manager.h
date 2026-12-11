#ifndef WHEELCHAIR_COMMAND_MANAGER_H
#define WHEELCHAIR_COMMAND_MANAGER_H
#include "grant_engine.h"

typedef enum { CM_OK, CM_WIRE, CM_TOKEN, CM_ORDER, CM_ARGUMENT } cm_result_t;
typedef enum { CM_SOURCE_MATCH, CM_SOURCE_BIND_NEUTRAL, CM_SOURCE_UNBOUND,
               CM_SOURCE_RESET, CM_SOURCE_INVALID } cm_source_t;
typedef enum { CM_BRIDGE_FIRST, CM_BRIDGE_SAME, CM_BRIDGE_CHANGED,
               CM_BRIDGE_INVALID } cm_bridge_t;
typedef struct {
    uint64_t bridge_id, tx_id;
    uint32_t watermark, neutral_at, armed_at;
    bool have_watermark, have_neutral, have_armed;
} command_manager_t;

void cm_init(command_manager_t *c);
void cm_revoke(command_manager_t *c);
cm_bridge_t cm_observe_bridge(command_manager_t *c, const proto_packet_t *hello);
cm_source_t cm_source(const command_manager_t *c, const proto_packet_t *report,
                      const ge_record_t *record);
bool cm_bind_neutral(command_manager_t *c, const proto_packet_t *report,
                     const ge_record_t *record);
/* Pure eligibility, no side effects. Binding/state policy belongs to Safety.
 * A transport-eligible but policy-denied REPORT is still consumed at commit. */
cm_result_t cm_check(const command_manager_t *c, const grant_engine_t *g,
                     const proto_packet_t *p, uint32_t now, ge_record_t *record);
cm_result_t cm_consume(command_manager_t *c, grant_engine_t *g,
                       const proto_packet_t *p, uint32_t now, ge_record_t *record);

#endif
