**16December PC development CLOSED:** actual microphone alias validation passed;
App exit2 was operator Ctrl+C, no spontaneous worker failure. Current local
checkpoint demo-voice-pc-offline-v1 and recoverable dependency/evidence archive
preserve the frozen PC implementation. [PC closure](B_LITE_VOICE_PC_OFFLINE_CLOSEOUT.md),
[current RF4 VM-OFF A/B/C procedure](B_LITE_VOICE_CHECKPOINT_VM_OFF_RUNBOOK.md).
This supersedes old PC hashes, extra offline recognition campaigns and historical
firmware/readback instructions below. Reuse current RF4 identity; no new
build/flash/reset/readback. Powered/physical acceptance remains separately gated.

# VOICE laptop-only closeout — 14/12/2026

**15December superseding integration decision:** HAND workstream closed with
operator-observed physical function/incomplete instrumented acceptance/limited
communication reliability. No HAND zero-incident gate for Voice preparation.
Current artifacts are RF4 Hand772608/Bridge811344/STM Option C38092, exact final
manifest `HAND_INTERACTIVE_V2/two_stage_20261215_01/final_manifest.json`.
[Offline current-artifact compatibility](evidence/B_LITE/M9_2_VOICE/rf4_integration_preparation_20261215_01/verification.json)
matches Bridge Voice build sources and159 STM sources; pure PC/codec checks PASS,
no hardware/network/microphone or rebuild. Historical source/host results below
are retained; their earlier deployment identities are not next-session commands.
Use [updated exact staged operator runbook](B_LITE_VOICE_PHYSICAL_INTEGRATION_RUNBOOK.md).
Powered Voice still needs its own gate + separate approval; VM stays OFF now.

**PC software/focused host + simulated integration PASS. Real microphone NOT RUN;
physical hardware NOT ACCESSED.** Operator requested laptop software work while
HAND awaits hardware; this supersedes “Voice deferred” only for software, not
the independent HAND stability/powered-admission gate. No target build, flash,
board reset, commit, push or change to shared firmware.

[Verification and timings](evidence/B_LITE/M9_2_VOICE/laptop_20261214_01/verification.json),
[microphone/laptop commands](B_LITE_VOICE_LAPTOP_RUNBOOK.md),
[single physical integration runbook](B_LITE_VOICE_PHYSICAL_INTEGRATION_RUNBOOK.md).

## Actual recovered state

Inspected `/home/kietnt/Projects/graduation-thesis-voice` and this main repository,
including existing uncommitted work. Reused M9.2 device_session/UDPv2, strict English
grammar, explicit10s `/confirm ID`, persistent app and existing test fixtures.
Offline dependencies present: whisper.cpp v1.8.2 revision
`4979e04f5dcaccb36057e059bbaed8a2f5288315`, tiny.en SHA256
`921e4cf8686fdd993dcd081a5da5b6c365bfde1162e72b08d75ac75289920b1f`;
local CLI executes `--help`. No download/rebuild/model swap, no new recognition
accuracy claim. Earlier real-CPU synthetic Stop success/Forward rejection is
retained in [interactive closeout](B_LITE_FINAL_INTERACTIVE_DEMO_CLOSEOUT.md),
and is not actual human-microphone acceptance.

| Function | Current result / practical limit |
|---|---|
| Persistent microphone + offline English ASR | Capture and ASR in separate processes; software path tested; actual mic deferred by operator |
| Commands/normalization | FORWARD/BACKWARD, TURN_LEFT/RIGHT90, STOP; whole utterance validation, F/B no distance; parser/audio tests PASS |
| Confirmation/cancel/timeout | Single-use fresh ID/10s, no automatic START; `/cancel` restrictive STOP; targeted pending-invalid bug corrected below |
| STOP | Worker serial mailbox before result queue; keyboard/EOF/quit bypass queue; checks between ARM/START/KEEP; spoken recognition quality/physical STOP remain unverified |
| Heartbeat/session | One owner, PC KEEP50ms independent of inference/ACK; ARM500ms, timestamp300ms source contract; existing production adapter reused |
| Stale/duplicate/background | Original capture-time/sequence/age barriers retained; old IDs/results cannot replay. Ambient speech may produce false transcripts/PENDING; only explicit confirm may START |
| Failure/shutdown | Worker death/timeout/capture lease/logging backpressure cease renewal/restrict; no worker auto restart; actual app process exit tested on loopback |
| Mode selection | Operator Bridge USB mode command, STM32 actual MODE_RESULT; `/pause` STOP before HAND, `/resume` fresh speech only; no fault clear |
| Logging | Existing bounded nonblocking reporter + transport traces; now logs rejection reason and local clip-to-owner timing |

