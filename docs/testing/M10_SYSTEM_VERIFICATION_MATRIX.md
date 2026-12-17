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

Current17December update: F-01 is independently checkpointed as eee3941d,
software-verified/unbuilt/undeployed. Approved [Triple Click](M10_TRIPLE_CLICK_SOFTWARE_CLOSEOUT.md)
adds an uncommitted paired RF5 candidate, not new hardware evidence. Existing
matrix outcomes below remain unchanged. Its [future consolidated plan](M10_TRIPLE_CLICK_VM_OFF_PLAN.md)
preserves the distinction between coordinated idle/button verification and the
seven separately approved active system stimuli. Voice V3/RF4 deployed identities
remain the original pins; obstacle physical work and IWDG disposition remain open.

# M10 system verification —17December2026

**Offline verification complete for the cases below; system hardware acceptance
remains partial.** M10.3 checkpoint
`bdb5903bc855f8f55eade0d1c29a154e88c2d406` is SOFTWARE-VERIFIED / PENDING PHYSICAL
SENSOR VERIFICATION. Both modules unavailable; sensor-dependent work is DEFERRED,
not a prerequisite to independent arbitration/fault/power/mechanical work.
The retained baseline involved no firmware/runtime changes. A subsequent approved
F-01 software correction is now host-verified but uncommitted/unbuilt/undeployed;
see [candidate closeout](M10_F01_SOFTWARE_CLOSEOUT.md). Deployed identities and
all baseline defect reproductions remain unchanged. No hardware/reset/push.

## Exact verification identities

[Deployment pins](evidence/M10_SYSTEM/session_20261217_01/deployment_pins.json):
Hand772608/f5dfbd47…, Bridge811344/d17b2971…, STM32 Option C powered38092/1bfef681…;
RF4 final manifest6316f535774e1f1ecbc0b3f8bf7bb224aed077706714f4eba744867434254025.
Voice indoor V3 commit854c032c00259d170a1801d14dff66258f049f2e, tools/voice tree
894a3414220f5585ee30f1dc3450298f8e872c4b, all62 files byte-verified. Existing
operator deployment/readback receipts were rehashed; no new hardware readback.

New C tests compile a **temporary source snapshot from58669631**, hash-matched to
176 C/H records in the actual Option C build receipt. Every compiled production
C/H input belongs to that verified snapshot, including RF4 hand_rf.c. No M10.3
source or obstacle module enters these executables. Host B2_ALLOW_VM0/1 profiles
model peripheral/encoder behavior and do not enable real motor power. PC tests
import exact V3 with fake workers, clients and clocks, not Whisper/mic/sockets.

## New source-transition results

[Latest receipts](evidence/M10_SYSTEM/session_20261217_01/host_09/results.json),
[test source](../../tests/m10_system/test_transitions.c),
[PC tests](../../tests/m10_system/test_pc_coordination.py).

| Case | New verified software behavior | Hardware boundary |
|---|---|---|
| Active HAND→VOICE | Fresh MODE revokes epoch/control/output even when REJECTED because nonstationary; selected remains HAND. No queued selection. Held input/late old-session report cannot start. After actual modeled settling, a NEW request gets MODE ACK, new Voice ARM/START required | Real RF4 radio/scheduling/physical transition remains missing |
| Active VOICE→HAND | Same revoke-before-selection behavior; stale START and wrong-selected Voice refused. Held non-Neutral cannot authorize; fresh release/Neutral/press after accepted HAND selection does | Complete physical mode transition/no auto-resume missing |
| Cross-source Voice STOP during HAND | Actual UART/Core/B2 immediately off and epoch retired, held glove cannot reauthorize | Previous actual Voice STOP under HAND was idle; active physical scope missing |
| Cross-source Hand STOP during VOICE | Off-mode local released-Neutral/press then release produces STOP. RF4 CRC codec/Bridge RF core translate HR_STOP to Hand-source UART STOP; central retires Voice; subsequent KEEP observes REVOKED | Radio pairing/ESP owner/hardware path is modeled or source-reviewed, not physically exercised |
| Delayed mode/source and recovery | Wrong-session MODE cannot select/grant. Retired-session commands refused; source expiry retires ARM; a fresh manual authorization is required | Current identity-specific real stale/queued traffic window missing; arbitrary malformed injection need not be repeated on hardware |
| HAND hard-UART recovery | Hard UART fault latches/off, normal traffic alone cannot clear; qualified released-Neutral plus explicit modeled K0 recovers, no START; old command rejected, fresh manual action starts | Older K0 hardware evidence retained; exact current owner physical recovery incomplete |
| VOICE hard-UART and Monitor faults — F-01 | Both reproduce a recovery deadlock: safe-off works, fault remains, HAND mode selection/Voice OPEN are refused; fresh Hand release proof cannot reach recovery, K0 count stays unchanged | **Deployed defect, not recovery PASS.** The new software candidate repairs both paths in36 host executions and2 proof-group runs; deployment/physical verification pending. See [proposal](M10_VOICE_FAULT_RECOVERY_PROPOSAL.md) |
| PC pending during mode coordination | /pause cancels pending; /resume alone/old confirm/pre-resume audio cannot START; fresh speech+confirmation needed. REVOKED retires active transport and requires deliberate resume | Existing live /pause/settled/resume turn gate retained; complete out-of-band source transition still unverified |
| PC uncoordinated idle pending | Pending has no device client/mode subscription and is not automatically canceled by unseen mode changes; it sends nothing without confirmation | Coordination limitation: use /pause before idle mode changes. Automatic notification is an optional separately scoped feature, not implemented |

