#ifndef MOMENTARY_BUTTON_H
#define MOMENTARY_BUTTON_H
#include <stdbool.h>
#include <stdint.h>
#define MB_DEBOUNCE_MS 20u
typedef enum { MB_NEED_RELEASE, MB_RELEASED, MB_HELD } mb_state_t;
typedef struct {
    mb_state_t state;
    uint32_t since_ms;
    bool timing;
} momentary_button_t;
typedef struct { bool pressed, released; } mb_event_t;
/* Active-low raw input. Boot/reset always requires a newly observed stable HIGH.
 * No delays/interrupts. One owner calls with its monotonic wrapping clock. */
static inline void mb_reset(momentary_button_t *b)
{ *b=(momentary_button_t){.state=MB_NEED_RELEASE}; }
static inline mb_event_t mb_poll(momentary_button_t *b,bool high,uint32_t now)
{
    mb_event_t e={0};
    if (b->state==MB_HELD) {
        if (high) {
            mb_reset(b); b->timing=true; b->since_ms=now;
            e.released=true; /* First HIGH removes permission immediately. */
        }
        return e;
    }
    bool qualifying=b->state==MB_NEED_RELEASE?high:!high;
    if (!qualifying) { b->timing=false; return e; }
    if (!b->timing) { b->timing=true; b->since_ms=now; }
    if ((uint32_t)(now-b->since_ms)>=MB_DEBOUNCE_MS) {
        b->timing=false;
        if (b->state==MB_NEED_RELEASE) b->state=MB_RELEASED;
        else { b->state=MB_HELD; e.pressed=true; }
    }
    return e;
}
#endif
