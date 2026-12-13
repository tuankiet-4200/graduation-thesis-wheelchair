# B-Lite — controlled powered bench, operator-led

**Latest operator decision:** physical four-direction motion retained; independent
Dead-man STOP is scoped Hardware PASS from bib2ze16 + separate YES YES, while its
raw overall FAIL remains for a later idle communication incident. No repeated
motion/STOP or active-loss run now: loss/reconnect/no-auto-resume PENDING / DEFERRED.
Next PC Voice dry-run/model completion; no helper expansion or safety waiver.
Future real5–10s loss-test action window needs a separate practical design within
safety constraints, not just a longer helper wait (current request4s). Ground/full
B2/MOTOR-STARTUP-01 still OPEN. [Current closeout](B_LITE_DEADMAN_STOP_HARDWARE_CLOSEOUT.md).
Older next-test instructions below are historical and superseded.

**Current M9.1:** physical movement4/4 observed, with the existing firmware. Do not
repeat direction/Hand/startup proof. Helper's FORWARD-only Motion-state guard was
the six new false START failures; minimal correction91 focused tests PASS.
Use [one release-STOP continuation](B_LITE_M9_1_FOUR_DIRECTION_MOTION_CLOSEOUT.md),
then active loss/reconnect and remaining essential bench gates before ground/Voice.
Full B2/MOTOR-STARTUP-01 OPEN; previous USB-recovery/direction loops are superseded.

**Latest simplification:** use only the terminal first-backward/first-left/first-right
commands in [the current short runbook](B_LITE_POWERED_DIRECTION_STOP_RUNBOOK.md).
They reuse FirstForward; no audio/spd-say/direction-stop mode. Latest identity
failure is explicit ST-LINK DEV_USB_COMM_ERR; restore that USB path once VM OFF,
do not increase timeout or bypass full readback. Firmware/four real FORWARD starts
retained. Earlier speech/proposal/first-start instructions below are historical.

**Current approved tooling continuation is implemented/host-tested:** use
[powered BACKWARD/LEFT/RIGHT + release STOP](B_LITE_POWERED_DIRECTION_STOP_RUNBOOK.md).
One independent case each, speech/bell cues and generous preparation/report
windows; require saved motion/STOP/output inhibition plus actual operator
observations, not a release cue.87 focused tests PASS, new hardware pending.
Firmware/manifest unchanged. Do not repeat FORWARD/Hand proof or use historical
first-start commands below. Existing latch stays until legitimate VM-OFF K0;
no powered K0/retry or automatic next direction. Ground only after essential
bench/startup/source gates pass; full B2/MOTOR-STARTUP-01 remain OPEN.

## Previous review checkpoint: physical motion achieved; first-proof commands are historical

13 December2026: four wireless Hand FORWARD captures prove actual PWM/PI, encoder
motion and Monitor confirmation, with operator-confirmed wheel rotation. All four
full trials remain FAIL/incomplete because Dead-man was not released; the2s
cue-relative ending abort is not measured firmware STOP latency. VM timing per
attempt is unknown; do not retrospectively award procedural admission PASS.
Read [the current offline review](B_LITE_POWERED_MOTION_PROGRESS_REVIEW.md) before
using any older next-action command below. Preserve Hand4/4 and all failed captures.

**Next is tooling-only continuation, not another first-FORWARD/communication loop:**
reuse the existing powered helper for independent BACKWARD/LEFT/RIGHT, pre-brief
the complete short tilt→rotation→release action while inhibited, and distinguish
observed STOP/revocation from a request to release. Allow generous human windows
before activation and after safe inhibition; never extend active firmware safety
deadlines/powered exposure for terminal reading. Accept an observed safe terminal
STOP even before a supplementary release cue; never auto-rearm on session renewal.
That review proposed the continuation; its approved implementation and current
hardware commands are now linked at the top of this runbook.

