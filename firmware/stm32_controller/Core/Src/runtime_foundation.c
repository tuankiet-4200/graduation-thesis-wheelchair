#include "runtime_foundation.h"

rt_config_t rt_default_config(void)
{
    return (rt_config_t){16000000u,5u,5u,10u,2u,10u};
}

static void observe(runtime_foundation_t *r)
{
    r->status.active_epoch=g_stm32_app_status.epoch;
    r->status.state=g_stm32_app_status.state;
    r->status.reason=g_stm32_app_status.reason;
    r->status.fault_mask=g_stm32_app_status.active_faults;
    r->status.motor_disabled=g_stm32_app_status.motor_enabled==0 &&
        g_stm32_app_status.left_setpoint==0 && g_stm32_app_status.right_setpoint==0 &&
        g_stm32_app_status.armed==0; /* PROBE reservations are not motor permission. */
}

static void stop_rng(runtime_foundation_t *r)
{
    if (r->rng_running) r->port.rng_stop(r->port.context);
    r->rng_running=false;
    r->previous_word=r->low_word=0;
}

static void rng_fail(runtime_foundation_t *r, rt_result_t reason, uint32_t now)
{
    stop_rng(r);
    r->status.epoch_result=reason;
    r->status.seed_material=0;
    stm32_app_runtime_tick(now,SF_FAULT_RNG);
}

static void timing_fault(runtime_foundation_t *r, uint32_t bits, uint32_t now)
{
    if ((bits & ~r->status.time_faults)!=0) ++r->status.timing_fault_events;
    r->status.time_faults|=bits;
    if (r->status.epoch_result==RT_PENDING) rng_fail(r,RT_CLOCK_ERROR,now);
    stm32_app_runtime_tick(now,SF_FAULT_TIMEBASE);
}

static bool config_valid(rt_config_t c)
{
    return c.core_hz>=1000000u && c.core_hz<=168000000u &&
        c.period_ms>0 && c.period_ms<=100u && c.max_safety_interval_ms>=c.period_ms &&
        c.max_safety_interval_ms<=100u && c.clock_window_ms>=5u && c.clock_window_ms<=100u &&
        c.clock_tolerance_ms<c.clock_window_ms && c.rng_timeout_ms>0 && c.rng_timeout_ms<=100u;
}

bool rt_start(runtime_foundation_t *r, const rt_port_t *port, rt_config_t config)
{
    if (r==NULL || port==NULL || port->clock==NULL || port->rng_init==NULL ||
        port->rng_word==NULL || port->rng_stop==NULL || !config_valid(config)) return false;
    if (r->started) {
        ++r->status.reinit_rejected;
        rng_fail(r,RT_REINIT_ERROR,r->last.ms);
        observe(r); return false;
    }
    r->port=*port; r->config=config; r->started=true;
    r->last=r->anchor=r->rng_started=port->clock(port->context);
    r->last_safety_tick=r->last.ms;
    r->last_safety_cycles=r->last.cycles;
    r->status.tick_ms=r->last.ms;
    r->status.debug_attached=r->last.debug_attached?1u:0u;
    r->status.safety_init=stm32_app_runtime_seed(0,r->last.ms,&r->status.boot_result);
    if (!r->last.valid) {
        r->status.rng_init=RT_CLOCK_ERROR;
        timing_fault(r,RT_TIME_INVALID,r->last.ms); observe(r); return false;
    }
    if (port->rng_init(port->context)!=RT_IO_OK) {
        r->status.rng_init=RT_INIT_ERROR;
        /* Stop even on partial HAL initialization; no stale word survives. */
        r->rng_running=true;
        rng_fail(r,RT_INIT_ERROR,r->last.ms); observe(r); return false;
    }
    r->rng_running=true; r->status.rng_init=RT_OK;
    observe(r); return true;
}

static uint32_t cycles_ms(runtime_foundation_t *r, uint32_t delta)
{
    return (uint32_t)(((uint64_t)delta*1000u)/r->config.core_hz);
}

