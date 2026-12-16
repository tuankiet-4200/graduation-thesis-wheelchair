# Remaining powered Voice V3 directions — proposal, not approved

Fresh session: `evidence/B_LITE/hardware/m9_2_voice/powered_remaining_directions_v3_20261216_01/`.
**Keep motor VM physically disconnected. New powered operator approval is required.**
C0 fails closed without an approval record for this exact session. The earlier
single-trial approval is consumed. No commands below were executed on hardware by
Codex. Full mock receipt is stored in this fresh directory; fake evidence only in
temporary directories. No execution/approval markers exist in the real proposal.

One campaign, one USB/source preflight, one actual VOICE ACK, one AP visit, one
manual VM ON/powered idle admission. Exactly **three planned STARTs**, in order:
Backward, Turn Left, Turn Right. Each separate persistent-mic app permits one
pending intent/one manual confirmation/one START; quit that app after its expected
ending. Fresh5s inhibited/settled admission before each stage. No new Forward trial,
HAND retest, generic baseline or repeated diagnostic campaign. Missing/unexpected
result ends the campaign; no restart, resume, auto-rearm, retry or fourth START.
The capture guard detects violations after sampling and cannot preclude a brief
central acceptance of an operator's prohibited second confirmation.

RF4 artifacts, indoor V3 commit854c032c/tag demo-voice-pc-indoor-v3 and62 sources,
Whisper binary/model, schemas, session helpers and configuration are hash pinned
in compatibility.json/session_file_hashes.json. Deployed firmware/runtime/VAD,
explicit confirmation10s, startup/ASR bounds, heartbeat50ms, UART120/160/200/queue20,
Monitor440ms and PWM160 remain unchanged. Voice motion cap remains4s; turn goal
remains90deg. No firmware rebuild/flash/reset/readback/rollback, no commit/push.

## Physical meaning and expected endings

Directions are **vehicle-normalized**, viewed from the seated rider position;
RIGHT/A and LEFT/B refer to vehicle sides. Electrical polarity/raw A count is not
vehicle direction. Existing output_begin maps A positive normalized direction to
electrical reverse, B positive to electrical forward; acquisition normalizes A.
Derived from retained differential_drive.c, icr_motion_hw.c and motion_controller.c.

| Stage | Voice utterance | RIGHT/A target | LEFT/B target | Physical observation / planned end |
|---|---|---:|---:|---|
| C3 | Go back | −30RPM | −30RPM | Both wheels reverse relative to Forward; say Stop immediately after rotation; actual spoken STOPPED before cap |
| C4 | Turn left | +30RPM | −30RPM | Right wheel forward, left reverse; wait for central encoder-derived COMPLETED90deg, then both off |
| C5 | Turn right | −30RPM | +30RPM | Right wheel reverse, left forward; wait for central encoder-derived COMPLETED90deg, then both off |

Turns use existing odometry completion, not a timer-based substitute. STOP or LIMIT
is not proof of turn completion; a turn reaching its4s bound/fault is a failed
stage and ends the campaign. Do not retry. Wheels are raised: encoder-derived90deg
completion does **not** prove a physical90deg ground turn, wheel calibration or slip.
No intentional wait for a limit on Backward. Persistent mic remains listening ACTIVE;
keyboard /stop and independent physical cutoff remain available in every stage.

## Budget logistics and abort — read before C0

Terminal A has one fixed **600s host evidence budget**, declared at capture start;
no live extension/retry. This replaces the previous single-trial300s logging budget
for this three-stage campaign only. It does not change any firmware/app motion or
safety deadline. Maximum3000 samples, same HOTPLUG reads/request-RAM handshake and
CLI5s timeout. Each app has a90s operator budget; a stage cannot start with less
than110s remaining. Insufficient time means disconnect/end, not renew the budget.
Capture budget expiry remains ABORT; it is never relabeled PASS.

Prepare all blocks while Home. Aim to finish C3–C5 promptly; each app gets one
recognition attempt, one explicit confirmation, expected ending, /quit,7s automatic
settling, then a single PASS/FAIL entry. Long descriptions are deferred until
**after C6 physical disconnection, A/B closure and return Home**. No long form before
C6. Normal budget is ample if following this sequence; no need to run extra captures.

