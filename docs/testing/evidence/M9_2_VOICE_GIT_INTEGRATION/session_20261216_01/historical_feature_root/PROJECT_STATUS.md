**16December indoor VAD checkpoint — partial live microphone observations retained.**
Local tag `demo-voice-pc-indoor-v3` resolves the source checkpoint; V1/V2 tags and
archives remain unchanged.203/203 software tests and seven retained PCM utterances
(including3 STOP) PASS. Actual offline mic: READY69 warm/89 total frames,1688 startup
rail samples handled, noise.002408622/threshold.008/ceiling.020. Forward/Left/Right/
Go back each produced a correct pending intent;3 LOCAL MOCK confirmations. Backward
pending4 remained unconfirmed when launcher90s operator budget expired. Actual exit2
and90.094081s preserved; first_exception/unhandled_timeout null, workers exit0.
Only STOP event is shutdown Ctrl+C/EOF, not spoken STOP. Full live spoken STOP
verification INCOMPLETE. Capped/rejected/stale transcripts retained; no statistical
recognition reliability or physical motion acceptance. Retain implementation; no
further VAD optimization/broad recognition rerun. Next is a separate spoken VM-OFF
session with fresh checkpoint hashes/actual ACK/current telemetry and existing
200ms timer STOP, never reuse old ACK/ABORT. See root main-repository handover and
`docs/testing/VOICE_PC_INDOOR_V3_CHECKPOINT.md`. Older states below are historical.

**16December indoor calibration correction — software/retained-PCM verified, not live hardware accepted.**
Actual44s PCM at measured gain0.19 reaches READY84 frames under old and new policy.
Current fix separately admits prior failed ordinary-background calibration statistics:
retain required=max(base,2.5*upper_median), reject required>2.5*base (default.020),
and reject any calibration frame>=required. Never clamp or force READY. Default
base.008, median estimator, DC/saturation,120-frame/2.4s/app5s budgets, full fresh
calibration/reacquisition, onset/endpoint/pre-roll/ASR/confirmation/STOP/UDP unchanged.
203 full PC regressions PASS (196 retained+7 new); only old ceiling assertions
updated, no cases removed. New actual PCM+prior stats fixtures distinguish raw replay
from a synthetic warm prefix for statistics-only calibration testing. Offline saved
PCM ASR recognizes all four directional utterances and three STOP utterances at
base and prior-noise threshold. First base-threshold STOP includes a capped clip;
STOP priority is retained, incomplete motion remains barred. No general accuracy,
physical STOP latency or live integration acceptance inferred. Baseline V1/V2
commits/tags/archives untouched; this is an uncommitted working-tree correction.
Earlier no-more-tuning and 2x calibration-limit advice below is historical.

**16December current Voice candidate: software-verified/offline microphone functional-observed.**
Third quieter run home_mic_NqJwBY reached READY (87 source frames, reacquisitions0),
Forward and Go back→BACKWARD pending; both10s confirmations expired/no automatic
confirm or START. LOCAL STOP is Ctrl+C/EOF; operator explicitly confirms Ctrl+C,
App exit2 retained; workers exit0/no first_exception/unhandled_timeout/FAIL_CLOSED.
Two earlier home_mic_iUe0OZ and home_mic_pE59XL calibration FAILs preserved.
Operator reports loud conversation during first noisy failure; environmental
calibration limitations remain, no statistical reliability/acoustic STOP bound or
hardware motion acceptance. Retain VAD unchanged;196 PC tests verified against
current source, no redundant rerun. New local source tag demo-voice-pc-offline-v2
preserves bounded reacquisition and latest evidence; old Voice V1/HAND RF4 tags
and archives unchanged. Next priority: fresh-session Voice VM-OFF integration,
updated v2 source hashes, fresh VOICE ACK/snapshot gates and one AP visit. Do not
restart microphone optimization or resume old ABORT. No hardware/firmware/build/
flash/reset/push. [Complete handover](CODEX_HANDOVER.md).

