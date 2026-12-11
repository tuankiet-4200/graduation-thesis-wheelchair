#ifndef M9_LOCAL_ACK_H
#define M9_LOCAL_ACK_H
#include <stdbool.h>
#include <stdint.h>
typedef struct {
    uint32_t polls, presses, releases, delivered, rejected_context;
    uint32_t state;
    bool initialized, held;
} m9_ack_status_t;
extern volatile m9_ack_status_t g_m9_ack_status;
void m9_local_ack_init(void);
void m9_local_ack_poll(void);
#endif