static void seed_step(runtime_foundation_t *r, rt_clock_t now)
{
    if (!r->rng_running || r->status.epoch_result!=RT_PENDING) return;
    if ((uint32_t)(now.ms-r->rng_started.ms)>=r->config.rng_timeout_ms ||
        cycles_ms(r,now.cycles-r->rng_started.cycles)>=r->config.rng_timeout_ms) {
        rng_fail(r,RT_RNG_TIMEOUT,now.ms); return;
    }
    uint32_t word;
    rt_io_t result=r->port.rng_word(r->port.context,&word);
    if (result==RT_IO_BUSY) return;
    if (result!=RT_IO_OK) { rng_fail(r,RT_READ_ERROR,now.ms); return; }
    ++r->status.words_read;
    if (r->status.words_read==1) { r->previous_word=word; return; } /* RM0090 discard first */
    if (r->status.words_read==3) {
        uint64_t seed=((uint64_t)word<<32)|r->low_word;
        if (seed==0) { rng_fail(r,RT_ZERO_SEED,now.ms); return; }
        if (word==r->previous_word) { rng_fail(r,RT_REPEATED_WORD,now.ms); return; }
        r->status.seed_material=seed;
        stop_rng(r);
        r->status.safety_init=stm32_app_runtime_seed(seed,now.ms,&r->status.boot_result);
        r->status.epoch_result=r->status.safety_init==SF_OK?RT_OK:RT_INIT_ERROR;
        return;
    }
    if (word==r->previous_word) { rng_fail(r,RT_REPEATED_WORD,now.ms); return; }
    r->low_word=r->previous_word=word;
}

void rt_poll(runtime_foundation_t *r)
{
    if (r==NULL || !r->started) return;
    rt_clock_t now=r->port.clock(r->port.context);
    ++r->status.polls; r->status.tick_ms=now.ms;
    r->status.debug_attached=now.debug_attached?1u:0u;
    uint32_t delta=now.ms-r->last.ms;
    uint32_t fault=0;
    if (!now.valid) fault|=RT_TIME_INVALID;
    if (delta>=UINT32_C(0x80000000)) fault|=RT_TIME_REGRESSION;
    if (fault==0) {
        r->status.last_step_ms=delta;
        if (delta>r->status.max_step_ms) r->status.max_step_ms=delta;
        r->status.elapsed_ms+=delta;
        uint32_t elapsed=now.ms-r->anchor.ms;
        uint32_t cpu=cycles_ms(r,now.cycles-r->anchor.cycles);
        if (elapsed>=r->config.clock_window_ms || cpu>=r->config.clock_window_ms) {
            if (elapsed==0 && cpu>=r->config.clock_window_ms) fault|=RT_TIME_STALL;
            else if ((elapsed>cpu?elapsed-cpu:cpu-elapsed)>r->config.clock_tolerance_ms) fault|=RT_TIME_DRIFT;
            r->anchor=now;
        }
        uint32_t safety_interval=now.ms-r->last_safety_tick;
        /* Publish the interval statistics before its missed-deadline count.
         * A completed status must never pair missed>0 with max<=deadline. */
        if (safety_interval>=r->config.period_ms) {
            r->status.last_safety_ms=safety_interval;
            if (safety_interval>r->status.max_safety_ms) r->status.max_safety_ms=safety_interval;
        }
        if (safety_interval>r->config.max_safety_interval_ms) {
            ++r->status.missed_deadlines; fault|=RT_TIME_DEADLINE;
            if (r->status.first_deadline.valid==0) {
                r->status.first_deadline=(rt_deadline_snapshot_t){
                    .fault_bits=fault, .safety_interval_ms=safety_interval,
                    .last_safety_tick_ms=r->last_safety_tick, .now_ms=now.ms,
                    .poll_delta_ms=delta, .poll_delta_cycles=now.cycles-r->last.cycles,
                    .safety_delta_cycles=now.cycles-r->last_safety_cycles,
                    .now_cycles=now.cycles, .last_safety_cycles=r->last_safety_cycles,
                    .period_ms=r->config.period_ms, .deadline_ms=r->config.max_safety_interval_ms,
                    .poll_number=r->status.polls, .safety_runs_before=r->status.safety_runs,
                    .words_read=r->status.words_read, .debug_attached=r->status.debug_attached
                };
                r->status.first_deadline.valid=1;
            }
        }
        if (fault==0 && r->status.time_faults==0) seed_step(r,now);
        if (safety_interval>=r->config.period_ms) {
            r->last_safety_tick=now.ms;
            r->last_safety_cycles=now.cycles;
            ++r->status.safety_runs;
            stm32_app_runtime_tick(now.ms,r->status.time_faults!=0 || fault!=0?SF_FAULT_TIMEBASE:0u);
        }
    }
    if (fault!=0) timing_fault(r,fault,now.ms);
    r->last=now;
    observe(r);
}