**16December startup-calibration correction —196/196 PC regressions PASS; uncommitted.**
RF4 continuation: actual idle central UDP STOPPED/VOICE/IDLE/active0/empty token,
RTT41.441546ms;154 snapshots with no START/authority/output/hard fault. Mic startup
failed closed before READY/ASR (DC range281.1>262.144 PCM), exit2/ABORT retained.
Before READY, discard failed partial calibration, reacquire10 fresh stable frames
then20 valid quiet frames. Preserve original absolute120-frame/2.4s sample-time
budget and5s application watchdog; no restart/renewal/threshold change. No audio
from discarded startup reaches ASR. Device/UDP/heartbeat/grammar/confirmation/
ACTIVE/4s limits unchanged. Recorded-statistics regression is not raw PCM replay.
Original demo-voice-pc-offline-v1/tag/archive and HAND RF4 checkpoint preserved;
this correction is newer than that frozen checkpoint, no new human validation yet.
No actual microphone/UDP/hardware, firmware/build/flash/reset/commit/push by Codex.
[Bounded startup behavior](tools/voice/docs/MIC_RUNTIME.md).

**16December VOICE PC CLOSED — functionally validated offline with real microphone.**
Latest alias session88.518s: READY, Forward/Go back/Left/Right/Backward,6 successful
local confirmations and2 local STOP events; App exit2 follows explicit Ctrl+C/EOF
STOP and operator Ctrl+C report, no fatal worker exception, both workers exit0.
Previous456s/7m36 session exit0,17 pending/14 local confirmations, one safely idle
inference timeout recovered. Full188 PC tests/1228 Java shared checks retained;
source hashes still match, no repeated campaign. No measured statistical accuracy,
bounded acoustic STOP latency or physical motor/STM32 acceptance inferred.
Freeze PC11 exact phrases/five intents/tiny.en/beam5/best5/promptOFF, VAD/startup/
2s inference/one idle recovery/10s confirmation/50ms heartbeat/current authority
contract. No further recognition optimization. Local checkpoint/tag explicitly
approved: demo-voice-pc-offline-v1; no push. Source/tests/config/dependencies/model
and relevant evidence have hash-indexed local restoration preservation.
[Checkpoint/restore](docs/testing/VOICE_PC_OFFLINE_CHECKPOINT.md).
Next manual RF4 VM-OFF integration reuses existing firmware identity; no new
build/flash/reset/readback. Hand772608/Bridge811344/STM Option C38092 and HAND
checkpoint83314ff9/demo-hand-rf4-observed-v2 unchanged. Actual physical integration
requires own mode/UDP/freshness/central ACK/STOP and separate powered approval.
No hardware/microphone/physical UDP operation or firmware changes by Codex.

**16December functional runtime preserved; exact whole-utterance aliases added.**
Actual home_mic_m4fytb exit0,456s/94 transcripts/17 pending/14 local confirmations,
one typed idle timeout recovered,4 local STOP events, no FAIL_CLOSED/first exception.
Original log remains unchanged; not STM32/physical motor or full reliability PASS.
Before edits, exact PC source/tests/fixtures/docs and successful evidence archived
with SHA256/full empty-directory restore verification, no Git commit/rollback.
Approved aliases11 phrases/five intents, unchanged whole-utterance parser and
motion semantics. Easier forms: Forward / Go back / Left / Right / Stop.
Negation/conflicts/extra words/incomplete/stale audio still rejected; explicit
confirmation/STOP/source/worker/recovery/timeout/heartbeat/VAD unchanged.
Installed whisper.cpp v1.8.2 --prompt supported; benchmark2/2 unprompted vs1/2
prompted accepted retained Forward clips, median1.100/1.194s,0/5 negative candidates
each. Small dataset lacks accented Backward/Left/Right; leave prompt disabled.
[Current short offline procedure](tools/voice/docs/COMMAND_ALIASES.md).
No actual microphone/physical UDP/firmware operation/build/commit/push by Codex;
HAND checkpoint83314ff9/demo-hand-rf4-observed-v2 preserved. Existing178 cases
retained plus new alias safety tests; full installed results in main closeout.

