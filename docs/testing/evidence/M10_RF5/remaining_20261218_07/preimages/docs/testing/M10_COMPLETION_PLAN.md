**Current17December — session05 C1 host powersave-format defect fixed; session06 ready.**
Exact old line36 compared literal2 with observed `disable`; confirmed false rejection
of the same disabled enum. Session05 ABORT C1/network/profile_powersave/exit1 and
all raw files preserved.121 CLI receipts/40 pairs hash/decode PASS, zero counter
deltas; runtime iw/UDP never reached. B UI/calibration/actual VOICE ACK succeeded.
Session01 used the same condition and generic ERR trap, so shared cause is possible
but not proven without its missing profile value. [Closeout](M10_RF5_NM_POWERSAVE_CLOSEOUT.md).
Pure host parser now accepts numeric/symbolic/consistent annotated enums, requires
explicit disable2, rejects default/ignore/enable/unknown/contradictory/multivalue.
Full raw value retained; runtime `Power save: off` and UDP STOP still mandatory.
No setting, firmware, B/V3 runtime, communication/motion deadline or guard changed.
Five focused tests +three assembled symbolic-output mocks PASS: normal full flow,
profile enable rejected, runtime on rejected; negative paths launch no UDP client.
[Session06](M10_RF5_VM_OFF_RESUME_RUNBOOK.md) uses retained7 deployed identity
files, B reduced display/status, fresh VOICE ACK, zero-START button/held/pending
phase and exactly one authorized F-01 logical START/recovery. RX05 PASS remains;
its180s freshness expired, so one fresh30s RX06 window is needed, not a new campaign.
No build/flash/readback/reset, hardware execution, commit or push. VM disconnected.
Physical recovery/arbitration results still pending; sensors/IWDG/ground/system
limitations remain unchanged. Prior statuses below historical where superseded.

**Current17December — session04 operator Ctrl+C; display-only B improvement/session05.**
Actual VOICE ACK16:11:00.317286 UTC, valid Hand calibration and actual115200/8N1
kernel settings retained. ABORT16:11:11.556609 B KeyboardInterrupt unchanged; no A,
UDP or PC phase started. Session04/diagnostic04 roots inventoried unchanged; D2
PASS retained, not recast as failure or full M10 acceptance. [Closeout](M10_RF5_CONSOLE_USABILITY_CLOSEOUT.md).
B now suppresses repetitive MPU/CONTROL_INPUT only on display; immediate readiness/
mode/Triple Click/STOP/fault/recovery events,5s summaries and explicit READY/VOICE
ACK cue. Separate terminal_status.sh reads files only, writes no marker/evidence.
Five focused tests PASS; AST equivalence preserves raw/parser/timestamps/heartbeat/
deadlines after stripping display statements. One complete assembled mock PASS,
including sole manual confirmation/Monitor raw exit2 and planned A/B endings.
Old D2 receipt is older than existing180s limit: one fresh30s RX-only readiness
window is necessary before [session05](M10_RF5_VM_OFF_RESUME_RUNBOOK.md), not
another deployment/investigation. No automatic retry or deadline relaxation.
All RF5/F-01/V3 identities, prior artifacts/archives, zero/one START scopes and
physical VM isolation remain. No hardware execution/build/readback/reset, commit
or push. Remaining sensor/IWDG/communication/system/ground limitations unchanged.
Prior statuses below historical where superseded.

