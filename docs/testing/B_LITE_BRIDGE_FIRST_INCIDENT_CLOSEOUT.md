# Bridge first-incident trace —15/12/2026

**Superseded by startup hardware FAIL:**808832/2da0ad47… deployed/readback PASS
but crashed task bridge_trace before mode ACK/arm. The4096-byte claim below was
incorrect: actual Xtensa StackType_t uint8_t allocated1024 bytes; the host shim
used uint32_t. No original STOP-cause trace was captured. See
[minimal correction/new candidate](B_LITE_BRIDGE_TRACE_STACKFIX_CLOSEOUT.md).
Original artifact/manifest/evidence and software record below preserved.

**Implemented / focused software PASS / ONE Bridge build PASS. NOT FLASHED or
hardware-verified. Diagnostic candidate only; powered HAND remains BLOCKED.**
[Manifest](evidence/B_LITE/HAND_INTERACTIVE_V2/bridge_first_incident_20261215_01/final_manifest.json),
[exact offline runbook](B_LITE_BRIDGE_FIRST_INCIDENT_RUNBOOK.md),
[preceding hardware review](B_LITE_HAND_OPTION_C_FRESHNESS_HARDWARE_REVIEW.md).

## Scope and production behavior

Only existing Bridge `main/app_b_lite.c`, `main/CMakeLists.txt` changed; new
`main/bridge_trace.h` and `main/bridge_trace.c` implement the record/exporter.
No STM32 source/build/artifact change; exact Option C38092/1bfef681…e5e647 retained.
Hand771360/f1e94cb9…83b838, common/RF adapter and Voice source untouched. Effective
Bridge CONFIG values match prior Bridge806384 exactly. No pin/clock/priority of
control owner, protocol, CRC, source/session, deadline, STOP/recovery or safety
condition changed. The only new task is diagnostic-only, idle priority.

The first event after explicit `trace arm` is frozen before destructive pending/
recovery reset. No I/O in capture: fixed456-byte record plus RF diagnostic copy.
Normal path only retains latest decoded Hand and a few parser/event scalars.
Record checks are observational; no branch uses trace data for permission, timing,
fault clear or recovery. Arming has no authority and cannot be repeated in a boot.

STOP selection order remains gateway STOP → Voice dispatcher → HELLO → Hand
report. The original UART submission occurs before zero-wait diagnostic export.
Record includes attempted bytes/result/time; it does not claim central acceptance
or physical STOP. Later events cannot overwrite the first frozen cause or TX.

| Reason | Producer/detail |
|---:|---|
|1|RF suspension/send-error counter change, before/after event consumption|
|2|UART byte parser result (COBS/length/CRC/partial/schema etc.)|
|3|UART idle partial expiry result|
|4|RF decode result and RF arrival/age/length|
|5|UART line event bitmask, pre-recovery state|
|6|Hand STOP received|
|7|Voice dispatcher emits STOP (Voice logic unchanged)|
|8|Hard Bridge fault, existing fault reason|

Frozen context: Bridge boot/session identifiers, genuine STATUS session/beacon/
state/fault/arrival; last decoded Hand session/seq/intent/flags/command/sensor age/
arrival/gateway admission; RF event age/result; parser state before failing call;
UART buffered bytes/slice/recovery; RF suspension/send-error/timeout/recovered/
callback ticket/owner/count/latency/consume lag, existing first timeout; Voice
dispatcher state and STOP submission. Last Hand `admitted` means gateway queue
admission, never STM32 acceptance. `first_timeout_*` can predate arm; compare
its local timestamp, do not attribute a historical timeout as the current one.

All arrival/callback/event times use Bridge clock. STATUS/Hand beacons are genuine
central-clock values; sensor age is a local duration. Do not subtract cross-clock
timestamps or assert central released state at the exact STOP from last STATUS.
This trace resolves producer attribution; it is not a full central transition log.