Fixture secured, both wheels raised/unloaded, no rider, no ground travel, cables/
hands/clothing clear, spotter/cutoff ready. Retain reviewed wiring, fuse, polarity,
source and bench limits; if configuration changed/unknown, stop before power.
USB/logic can remain supplied when VM is disconnected. Start with VM physically
absent. No intentional board reset or manual fault clear.

**Any ABORT, fault, wrong direction, one-wheel failure, unexpected START, loss of
telemetry, app error or uncertain behavior: immediately cut and physically disconnect
motor VM.** Use `/stop` if possible; Ctrl+C PC if needed, close A/B, C7 Home and
offline review. Preserve first cause/raw/actual exits; do not run C6 to fabricate a
normal ending. No /resume, retry or further movement confirmation. A fallback STOP
or cutoff must keep its actual label. If a spoken Stop is not confirmed promptly
(about2s after speaking), keyboard /stop plus physical cutoff for continuing motion/
uncertainty; any abnormality calls for immediate cutoff without waiting. This
operator response guidance does not alter runtime deadlines.

## Complete copy-paste order — after separate approval is recorded

Run blocks separately; require the expected output before proceeding. Every block
sets the complete working directory; scripts set the Voice working directory,
demo.env, PYTHONPATH, model/executable and session path themselves. Do not source
another session's environment. Keep A/B running through C6.

**C0 — Terminal C, VM disconnected, Home Wi-Fi.** Metadata-only USB preflight checks
Bridge `pci-0000:00:14.0-usb-0:2:1.0-port0`→ttyUSB1, separate Hand usb0:4→ttyUSB0,
character-device status and fuser free; no serial open/remapping. Checks clean V3,
all hash pins, empty pc parent/absent markers, serial Python and ST CLI file.
ST-Link37FF71064E57343643E71443 is configured, not probed/reset/read back. Enter
PREPARED only for unchanged firmware/physical fixture/cutoff/VM disconnected.
Expected `SOURCE/USB PREFLIGHT PASS`; any failure stops, no automatic retry.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_remaining_directions_v3_20261216_01/terminal_c0.sh
```

**B — Terminal B, VM still disconnected.** Open once, readiness5s then one mode
request. Require `FRESH ACTUAL VOICE ACK PASS` and live heartbeat; leave open.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_remaining_directions_v3_20261216_01/terminal_b.sh
```

**A — Terminal A, VM still disconnected.** Start fixed600s capture; wait at least6s
fresh off/settled samples. Guard allows zero START before C3, then exactly one
additional START in each stage, correct command/targets/generation; max total3.
Any new hard/UART/parser/overflow, fault or invariant violation aborts.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_remaining_directions_v3_20261216_01/terminal_a.sh
```

**C1 — Terminal C, VM disconnected.** Fresh admission; connect wheelchair-b-lite
once, verify actual powersave off. Actual idle STOP must return STOPPED/VOICE/IDLE/
active0/empty token/exit0. Enter PASS only after verifying it.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_remaining_directions_v3_20261216_01/terminal_c1.sh
```

**C2 — Terminal C, manual VM connection only here.** At prompt, recheck secured
fixture/raised wheels/no rider/cutoff/source; manually connect VM once. No twitch/
motion allowed. Enter VM_ON, require `POWERED IDLE PASS` (at least3s live idle plus
existing admission). Failure: disconnect VM/end, no power cycle.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_remaining_directions_v3_20261216_01/terminal_c2_powered_idle.sh
```

**C3 — Terminal C, Backward only.** Wait READY, say **Go back once**. Require pending
BACKWARD; type the displayed `/confirm ID` exactly once within10s (new app normally
/confirm1; never pretype). Both wheels must reverse. **Say Stop immediately** after
rotation; require STOP confirmed/STOPPED and both physically stopped without LIMIT.
Then `/quit`, exit0. Script retains7s off telemetry and checks fresh settled5s and
one new START. Enter PASS once only if correct wheels/ending/no abnormality. Expected
`backward: stage review recorded`. Do not issue another command inside this app.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_remaining_directions_v3_20261216_01/terminal_c3_backward.sh
```