**Current17December — session03 serial corruption; RX-only diagnostic +session04 prepared.**
Session03 preserved30 files/ABORT B empty reason; operator Ctrl+C before5s mode send,
no TX/MODE_RESULT/A/PC. Both Hand13518 and Bridge14642 raw bytes contain only the
same8 byte values and zero newlines; RX reconstruction/source/script hashes match.
Reviewed sdkconfigs console UART0/115200 and intended PC8N1 match. Actual kernel/
USB settings were not retained; unique physical cause remains OPEN, not a firmware
failure. [Serial review/operator diagnostic](M10_RF5_SERIAL_RX_RUNBOOK.md).
Separate RX-only namespace allows at most two manual30s opens, no serial TX/mode/
UDP/reset. Fixed115200/8N1, actual termios/framing, USB driver/ownership metadata,
raw per-role logs; require fresh cal1/Neutral Hand and readable Bridge. Bridge
silence is incomplete; operator SoftAP association may stimulate Wi-Fi logs only.
Seven focused regressions PASS plus normal full mock, corrupt official B/no TX and
missing RX-readiness C0/no marker. No general regression/deployment repeated.
[Session04 runbook](M10_RF5_VM_OFF_RESUME_RUNBOOK.md) pins diagnostic PASS before
C0/B, repeats current Hand quality check then fresh actual VOICE ACK under unchanged
5s deadlines. Official no-retry, zero/one START counts, Triple Click/held/pending/
F-01 scopes and all motion/communication guards remain. No RF5/V3 firmware change,
build/readback/reset, actual hardware execution, commit or push. VM disconnected.
Sensor/IWDG/ground/system fault gaps remain open; await operator evidence.
Earlier statuses below historical where superseded.

**Current17December — session02 operator-order ABORT preserved; session03 ready.**
Session02 C2 ran before C1: pc_idle.once09:58:21.614211 UTC, ABORT09:58:21.614461
`pc-idle / UDP STOP required`. No PC/mic/UDP child launched.103 CLI/34 raw pairs,
console and artifact hashes verified; no sampled counter increase. Entire141-file
session02 and session01 stay unchanged. [Sequence review](M10_RF5_VM_OFF_SEQUENCE_REVIEW.md).
Minimal host orchestration correction checks declared prerequisites before markers/
hardware. Missing prior stage returns NOT STARTED/exit3 without ABORT or marker;
consumed marker/existing ABORT/invalid receipt/runtime or budget failure still
latches fatal and forbids retry. P0 now records pin-bound offline readiness before
C0. Telemetry/authority/IO/UDP/first-abnormality guards and all deadlines unchanged.
Nine focused unit tests +four assembled mock scenarios PASS, including11 harmless
wrong-order invocations then full normal flow, ASR fault, excess START and sticky
ABORT. [Numbered session03 runbook](M10_RF5_VM_OFF_RESUME_RUNBOOK.md):
P0 → C0 → B → A → C1 → C2 → A fault → C3 → C4 → C5. Wait for UDP STOP PASS and
C1 complete before C2; existing40s A-to-C2 limit remains. Retain deployed RF5/F-01/
Voice V3, seven existing identity files, zero-START ordinary phase and exactly one
manually authorized logical Monitor START. No hardware/build/readback/reset,
firmware/V3 edit, commit or push. VM physically disconnected. Hardware functional
scope still pending operator results; sensors/IWDG/system/ground limits unchanged.
Prior statuses below historical where superseded.

**Current17December — RF5 deployed identities PASS; fresh VM-OFF session02 prepared.**
Hand14c539cd…/Bridgea66b6413…/STM32d839cf56… actual full identity PASS, no repeated
readback/deployment/reset/build. Session01 remains ABORT/FAIL: original latch
09:39:26.412701 UTC preceded A/B guard exits.253 CLI receipts/84 raw-decoded pairs
and hashes match; zero START/output/fault and no sampled counter increases in27s.
Exact original trigger is unknown: old C1 ERR trap and manual abort emitted the
same operator reason; no C1 receipts survive. [Review](M10_RF5_VM_OFF_ABORT_REVIEW.md).
Minimal host correction logs C1 network stages/raw output/actual exit, classifies
its own failure as C1/network while retaining first-cause ABORT. No runtime/safety/
firmware changes. Nine complete assembled mock scenarios PASS, including raw
expected Monitor exit2, network exit10/power-save rejection and cleanup/retry guards.
[Session02 runbook](M10_RF5_VM_OFF_RESUME_RUNBOOK.md) reuses7 retained identity
files in fresh C0, then fresh VOICE ACK/current admission/STOP, zero-START button/
pending/held-source phase and exactly one authorized F-01 logical START. Read all
steps before A; C2 must start within40s of A to retain existing260s reserve.
Original285 session files pinned unchanged. No Codex hardware execution, powered
operation, commit or push. VM stays physically disconnected; sensors/IWDG and
remaining system/ground fault scopes remain open. Prior states below historical.