Six acceptance cases ×normal/sanitized×two host profiles =**24 executions PASS**;
two F-01 characterization cases ×same variants =**8 reproductions**; **5 PC tests
PASS**. Four new native executables, no cached executions/target binaries. The
characterization executable's success means the defect was reproduced, not that
fault recovery succeeded. Early development receipts remain unchanged: snapshots
were initially read before forced publication, a model settling wait was too short,
and off-mode Neutral press preceded fresh-epoch release qualification. Test fixtures
were corrected to honor existing gates; production code/deadlines were not changed.

## Compact requirements-to-evidence matrix

SW = software behavior, HW = observed physical execution within stated revision/
fixture. Neither is a statistical reliability or whole-system safety verdict.

| Requirement / scenario | Verified SW | Existing HW evidence | Mandatory remaining gap / optional improvement |
|---|---|---|---|
| R-01/R-08 authority, mode transitions | New matrix above + retained RF4 Bridge wrong-mode/pending-mode filters; common core exclusivity | Current fresh VOICE ACK; older actual OFF/HAND refusal/no replay ([VM-OFF closeout](B_LITE_M9_2_VOICE_VM_OFF_HARDWARE_CLOSEOUT.md)) | Current coordinated idle transitions, active restriction and held/replay behavior. No arbitration redesign justified |
| R-08/R-09 STOP | Mode-independent restrictive STOP, priority processing, retirement, no restart; new RF4 codec path | M9.1 dead-man bench STOP; current powered Forward/Backward spoken STOP; current turns COMPLETED | Active cross-source STOP through both actual source paths. Do not repeat spoken/own-source directional acceptance |
| ESP-NOW source loss/reconnect | RF4 genuine challenge/source TTL120ms, no cached renewal; conditional308ms modeled lost-STOP bound | Older B1 loss/reset episodes retained with failures; current RF4 dead-man/Neutral functions observed, baseline/rehearsal/passive failures remain ([RF4 closeout](B_LITE_HAND_RF4_WORKSTREAM_CLOSEOUT.md)) | Current active source loss/return held/no restart. No empirical RF4 loss rate or physical STOP bound. Broad RF optimization optional |
| Wi-Fi/UDP source loss | ARM/source expiry, no duplicate/reorder renewal, fail-closed PC feedback guards; old host tests reused | Actual UDPv2 VM-OFF source-loss STOP282ms +47.512s inhibited tail on earlier Bridge ([session review](B_LITE_M9_2_VOICE_SESSION_HARDWARE_REVIEW.md)) | Current RF4 app-scheduling end-to-end active loss/no restart; do not relabel earlier identity as current. Sustained/range metrics need declared conditions/denominators |
| UART failure/recovery | Existing normal/sanitized line-error resync, freshness/residence/queue limits and hard-error tests; new HAND K0 path | Historical ORE baseline-only/blocked RX, earlier B2 K0 recovery and RF4 soft/resync observations | Current active UART interruption and restored-input no restart; no electrical/root-cause attribution from counters alone. Do not repeat old generic baselines |
| Duplicate/malformed/stale/delayed input | Retained parser/CRC/length/schema/replay tests; new stale epoch/MODE/source assertions | Historical communication traces expose incidents but do not prove all injected classifications on deployed RF4 | Host closes logical branches; targeted physical stale-window observation piggybacks mode test. Exhaustive physical corruption campaign optional |
| Central feedback silence | Retained fake-socket tests prove148ms guard, token retirement and STOP; successful turn pcap has advancing reports | Failed Turn Left had UNCERTAIN and fail-closed cleanup; later Left/Right completed ([failure](B_LITE_VOICE_TURN_FEEDBACK_SILENCE_REVIEW.md), [success](B_LITE_VOICE_POWERED_TURNS_CLOSEOUT.md)) | Delay/loss location remains unresolved. Nonrecurrence does not resolve root cause. Keep passive UDP payload/timestamps in next mandatory session; do not blindly increase timeout |
| Encoder/motor faults | Motion/PI/Monitor startup/running/mismatch/sign/settle/cap ordering and no-auto-resume host tests | M6 real encoders; M7.4 conditional fault/clear bench evidence; earlier B2 actual VM-OFF startup440ms; powered Voice PWM/encoders observed | Current shared-owner physical fault/recovery, real stopping/ground behavior and F-01 Voice recovery. Full M7 bench need not be repeated ([M7.4](M7_4_MOTION_MONITOR_CLOSEOUT.md), [B2](B2_ICR_MOTION_FAULT_HARDWARE_RETEST_CLOSEOUT.md)) |
| Controlled recovery | New HAND hard-UART test passes; Voice path F-01 reproduced | Older K0 sessions show no auto-START; RF4 Hand fault-binding fix is host-tested, not a current powered recovery verdict | Review implemented F-01 candidate and separately approve deployment before Voice fault injection; no K0 loops or reset workaround |
| CPU hang/watchdog/reset/brownout |20ms service checks and120/160/200ms freshness are cooperative-loop protections | No independent CPU-hang stop/brownout/central-reset system acceptance | IWDG/WWDG not configured, as [ICR contract](../architecture/ICR_B1.md) already states. Resolve required fault model; CPU-hang autonomous recovery is an implementation gap if required, not a test that can pass by freezing the current CPU. Any watchdog implementation needs separate scope/build/deployment review |
| R-07 obstacle sensing | M10.3 software checkpoint and explicit degraded policy retained | No real sensor acquisition/protection acceptance | **DEFERRED: modules unavailable.** No build/deployment now; not a dependency for independent system progress |
| R-02/R-05/R-10 power/mechanics/measurements | Component algorithms and bench outputs scoped; frozen source retained | Unloaded wheels, limited power/mechanical observations | Finish cutoff/fuse/rails/assembly readiness and external ground distance/angle/stop/range/latency and held-out recognition evidence. Two drive encoders are not independent ground truth |
| R-11 reproducibility | Local M10.3 checkpoint, source/deployment pins, historical raw archive retention | Deployment/readback receipts reused | Keep full success/failure matrix, raw verdicts, physical limitations and final release/archive restore gate |

