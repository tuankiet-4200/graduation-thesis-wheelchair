#ifndef OM_MOCK_PROVIDER_H
#define OM_MOCK_PROVIDER_H
#include "obstacle_monitor.h"
/* Sequential host model, NOT a concurrent/production queue. Failed push is
 * explicit: caller retains the control event and stops production/retries.
 * Continuity bits alone may coalesce; control events never overwrite slots. */
typedef struct {
    om_event_t fifo[4];
    unsigned head, count;
    uint32_t sticky;
} om_mock_provider_t;
bool om_mock_push(om_mock_provider_t *p, om_event_t event, uint32_t loss_scope);
void om_mock_loss(om_mock_provider_t *p, uint32_t scope);
om_event_t om_mock_claim(om_mock_provider_t *p);
#endif
