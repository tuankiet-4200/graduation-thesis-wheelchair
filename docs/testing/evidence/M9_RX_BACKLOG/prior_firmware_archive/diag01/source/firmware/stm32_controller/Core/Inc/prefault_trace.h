#ifndef WHEELCHAIR_PREFAULT_TRACE_H
#define WHEELCHAIR_PREFAULT_TRACE_H
#include "work_budget.h"
#include "uart_transport.h"
#ifndef STM32_PREFAULT_TRACE
#define STM32_PREFAULT_TRACE 0
#endif
#if STM32_PREFAULT_TRACE != 0 && STM32_PREFAULT_TRACE != 1
#error STM32_PREFAULT_TRACE_must_be_0_or_1
#endif
#define PFT_CAPACITY 16u
enum { PFT_SAFETY=1u, PFT_UART=2u, PFT_EARLY=4u, PFT_SKIP=8u,
    PFT_ALLOW=16u, PFT_DEFER=32u, PFT_DONE=64u, PFT_YIELD=128u,
    PFT_UT_FAULT=256u, PFT_CLOSE_DONE=512u, PFT_RETRY=1024u,
    PFT_CANCEL=2048u, PFT_REC_BEGIN=4096u, PFT_REC_END=8192u,
    PFT_INVALIDATE=16384u, PFT_FREEZE=32768u, PFT_CLOSE_TRY=65536u };
enum { PFT_BUDGET=1u, PFT_DUE=2u, PFT_SYSTICK=4u };
enum { PFT_INTENT=1u, PFT_BATCH=2u, PFT_BLOCKED=4u, PFT_READY=8u,
    PFT_FAULT=16u, PFT_OFFLINE=32u, PFT_RECOVERING=64u, PFT_PARTIAL=128u,
    PFT_DISCARD=256u, PFT_TX_PENDING=512u, PFT_RX_PENDING=1024u,
    PFT_UNSTABLE=2048u, PFT_CUT_VALID=4096u, PFT_STATE_VALID=8192u, PFT_GL_VALID=16384u };
typedef struct {
    uint32_t valid, at_ms, first_cycles, last_cycles, events;
    uint16_t samples, coalesced, close_allow, close_defer;
    uint32_t state_ms, flags, flags_seen, generation, recoveries;
    uint32_t head, tail, parser_used, occupancy_max, tx_state, tx_events, faults;
    uint32_t admission_valid, age_cycles, max_age_cycles, required_cycles;
    uint32_t remaining_cycles, min_remaining_cycles, waiting_since_ms, waiting;
    uint32_t defer_reasons, last_phase, last_result, service_cycles;
    uint32_t cancel_origins, backlog_since_ms;
    uint32_t first_generation, first_recoveries;
    uint32_t faults_seen;
    uint32_t close_defer_reasons, blocking_phases;
} pft_record_t;
typedef struct {
    uint32_t version, enabled, frozen, publish_seq, freeze_ms, freeze_phase, freeze_reason;
    uint32_t samples, saturated, regressions, calls, cost_last_cycles, cost_max_cycles;
    uint64_t cost_total_cycles;
    pft_record_t records[PFT_CAPACITY];
} pft_status_t;
typedef struct {
    uint32_t (*cycles)(void *);
    uint32_t (*ms)(void *);
    void *context;
} pft_port_t;
#if STM32_PREFAULT_TRACE
extern volatile pft_status_t g_prefault_trace;
/* Init once BEFORE Runtime time anchors. No recovery reset API. Main only. */
void pft_init(pft_port_t port);
bool pft_begin(uint32_t *start);
void pft_end(uint32_t start);
void pft_event(uint32_t ms, uint32_t cycles, uint32_t event);
bool pft_state(const uart_transport_t *u, uint32_t event, uint32_t flags, const ut_rx_cut_t *cut);
void pft_cancel(const uart_transport_t *u, const ut_rx_cut_t *cut, uint32_t origin, uint32_t since);
void pft_admission(const work_budget_t *b, wb_phase_t phase, wb_result_t result, rt_time_check_t c);
void pft_freeze(const work_budget_t *b, wb_phase_t phase, wb_reason_t reason, rt_time_check_t c);
void pft_systick(bool pending);
void pft_service(rt_clock_t entry, rt_clock_t end);
#define PFT_CALL(...) do { uint32_t pft_start_; if(pft_begin(&pft_start_)) { __VA_ARGS__; pft_end(pft_start_); } } while(0)
#define PFT_INIT(port) pft_init(port)
#else
/* Arguments, clocks, state snapshots, and function references disappear. */
#define PFT_CALL(...) ((void)0)
#define PFT_INIT(...) ((void)0)
#endif
#endif
