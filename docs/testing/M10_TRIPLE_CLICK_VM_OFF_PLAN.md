# Consolidated Triple Click + F-01 verification — review only

17December2026 · **NOT READY FOR HARDWARE EXECUTION / NO BUILD OR DEPLOYMENT APPROVAL.**
VM stays physically disconnected. No commands in historical consumed sessions may
be reused. [Software closeout](M10_TRIPLE_CLICK_SOFTWARE_CLOSEOUT.md) defines the
candidate. [Existing system plan](M10_SYSTEM_REMAINING_HARDWARE_RUNBOOK.md) retains
all remaining active cases and first-cause requirements. No direction reacceptance.

## Compatible future candidate, before execution preparation

Use an isolated source copy based on F-01 eee3941d plus the explicitly reviewed,
still uncommitted Triple Click overlay. Record full file SHA256 before any future
build; retain original source/worktrees/archives. No rollback or sensor enablement.

| Board | Future explicit configuration | Kept unchanged |
|---|---|---|
| STM32 | Existing ICR_Motion_Powered profile, ICR_LITE=1, ICR_HAND_INTERACTIVE_V2=1, B2_HAND_DEMO_MS=30000, **STM32_OBSTACLE=0**; F-01 source from eee3941d | Powered profile, PI/Monitor/source/watchdog timing; no obstacle source linked or I2C/XSHUT init |
| Hand | Existing verified physical mapping/14° enter/12° Neutral/40ms dwell; CONFIG_ICR_LITE=y; CMake ICR_HAND_INTERACTIVE_V2=ON + **ICR_TRIPLE_CLICK=ON** | GPIO27, calibration/classifier, RF freshness, single latest TX owner |
| Bridge | Existing RF4 Voice SoftAP/UART2/ESP-NOW configuration; CONFIG_ICR_LITE=y + CONFIG_B_LITE_VOICE=y; paired CMake **ICR_HAND_INTERACTIVE_V2=ON + ICR_TRIPLE_CLICK=ON** | UART115200/17TX/16RX, channel/endpoint/peer, UDPv2 and all deadlines |
| PC | Exact62-file Voice V3 checkpoint854c032c / tree894a3414 | Runtime, models, VAD, manual confirmation, pause/resume |

The current builder is not an RF5 builder: its --hand-interactive-v2 argument
allows Hand/STM32 only and never passes ICR_TRIPLE_CLICK. Future preparation must
supply a reviewed one-job isolated configuration recipe and record actual compile
commands/effective macros/link map, not reuse old successful receipts. Reject
mixed RF4/RF5, missing flag, obstacle macro1, degraded policy enabled, unexpected
config/source, warnings or output identity. Confirm obstacle init symbols absent
from the future map and inactive hooks compiled out. The repository .cproject has
no new persistent obstacle enablement; default STM32_OBSTACLE is0, but the future
candidate must explicitly pin0. No need to revert M10.3 source to exclude its path.
Build each affected board only after separate approval; deployment/readback scope
also needs its own approval. Repin actual three deployed candidates afterward.
RF4 Hand772608/Bridge811344/STM3238092 and their readback receipts remain the
**current deployed identity**, not the unbuilt source. No redundant live readback
or reset is part of this offline task. Preserve V1/V2/V3 tags and all artifacts.

## One future VM-OFF session, two declared phases

Exactly **one planned logical START total**, solely the intentional zero-encoder
Monitor recovery stimulus in PhaseII. PhaseI has zero START. No other movement
confirmation, automatic fault clear, retry or resumed movement. If PhaseII is not
separately approved, stop after PhaseI; do not silently consume the one START.
The actual process budget must reserve≥120s for closure; use fresh bounded capture
segments if needed without board restarts. Do not lengthen motion/safety limits.

A owns continuous current STM32 raw snapshot/companion capture and phase-specific
telemetry guard; B owns Bridge serial continuously, and saves actual MODE_RESULT
plus candidate mode-control logs; C owns frozen persistent PC, manual phase gates
and network/recorder provenance. Hand existing USB diagnostics may be read through
its distinct operator-owned port to preserve third-release REQUEST/actual RESULT.
No ESP serial reopen/reset during the sequence. Present complete absolute-path
A/B/C commands before the later Wi-Fi change, after actual artifacts are available.
Those executable commands cannot be hash-pinned honestly before that build/deployment.

Before enabling any logical test, offline verify fresh directories including all
pc/phase parents, exclusive one-attempt markers, ABORT persistence, exact artifacts,
62 PC files, model/environment and corrected M10.1 helper hashes. Operator USB
inventory/free-port check: historical Bridge usb0:2→ttyUSB1, Hand usb0:4→ttyUSB0;
if absent/busy, stop before transmission; no remap/reset. Mock complete A/B/C
ordering, missing/busy USB/ACK, no START phase violation, excess START, worker/
ASR timeout and recorder ending classification. Do not import hardware helpers in
mock mode. No Codex serial/ST-Link/Wi-Fi/microphone/UDP/hardware execution.

### PhaseI: button/mode and coordinated stale-source prevention, START ceiling0

1. Fresh deployed-source/hash/USB preflight. Verify physical VM disconnection,
   actual current off/stationary/fault-free admission. Fresh actual VOICE ACK and
   one connectivity STOP. Start any endpoint-specific passive capture before that
   STOP only if retained in the prepared procedure, with permissions/interface/
   file creation proven while VM off, bounded≤600s and corrected owned-PID cleanup.