**C4 — Terminal C, Left only, after C3 PASS/settled.** Wait READY, say **Turn left
once**, require TURN_LEFT/90deg pending; confirm displayed ID once. Observe RIGHT/A
forward, LEFT/B reverse. Remain quiet while observing expected automatic central
COMPLETED and both stopped; do not wait beyond an abnormality/guard/fault. Keyboard
STOP/cutoff are always available but make this intended completion test incomplete.
Only after COMPLETED, `/quit`; require exit0/7s off/fresh settled5s/exact next START,
then PASS. Expected `left: stage review recorded`. Never send a second command.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_remaining_directions_v3_20261216_01/terminal_c4_left.sh
```

**C5 — Terminal C, Right only, after C4 PASS/settled.** Wait READY, say **Turn right
once**, require TURN_RIGHT/90deg pending; confirm displayed ID once. Observe
RIGHT/A reverse, LEFT/B forward. Require central COMPLETED/both stopped, then
`/quit`, exit0/7s off/fresh settled5s/exact third START, PASS. Expected
`right: stage review recorded`. No further movement command or confirmation.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_remaining_directions_v3_20261216_01/terminal_c5_right.sh
```

**C6 — Terminal C, immediately after C5.** No long notes. Script checks all three
PASS/settled artifacts and off tail. At `Settled output-off PASS`, **physically
disconnect motor VM now**, verify both stopped; enter VM_DISCONNECTED immediately.
Timestamp records operator acknowledgement, not an instrumented cutoff instant.
Keep3s post-disconnection telemetry; require `TAIL/DISCONNECTION RECORDED`.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_remaining_directions_v3_20261216_01/terminal_c6_disconnect.sh
```

**Close A with Ctrl+C, then B with Ctrl+C**, only after C6 normal completion. Raw
capture interruption is retained; operator_finished marker distinguishes planned
closure. Abnormal/budget closure remains ABORT regardless of later observations.

**C7 — Terminal C, VM remains disconnected.** Return to saved Home connection.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_remaining_directions_v3_20261216_01/terminal_c7_home.sh
```

**C8 — Terminal C, retrospective descriptions after A/B ended.** Record each actual
wheel direction, stopping cause (spoken/COMPLETED/fallback/expiry/cutoff), anomalies
and keyboard use. Do not invent times. Only for normal C6 ending; after an abort,
preserve an honest separate operator note instead of bypassing the normal guards.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_remaining_directions_v3_20261216_01/terminal_c8_observations.sh
```

**Offline inventory — Terminal C.** Works on saved files only, even after an abort;
no automatic hardware acceptance. Raw single-attempt inventory is exclusive.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_remaining_directions_v3_20261216_01/offline_review.sh
```

Review before further powered tests: verify hashes/raw pairs, exact three separate
confirmed intents/STARTs/generations, targets/output/encoder directions, active
Backward speech STOP vs quit, turn central COMPLETED vs STOP/LIMIT/fault, all stop
origins/proof-expiry timing/counters, each settled gate and final disconnection
acknowledgement/tail. Record partial outcomes honestly if an earlier stage fails;
do not finish remaining directions in this same campaign after an abort. No physical
ground-angle, loaded motion, reliability or full safety acceptance from raised wheels.

## Offline preparation verification

[Final full-sequence mock receipt](evidence/B_LITE/hardware/m9_2_voice/powered_remaining_directions_v3_20261216_01/mock_dry_run_release.json)
records C0→B→A→C1→C2→Backward→Left→Right→disconnection→A/B closure→Home→
observations→offline inventory. Serial, programmer CLI/decoder, Voice Popen,
Wi-Fi tools, physical power and operator input are simulated; sockets forbidden.
Fake ACTIVE rows for commands2/3/4 and exactly3 STARTs exercise the actual capture
and per-stage wrapper. No microphone/UDP/ST-Link/USB device is accessed by Codex.

Checks cover missing pc parent recreation, once-only guards for all four clients,
closed/stale capture refusal, missing/busy USB, pre-approval lock, unexpected idle
START, repeated/fourth START, wrong command/target/generation and new hard/UART/
parser/overflow counters. Final Bash, Python and embedded-heredoc syntax pass.
Original session's2,958 files are rehashed unchanged. The retained mock failures
are preparation defects, not hardware attempts: stale last ACTIVE sample after
child exit now requires a fresh post-client ACK within the original1s freshness
bound and OFF before settling; C6 syntax was corrected before delivery. Failed
mock records and earlier passing versions are preserved, never hardware verdicts.
The final receipt pins the exact executable/helper/configuration files delivered.