Actual hardware history is narrower than full acceptance: Bridge806384-byte UDPv2
image was MAC/flash/full-readback verified; VM-disconnected source-loss STOP282ms
with47.512s safe tail is CLOSED. Operator observed **both wheels moving under
text-based Voice FORWARD**, A slightly slower. The attempt ended at existing
Monitor startup440ms, so FORWARD18/explicit powered STOP remained INCOMPLETE.
See [hardware review](B_LITE_M9_2_VOICE_SESSION_HARDWARE_REVIEW.md). Subsequent
startup-assist efficacy, real microphone→motion, physical90°, powered loss/reset/
cross-source, ground/standalone/full B2 and MOTOR-STARTUP-01 remain OPEN. Do not
reinterpret old FAIL/INTERRUPTED or repeat the accepted source-loss batch.

## Concrete PC correction

Symptom → reproduction: “Forward” PENDING followed by a fresh ambiguous/unsupported
utterance left the old Forward confirmable. A new regression failed on the original
app for five phrases, including “Forward and backward”/negative/distance/empty.
The exception path returned before cancelling Session pending.

Correction: validate original audio freshness first; fresh invalid transcripts
retire any pending command and log `REJECTED_TRANSCRIPT`. Stale invalid audio
cannot cancel a newer command. Active movement is not replaced by an invalid
utterance. STOP priority remains the worker mailbox; command vocabulary, transport,
confirmation/deadlines and firmware are unchanged. Transcript logging adds
`result_age_s` and `capture_to_owner_s`, not a physical STOP latency claim.

Files changed in Voice repository:

- `tools/voice/voice_control/interactive.py`: correction and local timing logs.
- `tools/voice/tests/test_interactive.py`: four regressions, 27→31 tests.
- `PROJECT_STATUS.md` and `tools/voice/docs/B_LITE_DEVICE.md`: current software
  scope, deployed Bridge status, links; historical records retained below updates.

Files added/changed in main repository:

- `tools/voice_laptop_bridge.py`: **loopback-only**, production C fixture adapter
  for the real app; bounded peer map and teardown STOP. Old Fake Bridge v1 retained.
- `tests/icr_lite/Makefile.voice_laptop`: isolated host fixtures with current
  HAND V2/HAND30 flags and0/1 output profiles; root Makefile/candidate untouched.
- `tests/icr_lite/test_voice_session.py`: optional fixture-directory env selection;
  original test defaults retained.
- `tests/icr_lite/voice_session_fixture.c`: test-only encoder hold injection to
  exercise the real Monitor startup fault; normal test behavior unchanged.
- `tests/icr_lite/test_voice_laptop.py`:9 focused current-candidate app cases.
- `tests/icr_lite/test_voice_laptop_process.py`:2 full app subprocess/real UDP
  tests, scripted PCM and ASR, no microphone/board.
- This closeout, laptop runbook, physical runbook, evidence namespace and
  `PROJECT_STATUS.md`: results, exact operator commands and remaining gates.

## Focused verification

