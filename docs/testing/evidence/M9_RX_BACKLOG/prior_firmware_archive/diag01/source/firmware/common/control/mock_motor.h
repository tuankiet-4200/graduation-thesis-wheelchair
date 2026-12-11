#ifndef WHEELCHAIR_MOCK_MOTOR_H
#define WHEELCHAIR_MOCK_MOTOR_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define MOCK_MOTOR_HISTORY 128u
typedef enum {
    SAFE_NONE, SAFE_BOOT, SAFE_STOP, SAFE_NEUTRAL, SAFE_NEUTRAL_LOST,
    SAFE_LINK_TIMEOUT, SAFE_BRIDGE_RESET, SAFE_TX_RESET, SAFE_ESTOP,
    SAFE_RX_STREAM, SAFE_TX_UNCERTAIN, SAFE_RX_BACKLOG, SAFE_RNG,
    SAFE_EPOCH, SAFE_INIT, SAFE_GUARD, SAFE_TIMEBASE, SAFE_SEQUENCE_LIMIT
} safe_reason_t;
typedef struct {
    uint32_t tick;
    int8_t left, right;
    bool enabled;
    safe_reason_t reason;
} mock_motor_event_t;
typedef struct {
    mock_motor_event_t output, history[MOCK_MOTOR_HISTORY];
    size_t count, next;
    uint32_t overwritten, writes;
} mock_motor_t;
void mock_motor_init(mock_motor_t *m, uint32_t now);
/* Unit magnitude u=1. This is a logical plumbing map, not speed or PWM. */
void mock_motor_apply(mock_motor_t *m, uint8_t command, bool permit,
                      safe_reason_t reason, uint32_t now);
const char *safe_reason_name(safe_reason_t reason);
#endif
