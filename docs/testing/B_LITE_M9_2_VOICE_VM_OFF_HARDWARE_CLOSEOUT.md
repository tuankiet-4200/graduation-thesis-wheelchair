# M9.2 Voice VM-OFF — scoped hardware closeout, 13 December 2026

**Subsequent powered result:** profile2 is now deployed; the first admitted Voice
attempt enabled STBY/PWM/PI briefly, then expired at205ms. VM-OFF acceptance below
is retained; no powered motion PASS. Skip historical reflash/retest instructions;
use [the current diagnosis/PC-only next step](B_LITE_M9_2_POWERED_VOICE_EARLY_REVOKE_REVIEW.md).


## Latest remaining-batch closeout — scoped VM-OFF Hardware PASS

The six-step batch is complete and verified offline. **Voice freshness revocation,
fresh confirmed intent, active logical Voice STOP before expiry, OFF/HAND source
exclusion, idle Voice STOP under HAND, and return to VOICE/no restart PASS within
the recorded VM-OFF scope.** The earlier FORWARD STOP/expiry ambiguity remains in
its original capture; the distinct BACKWARD case below closes that remaining
logical-STOP gate. Do not repeat completed VM-OFF/Hand cases.

Operator may progress to **one existing first powered Voice bench trial**, using
[runbook section3](B_LITE_M9_2_VOICE_NEXT_SESSION_RUNBOOK.md),
subject to its exact-image, physical/source/cutoff and powered-profile baseline
conditions. This is scoped progression permission, not a powered PASS. The powered
image is still not deployed in reviewed evidence. Codex has performed no hardware
operation, build, regression rerun, source/helper modification, commit or push.

### Evidence identity, timing and preserved interruption

Latest corresponding capture: `hardware/m9_2_voice/remaining_vmoff/capture_3zte9zmb`;
840 snapshots /1682 recorded CLI calls all exit0, exact35384-byte VM-OFF readback
SHA `5defbb5972d0d079523328e83be5ac5b53e2d99da33a602f8f56812325efa582`.
Snapshotv3/88 words/profile1; host interval21:50:05.295850–21:52:27.614956
Asia/Bangkok on13December (raw UTC14:50:05–14:52:27). Current software02 manifest
and deployed Bridge/Hand identities remain unchanged.

All4833 originals /19,409,041 bytes were hashed, including unchanged3142 originals
from the preceding review. Original capture status remains **`FAIL/INTERRUPTED: `**;
operator confirms Ctrl+C after all six steps. Separate addendum records
OPERATOR_INTERRUPTION_AFTER_COMPLETED_BATCH, not firmware failure. No raw file,
manifest status, failure or earlier receipt was rewritten.

[Batch verification](evidence/B_LITE/M9_2_VOICE/hardware_review_20261213_02/verification.json),
[original inventory](evidence/B_LITE/M9_2_VOICE/hardware_review_20261213_02/original_inventory.json),
[operator addendum](evidence/B_LITE/M9_2_VOICE/hardware_review_20261213_02/operator_addendum.json).

### Exactly two new STARTs and distinct stopping causes

START/generation/backend request and ICR starts all progress **1→2→3**, only at
snapshot indices151 and235 (zero-based). Every snapshot output_inhibited1, STBY/
CCR0, hard/ICR/backend/first-fault0. UART errors28003, parser errors3 and overflow0
are unchanged; comm_hard0. All inactive samples have authority/intent/command/
drive/PI/duty/electrical/integral output0. No physical motor/encoder result is inferred.

| Case | Correlated evidence | Stop distinction / result |
|---|---|---|
| Voice silence | PC `voice_loss_20261213_215023.log`, session `c50babf24f6a49318a4ff7910ece2484`; central `35177809d6df2ecd`; ACCEPTED→REVOKED/AUTHORITY_REVOKED, active0/token empty | FORWARD+30/+30RPM, generation/request2, intent2; start_ms2649343. stop_ms2649476 = saved beacon2649316+160; STOP counter52→52 at first inhibition, comm_soft100→101. Expiry revokes without an initiating STOP; backend run133ms.82 idle samples span13.918s before a distinct confirmed intent; no auto-restart |
| Fresh Voice STOP | PC `backward_fresh_stop_2_20261213_215038.log`, new session `23a4b6e4a236415ca808762fd3582a53`; central `35177809d6df2ece`; ACCEPTED→CONTINUING→CONTINUING→STOPPED | BACKWARD−30/−30RPM, generation/request3, intent2 in the new context; start_ms2663736. STOP at2663900, **40ms before** saved beacon2663780+160=2663940 and136ms before receive2663836+200=2664036. STOP counter53→55, final sequence4/two additional refreshes. Thus the logical stop precedes both freshness bounds; no fault preemption recorded |

