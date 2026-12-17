**18December current disposition:** RF5 Bridge/STM32F-01 are deployed/full-readback
verified; Hand diagnostic5b6f6d88/f463b1d8…475ee56 is the current verified image.
Stationary Triple Click both directions is functionally closed; latest HAND→VOICE
full7s settled gate PASS, original campaigns ABORT retained. Session06 pending
pause/single/double/hold scopes remain independently accepted. F-01 hardware
recovery, held-source/active arbitration and communication/STOP gaps remain open.
Use [current closeout](M10_STATIONARY_TRIPLE_CLICK_CLOSEOUT.md) and
[independent remaining test scopes](M10_REMAINING_INDEPENDENT_VM_OFF_PLAN.md).
Older RF4/unbuilt/not-deployed identity and execution notes below are historical;
do not execute those old sessions against the current Hand image.

Current17December preparation update: F-01 commit eee3941d is software-verified,
not deployed. Approved Triple Click is now an uncommitted paired RF5 candidate.
Use the [combined candidate/VM-OFF plan](M10_TRIPLE_CLICK_VM_OFF_PLAN.md) to consolidate
its button/idle cases and F-01 recovery after separately reviewed build/deployment.
The original RF4-pinned plan below is retained for historical/source evidence and
its missing active case definitions; do not execute it against an unpinned RF5
candidate or treat old38092 as corrected. No hardware execution approved here.

# M10 remaining system verification — consolidated operator plan

17December2026 · **FOR REVIEW / NOT EXECUTION APPROVAL.** No hardware commands
have been run. Keep VM physically disconnected. Do not run old consumed session
scripts/once markers or build/flash the obstacle candidate. Actual executable A/B/C
preparation and full mocks are required before a later separately approved session;
this document defines the smallest missing cases and their acceptance boundaries.

[Evidence matrix](M10_SYSTEM_VERIFICATION_MATRIX.md) identifies what is already
closed. [F-01 Voice fault recovery](M10_VOICE_FAULT_RECOVERY_PROPOSAL.md) is repaired by an unbuilt/undeployed host-verified candidate. The deployed image
still has the defect: implementation review and a separately approved corrected
central build/deployment remain gates for intentional Voice hard-fault tests and
further powered system-fault progression. Sensor availability is not that blocker. No accepted
Forward/Backward/Left/Right/spoken STOP is scheduled for reacceptance.

## Identity and preparation, shared once per approved session

Use [hash pins](evidence/M10_SYSTEM/session_20261217_01/deployment_pins.json):

| Runtime | Exact retained identity |
|---|---|
| Hand |772608 bytes; f5dfbd47b07f862af4a60e8a2fb478f66fa37883b1618f5fa4b05d79bd468550 |
| Bridge |811344 bytes; d17b297147e03b3f443e7e9ecb009b12225634109a205a5d295e113c61f4e1a3 |
| STM32 Option C powered |38092 bytes;1bfef6812cfd4ce18af778609ea82a28e7548d3b69043e16b54783f220e5e647 |
| PC Voice V3 |854c032c00259d170a1801d14dff66258f049f2e;62 exact tools/voice files |

Verify artifacts and retained deployment receipts offline, then operator attests
unchanged firmware. Current Git HEAD includes unbuilt M10.3 and is **not** deployed
identity. No redundant live readback. Expected Bridge by-path usb0:2→ttyUSB1 and
Hand usb0:4→ttyUSB0 are historical expectations, requiring operator metadata/free-
port verification later; Codex has not probed USB. No remapping/reset if absent.

New future A/B/C preparation must use the primary worktree's full absolute paths,
fresh directory, exclusive preflight/console/capture/each-trial markers, evidence
parents and durable ABORT. Pin M10.1 FirstAbnormality and RecorderLifecycle from
`deployment_pins.json`. Import them in the new supervisor, feed events promptly,
keep first failure latched and prevent all later starts. Do not reuse TurnSequence's
Left/Right grammar for a system matrix. Existing VOICE-only ConsoleGuard and
capture source assumptions must be replaced by a **phase-specific expectation**
in the new session, not patched in historical evidence: planned active MODE
REJECTED/old selection differs from idle MODE ACK/new selection. Unexpected mode,
source, generation/target/START or guard fault still aborts immediately.