Final interrupted K0 capture retains generation6 B2_MONITOR/STARTUP_FAILURE after
exactly440ms; FIRST_FAULT precedes the first saved snapshot by12325ms. Operator
confirms a direct Dead-man/FORWARD attempt before the helper; the fault already
existed when it started. PC capture is not a motion interlock, and this record
does not establish helper/Bridge causation or the physical startup failure cause.
Current fault/first record stays intact. A future eligible recovery
must occur VM OFF through existing source/stationary/K0 gates, never K0 with VM ON.
Powered direction/release cases may be combined; Neutral/INVALID/loss/reconnect/
reset/recovery still need independent acceptance. Full B2, ground demo and
MOTOR-STARTUP-01 remain OPEN. Historical preflight/source/fuse limitations remain.

**Current approved correction13December:** Bridge-only line-error STOP/discard/
fresh resync is Implemented/Host-tested/Target-built, hardware pending. Use
[Bridge-only deployment and one live recovery→FORWARD capture](B_LITE_BRIDGE_UART_RECOVERY_RETEST_RUNBOOK.md)
with its new combined manifest, retaining accepted Hand/STM32 artifacts. No Hand
retest or repeat of old switch/boot loops. This supersedes the review-only block
below only for this corrected candidate and bounded operator retest. Genuine
hard latches and all physical/runtime gates remain; physical trigger unresolved.

**Current blocker13December:** stable-VM startup also FAILED at first snapshot:
TRANSPORT2/sequence0, UART/parser/overflow0. Suspend all power/reset/recovery/
FORWARD commands below. No new helper or hardware sequence. Follow the
[offline diagnosis/Bridge-only software proposal](B_LITE_VM_STABLE_BOOT_FAILURE_REVIEW.md).
Single UART_FRAME_ERR→Bridge hard latch/report blockade is reproduced on host;
the episode's exact physical trigger is not uniquely proved. No firmware change,
target build or flash performed in this review. Powered motion remains BLOCKED.

**Current next action13December:** both OUT+ checks failed with soft renewal,
fault0 and no observed STM32 reboot. Follow the requested
[stable-VM idle-only startup](B_LITE_VM_STABLE_BOOT_IDLE_RUNBOOK.md): TB VCC powered
before VM, Bridge EN then MCU RESET/NRST once after VM settles, all USB retained.
No K0/motion.
`idle-vm-on` tooling65 focused tests PASS; hardware pending. Suspend older OFF→ON/
chained-FORWARD commands below. Review idle PASS before proposing stable-VM first
pulse. No Hand test/build/reflash; full B2/MOTOR-STARTUP-01 remain OPEN.

13 December2026. **Hand Mount V2 logical mapping4/4 Hardware PASS; execution-order change is conditionally justified; powered
motion is NOT admitted yet.** Operator replaces the impractical solo manual-encoder
arrangement with a secured, unloaded, wheels-off-ground bench. This moves missing
active tests to a physically contained powered phase; it does not mark them PASS.
Motor/STM32/Bridge safety parameters remain unchanged. The separate final Hand V2
correction/Neutral10 build is recorded in its closeout. No board was accessed,
flashed or reset by Codex. Hand admission is now closed; physical/source/cutoff
gates and powered-profile VM-OFF baseline remain mandatory before powered motion.

**Latest explicit operator decision13December:** baseline profile2 VM-OFF is now
PASS (`baseline-vm-off_00kttptk`), and the operator accepts the existing LM2596/3A
battery-fuse configuration for the single unloaded first FORWARD trial. Protection
review gates are recorded as **operator-accepted conditional admission**; actual
current-limit and fuse characteristics remain unverified. This scoped decision
supersedes the earlier default protection-block wording below for this one trial
only; it does not certify those properties or close later powered/ground gates.
[Decision/evidence and current command](B_LITE_POWERED_PROTECTION_REVIEW.md).
Do not repeat deployment, Hand tests, baseline, Bridge reset or temporary-source
preparation. Use the current accepted preflight record and `first-forward` once.