BACKWARD first inhibited snapshot is2663962, **22ms after** the subsequently
retained source deadline. Its comm_soft101→102 does not move the recorded stop
back to expiry: stop_ms2663900 is earlier. STOP can save the original proof and
its later expiry can still increment that counter while already inhibited.
There is no separate first-communication-cause timestamp in snapshotv3; use the
actual stop/proof bounds plus matched ACK/counters, not the counter delta alone.
40ms is firmware-tick headroom, **not physical STOP latency**. Both short active
cases remain Monitor STARTUP; no powered/Monitor RUNNING result is awarded.

After BACKWARD,604 inhibited snapshots span103.389s with starts3. A fresh/new PC
session is observed for the second intent; reused request2/intent2 values belong
to distinct central contexts and backend generations, not replay of the old command.

### Selected-source refusal and no START during mode changes

One persistent console `console/batch_biy72dxy.log` has central outcomes10/state0
for requests1/2/3/4 selecting VOICE4→OFF0→HAND1→VOICE4. Host send timestamps align
with snapshot session changes; mode1 context matches loss START, final mode4
context `35177809d6df2ede` matches the final snapshots.

- OFF: `off_reject_20261213_215117.log` reports WRONG_MODE/OFF, active0;127 samples
  in the mode window retain starts3, no authority/intent/command.
- HAND: `hand_reject_20261213_215137.log` reports WRONG_MODE/HAND, active0;
  `hand_voice_stop_20261213_215150.log` separately returns central STOPPED/HAND,
  IDLE/active0/token empty without confirmation.215 HAND-window samples retain
  starts3 and no authority/intent/command. This STOP is **idle**, not active cross-source.
- Final VOICE:122 idle samples span20.897s, starts3/no replay. No extra START is
  hidden by the short active sampling: cumulative counters stay monotonic and end3.

Soft/resync totals100→114 /99→113 are retained. HAND-selected idle alone includes
comm_soft102→113, without a new UART/parser/overflow/hard fault. Do not claim a
stable-communication/root-cause closeout or reopen that historical investigation;
source availability incidents did not grant motion or create unexpected STARTs.

### Startup console anomaly, without a reset/root-cause claim

The13309-byte console log contains duplicated/truncated prefix fragments:45 ROM
banner-string occurrences,129 `entry 0x4008063c` occurrences and32 NUL bytes.
They are **string occurrences, not physical reset counts**; no complete `rst:0x...`
reason record survives in this file. Normal application readiness is logged once,
with Bridge boot ID `43d0bc00a5683f50`; all four mode outcomes follow that readiness,
and no later ROM-banner fragment occurs in the recorded suffix. The operator
kept the console open throughout. Acquisition/display/serial/boot causation is
unresolved; neither repeated physical resets nor a firmware root cause is established.
Preserve the raw log unchanged; no extra reset/reflash/capture campaign is required
for this scoped progression. Retain the wait≥5s/readiness and central mode ACK gate.

### Acceptance boundary and next action

**M9.2 VM-OFF adapter gate is closed within this scope.** Continue with the existing
single powered FORWARD trial only; no repeated VM-OFF rejection/loss/STOP or Hand
mapping campaign. Prepare A=powered SWD capture, B=persistent console and C=PC pulse
before switching home Wi-Fi→wheelchair-b-lite; return home once afterward for review.
One necessary STM32-only powered-profile deployment is an operator next-stage
step, never performed by this review. Bridge/Hand stay unchanged; no build needed.

