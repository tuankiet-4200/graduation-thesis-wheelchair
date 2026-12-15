# HAND Option C — software closeout,15/12/2026

**Hardware follow-up:38092 deployed/full readback PASS; communication baseline
FAIL/powered BLOCKED.** Runtime maxima4/3/3ms improved; remaining Bridge STOP/
proof provenance unresolved. [Current review](B_LITE_HAND_OPTION_C_FRESHNESS_HARDWARE_REVIEW.md).
The software closeout below preserves its original pre-deployment scope.

**Implemented / focused host PASS / ONE STM32 build PASS. NOT FLASHED or hardware
verified. Deployed37980 remains rejected for powered use.**
[Manifest](evidence/B_LITE/HAND_INTERACTIVE_V2/runtime_simplification_20261215_01/final_manifest.json),
[offline operator runbook](B_LITE_HAND_RX_RUNTIME_RUNBOOK.md),
[regression evidence/proposal](B_LITE_HAND_RX_RUNTIME_REGRESSION_REVIEW.md).

## Implementation and exact source scope

Only these three production files changed relative to the saved37980 sources:

- `firmware/stm32_controller/ICR/Src/icr_stm32.c`: fixed64-byte work bound; remove
  frame-completion extension. Preserve partial parser/timestamps across ordinary
  steps, residence checks and start-to-start20ms guard. Each byte still ticks
  deadlines/checks UART errors before processing and again after decode. Full
  restriction on completed packet, parser/residence/transport error and ordinary
  control boundaries; service-loss inhibition now precedes ring flushing.
- `firmware/stm32_controller/ICRMotion/Src/icr_motion_hw.c`: small RX off-state
  guard. If core authority is absent/faulted/not RUNNING, inspect active software,
  PI enable/assist, motor enable/run and actual CCR/STBY. Any live state invokes
  the unchanged full restriction. Already-off state avoids repeated PI-stop;
  no cached off bit can conceal unexpected unauthorized CCR/STBY. The helper
  cannot enable output or grant authorization.
- `firmware/stm32_controller/ICRMotion/Inc/icr_motion_hw.h`: declare that guard
  only under `ICR_HAND_INTERACTIVE_V2`.

Test files: new `tests/icr_lite/test_rx_runtime.c`, `tests/icr_lite/Makefile.rx_runtime`; existing
`test_hand_v2_platform.c` only adds a main-name override so the focused test can
reuse actual coupled fixtures without duplicating them. Builder/capture helpers
unchanged. Documentation files updated/added:

- `PROJECT_STATUS.md`, `AGENTS.md`.
- `docs/architecture/B_LITE.md`, `docs/architecture/IMPLEMENTATION_ROADMAP.md`.
- `docs/protocols/B_LITE_HAND_INTERACTIVE_V2.md` (runtime note, no wire change).
- `docs/testing/B_LITE_HAND_RX_RUNTIME_CLOSEOUT.md`, `B_LITE_HAND_RX_RUNTIME_RUNBOOK.md`,
  `B_LITE_HAND_RX_RUNTIME_REGRESSION_REVIEW.md` (follow-up pointer only).

New evidence uses its own `runtime_simplification_20261215_01` namespace.
[Exact production patch](evidence/B_LITE/HAND_INTERACTIVE_V2/runtime_simplification_20261215_01/production.patch),
[preservation/hash inventory](evidence/B_LITE/HAND_INTERACTIVE_V2/runtime_simplification_20261215_01/preservation.json).

No protocol, common/Hand/Bridge, pins/clock/IRQ/baud, safety deadlines, output-apply
guard, Motion/PI/Monitor logic or parameters changed. Retain source/mode exclusion,
CRC/schema/seq/age, dead-man/rearm, original UART120/160/200 and service/residence20,
stationary200, startup440, settle1000, PWM20%, Hand30s/Voice4s/90-degree turn.
Ring remains256 entries/255 usable, no allocation or new queue. Existing45-word
companion/snapshot88 retain layout/version; tail counters naturally remain0.

## Before/after characterization and focused verification

Same genuine HELLO+released-Hand98-byte burst, actual UART/core/hardware adapter:

| Host operations, two complete service calls |37980 saved source |Option C |
|---|---:|---:|
| Full restriction calls from UART owner |200|6|
| PI-stop calls |410|22|
| Parsed/consumed bytes total |98|98|
| Maximum bytes in one service |98|64|
| Feedback / publication calls |2 /2|2 /2|

This counts real production function executions on host, **not STM32 cycles or
WCET**. C completes the34-byte remainder on the next ordinary step; it does not
renew timestamps or allow old queue data. If reservice is deliberately delayed,
the original residence>20 guard still rejects it. Fixed64 is not permission to
stall the main loop for17ms between slices as the earlier zero-cost model did.

[76 final executions PASS](evidence/B_LITE/HAND_INTERACTIVE_V2/runtime_simplification_20261215_01/tests_final.log),
[machine-readable results](evidence/B_LITE/HAND_INTERACTIVE_V2/runtime_simplification_20261215_01/tests.json):

-18 new RX cases ×normal/sanitizer=36:98-byte burst and rollover, repeated2/5-frame
  traffic, original residence rejection, service/background overrun, fixed ring
  overflow, unexpected unauthorized CCR/STBY, repeated recovery/session changes,
  STOP across partial/queued frames and active motion, CRC, hard fault, revoke,
  UART error and proof expiry. No stale held-command restart.
- Saved37980 operation/cost characterization ×normal/sanitizer=4.
-10 existing coupled HAND cases ×normal/sanitizer=20: natural four directions,
  direct rejection/recovery, release, loss, STOP, expiry, turn, Monitor, settle,
  waiting fault. Tests retain real Motion/Monitor/PI, only peripherals are fake.
-8 UDPv2 actual STM32/Bridge cases ×normal/sanitizer=16 with production V2/Hand30
  flags: ARM/run/results/rollover/loss/UART/replay/future. Voice code unchanged.

Complete-step model includes actual parsing/state dispatch, feedback/PI/TX/export
paths, with explicit synthetic costs65us/restriction,10us/PI-stop,10us/parse,
feedback2ms and publication1ms. At wire-complete9ms, old first step consumes20
integer ms and the next start-to-start gap crosses20; SERVICE remains visible.
C first step consumes3 modeled ms and tail meets residence. A deliberately22ms
non-RX phase still trips SERVICE. Repeated modeled traffic reaches service max5ms,
residence max17ms. These costs are not calibrated CPU costs, omit instruction-
level costs and **do not establish a real MCU timing or physical STOP bound**.

Development logs `focused_01/02.log` are retained: the initial old-model fixture
incorrectly demanded all98 bytes decode at17ms plus added execution cost, which
already crossed residence. Corrected fixture separates9ms whole-loop cost from
the explicitly tested delayed-tail residence failure. No deadline/safety behavior
was changed to satisfy those fixture expectations.

## Frozen build and next operator gate

Exactly one isolated CPU/serial STM32CubeIDE2.2.0 powered build, flags
`ICR_LITE=1`, `ICR_HAND_INTERACTIVE_V2=1`, `B2_HAND_DEMO_MS=30000`; no warnings.

- BIN **38092 bytes**.
- SHA256 **1bfef6812cfd4ce18af778609ea82a28e7548d3b69043e16b54783f220e5e647**.
- Hand771360/f1e94cb9…83b838 and Bridge806384/c8ba16ba…47872ba remain exact.
-37524,37980, V1 tag/archive/artifacts and original raw statuses/hashes preserved.
  No hardware/reset/flash/commit/push or Voice/microphone access.

Await separate deployment approval. Runbook requires manual STM32-only full
readback VM physically disconnected, actual central HAND ACK, one released-
Neutral120s baseline with zero new communication/session/STOP incidents and
advancing accepted source. Only after that gate and bench approval: one natural
raised-wheel HAND rehearsal, including ordinary rejected-transition recovery and
Neutral/dead-man STOP. No extra cold boots or broad diagnostic campaign.

Hardware reliability/efficacy remains unverified; Bridge boot fragment anomaly,
deferred Voice hardware, physical loss/reset, full B2/ground/standalone remain
OPEN. Startup assist is retained, not newly hardware-accepted by this build.
