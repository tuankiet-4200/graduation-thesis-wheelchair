Build review correction17December: targeted actual-Hand-loop test reproduced
UNKNOWN-after-fault suppressing released source proof, blocking F-01/K0. Minimal
Hand-only correction keeps motion blocked but permits genuine fresh released-Neutral
REPORT while UNKNOWN. Six normal/sanitized flow checks pass, including fault→manual
HAND selection→released proof→K0→explicit same-ID QUERY, zero START. Original
6a2ac153 checkpoint and failed reproduction are preserved; no fault gate/deadline
change. Original first Hand build is not deployment-eligible.

Checkpoint review17December: retained final source/log hashes PASS; no completed
suite repeated. Dedicated local software checkpoint and synchronized build approved.
SOFTWARE-VERIFIED / PENDING HARDWARE VERIFICATION. Original source-stage closeout
below is retained; build results and new candidate identity will be recorded separately.

# M10 Triple Click — software candidate closeout

17December2026 · **IMPLEMENTED / HOST-VERIFIED / UNCOMMITTED / UNBUILT / UNDEPLOYED.**
F-01 is independently checkpointed as **eee3941dc2a6054b10a1feced100c3376dcbcc0c**
(parent bdb5903bc855f8f55eade0d1c29a154e88c2d406). No new target executable,
flash/reset/readback, hardware operation or push. VM remains physically disconnected.
The RF4 deployment, frozen62-file Voice V3 and M10.3 sensor candidate are retained.
Historical PASS/FAIL/ABORT and interruption/provenance records are not reclassified.

## Implementation and operator contract

`common/input/triple_click.{h,c}` observes its own button state after ordinary
`icr_hand_input`. It never mutates the dead-man debounce/state. Active-low GPIO27
retains20ms LOW qualification and immediate first-HIGH release STOP. Fresh valid
calibrated Neutral is required on every observation, including gaps. Invalid,
stale, transitional, non-Neutral, lost-link, long/short/slow or reversed-clock
input cancels the candidate. After cancellation while held, release is required.
One/two clicks do not select mode. A six-click burst cannot toggle twice: after
an emission a quiet released gap exceeding350ms is required before a new series.
Configurable initial defaults are60–250ms press,80–350ms gap,≤1500ms through
third20ms-qualified release; these remain unmeasured physical usability candidates.

1. In the existing PC console, `/pause`; observe actual STOP confirmation and
   settled output-off. Remain paused while selecting HAND. Keep Neutral throughout.
2. Three short presses/releases; Hand logs `REQUEST gesture=… attempt=… query=0`.
   This grants no mode or movement. Each ordinary established dead-man release
   still sends its own restrictive STOP. No movement command may occur in a series.
3. Wait for matching actual central `MODE_RESULT` and Hand `RESULT … outcome=1
   known=1 actual=…`. Actual codes: HAND1, VOICE4, OFF0. Bridge logs the gesture/
   attempt result, and its existing central MODE_RESULT logs the UART sequence,
   outcome, actual selection/state and epoch. These are timestamped ACK records,
   not a continuous Hand display of externally changed mode. No LED/GPIO invented.
4. After HAND selection, release HIGH/Neutral, new press, then a new direction.
   Held input, previous intent and ACK itself cannot authorize motion. After VOICE
   ACK, `/resume`, new speech and explicit new confirmation are required.
5. Outcome2 is REFUSED from an actual central response;3 UNKNOWN means no trustworthy
   terminal selection acknowledgement;5 STATUS is a read-only reconciliation of
   actual central mode via a restrictive STOP. Never interpret UNKNOWN as OFF.
   After UNKNOWN the next deliberate Triple Click sends `query=1`, same gesture ID
   and higher attempt: it can only query/STOP, **never toggle**. Only after a known
   response can another deliberate gesture allocate a new toggle ID. No automatic
   transmission retry, MODE retry, confirmation, K0 or movement restart exists.

Assembly waits≤200ms for a genuinely received post-gesture challenge and newer
released-Neutral acquisition. Hand waits≤500ms after submission for a matching
reply; Bridge transaction budget≤500ms. These are control/UI bounds, not extensions
of queue20ms, proof120ms, source160ms, RX200ms, Voice source300ms, publisher50ms,
4s/30s caps or Monitor deadlines. Callback ownership/latest-slot rules remain.

## Changed source inventory (14 files, all uncommitted)