Powered motion/physical STOP, active cross-source STOP, simultaneous-source active
competition/reset, microphone/ASR or active spoken STOP, physical90-degree accuracy,
continuous>4s, ground/standalone/full B2 and MOTOR-STARTUP-01 remain unaccepted/open.
Prior active Hand-loss stays PENDING/DEFERRED, separate from accepted Voice silence.

---

## Preserved first-FORWARD review (historical, preceding the completed batch)


**Scoped Hardware PASS: FORWARD admission, two KEEP renewals, central STOPPED ACK,
and inhibited ending, VM-OFF profile.** Independent active STOP as the first cause
is **NOT ISOLATED** from freshness expiry in this capture. No physical motor motion,
powered Voice, ASR accuracy or full safety acceptance follows. Do not repeat the
successful FORWARD case to reproduce evidence.

Offline review only: no firmware/helper change, build, test-suite rerun, hardware
access, flash, reset, commit or push. New report/inventory/addendum are separate
from originals. [Verification and metrics](evidence/B_LITE/M9_2_VOICE/hardware_review_20261213_01/verification.json),
[original hash inventory](evidence/B_LITE/M9_2_VOICE/hardware_review_20261213_01/original_inventory.json),
[operator addendum](evidence/B_LITE/M9_2_VOICE/hardware_review_20261213_01/operator_addendum.json).

## Deployed identities

Candidate remains `M9_2_VOICE/software_20261213_02/final_manifest.json`, SHA256
`b8ac59e04be69f3602d0d9ce90b5ffc43b00ff99262d319019ff258692cc9dd1`.
Its software manifest/verification receipts remain historical and unchanged;
this closeout supplies subsequent flash/hardware status.

| Component | Evidence / verification |
|---|---|
| STM32 VM-OFF | `hardware/m9_2_voice/deploy_stm32/flash_uyi0ar63`: FLASH/VERIFY/READBACK PASS; full35384-byte readback SHA `5defbb5972d0d079523328e83be5ac5b53e2d99da33a602f8f56812325efa582` |
| Bridge | `deploy_bridge/bridge_68or4rp2`: MAC `38:3e:51:cb:11:dc`,30 CLI calls exit0, bootloader/partition/app complete readbacks and all28 chunks verified; app823440 bytes SHA `f396d212db71dde63970daeee816ae1157f89790f3105e3b602af4bd00bf23dd` |
| Hand | Unchanged per operator; no access/reflash/retest. Retained Mount V2 identity from candidate manifest |
| STM32 powered | Built artifact only; not deployed/accepted in this update |

All3142 original files /13,202,465 bytes hashed;1518 snapshots across three captures
read. Every stored manifest file/log hash checked. An additional successful STM32
`flash_rtttd2x2` and all failed/incomplete deployment attempts remain indexed.
Operator reports USB reconnect resolved deployment failures. Existing ST-LINK USB
error/ESP timeout evidence is preserved; no unique physical USB root cause claimed.

## PC / central / backend correlation

Accepted PC log: `hardware/m9_2_voice/pc/forward_stop_20261213_212822.log`.
One session `2c83961bc23d44c7ba3c3b7910b405bc`, requests2/3/4/5 produce
ACCEPTED→CONTINUING→CONTINUING→STOPPED; active2 then0, final token empty/stateIDLE,
transportSTOPPED, no PC error. OPEN is not separately printed in this log.
Central token prefix `35177809d6df2ecb` agrees with console and active snapshots.

Capture: `hardware/m9_2_voice/capture/capture_4ekhq16r`:265 snapshots,532 recorded
CLI calls all exit0, full exact-image readback. Snapshotv3/88 words, profile1.
All samples output_inhibited1, STBY/CCR0, fault/first-fault/overflow0. UART/parser/
overflow counters have **zero delta** here; their nonzero historical counts remain.

| Tick | Verified transition |
|---:|---|
|1315293|IDLE, starts0; prior communication hold, no authority|
|1315412|FORWARD2, authorized1, intent2, generation/request/starts1, targets+30/+30RPM; backend start_ms1315410, PI enables2, Monitor STARTUP1|
|1315519|Same generation/start/targets; sequence4, refreshes2; software duty146/146 while physical STBY/CCR remain0|
|1315635|authorized/command/intent/drive/PI/duty/integral/electrical output0, STOPPING6, STOP counter20→21, central session+1; stop_ms1315614|
|1315880|Motion IDLE; stationary qualification regained|
|1338226|Last saved sample IDLE, starts1, refreshes2; no restart|

