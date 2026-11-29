#include "runtime_foundation.h"
#include "prefault_trace.h"

rt_config_t rt_default_config(void)
{
    return (rt_config_t){16000000u,4u,5u,10u,2u,10u};
}

static void observe(runtime_foundation_t *r)
{
    r->status.active_epoch=g_stm32_app_status.epoch;
    r->status.state=g_stm32_app_status.state;
    r->status.reason=g_stm32_app_status.reason;
    r->status.fault_mask=g_stm32_app_status.active_faults;
    r->status.motor_disabled=g_stm32_app_status.motor_enabled==0 &&
        g_stm32_app_status.left_setpoint==0 && g_stm32_app_status.right_setpoint==0;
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

void rt_work_fault(runtime_foundation_t *r)
{
    if (r==NULL || !r->started) return;
    if ((r->status.time_faults&RT_TIME_WORK_BUDGET)==0)
        timing_fault(r,RT_TIME_WORK_BUDGET,r->port.clock(r->port.context).ms);
    observe(r);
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

static bool seed_expired(runtime_foundation_t *r, rt_clock_t now)
{
    return (uint32_t)(now.ms-r->rng_started.ms)>=r->config.rng_timeout_ms ||
        cycles_ms(r,now.cycles-r->rng_started.cycles)>=r->config.rng_timeout_ms;
}

static void seed_step(runtime_foundation_t *r, rt_clock_t now)
{
    if (!r->rng_running || r->status.epoch_result!=RT_PENDING) return;
    if (seed_expired(r,now)) {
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

static void record_deadline(runtime_foundation_t *r, rt_clock_t now, uint32_t fault)
{
    uint32_t interval=now.ms-r->last_safety_tick;
    r->status.last_safety_ms=interval;
    if (interval>r->status.max_safety_ms) r->status.max_safety_ms=interval;
    if (!r->deadline_reported) {
        ++r->status.missed_deadlines;
        r->deadline_reported=true;
    }
    if (r->status.first_deadline.valid==0) {
        r->status.first_deadline=(rt_deadline_snapshot_t){
            .fault_bits=fault, .safety_interval_ms=interval,
            .last_safety_tick_ms=r->last_safety_tick, .now_ms=now.ms,
            .poll_delta_ms=now.ms-r->last.ms, .poll_delta_cycles=now.cycles-r->last.cycles,
            .safety_delta_cycles=now.cycles-r->last_safety_cycles,
            .now_cycles=now.cycles, .last_safety_cycles=r->last_safety_cycles,
            .period_ms=r->config.period_ms, .deadline_ms=r->config.max_safety_interval_ms,
            .poll_number=r->status.polls, .safety_runs_before=r->status.safety_runs,
            .words_read=r->status.words_read, .debug_attached=now.debug_attached?1u:0u
        };
        r->status.first_deadline.valid=1;
    }
}

static bool safety_due(const runtime_foundation_t *r, uint32_t now_ms)
{
    return (uint32_t)(now_ms-r->last_safety_tick)>=r->config.period_ms;
}

rt_time_check_t rt_inspect_time(const runtime_foundation_t *r)
{
    rt_time_check_t c={.fault_bits=RT_TIME_INVALID};
    if (r==NULL || !r->started || r->port.clock==NULL) return c;
    c.available=true;
    c.at=r->port.clock(r->port.context);
    c.period_cycles=(uint32_t)(((uint64_t)r->config.core_hz*r->config.period_ms)/1000u);
    c.deadline_cycles=(uint32_t)(((uint64_t)r->config.core_hz*r->config.max_safety_interval_ms)/1000u);
    c.safety_age_ms=c.at.ms-r->last_safety_tick;
    c.safety_age_cycles=c.at.cycles-r->last_safety_cycles;
    c.fault_bits=c.at.valid?0u:RT_TIME_INVALID;
    if ((uint32_t)(c.at.ms-r->last.ms)>=UINT32_C(0x80000000)) c.fault_bits|=RT_TIME_REGRESSION;
    if (c.fault_bits!=0) return c;
    uint32_t elapsed=c.at.ms-r->anchor.ms;
    uint32_t cpu=(uint32_t)(((uint64_t)(c.at.cycles-r->anchor.cycles)*1000u)/r->config.core_hz);
    if (elapsed>=r->config.clock_window_ms || cpu>=r->config.clock_window_ms) {
        if (elapsed==0 && cpu>=r->config.clock_window_ms) c.fault_bits|=RT_TIME_STALL;
        else if ((elapsed>cpu?elapsed-cpu:cpu-elapsed)>r->config.clock_tolerance_ms)
            c.fault_bits|=RT_TIME_DRIFT;
    }
    c.control_due=safety_due(r,c.at.ms);
    /* Preserve the approved HAL-ms deadline. DWT is admission/observation,
     * not an implicit new fault threshold or an extension of the 5 ms limit. */
    if (c.safety_age_ms>r->config.max_safety_interval_ms) c.fault_bits|=RT_TIME_DEADLINE;
    return c;
}

rt_admission_t rt_admit(const runtime_foundation_t *r, rt_work_bound_t b)
{
    rt_admission_t a={.time=rt_inspect_time(r),.result=RT_ADMIT_UNSCHEDULABLE};
    if (!a.time.available || a.time.fault_bits!=0) { a.result=RT_ADMIT_FAULT; return a; }
    if (a.time.control_due) { a.result=RT_ADMIT_CONTROL_DUE; return a; }
    uint64_t required=(uint64_t)b.unit_cycles+b.exit_cycles+b.dispatch_cycles+b.irq_margin_cycles;
    uint64_t fresh=required+b.control_cycles;
    if (!b.verified || b.unit_cycles==0 || b.control_cycles==0 || required>UINT32_MAX ||
        fresh>=a.time.period_cycles) return a;
    a.required_cycles=(uint32_t)required;
    /* Compare before subtracting: no unsigned underflow into a false budget. */
    if (a.time.safety_age_cycles>=a.time.period_cycles) { a.result=RT_ADMIT_DEFER; return a; }
    a.remaining_cycles=a.time.period_cycles-a.time.safety_age_cycles;
    a.result=a.required_cycles<a.remaining_cycles?RT_ADMIT_ALLOW:RT_ADMIT_DEFER;
    return a;
}

rt_time_check_t rt_checkpoint(runtime_foundation_t *r)
{
    rt_time_check_t c=rt_inspect_time(r);
    if (r==NULL || !c.available) return c;
    ++r->checkpoints.calls;
    r->checkpoints.last=c;
    if ((c.fault_bits&RT_TIME_DEADLINE)!=0) {
        bool first=r->status.first_deadline.valid==0;
        record_deadline(r,c.at,c.fault_bits);
        if (first) r->checkpoints.first_deadline_from_checkpoint=1;
    }
    /* Once per new fault bit; repeated checkpoints cannot flood M2 callbacks.
     * The latch remains asserted, and rt_poll retains its normal fault path. */
    if ((c.fault_bits&~r->status.time_faults)!=0) {
        ++r->checkpoints.fault_notifications;
        timing_fault(r,c.fault_bits,c.at.ms);
        observe(r);
    }
    return c;
}

static void service_check(runtime_foundation_t *r, rt_time_check_t c)
{
    rt_clock_t now=c.at;
    uint32_t fault=c.fault_bits;
    /* Preserve the FIRST observation before taking the closer dispatch sample.
     * No timestamp update or housekeeping can erase an entry deadline miss. */
    if ((fault&RT_TIME_DEADLINE)!=0) record_deadline(r,now,fault);
    if ((fault&(RT_TIME_INVALID|RT_TIME_REGRESSION))==0 && safety_due(r,now.ms)) {
        c=rt_inspect_time(r);
        if ((uint32_t)(c.at.ms-now.ms)>=UINT32_C(0x80000000)) fault|=RT_TIME_REGRESSION;
        now=c.at;
        fault|=c.fault_bits;
    }
    if ((fault&(RT_TIME_INVALID|RT_TIME_REGRESSION))==0) {
        if ((fault&RT_TIME_DEADLINE)!=0) record_deadline(r,now,fault);
        if (safety_due(r,now.ms)) {
            uint32_t interval=now.ms-r->last_safety_tick;
            r->status.last_safety_ms=interval;
            if (interval>r->status.max_safety_ms) r->status.max_safety_ms=interval;
            /* Deadline was checked against the OLD anchor before any update.
             * This sample is the service dispatch boundary, not a fake release. */
            r->last_safety_tick=now.ms;
            r->last_safety_cycles=now.cycles;
            ++r->status.safety_runs;
            stm32_app_runtime_tick(now.ms,r->status.time_faults!=0 || fault!=0?SF_FAULT_TIMEBASE:0u);
            rt_clock_t end=r->port.clock(r->port.context);
            rt_service_status_t *s=&r->service;
            if (s->starts!=0) {
                s->last_interval_ms=now.ms-s->entry_ms;
                s->last_interval_cycles=now.cycles-s->entry_cycles;
                if (s->last_interval_ms>s->max_interval_ms) s->max_interval_ms=s->last_interval_ms;
                if (s->last_interval_cycles>s->max_interval_cycles) s->max_interval_cycles=s->last_interval_cycles;
                uint32_t limit=(uint32_t)(((uint64_t)r->config.core_hz*r->config.max_safety_interval_ms)/1000u);
                if (s->last_interval_cycles>limit) ++s->over_max_cycles;
            }
            ++s->starts; s->entry_ms=now.ms; s->entry_cycles=now.cycles;
            if (end.valid && (uint32_t)(end.ms-now.ms)<UINT32_C(0x80000000)) {
                s->last_duration_cycles=end.cycles-now.cycles;
                if (s->last_duration_cycles>s->max_duration_cycles) s->max_duration_cycles=s->last_duration_cycles;
            } else ++s->invalid_samples;
            PFT_CALL(pft_service(now,end));
            r->deadline_reported=false;
        }
    }
    if (fault!=0) timing_fault(r,fault,now.ms);
}

void rt_poll(runtime_foundation_t *r)
{
    if (r==NULL || !r->started) return;
    rt_time_check_t c=rt_inspect_time(r);
    rt_clock_t now=c.at;
    ++r->status.polls; r->status.tick_ms=now.ms;
    r->status.debug_attached=now.debug_attached?1u:0u;
    uint32_t delta=now.ms-r->last.ms;
    if ((c.fault_bits&(RT_TIME_INVALID|RT_TIME_REGRESSION))==0) {
        r->status.last_step_ms=delta;
        if (delta>r->status.max_step_ms) r->status.max_step_ms=delta;
        r->status.elapsed_ms+=delta;
        if ((uint32_t)(now.ms-r->anchor.ms)>=r->config.clock_window_ms ||
            cycles_ms(r,now.cycles-r->anchor.cycles)>=r->config.clock_window_ms) r->anchor=now;
    }
    service_check(r,c); /* Due Safety and faults ALWAYS precede RNG housekeeping. */
    if (r->rng_running && r->status.epoch_result==RT_PENDING && r->status.time_faults==0) {
        c=rt_inspect_time(r); /* Service itself or an IRQ may have consumed time. */
        if (c.fault_bits!=0 || c.control_due) {
            service_check(r,c);
            /* Priority may defer reads, never indefinitely leave an expired
             * RNG attempt PENDING. This check consumes no RNG material. */
            if (r->rng_running && r->status.time_faults==0 && seed_expired(r,c.at))
                rng_fail(r,RT_RNG_TIMEOUT,c.at.ms);
        }
        else {
            seed_step(r,c.at);
            /* A slow port/startup operation must not hide a deadline or hand
             * control to UART with Safety already due. No loops/catch-up. */
            service_check(r,rt_inspect_time(r));
        }
    }
    r->last=now;
    observe(r);
}