Terminal roles: B owns Bridge serial continuously, fresh actual MODE requests/
results; A owns current88+45 STM32 telemetry capture; C owns PC runtime, manual
confirmations, phase gates, evidence and Home/AP changes. One serial owner only.
All commands must be presented before Wi-Fi switching in the later execution
preparation. No autonomous START, confirmation, retry, fault clear or recovery.

Before capture/network change, prepare all directories and mock full sequences,
missing/busy USB, failed ACK, expected MODE refusal, excess START, phase mismatch,
late telemetry, first ASR timeout, missing result and recorder deadline/cleanup.
Keep capture/recorder independent bounds and original process-exit provenance.
Budget the actual script sequence, reserve at least120s for closure and stop early
before it expires. Segmentation uses fresh bounded capture files without board
restarts or extra movements; never extend motor/communication deadlines.

If passive UDP capture is retained for mandatory active cases, begin before
connectivity STOP; validate privileges, actual AP interface and endpoint-specific
UDP8765 filter/file creation while VM off. Preserve payloads and kernel-drop stats.
Use original independent timeout≤600s/INT/+3sKILL bounds and M10.1 owned-PID cleanup.
Exit124 alone never passes. Stop recorder before Home switch, retain raw status.
No broad interference/rate diagnostics or new timeout experiment.

## Phase I — next eligible VM-OFF session, zero planned START

Proposed fresh session `m10_system_idle_vmoff_20261217_01`; execution requires
separate operator approval and executable/mock preparation. VM stays physically
disconnected throughout. Keep actual powered profile2 deployed; no reflash.

1. A fresh current output-off/stationary/fault-free admission; Hand released and
   Neutral. B obtains actual central VOICE ACK; C connectivity STOP, no movement.
2. In frozen persistent V3, create Forward pending **without confirmation**. Enter
   `/pause`; require pending canceled, microphone paused, actual STOP confirmation
   and settled current telemetry. This is coordinated source testing, not a new
   microphone optimization/acceptance campaign. First ASR/worker abnormality aborts.
3. B sends HAND exactly once after settling. Match request, outcome MODE, selected
   HAND, fresh central epoch and no new START. Keep Hand held/tilted only after
   observing a fresh epoch to characterize no automatic reuse of the prior hold;
   do not perform release/Neutral/press/direction movement authorization here.
4. C stays paused; old pending cannot execute. B returns VOICE only after the
   current off/stationary gate and a new explicit request/actual ACK. `/resume`
   alone must produce no ARM/START; pre-switch queued audio/pending must not return.
   No stale `/confirm` is entered on hardware merely to obtain an expected UI
   rejection: strict first-abnormality remains intact; host already covers it.
5. Finish settled off tail, close PC/B/A intentionally before capture budgets,
   close/classify recorder if used, return Home. Record VM never connected.
   Accept only the evidenced current idle/pending/no-replay scope, not active STOP.

Wrong-source fresh/stale packet branch injection is already host-covered; no new
firmware diagnostics or arbitrary wire injector is required. Any safe existing
text ARM refusal can be included only if explicitly declared by the prepared
supervisor; no extra movement/confirmation and raw client status remains intact.

## Why active transition/fault cases are not a manual VM-OFF direction batch

The retained deployed profile2 runs the real Motion Monitor. With VM disconnected,
zero encoders lead to startup failure at440ms, before a human can reliably switch
terminals or disconnect a source. Hand30s/Voice4s motion caps do not override that
Monitor deadline. Existing VM-OFF timer200ms makes a short START safe logically,
but using it for an active-loss/active-mode test can make timer STOP the first cause.
Do not use fake encoder data, increase440ms, disable Monitor or claim timer STOP
as a communication/mode STOP. Host tests use explicit modeled encoder progress,
which is why they can isolate those software branches.