2. In one existing persistent microphone process, create Forward pending without
   confirmation. `/pause`; require canceled pending, STOP confirmation, paused
   capture and independent7s output-off settled telemetry. ASR_TIMEOUT/RECOVERED,
   UNCERTAIN or worker failure immediately aborts via M10.1 FirstAbnormality.
3. Neutral throughout: one short click, wait>350ms; verify no mode change/START.
   Two short clicks, wait>350ms; same. Normal press/hold Neutral then release:
   observe immediate Hand STOP, no mode toggle/START. Do not tilt after a qualified
   fresh press in this zero-START phase.
4. Three60–250ms presses with80–350ms gaps, after third20ms-qualified release:
   match Hand gesture/attempt, Bridge internal STOP/context, actual MODE_RESULT
   HAND and Hand CONFIRMED. Verify revoked old epoch and zero START.
5. To test a held old-source explicitly without racing a subsecond RF ACK: use
   existing console mode to select VOICE while Hand released/settled; then hold
   Hand Neutral and tilt while VOICE (no Hand authority), pause PC throughout,
   and request HAND once while held. Match actual ACK/new epoch; held/tilted Hand
   must not START. Return released Neutral; do not perform fresh movement press.
   This is a declared console-mode test, not a Triple Click acknowledgement claim.
6. With released Neutral, deliberate Triple Click selects VOICE with actual ACK.
   `/resume` alone produces no ARM/START and no old pending/audio restoration.
   Do not enter a stale /confirm solely to cause an expected strict-policy abort:
   stale-confirm refusal is already covered by host tests. Pause again before
   any next mode change. End off/settled if PhaseII was not approved.

### PhaseII: F-01, START ceiling1; separately approved expected-fault phase

Keep VM physically disconnected and PC microphone paused/closed. This phase uses
one existing **text device-transport** request with manual confirmation and current
admission; not a microphone test and not the200ms timer-STOP direction procedure.
Declare the expected central zero-encoder Monitor fault at existing440ms; retaining
timer STOP200ms would prevent that stimulus. Do not change either runtime limit or
claim an unexpected central fault as a pass. The prepared phase-specific observer
must distinguish expected central Monitor/Voice terminal rejection from any ASR/
worker/communication/extra-START abnormality; FirstAbnormality is never disabled.

1. Fresh actual VOICE ACK/current off/stationary gate. Operator creates one Forward
   intent, explicitly confirms once. Correlate actual START/generation/targets,
   then expected Monitor startup failure with zero encoders. Exactly one START.
   No source-loss/cap/cleanup STOP may be substituted for the intended first cause.
2. After off/stationary proof, a Triple Click in FAULT must not change mode/clear
   fault or authorize anything. F-01 recovery deliberately uses the existing B
   console `mode hand`, not Triple Click: actual HAND ACK while fault and first
   cause stay latched. A MODE request without valid proof must not pass.
3. Held/stale/nonreleased Hand cannot recover. Operator supplies new released
   Neutral proof and the existing manual K0/PE4 press after release qualification.
   Require actual fault clear only with all existing recovery gates, retained first
   cause, zero output and no new START. No reset/automatic clear/workaround.
4. Re-select VOICE only after new settled admission/actual ACK, or end HAND with
   its released input. Resume alone cannot ARM/START; fresh speech/manual
   confirmation is still required for any later movement, which is outside this
   session's remaining START budget. Old tokens/commands are not replayed on hardware.

## Closure and independent powered scope

Reserve time to save settled off tail and operator's VM-never-connected attestation,
close PC then B/A intentionally before their fixed budgets, record raw exits and
closure separately, stop/classify recorder before Home switch, hash every raw
artifact and correlate events offline. Never fabricate result.json, a PASS marker
or disconnection timestamp. On first unexpected event stop logical work, preserve
ABORT and raw interruption, leave VM disconnected and do not retry/rearm.

M10.1 RecorderLifecycle must record owned PID, monotonic start/deadline/operator
signal/end, raw exit, complete packet file and drops. Exit124 alone is not success;
missing provenance is UNKNOWN. Its existing≤600s/INT/+3s limits stay unchanged.
The plan mock in `tests/triple_click/test_campaign_plan.py` exercises declared phase
ordering and corrected abort/cleanup semantics with fake process/time/IO. Concrete
A/B/C launcher, actual directory/marker/USB preparation and full-script mocks remain
required after candidate artifacts and separate deployment approval exist. It is not an executable or approved hardware campaign launcher.

The separately approved future unloaded powered system campaign still has the
**seven planned START stimuli** in the system runbook: HAND loss/restore held;
HAND-active→VOICE request; Voice publication loss; VOICE-active→HAND request;
Voice STOP under HAND; UART-path loss/recovery; Hand-release STOP under VOICE.
Use current real encoder response, independent per-trial settled/fresh admission,
physical cutoff, secured fixture/raised wheels/no rider. No extra direction trial.
Triple Click requires stationary off admission and cannot replace the active MODE
request stimuli (which use the existing reviewed explicit mode path). CPU-hang/
IWDG disposition, obstacle sensors, electrical/mechanical/ground measurements and
final evaluation remain separate mandatory work, not silently accepted by this plan.