**Current first-FORWARD workflow correction:** two immediate failures had hard
TRANSPORT2/hold0 in a newly initialized runtime after the historical baseline.
Follow [one continuous live recovery→VM ON→FORWARD](B_LITE_FIRST_FORWARD_COMM_REVIEW.md).
The command now **starts VM physically OFF**, requires an interactive terminal,
cues the VM switch and Enter confirmation inside the capture, then permits PRESS.
No separate baseline/Hand test or repeated readback is scheduled. Bridge EN once
while VM OFF addresses the current no-source state; no automated reset. If the
power transition changes context or faults, cut and stop, no retry.42 host tests
PASS; runtime safety parameters/firmware unchanged. This supersedes older VM-ON-
before-command wording and the need to run the earlier standalone recovery first.

**Latest VM-switch finding:** `first-forward_8wac09wl` did not show STM32 reboot:
continuous counters, same high/session+1 and soft interruption/fault0. Stop the
recovery/first-forward loop. The operator's switch is at LM2596 IN+; next is the
[one existing-hardware output-switch/DMM check](B_LITE_VM_SWITCH_POWER_REVIEW.md#current-physical-topology-and-one-practical-next-action).
Do not run the first-forward command below during this physical diagnosis. No
firmware change, Hand test, K0/Bridge reset or new protection campaign is requested.
The earlier admission/history remains scoped; the latest check is not a powered PASS.

**Current action after operator-completed OUT+ switch relocation:** voltage check
reported satisfactory, fuse/GND/caps retained. Run exactly one
[no-motion VM OFF→ON check with60s preparation](B_LITE_VM_OUTPUT_SWITCH_CHECK_RUNBOOK.md).
The optional explicit `--then-forward` continues only after CHECK PASS to one fresh
press/FORWARD in the same capture; no second toggle/readback. Do not repeat wiring,
Hand tests, a separate baseline, Bridge resets or old failed procedures below.
53 focused tooling tests PASS; the new hardware result is still pending. Numeric
readings not supplied for the relocation are not invented. Runtime parameters and
prior conditional source admission stay unchanged.

## Decision and residual risk

Current integration and final Hand Mount V2 logical direction mapping4/4 are hardware PASS;
old-mount4/4 is retained separately;
zero-feedback startup Monitor is observed. Release STOP is PARTIAL, Neutral STOP
NOT EXERCISED, independent INVALID/active loss/reconnect/reset coverage incomplete.
Current host normal+ASan/UBSan coverage includes these paths and real output-gate
code with fake peripherals; it is not physical safety evidence. The46 STOP tooling
tests are host tests, not motor STOP tests. Previous evidence stays unchanged.

For a **single short, unloaded startup trial only**, containment and a tested
independent energy cutoff can mitigate the risk of unverified active stop/reset
behavior. They do not prove the missing behavior. First-pulse success permits the
next bounded bench case, not ground operation or full B2 acceptance. No person sits
on/rides the model. MOTOR-STARTUP-01 remains OPEN until actual startup evidence is
reviewed; one successful pulse alone does not establish repeatability/load adequacy.

Approved sequence: physical bench preflight + new Hand VM-OFF admission → one
controlled startup → actual wheel direction/encoder feedback → independent STOP,
INVALID, loss/no-auto-resume and essential reset/recovery on the bench → ground Hand
demo only after acceptance → Voice integration. No old UART/ORE campaign resumes.

## Gate H — Hand Mount V2 CLOSED: logical mapping4/4 Hardware PASS

[Final offline closeout](B_LITE_HAND_MOUNT_V2_HARDWARE_CLOSEOUT.md): full Hand
readback SHA256 PASS, Neutral/button40/40 PASS and FORWARD/BACKWARD/LEFT/RIGHT
logical mapping PASS on the current combined manifest. RIGHT has4 coherent raw
mapping snapshots, new START/generation4→5 and safe VM-OFF ending. No additional
Hand/Neutral/button/direction retest, Hand/Bridge flash/readback or recalibration
is scheduled. Keep the same mounting and comfortable verified Neutral. If mounting
or calibration has actually changed since acceptance, stop rather than silently
reusing the result. Physical powered wheel direction remains unverified.

## Gate P — essential physical preflight

Operator currently reports: fuse3A installed; switch reachable with the other hand;
7.4V nominal pack/about7V measured feeding a buck set to VM5V; frame support leaves
both wheels free. These are useful updates, not completed protection measurements.
Type/time curve/DC interrupt rating/fuse location, actual current-limiter device/
setpoint/behavior and the other checks below remain to be recorded.

| Required before live motion | Evidence/decision |
|---|---|
| Secure fixture | Positively retain chassis against reaction torque/sliding/tipping; both drive wheels and leads clear for all directions. No balancing loose blocks, ground contact, nearby hands or clothing |
| Independent VM cutoff | In a separately started physical preflight, use the still-installed VM-OFF firmware, Hand released and outputs inhibited to check the existing power path without commanding motion. Demonstrate switch removes motor VM even while USB/logic remain powered; record VM on/off readings and residual discharge, then leave VM disconnected. Free hand can cut power without reaching near wheels or releasing a fixture. Software, USB cable, K0 and STBY alone are not this cutoff |
| Fuse/source | Record3A fuse marking/type/time curve/DC voltage/interruption rating and location near source positive ahead of downstream unprotected leads. Review against wire/connectors, buck/driver/motor ratings and available fault current. A3A label alone is not driver protection |
| Current limitation | Identify actual device and numeric limit/response, acceptable for the weakest path component and both motor branches. An LM2596 label/internal protection is not evidence of a user-set motor-safe current limit. If present battery/buck protection cannot be justified, remain BLOCKED until a suitable current-limited arrangement is available; do not invent a setpoint |
| Voltage/polarity | Retain **VM5.0V nominal through the existing buck** and logic/encoder3.3V. Record actual rail/polarity and motor voltage rating. No direct7–8.4V pack feed in this plan. Observe rail sag/current during the pulse if existing instrumentation permits; unobserved dynamics remain a limitation |
| Ground/routing | Existing common signal/power GND, correct A RIGHT/B LEFT motor/encoder connections; motor current does not flow through small signal/USB return wiring. No pin/protocol changes |
| Decoupling | Verify existing470µF/16V near VM/GND, polarity/rating and actual local high-frequency bypass on VM/VCC. Bulk alone does not prove local decoupling. Toshiba's reference uses10µF +0.1µF at each supply, close to IC; inspect actual module population, do not add wiring blindly |
| STBY/boot | Existing external10kΩ STBY→GND present and effective; no tying STBY HIGH. Before connecting motor VM, powered-profile safe boot/baseline must show STBY LOW/CCRs0, PI/authority0; verify actual idle STBY with existing means |
| Solo abort | Hand on controller, other hand at cutoff, audible cues tested; no need to watch terminal while gesturing. Independently release/cut VM after about1s of actual wheel rotation (or earlier on cue/abnormality), even if host/audio stalls. Do not time from the tilt cue or react to a RUNNING snapshot. If a physical action would prevent reaching cutoff, do not run that case |

TB6612 standby is high-impedance: output inhibition/removing power can leave wheels
coasting, not active braking. The fixture/clearance must contain that coast. PWM20%
does not cap peak/stall current. Datasheet limits depend on pulse duration/thermal
conditions, not the fuse label. See [Toshiba datasheet §§Operating Range, Control,
Application](https://toshiba.semicon-storage.com/info/datasheet_en_20141001.pdf?did=10660),
[TI LM2596 device protection](https://www.ti.com/product/LM2596) and the retained
[power-protection history](../hardware/POWER_PROTECTION_STATUS.md).

**Any essential item unverified/unavailable = no powered motion.** No requirement
to buy an analyzer, add measurement wiring, turn encoders by hand or find an assistant.
This does not assume an adjustable current-limited supply is already owned.

**Latest deployment/baseline update13December:** powered STM32 flash/readback
`deployment/flash_zjlx6x42` PASSED; do not repeat deployment below. The first
profile2 VM-OFF baseline failed with TRANSPORT2, advancing RX but sequence0;
no K0 cue was eligible. Follow only the [one bounded Bridge EN + conditional K0
recovery procedure](B_LITE_POWERED_BASELINE_BOOT_REVIEW.md#exactly-one-bounded-operator-procedure--vm-physically-disconnected).
No firmware/Hand retest/reflash is needed. Powered motion remains BLOCKED. Historical
failed baseline cannot satisfy preflight; only a new successful result may replace
that reference. Stop if the bounded recovery fails; no reset/baseline loops.

## Exact artifact and local verification

Current combined manifest (new Hand, unchanged motor peers):
`docs/testing/evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json`.
Powered STM32: **34156bytes**, SHA256
`849f71505b561a0295e77b8e787ff938513d9ef29564fc9482f193ca294b66ff`,
`ICR_LITE=1`, `B2_ALLOW_VM=1`, runtime profile2, wire3/snapshotv3/88words.
VM-OFF image33984bytes/SHA1cb0ccaf792c… cannot drive motors. Hand and Bridge are
already verified; retain both running images. Do not repeat their flash/readbacks. Both STM32 images are unchanged; no target rebuild needed.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_hardware.py --verify-local --phase powered \
  --manifest docs/testing/evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json
```

Local hashes/build records are verified offline. The command prints the immutable
manifest's original software-phase status; its NOT FLASHED label is historical,
not a reason to repeat the accepted Hand deployment. Current hardware status is in
the final Hand closeout. Installing the existing powered
STM32 candidate is a **later operator hardware deployment, with VM physically OFF**;
Codex does not execute it. First complete and record Gate P physical checks
(except the powered-profile baseline which follows deployment). Then, VM physically
OFF, the operator deploys only STM32 using:

<details>
<summary>Historical powered STM32 deployment command — already PASS; do not repeat</summary>

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_hardware.py --flash --phase powered \
  --manifest docs/testing/evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json \
  --session docs/testing/evidence/B_LITE/hardware/powered_bench/deployment \
  --stlink 37FF71064E57343643E71443
```

Require FLASH/VERIFY/full READBACK exact hash. It resets STM32 as part of deployment;
never run it with VM connected. Mismatch/failure means stop, not reflash loops.


</details>

## Powered-profile baseline with VM still OFF

Deployment is already PASS. For the one current recovery attempt, first follow
the linked Bridge EN procedure above. Keep VM disconnected, Hand released at the
unchanged verified Neutral; no Hand reset/recalibration. This helper is specifically profile2; the existing `b2_policy_retest.py`
hardware modes always select VM-OFF and must not be used as powered commands.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b_lite_powered_bench.py baseline-vm-off --vm-off-confirmed \
  --manifest docs/testing/evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json \
  --session docs/testing/evidence/B_LITE/hardware/powered_bench
```

State-driven READY window≤30s; no fixed10s cue. K0 once only on an eligible
existing-hard-fault cue while VM physically OFF; otherwise no K0. No Hand press.
Stable final READY≥2s in one session, RX/accepted-sequence progress, valid real feedback,
no authority/intent/START, STBY/CCR/PI/duties0 required. Full profile2 flash readback
is repeated read-only by capture. Failure stops; no reset/baseline loop. Save printed
`operator_result.json` path. It is a baseline gate, not powered acceptance.

Prepare the current [preflight JSON template](evidence/B_LITE/HAND_MOUNT_V2/final_acceptance_20261213_01/preflight_template.json)
and [physical record template](evidence/B_LITE/HAND_MOUNT_V2/final_acceptance_20261213_01/power_protection_template.md).
Only the Hand gate is already true from actual reviewed evidence. All physical
booleans remain false. These templates are preparation, not synthetic measurements.
Create operator working copies once (refuses overwrite; preserve any prior record):

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B - <<'PY'
from pathlib import Path
source = Path('docs/testing/evidence/B_LITE/HAND_MOUNT_V2/final_acceptance_20261213_01')
root = Path('docs/testing/evidence/B_LITE/hardware/powered_bench')
pairs = [('preflight_template.json', 'preflight_20261213_01.json'),
         ('power_protection_template.md', 'power_protection_20261213_01.md')]
assert not any((root / target).exists() for _, target in pairs), 'Existing record preserved; open it, do not replace'
root.mkdir(parents=True, exist_ok=True)
for name, target in pairs:
    with (root / target).open('x') as output:
        output.write((source / name).read_text())
    print(root / target)
PY
```

Edit those two files in the IDE: record actual measurements/component markings,
set a gate true only after its check, and paste the **printed successful**
`baseline-vm-off_*/operator_result.json` path into `powered_profile_VM_OFF_baseline`.
Do not use an old VM-OFF-profile result or merely set every boolean true. Keep
Hand evidence path pointing to the new final4/4 acceptance JSON. No numeric current
limit is assumed or prescribed without the actual component/source ratings.
Missing essential current protection, accessible cutoff or fixture means BLOCKED.

Verify the completed records locally, still with VM OFF (no board access):

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b_lite_powered_bench.py verify-preflight \
  --preflight docs/testing/evidence/B_LITE/hardware/powered_bench/preflight_20261213_01.json \
  --manifest docs/testing/evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json
```

PASS checks candidate hashes, actual current Hand4/4 acceptance, baseline result
and its file hashes plus recorded gate attestations. It does not electrically
certify fuse coordination, current limiting or physical VM removal. An incomplete
record stops before any device access; do not waive missing gates for the demo.

## One first powered FORWARD attempt — only after every gate passes

Start at released Neutral with **motor VM physically OFF** and logic power
unchanged. For the current no-source fault perform the one Bridge EN described
in the linked review, then run exactly once. Enable VM only at the live cue,
press Enter while Hand is still released, then place the free hand at cutoff.
Any twitch/motion at idle: cut VM and stop immediately.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b_lite_powered_bench.py first-forward --vm-off-confirmed \
  --preflight docs/testing/evidence/B_LITE/hardware/powered_bench/preflight_20261213_01.json \
  --manifest docs/testing/evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json \
  --session docs/testing/evidence/B_LITE/hardware/powered_bench
```

| State cue | Operator action; no absolute gesture schedule |
|---|---|
| Live VM-OFF recovery≤30s | Keep VM physically OFF/Hand released/Neutral; K0 once only if fresh-source cue appears. No separate baseline |
| VM ON confirmation≤30s | Enable VM only at cue; with Hand released press Enter to confirm, then keep free hand at cutoff. Capture watches context before/after. No K0/reset/retry after this cue |
| Live READY after VM ON | Stable current source/READY2s automatically checked; no PRESS before confirmation |
| PRESS DEAD-MAN≤30s | Press and hold at Neutral; allow≥5s preparation and WAIT for actual fresh-intent verification. Do not tilt just because a clock interval elapsed |
| Verified intent / FORWARD≤15s | Lower fingertips naturally, keep held, observe actual wheel directions. Do not monitor or react to a RUNNING snapshot within440ms |
| Actual START + feedback or pulse budget | The helper automatically saves coherent START/targets, output and real encoder/Monitor proof if available. It cues RELEASE/CUT as soon as positive feedback+MM_RUNNING are saved, or at the short host budget1s from **actual target START**, whichever comes first |
| RELEASE/CUT VM, safe ending≤30s | Release while still in pose and physically cut VM with the other hand, then Neutral. Independently cut after about1s of actual wheel rotation even if the helper is silent/stalled; sooner for any abnormality |
| DONE | Keep VM OFF/Hand released. Save output/evidence and report actual wheel direction, cutoff and action deviations. No immediate repeat |

The15s tilt window does not permit15s powered rotation. The brief pulse budget
starts only with a measured target START, **not**1s after the direction cue. It is
an energy bound for the host plan, not a new firmware timeout or guaranteed
hardware cutoff. Source120/160/200ms freshness,440ms startup Monitor, target4s run
bound, PI200permille/CCR160 cap and all fault gates remain unchanged. CLI polling
can block/delay; the operator's independent cutoff and physical containment remain
essential. Both hands may stay on Hand/cutoff throughout; no keyboard response or
live-terminal timing is required once the trial begins.

One fresh START maximum. No source resync retries, K0 or second gesture in the
powered attempt. Missing intent, fault/hold/new error, wrong targets, unsafe output,
reset, extra START, lost session or expired window aborts with RELEASE/CUT. The
host capture ends normally only after safe inhibited ending; failure/interruption
also saves evidence but never removes physical motor power. No immediate retry,
voltage boost or gain change. If the operator cuts/releases early, preserve that
safe-abort evidence; do not chase a missing snapshot by repeating pulses.

Immediately abort/cut VM for wrong wheel direction, one wheel stationary/struggling,
fixture/lead movement, rail collapse, current-limit operation, abnormal sound/smell/
heating, unexpected START or failure to inhibit. Keep hands away from rotating wheels.
Save the latched fault/first record; no K0 to erase context before review.

Review actual vehicle-forward wheel rotation A RIGHT/B LEFT, fresh normalized
encoder signs/speed, Monitor confirmation if reached, current duty≤200permille,
CCRs≤160 and safe post-release output. Snapshot polling does not prove PWM waveform,
precise physical stop time, current peaks or fuse coordination. A short pulse that
ends before MM_RUNNING cannot be promoted to sustained-startup PASS.

## Shortest route after reviewed first startup

Reuse fixture/cutoff and actual motor-provided feedback; no manual encoder campaign.
Each bounded case needs its own fresh Neutral/release/press; do not sweep held intent.

1. Confirm the other actual motor directions/encoder signs on the new mounting,
   then independently release STOP and Neutral STOP/no held resume. The first
   pulse can count for release STOP only if raw cause/timing is independent.
2. INVALID while running → inhibit/revoke → VALID returns held without resume.
3. Genuine Hand/source loss → timeout, held reconnect/boot without auto-START →
   release/VALID Neutral/new press works. Transient link recovery alone needs no K0.
4. Essential active Hand/Bridge/STM32 reset and local hard-fault recovery; distinguish
   physical board/event, prove active precondition and first-record preservation.
   Arrange actions in reach of cutoff; otherwise defer, not improvise. Existing
   VM-OFF reset helpers are not powered scripts. No deliberate stall/encoder rewiring
   or further powered reset automation is prepared in this review.
5. Only after independent bench safety acceptance, repeatable startup/source adequacy
   and resolution of MOTOR-STARTUP-01: controlled ground Hand phase. Then Voice.

The above later cases need their bounded operator phase/runbook after the first
result is reviewed; do not execute them ad hoc during this first attempt. Every
missing case stays OPEN/PARTIAL/NOT RUN. No powered/full B2/ground PASS is declared
by this preparation. Hand-only source/build work is recorded separately; no motor
firmware change or board flash/reset/hardware operation was performed by Codex;
no stage/commit/push.

## Preparation verification scope

Only host tooling and documentation changed in this transition. The subsequent
[boot review](B_LITE_POWERED_BASELINE_BOOT_REVIEW.md) adds a current-session recovery
anchor correction and WAIT SOURCE explanation;29 focused powered-helper tests PASS.
The preceding transition had26 powered-helper
regressions and19 single-direction compatibility tests PASS, device calls mocked.
Actual delay windows, fresh/session/sequence gates, coherent targets, short pulse
budget from actual START, current output+encoder proof, fault/error abort, no K0
with VM ON, safe ending and preflight/no-device gates are covered. Candidate local
hash verification passes; no firmware source/build/manifest change. This prepared
powered orchestration is **Implemented/Host-tested, not Hardware-verified**.
[Logs and preservation checks](evidence/B_LITE/HAND_MOUNT_V2/final_acceptance_20261213_01/).