**16December PC-only final runtime stabilization implemented; focused/full regression evidence retained.**
Retained real offline mic run reached READY/four intents/spoken STOP/five local
confirmations, then failed an inference2s timeout; exact cause of slow CLI unknown.
Typed timeout records bounded cleanup/PID/exit/argv/tail. Exactly one recovery per
app lifetime, only after owner proves no current-PC client/ARM/START/authority,
valid health/context, clears pending/old audio and requires quiet boundary/fresh
speech+confirmation. ACTIVE/uncertainty/repetition/capture/genuine worker failures
still fail-closed. No auto START/replay/restart or increased deadlines. Actual
RECORDING/RECOGNIZING/PENDING/currentID/STOPPED/BLOCKED status is bounded-rate/in-place,
raw JSON remains file evidence. Pre-roll200ms retains more weak leading audio;
cap2s/endpoint200ms/Whisper beam5/best5/tiny.en/English/grammar unchanged.
Saved-PCM benchmark does not establish recognition accuracy or physical STOP
latency. No real microphone/vehicle operation by Codex. Preserve RF4 checkpoint
83314ff9/demo-hand-rf4-observed-v2 and all previous FAIL evidence.
[Current offline command/procedure](tools/voice/docs/FINAL_RUNTIME.md).
No firmware build/flash/reset/commit/push.

**15/12/2026 — reproduced startup saturation/DC transient; bounded PC-only stabilization implemented.**
Original production Segmenter reproduces failed400ms fixture: upper median390.937
PCM, required.02982615549>.016; three full-negative-rail frames had DC−32768/RMS0.
Driver/hardware origin and actual full settling time remain unconfirmed. Candidate
startup discards minimum1s, requires last200ms valid DC/saturation/stability,
qualifies by2s or fails, then original400ms noise calibration. Noisy input remains
rejected with original.008/2x/2.5 limits; brief speech in calibration now rejects
rather than hiding in the median. Warm/calibration audio never reaches Whisper.
App startup5s and worker/UDP/freshness/confirmation/heartbeat/Voice4s unchanged.
Detailed AUDIO_STARTUP/first-error stats are file evidence; human console stays
quiet and shows updated preparation cue. Actual microphone NOT RUN by Codex.
Next operator Home Wi-Fi/volume27%/VM disconnected: one offline MockSink app run
per [current mic command](tools/voice/docs/MIC_RUNTIME.md). No old20-frame proposal
rerun, UDP connection, firmware operation, build, commit or push. Retain all FAIL
records and completed RF4 HAND checkpoint. Relevant no-network tests recorded in
main repository VAD startup-fix evidence; original133 suite retained.

**15/12/2026 — PC-only microphone runtime/usability correction implemented.**
Human console/stdin separated from full JSON evidence; blank/non-speech does not
cancel pending or advance audio barriers; identical pending does not renew10s.
Conflicts/ambiguity still cancel, STOP/cancel/expiry/START/resume barriers and2s
audio age retained. Atomic worker health deadline + first-cause/process timing
export; bounded fail-closed evidence queues. DC-removed RMS/hysteresis/voiced
qualification/bounded startup calibration, endpoint200ms/clip2s candidates with
clipped-tail movement rejection. No actual microphone run by Codex; no new
physical latency/recognition/STOP acceptance. Explicit offline MockSink opens no
socket and rejects UDP; local confirmation never claims STM32 ACCEPTED/ACTIVE.
UDPv2/core/grammar/audio backend and all deployed RF4 firmware unchanged.
Focused and retained PC tests are recorded in the linked software closeout.
Next: operator Home Wi-Fi, VM disconnected, local microphone validation only:
[exact command/procedure](tools/voice/docs/MIC_RUNTIME.md).
HAND workstream closed with limited reliability; no HAND retest prerequisite.
Old physical-integration source receipt is historical after these PC source changes;
prepare current-source compatibility before any separately approved vehicle visit.
No build/flash/reset/hardware/commit/push.

**14/12/2026 — VOICE laptop-only closeout: software PASS; actual microphone NOT RUN.**