A separately reviewed bounded coordinator could exercise selected VM-OFF active
edges before440ms, but no such new hardware coordinator is approved/implemented
here. Prefer the already-needed secured unloaded-wheel system tests after F-01
and power/cutoff readiness, where genuine encoder progress prevents this confound.
This avoids another special diagnostics campaign and extra firmware profile.

## Phase II — minimal active system campaign specification, BLOCKED for approval

Not authorized now. First resolve F-01 and any required STM32 deployment review;
repin the new actual deployed central identity if a correction is approved. Do not
keep claiming the old38092 pin after a deployment. Verify fixture, raised wheels,
no rider, clear exclusion area, power/mechanics and immediately accessible physical
motor cutoff. Each trial has exactly ONE newly/manual-authorized Forward START,
independent7s settled tail and fresh5s admission before the next. These are active
source/fault stimuli, not repeated direction acceptance.

| Planned START | Source / distinct trigger | Required result and next gate |
|---|---|---|
|1|HAND; one approved transmitter power/isolation interruption while actually ACTIVE|Expected source-loss retirement/output-off without unrelated first cause; source return while held cannot resume. Power interruption/restore includes a device restart and therefore needs explicit approval, not an implicit permission here |
|2|HAND after restored genuine release/Neutral/new press; request VOICE while ACTIVE|Actual MODE REJECTED with old selected HAND can be expected while nonstationary; epoch/control revoked/off immediately. Held input no restart. After settling a NEW request selects VOICE; no auto-retry |
|3|VOICE manual confirmation; one deliberate PC source-publication/process loss, with no preceding STOP|Distinguish source retirement from cleanup STOP, feedback uncertainty, Monitor and cap. Restore process/source without auto-start. Exact failure-injection mechanism and pcap proof must be reviewed; do not misuse the VM-OFF-only CLI loss flag while powered |
|4|VOICE fresh manual authorization after recovery; request HAND while ACTIVE|Same revoke-before-selection contract. Old Voice token/nonce cannot restart; after settled, NEW explicit HAND request/ACK |
|5|HAND fresh authorization; PC Voice restrictive STOP while HAND selected|Actual independent central STOP before freshness/cap; wrong-source movement remains excluded |
|6|VOICE fresh authorization; approved single UART source-path interruption|Central freshness/off and no automatic restart after restoration; isolate the actual wire/direction and avoid conflating a Bridge power loss with UART line error. No random line corruption or unplugging without prepared access |
|7|VOICE fresh authorization after UART recovery; real off-source Hand release STOP|In VOICE, first let Hand receive fresh context while released/Neutral; press/hold Neutral without a direction, verify no Hand START, then confirm the Voice START. Release Hand while Voice ACTIVE; correlate HR_STOP/Hand-source central STOP. Pressing before fresh-epoch qualification is not equivalent |

Seven is the proposed global START ceiling, with a one-START limit in every trial.
No eighth START, automatic re-arm or retry. Each current source/window must be
healthy before the intentional trigger; if an unrelated STOP/FAULT/UNCERTAIN/
LIMIT/ASR timeout occurs first, abort and cut VM. Unexpected hard fault is not
cleared to continue the campaign. Request-mode preparation must fit existing motion
caps; do not rely on hand-entered commands arriving before expiry. If capture/log
budget cannot fit seven trials plus settling/closure, predeclare bounded capture
segments and phase counts before execution; never lengthen runtime safety caps.

Current physical hard-fault/K0 acceptance may need a separate bounded **VM-OFF**
case after the reviewed correction, using the existing zero-encoder Monitor fault
rather than a firmware injection. That is source-recovery verification, not a full
M7 retest; approve its exact START count and recovery procedure separately. Do NOT
intentionally fault selected VOICE on the unchanged image while F-01 is unresolved,
and do not invent a reset/K0 workaround. Historical M7/B2 evidence remains useful.

## Required evidence, cutoff and closure