| Area | Exact paths |
|---|---|
| Gesture observer (new) | `firmware/common/input/triple_click.h`, `firmware/common/input/triple_click.c` |
| RF schema | `firmware/common/icr/hand_rf.h`, `firmware/common/icr/hand_rf.c` |
| Hand control correlation (new) | `firmware/common/icr/hand_mode.h`, `firmware/common/icr/hand_mode.c` |
| Hand loop | `firmware/esp32_hand/main/app_icr.c` |
| Bridge coordinator (new) | `firmware/esp32_bridge/main/hand_mode_bridge.h`, `firmware/esp32_bridge/main/hand_mode_bridge.c` |
| Bridge loop/adapter | `firmware/esp32_bridge/main/app_b_lite.c`, `firmware/esp32_bridge/main/voice_b_lite.h`, `firmware/esp32_bridge/main/voice_b_lite.c` |
| Opt-in source/config wiring | `firmware/esp32_components/icr/CMakeLists.txt`, `firmware/esp32_bridge/main/CMakeLists.txt` |

Focused tests/scripts are in `tests/triple_click/`; documentation changes are
PROJECT_STATUS.md, CODEX_HANDOVER.md, M10_COMPLETION_PLAN.md, the F-01/design/system
cross-reference notes, this closeout and the new VM-OFF plan. No STM32/F-01 or
obstacle source change is part of this overlay. Source hashes and preservation
checks are in [final inventory](evidence/M10_TRIPLE_CLICK/software_20261217_01/preservation_final.json).
Generated native executables/logs are retained in the new evidence namespace and
remain outside any approved commit; original75 restored local payloads remain intact.

## Authority, wire and failure behavior

Paired Hand/Bridge opt in with `ICR_TRIPLE_CLICK=ON` and HAND V2. Default OFF retains
RF4 schema. Opt-in uses **RF5**, same46-byte framing/CRC and existing peer/MAC gate.
RF4↔RF5 mixed deployment is incompatible and must not be attempted.

| Field | MODE_REQUEST type4 | MODE_RESULT type5 |
|---|---|---|
| session/bridge/hand | Current genuine challenge epoch/Bridge boot/Hand boot | Actual result epoch when available, same Bridge/Hand boot |
| challenge | Genuine unexpired history entry | Echoed control challenge, not new motion proof |
| seq | Monotonic per-Hand-boot gesture ID; never MAX/wrap | Echoed gesture ID |
| intent | Attempt number, initially1 | Echoed attempt |
| command |0 TOGGLE,1 QUERY | Actual selected mode0/1/4; unknown outcome does not assert it |
| flags | SAMPLE + VALID, with no pressed/enable movement bits |1 CONFIRMED,2 REFUSED,3 UNKNOWN,4 reserved PENDING,5 STATUS |
| after/age | Strict post-challenge acquisition, existing120ms TTL/40ms age | Both zero |

`hand_mode.{h,c}` owns Hand correlation/freshness, not the RF motion lease.
`hand_mode_bridge.{h,c}` consumes IDs **before** side effects; duplicate returns the
cached outcome, older ID/attempt/retired Hand boot is rejected. Four retired boots
are retained without recycling; overflow exhausts control rather than reopening
old IDs. Bridge restart cancels in-flight work; after earlier mode work a new manual
query is required. Ordinary Hand boot recovery before any mode work is unchanged.

Bridge requires fresh fault-free/off STATUS and an idle/unbound Voice RPC owner.
It uses one internal **existing Voice STOP RPC** to obtain actual central selected
mode; it never guesses from the RF binding IDLE marker or Bridge's initial HAND
cache. It then waits for genuine current STATUS in that new STOP epoch and queues
one absolute existing MODE(HAND↔VOICE). OFF/FAULT/active/unavailable/competing state
fails closed. STM32 performs existing physical off/stationary/fault admission;
nonstationary MODE remains restrictive but refused. No new STM32 opcode or Triple
Click STM32 edit. F-01 recovery-only entry is never used by this gesture.

The same UART owner and existing40ms RF downlink slot send the result. There is
no second callback owner/publisher or fabricated UDP peer/session. Internal STOP
responses never become replies to a zero/fictional UDP peer. While mode work is
pending, UDP movement is refused with MODE_PENDING; UDP STOP remains priority.
Hand STOP, UART/Bridge fault, console mode conflict, new epoch/fault during the
transaction, lost owned RPC or unchanged existing reply/queue deadline cancels it.
A delayed actual MODE may have happened despite lost ACK: UNKNOWN stays UNKNOWN
until explicit fresh query. ACK never counts as Hand acquisition or Voice ARM.

## Fresh tests and retained evidence

[Final unit logs](evidence/M10_TRIPLE_CLICK/software_20261217_01/unit_final/):
**44 groups /242 checks each normal and ASan+UBSan**. Covers timing boundaries,
wrap/reversed clock, bounce,1/2/3/6 clicks, long/slow/invalid Neutral, first-HIGH
immediate STOP/no extra movement wait, schemas/version refusal, replay/dedup,
lost/refused/wrong ACK, lost-request query, both selections, active/nonstationary,
fault between STOP and STATUS, competing UDP STOP/ARM, console cancel, queue/whole
budget, boot retirement/Hand ID exhaustion and F-01 fault-preserving compatibility.