Operator authorized PC work alongside HAND, with no vehicle hardware access. Fixed
fresh invalid/ambiguous speech leaving an older movement pending; stale audio still
cannot cancel newer intent. Added rejection reason/local clip-to-owner timing.
Installed PC suite114 PASS (31 interactive+83 retained), current HAND V2/HAND30
production-C platform48 PASS,16 native sanitizer runs and2 full app/loopback
process tests PASS. Capture/ASR in process tests are scripted, not real microphone.
Operator chose prepare-only microphone testing; no human recognition result claimed.
UDPv2/confirmation/STOP/Voice4s/turn90 and shared firmware unchanged. HAND candidate
37524/9d837730…4434d5 +771360/f1e94cb9…83b838 preserved and NOT FLASHED; Bridge exact
806384/c8ba16ba…47872ba retained (previous operator deployment/readback PASS).
No target build, board access/reset/flash/commit/push. HAND stability remains the
physical powered-admission gate; powered/microphone/full B2 acceptance remains OPEN.
[Audit/results](../graduation-thesis-wheelchair/docs/testing/B_LITE_VOICE_LAPTOP_CLOSEOUT.md),
[laptop/microphone commands](../graduation-thesis-wheelchair/docs/testing/B_LITE_VOICE_LAPTOP_RUNBOOK.md),
[physical integration](../graduation-thesis-wheelchair/docs/testing/B_LITE_VOICE_PHYSICAL_INTEGRATION_RUNBOOK.md).
Earlier candidate/deployment statements below retain their historical scope.

**14/12/2026 — persistent interactive microphone software validated, hardware microphone check pending.**

Run the actual installed app from this repository, not /tmp. Audio capture and
whisper inference run separately from the single UDPv2 heartbeat owner; movement
still requires a fresh `/confirm ID` and actual STM32 ACCEPTED. Spoken Stop and
keyboard `/stop` have priority. `/pause` sends STOP before changing to HAND;
`/resume` permits new speech after VOICE mode ACK, without replay or automatic START.
Bridge UDPv2 and its timestamp/clock/source-age contract are unchanged. New final
STM32 candidate retains Voice4s and permits HAND30s per authorized intent only.
The source cap is not extended by KEEP or same-intent direction changes.

Persistent offline dependencies: whisper.cpp v1.8.2 CPU Release at
`/home/kietnt/Projects/voice-whisper-deps/whisper.cpp`; tiny.en checksum
`921e4cf8686fdd993dcd081a5da5b6c365bfde1162e72b08d75ac75289920b1f`.
Load paths with `source tools/voice/demo.env`. Main repository owns the complete
Terminal A/B/C deployment/demo/fallback instructions:
[B_LITE_FINAL_INTERACTIVE_DEMO_RUNBOOK.md](../graduation-thesis-wheelchair/docs/testing/B_LITE_FINAL_INTERACTIVE_DEMO_RUNBOOK.md).
No downloads needed on wheelchair-b-lite. Real microphone recognition must be
checked with VM physically disconnected before confirming any motion. A synthetic
Forward fixture was misrecognized/rejected; synthetic Stop was recognized. This is
not human microphone acceptance. `--keyboard-stop-only` keeps real speech while
idle and uses keyboard STOP during motion; HAND remains the primary fallback.

Operator-confirmed deployed Bridge806384-byte c8ba16ba…47872ba passed
MAC/FLASH/FULL READBACK; UDPv2 source-loss and physical two-wheel Voice motion
have scoped evidence in the main repository. Prior NOT DEPLOYED statements below
are historical. Startup assist and final HAND30s STM32 image remain NOT FLASHED /
hardware-unverified. No Codex hardware/flash/commit/push.27 new interactive tests,
83 retained PC tests and6 production PC/Bridge/STM32 host integration cases PASS.
Old evidence and candidates retained; no broad hardware safety acceptance.

# GRADUATION THESIS — PROJECT STATUS

**14/12/2026 Voice session UDPv2 implemented/host-tested; one Bridge build PASS, not flashed.**
Old PC end-to-end proof RPC is replaced by ARM500ms, single confirmed START with
actual central ACCEPTED, PC50ms generation-stamped heartbeat/source300ms and a
bounded Bridge50ms publisher. Cooperative relative clock ratio<=1.01/5s epoch,
no age renewal at arrival; STOP/expiry/reset/revoke retires nonce/cache. STM32/
Hand remain exact, central UART120/160/200/Monitor/4s unchanged. Nominal460/610ms
needs service/drift assumptions; conservative482/632 Bridge-ms under20ms/1% model,
not measured physical STOP. New device_session.py is installed in this repo.
33 actual STM32 platform integration tests,32 native sanitizer/normal executions,
68 PC regressions PASS. New Bridge806384-byte SHA c8ba16ba…47872ba, NOT DEPLOYED;
current board still has earlier failed c3a0 proof-chain candidate. New PC requires
new Bridge; no silent v1 device fallback. MOCK_ONLY v1/ASR/parser unchanged.
No hardware/flash/commit/push. Main repo owns voice_session_20261214_01 manifest,
B_LITE_M9_2_VOICE_SESSION_CLOSEOUT and SESSION_RETEST_RUNBOOK. Motor A startup OPEN.
Older pending-proposal/current-deployment notes below are historical.


