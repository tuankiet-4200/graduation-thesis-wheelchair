**18December current scope overrides historical plan below:** use only simplified
F-01 session08 in the [seven-step runbook](M10_INDEPENDENT_VM_OFF_OPERATOR_RUNBOOK.md).
Held-source/bench Triple/directions are CLOSED. After F-01, only essential STOP,
loss-output inhibition/no-auto-restart and M10-XSTOP-ACK-01 characterization remain
before physical readiness/ground admission. Stationary mode switching only; old
active-transition/seven-stimulus campaign proposals are outside current scope.
IWDG/CPU-hang deferred with explicit limitations; physical sensors after basic
ground functionality. [Authoritative roadmap](M10_COMPLETION_PLAN.md).
All older preparation commands below are historical, not current instructions.

**F-01 current continuation:** session06 is ABORT due to the host18RPM expectation,
not operator sequence or a demonstrated firmware defect. Correct RF5 target is
+30/+30RPM. Monitor/K0 are still unverified.28 host tests/four launcher mocks PASS;
use only session07 in the [current runbook](M10_INDEPENDENT_VM_OFF_OPERATOR_RUNBOOK.md).
[Forensic review](M10_F01_TARGET_GUARD_REVIEW.md). Same deployed firmware/V3, no build.

**Held-source scope CLOSED:** session04 has scoped hardware PASS; do not rerun A.
Use [closeout](M10_HELD_SOURCE_HARDWARE_CLOSEOUT.md). Next is the independently
prepared simplified F-01 using the same deployed firmware, explicit manual START/
K0 and automatic physical proof. Only fresh f01_recovery_vmoff_20261218_07 is current;
all older numbered preparation commands below are historical. Other active/system
scopes below remain pending.

**Historical preparation note (superseded by closed session04):** held-source01 aborted during shared console initialization,
not a held-source result. Use ONLY session02 in the
[operator runbook](M10_INDEPENDENT_VM_OFF_OPERATOR_RUNBOOK.md), after reading the
[shared connection review](M10_SHARED_CONSOLE_CONNECTION_REVIEW.md). Physical cause/
effectiveness remains unproved; unchanged guards stop any persistent corruption.
Old session01 pins/reports remain historical; no firmware/redeploy/readback is needed.

**18December executable preparation completed:** use the [independent one-terminal
operator runbook](M10_INDEPENDENT_VM_OFF_OPERATOR_RUNBOOK.md) and
[final preparation review](M10_INDEPENDENT_PREPARATION_REVIEW.md). Both new sessions
pin current diagnostic Hand and retain all guards. Minimal F-01 uses console
recovery HAND and omits optional fault-Triple/UNKNOWN/QUERY checks below; no
stationary Triple retest. The old executable-preparation gate below is historical;
its identity adaptation/mock requirement is now completed for these two scopes.
Hardware execution/evidence review remains outstanding.

# M10 — shortest remaining independent VM-OFF tests

18 December2026. **Preparation for review, not hardware execution.** VM stays
physically disconnected. Stationary Triple Click both directions is closed by the
[functional closeout](M10_STATIONARY_TRIPLE_CLICK_CLOSEOUT.md). Keep Hand diagnostic
5b6f6d88/f463b1d8…, BridgeRF5/a66b6413…, STM32F-01/d839cf56…/OBSTACLE=0 and V3.
Reuse actual full-readback receipts; no build, reset, flash or redundant readback.
Do not rerun old consumed scripts or repin their ABORT/once files.

Use separate evidence/ABORT/one-attempt markers for each independently reviewed
scope. One console initialization/one serial owner, current paired telemetry,
explicit ACK correlation, strict first-abnormality handling, unchanged capture
budgets/deadlines and no retry. Reserve closing time. Final response must be the
literal `VM OFF`; preserve a failed response as failure rather than repair it.
No extra diagnostic framework or generic baseline is needed.

## 1. Held-source restriction — zero START, no microphone or UDP

Proposed scope `m10_held_source_vmoff_01`; keep separate from F-01.

1. Fresh actual VOICE ACK plus seven seconds of fault-free output-off/stationary
   telemetry. Hand starts released/calibrated Neutral.
2. With VOICE still selected, manually hold deadman and tilt to one valid
   direction. Require fresh readable Hand CONTROL_INPUT proving the held/raw
   button and valid directional classification; an operator HELD response alone
   is insufficient. Keep holding through the next mode request.
3. Operator explicitly authorizes one console HAND request. Require actual
   central HAND ACK/new epoch. Continue holding: current telemetry must show zero
   new START/generation/authorization/PWM throughout and for seven settled seconds.
   Save Hand raw/debounce/need-neutral states. Unexpected START aborts immediately.
4. Release and return Neutral, prove fresh release/Neutral and seven output-off
   seconds. Do not press again or request another movement. Close with VM OFF.