189 inhibited tail snapshots span22.591s. Two active samples and subsequent tail
suffice for this bounded VM-OFF adapter transaction; zero encoder motion is
expected and is not a motor/encoder performance result.116ms active→first-inhibit
sample spacing is **not** a measured STOP latency.

## STOP causality boundary

Last saved proof is receive1315504 /beacon1315454. Its unchanged160ms deadline is
**1315614**, exactly the backend stop_ms. `comm_soft99→100` in the first inhibited
sample confirms a source-expiry incident by then. A real central STOPPED ACK and
STOP counter progress prove STOP delivery/acknowledgement and no authority afterward;
they do not establish that this STOP preceded the deadline. No separate first-cause
record exists for these two communication events. This is neither a demonstrated
unsafe STOP failure nor an isolated active STOP priority PASS.

The existing200ms CLI check need not be changed to award the supported acceptance.
One different, freshly confirmed BACKWARD intent can resolve the remaining active
STOP distinction: two KEEP ACKs then immediate STOP while proof is fresh, within
VM-OFF startup budget. That is a targeted remaining check, not a FORWARD rerun.
No timeout/firmware adjustment, rapid operator reaction or encoder manipulation.

## Console readiness and interruption classification

`console/voice_delayed_fiv17uaw.log` contains Bridge boot/readiness, channel6
SoftAP192.168.4.1 and `MODE_RESULT request=1 outcome=10 selected=4 state=0
session=35177809d6df2ecb`. The operator waited5s after serial open before sending
`mode voice`; this succeeded. Earlier two console logs show the command before
boot/readiness, no MODE_RESULT, and a separate PC WRONG_MODE/HAND rejection. Record
a readiness workaround, not a confirmed firmware admission bug.

Boot banners occur in these serial sessions even though no manual reset sequence
was requested. Do not promise reset-free serial opening. Open one console VM OFF,
wait≥5s/readiness, require central ACK, and **keep it open across all mode changes**.
Do not reopen USB serial or use miniterm/esptool concurrently mid-capture.

Original capture status remains exactly `FAIL/INTERRUPTED: `. User confirms Ctrl+C
in Terminal A after Terminal B completed. Separate addendum classifies
OPERATOR_INTERRUPTED_CAPTURE_AFTER_COMPLETED_PC_TRANSACTION. This does not rewrite
the capture to an overall PASS; scoped transaction acceptance is independent.

Earlier idle captures (`44iu8yw6`, `ay1wrek3`) contain no START but retain UART-error
and soft/resync growth. Do not turn this short success into sustained link/reboot/
physical-cause acceptance or restart an old diagnostic campaign.

## Next scope

Use [the complete next-session instructions](B_LITE_M9_2_VOICE_NEXT_SESSION_RUNBOOK.md)
**before leaving home Wi-Fi**: one persistent USB console, one bounded SWD capture,
and one PC terminal for the grouped VM-OFF batch. Remaining essentials: controlled
Voice silence/revocation/no replay; fresh distinct intent with fresh-proof STOP;
OFF/HAND refusal of Voice and confirmation-free Voice STOP under HAND. Restore
VOICE at rest; no repeated Hand mapping/four-direction or successful FORWARD trial.

Then return home Wi-Fi once for offline review. A subsequent single powered Voice
bench session uses the already-built powered profile after its VM-OFF baseline,
secured unloaded fixture/source/cutoff gates, one bounded FORWARD intent and safe
ending. That profile change necessarily requires one STM32-only deployment, not
a rebuild or another Hand/Bridge flash. Commands are prepared conditionally, not
executed by Codex or admitted by the current VM-OFF acceptance alone.

Active Hand-loss/reconnect remains PENDING/DEFERRED. Simultaneous-source competition,
active mode-switch/reset safety, real turn completion, continuous>4s, active spoken
STOP, ground/standalone/full B2 and MOTOR-STARTUP-01 remain unaccepted/open within
their existing scopes. No planned check below is recorded as a PASS in advance.