**14/12/2026 — KEEP correction software PASS / Bridge built, new Bridge not flashed.**
PC now uses nonblocking50ms KEEP/ACK service, max4 outstanding, original150ms
response and120ms proof bounds; delayed ACK cannot roll state/proof back. STOP,
terminal/uncertainty cancel pipeline, confirmation/no START replay retained.
Bridge bounded issued-proof/pending correction belongs to main wheelchair repo;
STM32/common/Hand sources/config/artifacts unchanged.16 PC+production-C virtual
network tests,6 legacy client and68 existing PC regressions PASS. CLI bounded
`--pulse-keeps 18` sends priority STOP after18 sends, request_trace prints at end.
One Bridge target build824432 bytes SHA c3a0fd29…24bfc7, not deployed. No hardware,
flash, commit/push. New main manifest: M9_2_VOICE/keep_correction_20261214_01.
Use main `B_LITE_M9_2_VOICE_KEEP_RETEST_RUNBOOK.md` only after separate deployment
permission; no old synchronous wrapper/VM-OFF repetition. Motor A startup OPEN,
no tuning. Powered/physical STOP/microphone/full B2 acceptance still pending.
Older pending software/current deployment notes below are historical.

**13/12/2026 M9.2 update:** existing English Voice now has an explicit B_LITE_DEVICE
PC adapter, terminal results and send-based50ms KEEP; ASR/parser/confirmation reused.
Main wheelchair repository owns the new Bridge/STM32 firmware and final manifest.
Software-only; no hardware/flash/commit/push.4s bound retained; longer continuous,
active spoken STOP and real90-degree completion remain unaccepted. See
[device profile](tools/voice/docs/B_LITE_DEVICE.md). Older embedded status below
is historical; current deployed hardware remains the main repo M9.1 checkpoint.


**Last updated:** 12/11/2026  
**Last confirmed schedule:** Week 10/17 (11/11/2026)  
**Current focus:** STM32 firmware integration, communication and safety testing.

## 1. Project

**Topic:** Design of a gesture- and voice-controlled wheelchair model using STM32F407, with monitoring and fault handling.

**Confirmed architecture:**

ESP32 Hand ↔ ESP-NOW ↔ ESP32 Bridge ↔ UART ↔ STM32F407.

STM32F407 retains final authority over motion permission and motor control.

**Protocol:** Bidirectional Grant/Epoch, Task 01 Revision 2.

## 2. Hardware Status

### Available and confirmed

- 1 STM32F407VET6 board (STM32_F4VE).
- 2 ESP32 boards.
- ST-LINK/V2 debugger.
- Ubuntu 26.04 development environment.
- STM32CubeIDE and STM32CubeMX installed.

### Not yet available or not confirmed

- 2 GA12-N20 motors with encoders: not yet confirmed purchased or received.
- Motor driver, power supply and independent emergency-stop circuit: final configuration not confirmed.
- Independent measuring wheel and its sensor: not confirmed.
- Front/rear obstacle sensors: not confirmed.

## 3. Milestone Progress