**Current17December — Bridge actual full identity PASS; STM32 preflight correction.**
Fresh-ROM Bridge all3 complete live images byte/SHA PASS, worker exit0, application
reset requested/completed; retain existing Hand PASS. Do not repeat either ESP
readback/deployment. Subsequent STM32 USB preflight created ABORT, but no STM32
once/worker/CLI/write/readback occurred. Old ABORT and all488 historical files stay
unchanged. [Use the STM32-only continuation](M10_RF5_STLINK_SERIAL_RESUME_RUNBOOK.md) in new
`stm32_serial_resume_20261217_01`: corrected strict sysfs UTF-8/Latin-1 or canonical
hex normalization, exact SN37FF71064E57343643E71443, VID0483/PID3748 and unique/free
probe;13 focused offline/mock tests PASS. Existing programming/target/verify/reset/
full-readback sequence unchanged. Then only its C0 wrapper reuses original Hand3,
completed Bridge3 and new STM321 readbacks; continue unchanged A/B/C from B.
Do not run old STM32/C0/ROM/deployment wrappers or alter historical pins. No firmware
source change/build/hardware access/commit/push by Codex. VM remains disconnected.
Older statements below are historical where superseded.

**Current17December — failed no-reset recovery; fresh ROM read-only session prepared.**
Original deployment FAIL/ABORT and no-reset recovery FAIL/ABORT (actual exit1,
invalid head0x77 before live MAC/any new flash read) are preserved. Hand full
identity PASS retained; STM32 NOT EXECUTED. Use only [the fresh ROM procedure](M10_RF5_BRIDGE_FRESH_ROM_RUNBOOK.md)
now: new `readback_bridge_fresh_rom_20261217_01`, one approved Bridge ROM reset,
live MAC38:3e:51:cb:11:dc on USB0:2, standard esptool4.13.0 RAM stub,115200/8N1,
three full-image read_flash calls842784 bytes, SDK MD5 plus complete byte/SHA
comparison. No Bridge programming/erase or old-chunk reuse. Application reset
only after all3 identity PASS; failure stops, no retry.11 offline/mock tests PASS;
470 original/recovery files pinned unchanged. Preparation only, no Codex device
access/build/commit/push. Only then gated existing STM32 deployment and new C0
handoff using original Hand PASS +new Bridge/STM32 readbacks, followed by the
unchanged A/B/C session from B. Do not run old deployment/no-reset/app-start/C0
wrappers. Old descriptions below are historical where superseded. VM stays
physically disconnected; Voice V3 and RF5 artifacts remain unchanged.

**Current17December RF5 deployment gate:** Hand actual identity PASS; Bridge
programming/MD5 complete but full readback INCOMPLETE with original ABORT; STM32
not deployed. [One read-only recovery](M10_RF5_BRIDGE_READBACK_RECOVERY.md) is
prepared/mocked, not executed. Resolve full Bridge identity first; then gated
remaining STM32 deployment and the already approved VM-OFF session. No reflash,
new build, Hand/direction repeat, sensor activation or watchdog implementation
is justified by this transport-read failure. Older preparation states below are
historical where superseded.

# M10 completion plan —17December2026

Current build/checkpoint update: [RF5 build closeout](M10_RF5_BUILD_CLOSEOUT.md)
and [prepared operator runbook](M10_RF5_VM_OFF_OPERATOR_RUNBOOK.md) supersede older
unbuilt/uncommitted/recipe-pending statements below. Current runtime HEAD15e72f78
contains dedicated Triple Click6a2ac153 + minimal Hand proof fix; F-01 eee3941d
remains separate. All3 apps built, no deployment/hardware execution.


M10.1 tooling commit58669631916e8823651fe96f563121804d02f39d is retained. M10.3
checkpoint **bdb5903bc855f8f55eade0d1c29a154e88c2d406** is SOFTWARE-VERIFIED /
PENDING PHYSICAL SENSOR VERIFICATION. Both modules unavailable; physical obstacle
work/build/deployment is DEFERRED without blocking independent M10 progress.