This checks held-source rejection at an idle source transition. It does not close
active source switching or prove fresh HAND motion authorization. Single/double/
long-hold negatives and pending `/pause` cancellation from session06 are reused;
no repetition of those or of Triple Click recognition is needed here.

## 2. F-01 restricted recovery — exactly one explicitly confirmed logical START

Proposed scope `m10_f01_vmoff_01`, independent of held-source success/failure.
Reuse existing `m10_rf5_operator.fault` guards and PC text transport; no new fault
injector, microphone or motion runtime is required.

1. Fresh VOICE ACK, current output-off/stationary admission, connectivity STOP
   while VOICE is selected, profile powersave disabled AND runtime power-save off.
   A connectivity abnormality ends this scope before START; do not proceed or retry.
2. Operator types `ONE MONITOR START VM OFF`, then manually `/confirm 1` for text
   Forward. Exactly one central ACCEPTED START is allowed. With VM disconnected,
   require the existing zero-feedback Monitor startup fault at440–460ms, expected
   Forward targets18000/18000 and first-origin8/stage4/reason1. Preserve PC exit2
   as EXPECTED_MONITOR_FAULT_STIMULUS, not a normal successful motion exit.
3. One deliberate Triple in FAULT verifies refusal/UNKNOWN, not the already
   accepted ordinary stationary toggle. Require actual gesture/request/result;
   no mode change or fault clear. Stop if eligibility rejects; no automatic retry.
4. Hold tilted; explicitly request restricted recovery HAND. Require actual HAND
   ACK while fault stays latched. One K0 must be rejected while held; no recovery
   count increment or output. Then release/Neutral, require fresh accepted released
   proof, and manually press K0 once. Exactly one recovery, preserved first cause,
   zero automatic restart and seven settled seconds are required.
5. One deliberate same-ID higher-attempt QUERY reconciles UNKNOWN to actual HAND;
   it must not toggle mode or start motion. Explicitly select VOICE after settling;
   operator types `ARM ONLY` for fresh authorization then STOP, with no second
   START. Close seven output-off seconds and VM OFF. No post-recovery movement.

This independently closes the selected Monitor recovery path if supported; it
must not be relabeled as hard-UART fault recovery or independent CPU-hang safety.
The current Hand diagnostic implementation already supports the same query and
STOP protocol; no new firmware is justified by existing evidence.

## 3. Remaining active arbitration and communication/STOP

Retain host-verified transition/stale/replay branches. Hardware gaps remain active
HAND→VOICE and VOICE→HAND revocation; active cross-source STOP both paths; RF/UDP/
UART loss/restoration and no automatic restart. Follow the existing
[M10 system matrix](M10_SYSTEM_VERIFICATION_MATRIX.md), using current identities.
Do not repeat direction or own-source spokenSTOP acceptance.

VM-OFF Monitor trips after440ms without encoders. Manual terminal switching cannot
reliably isolate these active stimuli before that deadline. Before each later
approved logical START, prepare a deterministic host trigger after actual ACCEPTED
and an independent bounded fallback, retaining Monitor and all runtime deadlines.
Only attribute STOP if the stimulus/cause precedes proof expiry, fallback and
Monitor. Cases not isolated are INCOMPLETE, not PASS. Use existing passive endpoint
UDP8765 payload capture only in these mandatory transport cases; corrected M10.1
recorder lifecycle must retain actual termination provenance.

Prioritize the open HAND UDP STOP acknowledgement case in this dedicated scope:
one direct STOP while HAND selected, no ARM/START, with timestamped passive UDP
and current central reports. Packet/request/response matching must distinguish
no reception, rejected/missing forwarding, central STOP with missing reply and PC
filtering; a150ms timeout alone does not prove a firmware STOP defect. No blind
retry, timeout increase or general RF campaign. Earlier feedback-silence root
cause also remains unresolved after subsequent successful turns.

## Executable preparation gate

The old `m10_rf5_simple`/`prepare_m10_rf5_resume` launcher is pinned to the original
HandRF5 application14c539cd…, not the now deployed diagnostic f463b1d8…. **Do not
execute its old prepared sessions.** Before the next operator run, adapt only the
fresh-session identity references to the seven current verified image files in
[closeout review](evidence/M10_TRIPLE_CLICK/stationary_closeout_20261218_01/actual_review.json),
reuse the reviewed console/capture/fault functions, and mock that selected
independent sequence plus its abort/cleanup. This is a host preparation dependency,
not a reason to reflash boards, repeat Triple Click, or relax safety gates. No new
executable hardware session has been represented as ready by this document.

Sensor-dependent obstacle acquisition/STOP remains deferred; no deployed obstacle
protection. IWDG/CPU-hang scope requires the separate reviewed correction or honest
fault-model limitation. Power/mechanical readiness, external ground angle/distance/
stop measurements and final thesis evidence remain mandatory; broad optimization
of VAD/Whisper/PI/radio is optional and outside this path.