| Milestone | Status | Evidence |
|---|---|---|
| Task 01 — Architecture and Protocol | DRAFT Reviewed | Revision 2 specifications and test plan |
| M1 — Protocol Core | HOST VERIFIED | 17 host tests PASS, CRC/COBS/codec/parser |
| M2 — Grant/Epoch and Safety FSM | HOST VERIFIED | 24 host tests PASS |
| M3.1 — STM32 Target Integration | HARDWARE VERIFIED | Build, flash, LED PA5, debugger safe-state inspection and reset |
| M3.2A — USART2 Configuration | BUILD VERIFIED | CubeMX configuration and STM32 build |
| M3.2B — USART2 Adapter | HARDWARE LOOPBACK VERIFIED | Six valid protocol frames verified on STM32 |
| M3.2C — UART Fault/Recovery | HARDWARE VERIFIED | 13/13 fault tests PASS; peripheral ORE confirmed |
| M3.3A — RNG & Runtime Foundation | HARDWARE FUNCTIONAL VERIFIED | 4/4 startup tests PASS; UART loopback and CRC regression PASS |
| M3.3B — Grant Scheduler & UART Integration | SAFE-START HARDWARE VERIFIED / GRANT-LINK HOST VERIFIED | STM32 no-Bridge test PASS; no unauthorized GRANT or motion |
| M3.3C — Atomic Safety Commit | SOURCE/HOST VERIFIED + SAFE-START HARDWARE VERIFIED | 27 atomic RX host tests PASS; STM32 runtime safe-start PASS with PA2–PA3 loopback, no unauthorized motion |
| M4 — ESP32 Bridge | NOT STARTED | Firmware based on Revision 2 pending |
| M5 — ESP32 Hand | NOT STARTED | Firmware based on Revision 2 pending |
| M6 — Three-board Integration | NOT STARTED | Communication and safety verification pending |

## 4. Verified Results

### Baseline

- All three boards previously built and flashed experimental firmware.
- STM32F407VET6 HelloWorld LED project built, flashed and ran successfully on Ubuntu.

### M1 and M2 — Host

- M1: 17 tests PASS.
- M2: 24 tests PASS.
- Host sanitizer tests completed successfully in the tested cases.
- No claim of hardware verification for the complete Grant/Epoch runtime.

### M3.1 — STM32 Hardware

- STM32 project successfully built and flashed.
- PA5 LED continues blinking.
- Verified safe-state variables through STM32CubeIDE debugger.
- Reset test confirmed firmware restarts with safe logical outputs.
- Safety state: `SF_FAULT_LATCHED`.
- Reason: `SAFE_RNG`.
- Epoch: 0.
- Motion enable: 0.
- Left/right setpoints: 0.

### M3.2B — USART2 Hardware Loopback

**Configuration:**

- Peripheral: USART2.
- TX: PA2, AF7.
- RX: PA3, AF7.
- Baud rate: 115200, 8N1.
- Hardware test wiring: PA2 directly connected to PA3.

**User-confirmed debugger results:**

| Measurement | Result |
|---|---|
| Loopback state | `LB_PASS` |
| Loopback error | 0 |
| Verified frames | 6 |
| Verification mask | `0x3F` |
| UART TX START / TC | 6 / 6 |
| UART RX bytes | 173 |
| UART RX valid packets | 6 |
| UART RX rejected | 0 |
| HAL errors / TX failures | 0 / 0 |

Safety FSM remained unarmed with Mock Motor disabled.

These results verify normal UART loopback on STM32 hardware. They do not verify communication with ESP32 or worst-case fault timing.

### M3.2C — USART2 Fault Handling & Recovery

**Verification date:** 12/11/2026

**Status:** HARDWARE VERIFIED — Defined fault-injection scenarios.

**Hardware:** STM32F407VET6, USART2 PA2 ↔ PA3 loopback.

**User-confirmed results:**
- 13/13 fault-injection scenarios PASS.
- CRC, COBS, length and schema rejection PASS.
- Truncated frame and missing delimiter recovery PASS.
- RX ring overflow and stream fault recovery PASS.
- TX START failure, timeout and active abort PASS.
- Repeated recovery (8 cycles) PASS.
- Peripheral UART ORE test PASS.
- `delta.hal_errors >= 1`.
- `delta.last_hal_error & 0x8 != 0`.
- UART returned to ready/online/idle state.
- No observed safety invariant violations.

**Limitations:**
- Worst-case interrupt latency and PRIMASK duration not measured.
- Stack watermark not measured.
- RX atomic motion-commit gate not yet integrated.
- STM32 ↔ ESP32 UART not yet tested.
- No real motor or encoder connected.

### M3.3A — Hardware Verification

**Verification status:** HARDWARE FUNCTIONAL VERIFIED.

