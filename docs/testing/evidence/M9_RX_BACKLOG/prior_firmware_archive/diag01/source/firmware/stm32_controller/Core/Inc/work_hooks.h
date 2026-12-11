#ifndef WHEELCHAIR_WORK_HOOKS_H
#define WHEELCHAIR_WORK_HOOKS_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
typedef enum { WB_NONE, WB_UT_SERVICE, WB_RX_BYTE, WB_RX_FRAME, WB_UT_TAIL,
    WB_RECOVERY, WB_GL_PRE, WB_GL_CLOSE, WB_GL_TX, WB_APP_PUBLISH,
    WB_UART_ADMIN, WB_UART_PUBLISH, WB_MAIN_AUX, WB_GL_POST,
    WB_GL_POST_MAINTENANCE, WB_PHASES } wb_phase_t;
typedef enum { WB_ALLOW, WB_DEFER, WB_FAULT } wb_result_t;
typedef enum { WB_UNAVAILABLE, WB_ENGINEERING, WB_VERIFIED } wb_kind_t;
typedef enum { WB_NO_FAULT, WB_CLOCK, WB_INTERVAL, WB_UNIT_OVERRUN,
    WB_RELEASE_CROSSED, WB_UNSCHEDULABLE, WB_STARVATION, WB_CONTEXT } wb_reason_t;
typedef struct {
    void *context;
    wb_result_t (*begin)(void *, wb_phase_t);
    bool (*end)(void *, wb_phase_t);
} work_hooks_t;
/* NULL pair preserves explicitly unconfigured legacy/diagnostic callers.
 * Configure the complete pair only at startup. Hooks NEVER run periodic M2
 * or yield: they return the decision to the main-owned worker. */
static inline wb_result_t work_begin(const work_hooks_t *h, wb_phase_t p)
{ return h->begin!=NULL ? h->begin(h->context,p) : h->end==NULL ? WB_ALLOW : WB_FAULT; }
static inline bool work_end(const work_hooks_t *h, wb_phase_t p)
{ return h->end!=NULL ? h->end(h->context,p) : h->begin==NULL; }

#endif