[Final host run](evidence/M10_TRIPLE_CLICK/software_20261217_01/host_final_02/results.json):
all fresh executables;24 actual Hand-loop ordinary-case executions,30 actual
Bridge-loop ordinary-case executions,4 actual Hand-loop two-gesture/lost-ACK
executions,4 actual Bridge-loop two-gesture/failed-ACK-submission executions;
all PASS, normal/sanitized, plus the final44/242 unit group in each build.
Feature paths use real production app loops/core/codec with fake GPIO/IMU/radio/
UART/time. Two deliberate gestures select both modes with zero START. Lost ACK
changes the second gesture into QUERY, with exactly one MODE total. Held directional
input after switching cannot START. No actual ESP SDK binary or peripheral runs.
A refused ACK API submission is attempted once; the next40ms RF slot returns to
fresh challenges, not a cached-ACK retry loop. After500ms UNKNOWN, an explicit query
gets actual mode with no second MODE. The retained Host08 and unit_final logs are
intermediate passing revisions; host_final_02 pins the final production bytes.

[Regression02](evidence/M10_TRIPLE_CLICK/software_20261217_01/regression_02/results.json):
RF4 lease/CRC/freshness normal+sanitized PASS;32 native real Voice transport/STM32
platform executions across VM0/1 normal/sanitized PASS,5 frozen-PC coordination
fake-client tests PASS,30 M10.1 helper tests PASS. These are newly compiled native
executions, not cached target firmware. This run does not compile the subsequently
corrected mode coordinator; its production dependencies remain unchanged and
the final host run exercises that coordinator. F-01's retained36 transition runs,
2×114 proof checks,76 platform runs and SDK syntax remain separately recorded;
that already completed suite was not unnecessarily repeated.

Initial host01 invalid-JSON fixture, host02/04 harness compile errors,
regression01 Makefile path error and host_final failed-ACK fixture (second gesture
scheduled after its retained650ms fake-loop budget) remain preserved. The latter
was corrected to fit the test clock, without shortening the500ms production UI bound. Host05 exposed overly broad
new-Bridge UNKNOWN blocking ordinary Hand recovery; fixed to apply only after
prior mode work. Host07 exposed late fault cancellation due to checking epoch
before FAULT; fixed by examining fresh post-STOP STATUS/fault before proceeding.
Successful final receipts do not erase these intermediate failures or any hardware
campaign ABORT. No broad VAD/recognition/direction campaign was added.

## Deployment and remaining gates

See [consolidated VM-OFF/deployment plan](M10_TRIPLE_CLICK_VM_OFF_PLAN.md) for the
future configuration and operator-only phases. Build/deployment approval remains
separate. Existing `build_b_lite.py` does **not** yet select RF5 for Bridge and
rejects its HAND V2 option on Bridge; do not run it unchanged and assume the feature
is present. Prepare a reviewed isolated build recipe adding the paired flags;
no target build/configuration has been executed here.

Use F-01 STM32 with explicit STM32_OBSTACLE=0, HAND V2 and existing HAND30s/Voice4s
powered profile; do not silently enable M10.3 DEMO_DEGRADED or physical acquisition.
Leave ObstacleAcquisition/Integration/Monitor source and checkpoint unchanged.
Keep all original deployment manifests/binaries and Voice checkpoints. New binaries,
stack/WCET/service timing, actual RF5 pairing, click usability and hardware recovery
are unverified; host tests are not those measurements.

PC automatic synchronization would require a fresh central-mode subscription while
idle, authenticated/correlated epoch changes and audio/pending cancellation boundary
handling. Existing replies are request/active-session only; idle pending has no
connection. That exceeds a small RF gesture patch. **Frozen Voice V3 is unchanged**;
coordinated `/pause`/actual ACK/`/resume` remains required. An operator who omits
pause does not obtain automatic pending cancellation. Existing central source/session
and fresh ARM/confirmation guards remain; no automatic-start claim is weakened.

IWDG/WWDG remains unconfigured. Cooperative loop/freshness checks do not remove
latched PWM if the central CPU stops. R-09 fault-model/watchdog disposition is a
mandatory closure item for a whole-system fault claim: either a separately reviewed
independent watchdog/interlock implementation and validation or explicit approved
scope exclusion. It is not optional tuning, nor solved by F-01/Triple Click. No
unapproved CPU-freeze/reset experiment is proposed as a passing test.
