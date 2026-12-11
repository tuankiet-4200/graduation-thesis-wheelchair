#include "mock_motor.h"
#include "protocol.h"

void mock_motor_apply(mock_motor_t *m, uint8_t command, bool permit,
                      safe_reason_t reason, uint32_t now)
{
    mock_motor_event_t e = {0};
    if (m == NULL) return;
    e.tick = now;
    e.reason = reason;
    if (permit) {
        switch (command) {
        case PROTO_FORWARD: e.left = 1; e.right = 1; break;
        case PROTO_REVERSE: e.left = -1; e.right = -1; break;
        case PROTO_LEFT: e.right = 1; break;
        case PROTO_RIGHT: e.left = 1; break;
        default: break;
        }
        e.enabled = e.left != 0 || e.right != 0;
    }
    ++m->writes;
    m->output = e;
    m->history[m->next] = e;
    m->next = (m->next + 1u) % MOCK_MOTOR_HISTORY;
    if (m->count < MOCK_MOTOR_HISTORY) ++m->count;
    else ++m->overwritten;
}

void mock_motor_init(mock_motor_t *m, uint32_t now)
{
    if (m == NULL) return;
    *m = (mock_motor_t){0};
    mock_motor_apply(m, PROTO_STOP, false, SAFE_BOOT, now);
}

const char *safe_reason_name(safe_reason_t reason)
{
    switch (reason) {
    case SAFE_NONE: return "NONE";
    case SAFE_BOOT: return "BOOT";
    case SAFE_STOP: return "STOP";
    case SAFE_NEUTRAL: return "NEUTRAL";
    case SAFE_NEUTRAL_LOST: return "NEUTRAL_LOST";
    case SAFE_LINK_TIMEOUT: return "LINK_TIMEOUT";
    case SAFE_BRIDGE_RESET: return "BRIDGE_RESET";
    case SAFE_TX_RESET: return "TX_RESET";
    case SAFE_ESTOP: return "ESTOP";
    case SAFE_RX_STREAM: return "RX_STREAM";
    case SAFE_TX_UNCERTAIN: return "TX_UNCERTAIN";
    case SAFE_RX_BACKLOG: return "RX_BACKLOG";
    case SAFE_RNG: return "RNG";
    case SAFE_EPOCH: return "EPOCH";
    case SAFE_INIT: return "INIT";
    case SAFE_GUARD: return "GUARD";
    case SAFE_TIMEBASE: return "TIMEBASE";
    case SAFE_SEQUENCE_LIMIT: return "SEQUENCE_LIMIT";
    default: return "UNKNOWN";
    }
}