Retained deployed-source host tests reproduce **F-01 Voice hard-fault recovery
deadlock**; the subsequently approved seven-file correction is now implemented
and host-verified, checkpointed as eee3941dc2a6054b10a1feced100c3376dcbcc0c, unbuilt/undeployed. See [system matrix](M10_SYSTEM_VERIFICATION_MATRIX.md),
[correction proposal](M10_VOICE_FAULT_RECOVERY_PROPOSAL.md) and
[operator plan](M10_SYSTEM_REMAINING_HARDWARE_RUNBOOK.md). F-01 source/tests/docs are independently committed; approved Triple Click changes
remain uncommitted for review. No Voice runtime change, target build, hardware,
flash/reset or push. VM stays physically disconnected.

M9.2 secured unloaded Forward, Backward, Left, Right and active spoken STOP scopes
remain accepted as documented. Raw ABORT/FAIL, incomplete endings and reliability/
recognition/startup limitations remain. No direction acceptance is repeated for
cleaner historical results. Every physical step still needs separate approval.

## Mandatory completion work, in order

| Priority | Current state | Smallest remaining work / gate |
|---|---|---|
| P0 — Voice fault recovery F-01 | Retained deployed-source reproductions remain. Approved seven-file software correction now passes36 transition/recovery executions,2 proof groups, existing core/platform regressions and SDK syntax; no target build/deployment. | Retain F-01 eee3941d, Triple Click6a2ac153 and Hand proof fix15e72f78. Three apps are now built; review actual artifacts/configuration before separate synchronized deployment/execution approval, explicitly obstacle-disabled. [Consolidated VM-OFF plan](M10_TRIPLE_CLICK_VM_OFF_PLAN.md) has zero-START idle/button/pending phase plus separately declared single-START Monitor recovery/K0/no-restart phase. Fault remains through recovery HAND selection; no relaxed K0 or movement guard. Gate powered system-fault progression on actual deployed correction evidence. |
| P0 — fault model / trustworthy tooling | M10.1 committed58669631; strict event and recorder provenance rules retained. IWDG/WWDG not configured; loop/freshness watchdogs do not cover a stopped CPU. | Use/hash-pin corrected helpers in new phase-aware campaign preparation and mock complete A/B/C before execution. Follow [watchdog disposition](M10_WATCHDOG_DISPOSITION.md): independent CPU-hang implementation is absent; minimally implement/validate watchdog +safe reset under separate scope or formally narrow the thesis fault model; no invented autonomous-watchdog acceptance or unapproved freeze/reset test. |
| P1 — HAND/VOICE arbitration |24 new native acceptance executions +5 PC cases PASS; no arbitration redesign beyond the separate recovery proposal justified. | [Current matrix](M10_SYSTEM_VERIFICATION_MATRIX.md): coordinated nonmoving VM-OFF mode ACK/pending/no-replay first, zero START; then only missing active transitions/held old source/cross-source STOP under separate approval. Active MODE refusal still revokes and needs a new settled request. /pause remains necessary for idle pending mode coordination. |
| P1 — communication and controlled faults | RF4 conditional source-loss contract and existing host regressions retained; feedback-silence root cause/radio reliability unresolved.8 new tests characterize F-01, not recovery acceptance. | Review only missing current active RF/UDP/UART loss, restored-source no-auto-resume and current owner recovery. [Consolidated operator plan](M10_SYSTEM_REMAINING_HARDWARE_RUNBOOK.md) has7 proposed active START stimuli, not approved now. Keep all runtime limits and distinguish first cause from timer/Monitor/proof expiry/cleanup. Do not repeat generic baselines or direction acceptance. |
| P2 — obstacle physical verification — DEFERRED | SOFTWARE-VERIFIED checkpoint bdb5903bc855f8f55eade0d1c29a154e88c2d406. Both physical modules unavailable. Directional and explicitly selected DEMO_DEGRADED implementation preserved. | Resume actual wiring/rails/pull-ups/XSHUT/mounting, live acquisition/quality/cadence, configuration and physical obstacle STOP when components return, with separate build/deployment/hardware approval. No deployed obstacle protection or R-07 hardware acceptance. This dependency does not block independent M10 work. |
| P3 — power/mechanics and physical measurements | Bench F/B/L/R/spoken STOP accepted within unloaded scope; no ground90° or full stopping/reliability guarantee. | Complete fuse/DC wiring/rails/current/sag/cutoff, wheels/caster/frame/strain relief and standalone-power readiness. Prepare external reference measurements of ground distance/angle/speed/stop/latency/wireless range under separately approved no-rider conditions. A controlled clear-course measurement can be reviewed independently of unavailable obstacle components; never imply obstacle protection. |
| P4 — evaluation/report/release | Historical PASS/FAIL/ABORT and raw status preserved; source/deployment identities pinned. English/continuous F-B/90° odometry/two drive encoders retained. | Declare acceptance criteria and denominators before held-out recognition/latency/accuracy/reliability collection; no tuning on evaluation set. Complete requirement-by-requirement matrix, scope differences, schematics/BOM/operator/evidence archive restore and final scoped release checkpoint. No main merge/push or release acceptance yet. |