- STM32F407VET6 runtime firmware, mode 0.
- Hardware RNG initialized successfully.
- Epoch generated successfully and nonzero.
- Four startup runs generated four different epochs.
- No missed deadlines or time faults in those four runs.
- Safety remained unarmed; motor output and setpoints stayed zero.
- UART diagnostic regression: normal loopback PASS.
- UART diagnostic regression: CRC fault handling PASS.
- Runtime mode restored successfully.

**Known limitations:**
- Earlier firmware runs observed a 7 ms Safety interval and a latched deadline fault.
- Root cause of intermittent deadline delay not yet established.
- Worst-case timing, interrupt masking latency and stack watermark not verified.
- Grant Scheduler, RX atomic commit and ESP32 communication not yet integrated.

### M3.3B — STM32 Safe-Start Verification

**Status:** SAFE-START HARDWARE VERIFIED / GRANT-LINK HOST VERIFIED.

**Verified on STM32F407VET6:**
- Runtime mode 0.
- Hardware RNG generated a valid nonzero epoch.
- Safety FSM remained `SF_FAULT_LATCHED`.
- Fault mask remained `SF_FAULT_TRANSPORT | SF_FAULT_GUARD`.
- No Bridge HELLO was received.
- No Grant was offered or transmitted.
- Motor enable and both setpoints remained zero.
- No timing faults observed in the test.

**Not yet verified:**
- PROBE Grant transmitted after a real Bridge HELLO.
- GRANT/REPORT exchange with ESP32.
- End-to-end STOP, timeout and re-arm.
- Worst-case Safety deadline and stack watermark.
- RX atomic motion commit gate.

### M3.3C — Atomic RX Safety Commit & Hardware Safe-Start Verification

**Verification date:** 13/11/2026

**Status:** SOURCE/HOST VERIFIED + SAFE-START HARDWARE VERIFIED.

**Hardware:** STM32F407VET6, USART2 PA2/PA3, no ESP32 peer or motor connected.

**Firmware:** M3.3C Runtime Debug, `STM32_UART_DIAGNOSTIC_MODE=0`, build tag `M3.3C_ATOMIC_INHIBIT_V1`.

**Source/host verification:**
- Atomic RX commit integration implemented using M2 prepare/validate/publish/finish and UART commit gate.
- Safety state preparation is performed outside the interrupt-masked critical section.
- Commit validation checks RX integrity, generation, pending events and timing.
- Internal Safety FSM decisions remain separate from the physical motor-output inhibit.
- M1: 17 host tests PASS.
- M2: 24 host tests PASS.
- M3.1: 5 host tests PASS.
- USART2 and runtime regression tests PASS.
- Grant Link: 18 tests, 36,873 checks PASS.
- Atomic RX: 27 tests, 9,484 checks PASS.
- ASan/UBSan host tests PASS.
- STM32 Runtime/Diagnostic Debug and Release builds PASS according to Codex build report.

**Hardware test A — USART2 RX disconnected:**
- PA2 and PA3 not connected.
- UART HAL error callbacks: 50.
- UART HAL errors: 50.
- Last HAL error: 4 (`HAL_UART_ERROR_FE`).
- UART recoveries: 25.
- RX bytes: 0.
- Commit attempts: 8.
- Commit accepted: 4.
- Commit rejected: 4.
- Last commit reason: `RC_ACCEPTED`.
- No Bridge HELLO or unauthorized Grant observed.
- Safety remained fault-latched and motor outputs remained inhibited.

**Hardware test B — PA2–PA3 loopback:**
- PA2 TX connected directly to PA3 RX on the STM32 board.
- No ESP32 or motor connected.
- UART HAL error callbacks: 0.
- UART HAL errors: 0.
- Last HAL error: 0.
- UART recoveries: 0.
- RX bytes: 0.
- Commit attempts: 0.
- Commit accepted: 0.
- Bridge HELLO received: 0.
- Grant offers: 0.
- Safety state: `SF_FAULT_LATCHED`.
- Active fault mask: 36 (`SF_FAULT_TRANSPORT | SF_FAULT_GUARD`).
- Motor enabled: 0.
- Motor output inhibited: 1.
- Missed Safety deadlines: 0.
- Time faults: 0.

