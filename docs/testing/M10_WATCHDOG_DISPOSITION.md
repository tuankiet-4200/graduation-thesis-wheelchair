# M10 watchdog / CPU-hang disposition

17December2026 · SOURCE/POST-LINK REVIEW ONLY. No new watchdog implementation,
clock/prescaler/timeout change, reset injection or hardware execution in this task.

The available project requirements record is [REVIEW_CHANGELOG R-09](REVIEW_CHANGELOG.md#requirements-traceability):
§3.4/A36 and§4/A52/A67 require emergency STOP/fault/recovery testing and watchdog
consideration in the design. This task reviewed that retained official-assignment
mapping, not a newly retrieved external assignment sheet. It does not establish
that the sheet literally mandates a particular IWDG peripheral or timeout.

| Existing protection | What it covers | Boundary |
|---|---|---|
| STM32 queue20ms / source proof120ms admission,160ms expiry / UART RX200ms | Stale/late/missing commands and cooperative service faults | All enforcement needs the controller to execute its loop |
| Motion Monitor startup440ms, feedback/encoder/motor/PI checks,4s Voice/30s HAND caps | Existing modeled/partly physically verified fault/motion scopes | Not an independent CPU-hang clock or output interlock |
| STOP priority, source/mode/session revocation, fault latch, F-01 off/stationary +released proof +manual K0 | Restriction and controlled recovery without automatic START | A stopped CPU cannot process UART STOP or K0 |
| ESP SDK watchdogs and PC worker/feedback deadlines | Their own processors/workers and upstream traffic | Cannot directly force a hung STM32's PD2/PWM low |
| Physical motor-power cutoff and safe boot inhibition | Operator isolation and default initialization | No evidence of an independent automatic running-CPU interlock or reset/pulldown effectiveness |

`Core/Inc/stm32f4xx_hal_conf.h` leaves HAL_IWDG_MODULE_ENABLED and
HAL_WWDG_MODULE_ENABLED disabled. Current Core/ICR/Motion source does not start or
refresh an independent watchdog. The candidate ELF has no IWDG/WWDG init/refresh
path. Main-loop freshness checks are not an independent watchdog. If main stops
with STBY/PWM latched, current source provides no demonstrated autonomous removal
of those outputs. STM32 reset/brownout/CPU-hang system evidence is also missing.

**Disposition:** independent CPU-hang coverage is an implementation gap, not merely
an unrun test. For full claimed R-09 watchdog/system-fault completion, the shortest
credible path includes a separately reviewed minimal independent watchdog and
verified safe-off reset path. It must not be treated as optional optimization or
closed by the RF5/F-01 build. An explicit adviser/operator-approved exclusion could
narrow the thesis fault model, but absent that disposition do not claim full closure.
The literal original mapping does not justify inventing a specific mandatory IWDG
setting or a certified stopping bound.

Proposed minimum future scope: use the existing STM32 independent watchdog rather
than redesign arbitration/transport; refresh only after a completed bounded main
service with coherent inhibited/authorized output state, never merely from an ISR.
Healthy latched-fault/off operation must retain manual K0 and must not intentionally
reset away the fault. Select watchdog period using real loop/blocking and LSI-rate
bounds, without lengthening existing communication or motion limits. Verify PD2/
STBY electrical pulldown and safe reset/startup before any autonomous-reset claim.
After separate software/build/deployment approval, one bounded VM-OFF fault-model
verification may establish hang/reset/off/no-auto-restart behavior; no current
freeze/reset command or powered repetition is authorized/prepared by this review.

RF5 button/mode/F-01 VM-OFF verification can progress independently after its own
deployment/execution approvals. Full powered system-fault/ground/release acceptance
must carry this open item until implementation/validation or formal scope exclusion.