## M1–M9 evidence reuse and precedence

Original R-01..R-11 mapping is retained in [REVIEW_CHANGELOG](REVIEW_CHANGELOG.md#requirements-traceability);
legacy M1–M5 Safety/Grant/Epoch, parser and radio tests do not establish current ICR
hardware acceptance. [B1 freshness](B1_ICR_FRESHNESS_INTENT_HARDWARE_CLOSEOUT.md)
retains FAIL/BLOCKED with partial functions and loss/recovery observations. M6/M7
encoder/PI/Monitor measurements remain scoped to their bench images, not current
whole-system guarantees. M8 pure cores and M10.3 are software evidence only. M9.1
bench and RF4 closeouts plus [M9.2 summary](M9_2_VOICE_INTEGRATION_SUMMARY.md) retain
accepted unloaded Forward/Backward/Left/Right/spoken STOP separately from raw
campaign ABORT/FAIL. No earlier failure or unmeasured reset/disconnection timestamp
is rewritten. Current source tests strengthen missing assertions, not those raw
hardware verdicts. Relevant older reports are linked rather than all rerun.

Shortest next steps: review [implemented F-01 candidate](M10_F01_SOFTWARE_CLOSEOUT.md); prepare one **nonmoving VM-OFF** source
coordination session with corrected M10.1 observers; perform only separately
approved active-source/fault cases after recovery/power/cutoff readiness. Details
and Monitor440ms constraint in the [operator plan](M10_SYSTEM_REMAINING_HARDWARE_RUNBOOK.md).

## Subsequent candidate and proposed UI feature

F-01 candidate:36 new normal/sanitized native executions +114 proof checks per
mode +existing regression +5 PC cases +real-SDK syntax PASS. These are separate
from the retained deployed baseline above; the actual hardware still runs the
reproduced defect until a separately approved correction deployment. No deployed
obstacle protection is inferred. [Triple Click design](M10_TRIPLE_CLICK_MODE_SWITCH_DESIGN.md)
requires paired Hand/Bridge/shared-RF extension; no implementation or PC changes.
STOP/result probing can obtain actual mode without a new STM32 opcode; never infer
mode from RF4's projected IDLE marker or Bridge boot-default cache. PC pause/resume
remains necessary because idle pending speech has no device mode subscription.