Current substantive offline work includes the M10.3 checkpoint, completed retained
transition matrix and independently checkpointed F-01 software correction/tests.
[Triple Click](M10_TRIPLE_CLICK_SOFTWARE_CLOSEOUT.md) is now an approved implemented
optional mode-selection candidate, host-verified and uncommitted; target and physical
verification remain separate. It is not a dependency of mandatory fault-model closure. Hardware remains gated;
VM stays disconnected. No sensor availability wait is imposed on source/fault,
power/mechanical preparation or documentation progress. Old roadmap notes retain
their dates and are superseded by this table.

## Thesis scope decisions that must stay explicit

The repository retains the original requirements mapping in
[REVIEW_CHANGELOG R-01..R-11](REVIEW_CHANGELOG.md#requirements-traceability)
and [current design comparison](REVIEW_CHANGELOG.md#current-design-traceability).
This plan uses that retained mapping; it does not claim to have reopened the
external original assignment sheet.

- R-02: model/no rider and specified wireless range require measured system
  evidence, not a desk-distance or functional motor observation.
- R-03/R-04: original Vietnamese/small-model/UI and six distance commands differ
  from current English/tiny.en/continuous Forward-Backward/default90° design.
  User reaffirmed the current project scope on17December: retain English,
  continuous Forward/Backward under existing limits and90-degree odometry turns.
  Document the original-assignment differences and any formal adviser disposition;
  do not label the old requirements met or add removed language/mission features.
  Confirm the required progress display/logging and held-out/out-of-grammar
  evaluation deliverables for that agreed scope.
- R-05/R-06: wheel encoder/PI/odometry evidence is scoped; independent measuring
  wheel/AS5600 and independent slip-discrepancy detection were superseded by the
  current design. Do not reintroduce them or claim equivalent independent sensing
  without an explicit scope decision. User reaffirmed two drive-wheel encoders
  without an independent measuring wheel; keep that decision. Ground measurement
  uses an outside reference.
- R-07..R-10: front/rear obstacles, source arbitration, STOP/fault recovery,
  externally measured latency/accuracy and controlled validation remain mandatory
  where retained in the agreed thesis scope. No quantitative reliability or
  stopping guarantee follows from a single successful trial.
- R-11: preserve all failed and successful evidence and deliver reproducible
  source/configuration/operator documentation. A Git clone needs the matching
  local payload archives; it is not an independent backup by itself.

## Optional optimization — outside the mandatory path

Further Triple Click/automatic-PC-sync usability changes, VAD/model/gain
tuning, broad ASR benchmarks, new recognition engine, more responsive
UI, PI/speed matching, faster transport, architecture redesign, repeated positive
direction demos and cosmetic evidence cleanup are optional. None is justified
solely to improve historical campaign verdicts. Optimize only after a documented
requirement or measured defect makes it necessary and a separate scope is approved.
Required recognition evaluation is measurement, not permission to tune on the
held-out set. Keep raw failures and the frozen V1/V2/V3/RF4 checkpoints.

References: [accepted Voice scope](M9_2_VOICE_INTEGRATION_SUMMARY.md),
[HAND RF4 limitations](B_LITE_HAND_RF4_WORKSTREAM_CLOSEOUT.md),
[M8 software-first closeout](M8_SOFTWARE_FIRST_CLOSEOUT.md),
[current power record](../hardware/POWER_PROTECTION_STATUS.md),
[M10 roadmap](../architecture/IMPLEMENTATION_ROADMAP.md#m10--system-validation),
[current validation plan](INTEGRATION_TEST_PLAN.md#current-validation-plan).


## Deferred M10.3 completion gates — when components return

The host-tested software candidate is checkpointed locally as bdb5903b. Both
physical modules are unavailable; the following sensor-dependent sequence is
DEFERRED and is not a prerequisite to independent system/power/mechanical work.
Proceed in one sequence: actual module/board inspection → reviewed physical config
and source → separately approved target build/deployment → one bounded VM-OFF
sensor/central session → evidence review → separately approved missing obstacle
stopping/ground measurements. Default strict mode remains fail-closed; explicitly
selected DEMO_DEGRADED has the approved per-sensor warning/restriction behavior.
No acquisition or mock test establishes electrical compatibility, physical stopping
or pivot-side protection. New driver native tests do not close P1 system arbitration,
communication/fault reliability, P3 power/mechanics/ground or P4 final evidence.
Retain English, continuous bounded F/B,90° odometry and two drive-wheel encoders.

## Approved Triple Click candidate — pending source review/build/deployment

[Closeout](M10_TRIPLE_CLICK_SOFTWARE_CLOSEOUT.md) records44 unit groups/242 checks
normal/sanitized,62 actual fake-IO app-loop executions,32 transport/platform native
executions, RF4 lease,5 PC,30 tooling and3 plan-only mock tests PASS. Implementation
is checkpointed6a2ac153 plus Hand fix15e72f78; F-01 eee3941d remains independently recoverable. Hand/Bridge/STM32 builds PASS; no deployment.
Actual hardware click usability/RF5 pairing/mode/F-01 recovery must follow reviewed
candidate configuration and separate approvals; never label RF4 as RF5 deployed.
The [consolidated plan](M10_TRIPLE_CLICK_VM_OFF_PLAN.md) keeps obstacles explicitly
out, uses corrected M10.1 helpers and retains all safety/deadline constraints.
Actual artifact-pinned A/B/C scripts and complete hardware-mocked shell sequence are now prepared in the RF5 runbook; their real session is unexecuted. Deployment identity readbacks/execution approval remain gates.
Voice V3 is unchanged; /pause/actual ACK//resume remains required. Automatic idle
PC notification/audio invalidation is a separate optional feature, not a reason
to retune VAD or transport. R-09 CPU-hang/IWDG scope disposition is mandatory for
whole-system fault acceptance, distinct from optional tuning. No hardware access,
commit of Triple Click, push or powered campaign authorized by this completion.

## Current shortest mandatory path after the RF5 build

1. Review [exact candidate/rollback identities](M10_RF5_BUILD_CLOSEOUT.md). Separately
   approve synchronized deployment, then the prepared two-phase VM-OFF session.
   Keep VM disconnected; no duplicate direction acceptance or redundant identity
   read. Corrected Hand proof fix is part of the eligible candidate.
2. Resolve P0 independent CPU-hang/reset-safe-off gap using the narrowly scoped
   [disposition](M10_WATCHDOG_DISPOSITION.md), not transport/VAD tuning. No full
   R-09/watchdog acceptance while this remains an implementation gap.
3. After reviewed VM-OFF evidence and physical readiness, separately approve only
   missing active HAND/VOICE arbitration/cross-source STOP/communication-loss and
   restoration cases (the retained7 planned START stimuli), preserving all existing
   protections and first-cause attribution.
4. Continue power/mechanics/standalone readiness, then no-rider controlled ground
   reference distance/angle/speed/STOP/latency/range measurements. Unloaded wheel
   directions do not establish ground90° accuracy or system reliability.
5. Physical obstacle modules/wiring/acquisition/obstacle STOP are DEFERRED, not
   closed or implicitly degraded. Resume only when components and separate approval
   exist. Their absence does not block the independent work above.
6. Finish held-out recognition/out-of-grammar/latency evaluation, requirements/scope
   differences, schematic/BOM, evidence restore/report and scoped release checkpoint.
   Keep English, bounded continuous F/B,90° odometry and two drive encoders. No
   optional VAD/PI/transport/UI optimization or cleaner historical-campaign rerun.
