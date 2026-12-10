#include "mock_provider.h"
bool om_mock_push(om_mock_provider_t *p, om_event_t e, uint32_t scope)
{
    if (p->count == 4) {
        p->sticky |= e.type == OM_EVENT_MEASUREMENT ? scope : OM_SOURCE_GLOBAL;
        return false;
    }
    p->fifo[(p->head + p->count) % 4] = e; ++p->count; return true;
}
void om_mock_loss(om_mock_provider_t *p, uint32_t scope) { p->sticky |= scope; }
om_event_t om_mock_claim(om_mock_provider_t *p)
{
    if (p->sticky != 0) {
        uint32_t mask = p->sticky; p->sticky = 0;
        return (om_event_t){.type = OM_EVENT_CONTINUITY_LOST, .continuity_mask = mask};
    }
    if (p->count == 0) return (om_event_t){.type = OM_EVENT_NONE};
    om_event_t e = p->fifo[p->head]; p->head = (p->head + 1) % 4; --p->count;
    return e;
}
