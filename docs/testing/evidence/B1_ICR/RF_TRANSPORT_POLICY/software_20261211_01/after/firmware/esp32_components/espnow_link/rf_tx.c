#include "espnow_link.h"
#include <string.h>
bool rl_tx_start(rl_tx_t *t, const uint8_t *raw, size_t n, uint32_t now)
{
    if (t==NULL || raw==NULL || n<PROTO_RAW_MIN || n>RL_RAW_MAX || t->active || t->fault) return false;
    if (t->ticket==UINT32_MAX) { t->fault=true; return false; }
    memcpy(t->raw,raw,n); t->length=n; t->at_ms=now; ++t->ticket; t->active=true;
    t->owner=RL_CONTROL; return true;
}
void rl_tx_poll(rl_tx_t *t, uint32_t now)
{
#ifdef CONFIG_ICR_ENABLED
    if(t->active && !t->fault && !t->suspended && (uint32_t)(now-t->at_ms)>=RL_TX_MS) {
        ++t->timeouts;t->suspended=true;
    }
#else
    if (t->active && !t->fault && (uint32_t)(now-t->at_ms)>=RL_TX_MS) {
        ++t->timeouts; t->fault=true;
    }
#endif
}
bool rl_tx_complete(rl_tx_t *t, uint32_t ticket, bool success)
{
    if (t->fault || !t->active || ticket!=t->ticket) { ++t->stale; t->fault=true; return false; }
#ifdef CONFIG_ICR_ENABLED
    if(t->suspended) { ++t->recovered;t->suspended=false; }
#endif
    t->active=false; if (success) ++t->completed; else ++t->mac_fail; return true;
}