**Assessment:**
- STM32 safe-start invariants PASS.
- No unauthorized Grant or motion observed.
- The disappearance of UART framing errors after connecting PA2–PA3 strongly supports the hypothesis that the disconnected RX line caused the earlier errors.
- The earlier eight commit attempts did not demonstrate unauthorized motion or an atomic-commit failure.
- The exact source of every earlier commit attempt was not independently reconstructed.
- PA2–PA3 loopback is a diagnostic setup, not actual STM32–ESP32 communication.

**Remaining limitations:**
- Positive atomic commit with real ESP32 REPORT not yet verified on hardware.
- STOP, timeout, replay, fault and recovery across real peer communication not yet verified.
- ARM critical-section worst-case execution time and IRQ latency not measured.
- Runtime stack watermark not measured.
- Previously observed intermittent 7 ms Safety interval remains without a confirmed root cause.
- No motor, encoder or physical motion test performed.

## 5. Not Yet Verified

- STM32 ↔ ESP32 Bridge UART communication.
- ESP-NOW communication between the two ESP32 boards.
- Full bidirectional Grant/Epoch behavior across three boards.
- Worst-case UART interrupt latency, PRIMASK duration and critical-section timing on hardware.
- Positive RX atomic commit with a real ESP32 peer.
- ARM/re-arm, STOP, timeout and fault recovery across physical communication links.
- Physical motor PWM, encoder feedback and PI control.
- Odometry, commanded distances and 90-degree turns.
- Independent measuring-wheel mismatch detection.
- Front/rear obstacle monitoring.
- Vietnamese voice recognition, command confirmation and PC integration.
- Final integration, measurement and acceptance testing.

## 6. Technical Decisions

### Confirmed

- STM32F407VET6 is the central controller.
- Two ESP32 boards provide gesture-side and bridge-side communication.
- Bidirectional Grant/Epoch architecture selected.
- M1/M2 portable C libraries reused across firmware targets.
- USART2 PA2/PA3 selected and verified through STM32 loopback.
- Motor output remains disabled during current UART tests.

### Provisional / Awaiting Verification

- Timing thresholds: GRANT 20/80 ms, armed freshness 200 ms, Safety target 5 ms.
- UART gap, TX-drain and RX-backlog thresholds.
- USART2 interrupt priority and final pin-resource allocation.
- Hardware emergency-stop/interlock implementation.
- Motor driver suitability and encoder wiring.
- Mission commands, PC command acknowledgements and safety arbitration.

## 7. Next Task

M4 — ESP32 Bridge UART Bring-up & Protocol Integration.

Primary objectives:

Configure ESP32 Bridge firmware and UART communication with STM32F407.

Implement real Bridge HELLO exchange.

Verify STM32 PROBE Grant transmission after valid Bridge HELLO.

Implement safe Grant reception and REPORT handling according to the confirmed M1/M2 protocol.

Verify UART communication timeout, reset and recovery across physical boards.

Preserve STM32 as the final authority for motion permission.

Keep physical motor outputs inhibited during initial integration.

Hardware available:

1 STM32F407VET6 board.

2 ESP32 boards.

No motor/encoder hardware confirmed available.

Required verification:

ESP32 Bridge firmware build and flash.

ESP32 ↔ STM32 UART physical communication.

Valid protocol frames and transaction diagnostics.

Grant/Epoch matching and freshness checks.

Safe behavior under disconnect, timeout and peer reset.

No unauthorized motion or automatic re-arm.

Pending from M3.3:

Positive atomic commit verification with real peer traffic.

Worst-case Safety deadline, critical-section duration and IRQ latency measurement.

Stack watermark measurement.

Root-cause investigation of the earlier intermittent 7 ms Safety interval.

Next integration stages:

M5 — ESP32 Hand and ESP-NOW communication.

M6 — Three-board Grant/Epoch integration and safety verification.

Do not claim end-to-end communication or physical motor control until verified on real hardware.
## 8. Evidence Rules

- BUILD VERIFIED means successfully compiled for the actual target.
- HARDWARE VERIFIED requires observed behavior on physical hardware.
- HOST VERIFIED does not imply integration success.
- No motor or ESP-NOW tests are considered complete without actual evidence.
- Update milestone status only after verification and retain relevant logs or debugger records.