Static one-record queue456bytes, static logger stack4096bytes, finite15 chunks+
BEGIN/END. ESP-IDF5.4.1 task stack argument is bytes; verified against installed
SDK. Logger blocks on its queue before event, runs at idle priority only after
STOP submission, yielding between chunks. Export adds no per-packet text logging.
Fixed record remains in RAM after export. CPU overhead is bounded in source;
it is not measured MCU WCET or a zero-observer-effect guarantee. Post-incident
logging can affect later timing; analyze frozen pre-export evidence first.

## Focused validation

[Results](evidence/B_LITE/HAND_INTERACTIVE_V2/bridge_first_incident_20261215_01/tests.json):

-34 actual-app trace evaluations normal/sanitizer: released Neutral(no incident),
  RF suspension and recovered-in-same-loop callback state, UART parser/partial,
  RF CRC, UART line recovery, Hand STOP; plus actual Voice-enabled dispatcher
  and diagnostic-arm checks. One frozen record/export, reason/detail/context
  checks, no later overwrite, original STOP submission precedes exporter.
-24 existing Bridge evaluations:8 scenarios old source/current/current sanitizer;
  output result lines match exactly. Stable, UART corrupt/line, RF suspension,
  held recovery, lost STOP, FIFO hard fault and stale/duplicate source covered.
-2 normal/sanitizer actual ESP-only exporter executions with fake RTOS: static
  stack bytes/priority/one-slot queue, immutable queue copy, blocking receive,
  finite chunks. Actual generated C output decodes/checksums in Python.
-7 decoder tests: complete/color-prefixed, reordered chunks, duplicate, missing,
  corrupt, wrong version and missing BEGIN. Truncated trace is not a diagnosis.

Total67 focused evaluations; peripherals/RTOS clocks are fakes, no physical
RF timing, hardware latency or safety acceptance claimed. Development fixture
failures remain logged; the final ASan/UBSan runs use halt_on_error and the
existing detect_leaks=0 convention (LeakSanitizer cannot run under ptrace).

New tests: `tests/icr_lite/test_bridge_trace.c`, `test_bridge_trace_export.c`,
`test_bridge_trace_decode.py`, `Makefile.bridge_trace`; existing `Makefile` links
the new module and `test_bridge_app.c` adds optional test hooks/source selection.
New operator tool `tools/bridge_first_incident.py` uses serial only in explicit
operator mode. Pure decoder/tests import no serial or open devices. It opens
without intentional DTR/RTS reset, waits5s, uses the newline prelude, requires
actual HAND ACK, waits operator Enter after A READY, arms once and collects at
most120s. It saves raw bytes, complete decoded record, TX timestamps and hashes.

## Frozen candidate and operator boundary

One ESP-IDF5.4.1 Bridge configure/build PASS, no C warnings. Existing Bluetooth
Kconfig unsupported `visible if` warning retained. No Hand/STM32 build.

- BIN **808832 bytes**.
- SHA256 **2da0ad47c131e7739d41661b84a273d83f03f02a41ab08a692fd4462385057d5**.
- Expected Bridge STA MAC **38:3e:51:cb:11:dc**.
- Prior Bridge806384/c8ba16ba…47872ba, Option C38092,37524/37980,V1 archive/tag,
  manifests and all input evidence preserved by hash in
  [preservation](evidence/B_LITE/HAND_INTERACTIVE_V2/bridge_first_incident_20261215_01/preservation.json).

Await separate Bridge deployment approval. Exact runbook: VM physically OFF,
Home Wi-Fi, manual Bridge-only MAC/flash/full readback; B persistent console,
A existing STM32 identity+88/45 context, one released-Neutral first-event capture.
No quick reaction or continuous observation required; no powered continuation.
No actual hardware/flash/reset/commit/push occurred in this software task.

After the first hardware record, choose one demonstrated correction or explicit
fallback recommendation. No automatic rollback, deadline relaxation, second
generic diagnostic campaign or Voice test. Unknown physical root cause, remaining
proof instability, powered HAND/full safety and deferred Voice hardware stay OPEN.