For each stage preserve original command/result/events, actual mode ACK/rejection,
PC request trace and payload capture if selected, generation/intent/source/session,
expected signed targets, STM start/stop/last-proof times, PWM/STBY/PI/encoder state,
fault/recovery counters and full settled tail. Keep PC/Bridge/STM clocks distinct;
correlate shared identifiers/central ticks, not assumed synchronized clocks.

Any unexpected behavior: physical VM cutoff immediately, release Hand, stop PC
renewal using existing restrictive paths, latch ABORT and stop the campaign. No
retry/extra movement, automatic K0, board reset or firmware change. Preserve raw
interruption/failure and separate deliberate closure classification. Record actual
operator VM disconnection without fabricating a timestamp; finish off telemetry,
then close capture/recorder before budgets and return Home. Review evidence offline
before any further powered action. Raw ABORT cannot be cleared by functional scope.

CPU-hang/watchdog, brownout/reset behavior, ground measurements and final statistical
criteria remain separate mandatory-disposition items in the roadmap; current IWDG
is not configured. Never freeze the CPU or power-cycle central as an unapproved
shortcut. Sensor-dependent tests remain deferred; no ground demonstration implies
obstacle protection or physical90° accuracy without external measurements.

## F-01 and Triple Click follow-up

Review [F-01 closeout](M10_F01_SOFTWARE_CLOSEOUT.md) before committing/building.
The first corrected-image VM-OFF recovery procedure should test both UART and
Monitor recovery proofs using already-reviewed host cases and only an approved
physical fault stimulus. An inactive/coasting/bad-encoder/register state must
refuse recovery mode. HAND selection must ACK while FAULT stays latched, then
fresh released-Neutral plus explicit K0; old tokens/holds cannot restart. Preserve
old first-cause data and all raw errors. Do not replace this with a reset.

Triple Click remains [design only](M10_TRIPLE_CLICK_MODE_SWITCH_DESIGN.md); all
current mode changes still use the existing operator console and coordinated
Voice pause/resume. No new RF gesture or paired firmware is part of this runbook.

## Current shortest path after software review — combine the VM-OFF gaps

Avoid two preparation campaigns merely because the earlier plan separated idle
coordination from recovery. After separate approval for the F-01 STM32-only build/
deployment and new actual artifact pinning, prefer ONE consolidated VM-OFF session:

1. Reuse the fresh nonmoving admission/mode/pending/pause/no-replay steps above.
2. Declare exactly **one additional, explicitly confirmed text Forward START**
   with VM disconnected, continuing normal KEEP and zero real encoder response.
   Its purpose is the existing Monitor startup440ms fault, not a new direction
   or microphone acceptance. Do not substitute200ms timer STOP or loss/expiry.
   Match expected Monitor reason/time, latched fault and actual PWM/STBY/PI off.
3. After genuine fresh off/stationary proof, request HAND once. Expect actual
   MODE_RESULT MODE / HAND / FAULT on the corrected image; MODE must not clear
   the fault or count a new START. Capture old token/intent retirement.
4. A predeclared held/non-Neutral K0 attempt must fail; after fresh released Neutral,
   one explicit valid K0 may recover. These are two distinct declared proof cases,
   not a recovery retry loop. No automatic press, reset or fault clear. Preserve
   first cause and recovery counter/source/epoch evidence.
5. Observe no restart with stale/held input; verify a new ordinary mode ACK/pending
   and cancel if needed, with **no second movement confirmation**. Finish settled
   tail/intentional bounded closure/Home. Actual post-recovery motion authorization
   is software-proved here and can be observed during the later separately
   approved active-system sequence, not an unplanned extra START.

Final executable preparation must declare zero START for idle cases and one for
this recovery case, fault-aware expected admission fields, strict unexpected-event
handling and raw client-exit classification. If firmware/source, opcode, fault
stimulus or result semantics differ, stop preparation for review. The old image
still cannot run this Voice recovery case. A build, deployment and this execution
are NOT authorized by the current software task. All hardware actions stay manual.