| Gate | Result / log in `laptop_20261214_01/` |
|---|---|
| Installed real Voice repo PC suite | **114 PASS**, `pc_all_loopback.log` (31 interactive +83 retained) |
| Production Bridge C + actual STM32 UART/Motion/Monitor/PI with fake HAL/time/network | **48 PASS**, `platform_verified.log` (33 retained +6 interactive +9 new) |
| ASan/UBSan/float-cast-overflow, current candidate flags | **16 native executions PASS**, both profiles, `host_build_sanitize_final.log` |
| Actual app processes + real OS UDP loopback | **2 PASS**, `process_final.log`, raw `process_final/*.jsonl`; PCM/ASR scripted |
| Manifest/all associated artifact hashes | **PASS**, `candidate_local_hashes.log`; helper `--verify-local` only |
| Source/candidate preservation | 6918 protected inventoried files unchanged/missing0; `before.json` + `verification.json` |

The current-candidate suite verifies source exclusion, session/mode/nonce handling,
ACK loss, stale/duplicate/reordered messages, heartbeat/source loss/recovery with no
automatic restart,4s expiry, turn target completion, stationary rejection followed
by fresh confirmation, genuine Monitor fault retained after `/resume`, active
shutdown, STOP during ARM/START and worker failure. All peripheral/motor/encoder
observations in these tests are **simulated**, not hardware PASS.

Process test kept22 KEEP across the active interval including background blocking ASR: intervals
**52.134–54.930ms**, mean53.130ms. Scripted delay350ms, measured ASR includes
subprocess/polling overhead. These are measured laptop scheduling results from
this run, not a hard real-time bound or real-mic accuracy result.

Preserved unsuccessful attempts: original defect reproduction; sandbox denied
UDP socket creation (rerun with local-socket permission PASS); first process test
started fake PCM across post-START preroll barrier and correctly discarded it
(test timing corrected); stationary test initially expected the wrong rejection
text (actual `CENTRAL_REJECTED`, assertion corrected). Raw failures remain intact,
no product deadline/guard relaxation was used to make tests pass.

## Firmware compatibility and preserved candidates

**No shared firmware defect found by this audit/focused tests.** Source inspection:
`icr_lite.c::icr_voice_receive()` retains source/session/beacon/sequence and central
stationary gates. V2 hand_pause/complete logic is source-specific; global revoke,
STOP, mode/fault/communication paths still retire Voice authority. `icr_motion.c`
selects HAND30 only for HAND; Voice gets4000ms, turn90 backend and genuine fault
priority. Snapshot88/wire3/UDPv2 unchanged. New classifier thresholds/Neutral40ms
do not process VOICE input. Startup assist remains A/Voice FORWARD only.

Host fixtures compile **current sources** with `ICR_LITE=1`,
`ICR_HAND_INTERACTIVE_V2=1`, `B2_HAND_DEMO_MS=30000`, both `B2_ALLOW_VM=0/1`.
They are native host `.so`/test binaries; the candidate ELF/BIN/map were not built.
Physical boot/RF/Wi-Fi/UART/electrical timing remains outside this finding.

Exact manifest retained:
`docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/responsiveness_20261214_01/final_manifest.json`.

- STM32 **37524 bytes**, SHA256
  `9d837730976eb2b1811d55a09e2c9363eae595326f5f3d84b520af6f4d4434d5`.
- Hand **771360 bytes**, SHA256
  `f1e94cb976588b08188a392d691f50120a624ac1af8d70a4261da920e383b838`.
- Retained Bridge **806384 bytes**, SHA256
  `c8ba16ba2745a44c7de726d1eb5151787fd882c229d00c41712599c8447872ba`.

HAND responsiveness still **NOT FLASHED/hardware-unverified**; previous deployed
V2 hardware evidence is separate. Keep V1/V2/raw/archive/tag and all runbooks.
Operator can next run the [laptop micro procedure](B_LITE_VOICE_LAPTOP_RUNBOOK.md)
at a suitable location, then the [physical runbook](B_LITE_VOICE_PHYSICAL_INTEGRATION_RUNBOOK.md)
after HAND gates. Real microphone results/accuracy/latency are **NOT RUN**, because
the operator chose “prepare commands; I will run the microphone later”.
