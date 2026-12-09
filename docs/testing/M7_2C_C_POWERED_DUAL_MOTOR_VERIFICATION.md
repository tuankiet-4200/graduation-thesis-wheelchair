# M7.2C-C — Powered Dual Motor PI Hardware Verification

08/12/2026 · **M7.2C-C — Conditional Hardware PASS (Dual Motor Closed-Loop PI,
Unloaded Bench,with Known Intermittent Startup Limitation)**.
Generation9 remains a genuine failed dual startup trial. Successful retries and
steady-window tracking do not validate startup reliability,loaded operation,
ground motion or the entire M7.2 milestone.

Branch `feature/demo-runtime`,starting/final HEAD
`a0a2ea8d4508c6de590d3f281aea9c7720b64a6f`. A/B/C-A/C-B remain uncommitted;
C-B is CLOSED Conditional Hardware PASS. This task was offline evidence/documentation
only,no hardware/ST-LINK/SWD,flash/reset/halt,motor command,firmware/configuration/
gain change,rebuild,delete/clean/revert,ignore-rule edit,stage,commit or push.

[Originals/provenance](evidence/M7_2C_C_POWERED_DUAL/README.md) ·
[Full independent audit](evidence/M7_2C_C_POWERED_DUAL/audit.json) ·
[Manifest](evidence/M7_2C_C_POWERED_DUAL/manifest.json) ·
[Current Git hygiene/allowlist](M7_2_GIT_HYGIENE_AUDIT.md).

> **Corrigendum2026-12-09:** the earlier "3A fuse" description was incorrect.
> Operator confirms no external fuse has ever been installed, including these
> M6–M7.3 bench trials. Fuse installation is planned for full assembly.
> [Current protection limitations/gate](../hardware/POWER_PROTECTION_STATUS.md).
> Original raw acquisitions/manifests and functional classifications are unchanged;
> BMS thresholds/response and full-path protection remain unverified.

## Exact identity and source readiness

All four existing artifacts match supplied SHA-256;offline nm/ELF→BIN extraction
also agrees,no compilation or device operation:

| Artifact | SHA-256 |
|---|---|
|Powered ELF |`12a1b882f21ec2ad1dcd97ece66fda44ebeadce9382770685685bc2d8c9a6638` |
|Powered BIN |`708045088042119b048e63d4d9a8e565cbc18a883c4ef2d27b2aba44d954834e` |
|Logic ELF |`aedaa60a477ad53b802436915426f31a9916559357a0bb858b3e852e10383df9` |
|Logic BIN |`a47cfe75d0abce5f3741b9b2002606d94779f45757fbd68f4f9e39cb581e2503` |

Powered ABI version459266(0x70202),profile2,allow_vm1,snapshot536bytes,record176,
capacity232,trace40928bytes match source,actual artifacts and every acquisition.
No C-C flash was performed per operator;archived commands are RAM uploads/mailbox
writes only. Snapshot IDs/run generations continue the C-B session. ELF attribution
uses exact local identity,per-acquisition metadata and user account,not a fabricated
new MCU flash hash/readback. Existing hardware-tested artifacts are not overwritten.

Pre-power source-readiness capture `/tmp/m72_powered_capture_ac5q9e6q`:
ID45/seq90,tick3276280,DISABLED,run14/ACK3594,positionsA−482/B7,valid/fresh0RPM,
PI/I/effort/CCR/driver/STBY command0,faults0. Operator retained Li-ion2S1P nominal
7.4V/2000mAh,main switch,LM2596 nominal VM5V,TB6612FNG,two GA12-N20,
common ground and existing bulk capacitor. These are reported nominal configuration,
not new current/capacity/protection certification.

Operator accepted readiness/static voltages and reported no significant observed
voltage sag during retries. Exact GPIO/VM/current readings,BMS ratings,dynamic
waveforms and thermal margins were not supplied. Ordinary voltage observations
do not exclude short transients.373 archived RAM CLI calls report probe3.30V358
and3.29V15 times;these are not motor-rail or individual GPIO measurements.

## Preservation, recovery and publication

**812 original files /3,303,404bytes** from26 directories plus auxiliary helper:
811 hardware evidence files/3,294,544bytes and `/tmp/m72_analyze_dual.py`8860bytes.
All copied bytes/size/SHA match sources;source paths and original names retained;
no temporary evidence deleted. Auxiliary analysis was not executed or trusted in
place of this independent recomputation.

**41 coherent frozen snapshots**,IDs45..85/publish sequences90..170,match original
binary/JSON and request/before-frame-after uploads.274 RAM reads/99 RAM writes
have successful logs,selected SN `37FF71064E57343643E71443`,HOTPLUG,valid RAM bounds
and allowed mailbox/capture writes. Logs are parsed as data,never executed.

**15 trace acquisitions** contain eight unique C-C trials plus a prior C-B gen7
carryover and six duplicate acquisitions. All binary/JSON/header-payload-header
uploads agree. Unique C-C records=**754**;unique including historical gen7=822;
all acquired records including duplicates=1458. Prior gen7 bytes match preserved
C-B trace exactly and are not counted as a ninth C-C trial.

Generation11 has no separately listed trace directory. Its complete51-record
binary and matching JSON/publication uploads were recovered from
`m72_powered_BOTH_FORWARD_zxzoc861/previous_trace.*` in the full next-run directory.
Gen12 `before` provides a later disabled/complete observation of gen11. This is
original evidence,not reconstructed/fabricated records. All auto-downloaded prior
traces are kept and shown to precede subsequent ENABLE writes.

## Eight-trial matrix — including failure

| Gen /seq | Command /requested ms | Actual ms | Running A/B counts | Post-tail A/B | Tail final A/B | Max CCR A/B | Result |
|---|---|---:|---|---|---|---|---|
|8 /16 |BOTH_FORWARD /100 |100 |-21/+26 |-10/+14 |-513/+47 |102/100 |Functional bench PASS;not reliability acceptance |
|9 /18 |BOTH_FORWARD /500 |500 |-2/+185 |+2/+18 |-513/+250 |157/104 |**STARTUP FAIL**,PI/deadline/output PASS |
|10 /20 |RIGHT_FORWARD /500 |500 |-98/+0 |-14/+0 |-625/+250 |157/0 |Diagnostic A-only PASS |
|11 /22 |BOTH_FORWARD /500 |500 |-113/+193 |-9/+19 |-747/+462 |159/102 |Functional bench PASS;not reliability acceptance |
|12 /24 |BOTH_FORWARD /500 |500 |-149/+192 |-19/+18 |-915/+672 |140/104 |Functional bench PASS;not reliability acceptance |
|13 /26 |BOTH_FORWARD /4000 |4000 |-2464/+2482 |-28/+38 |-3407/+3190 |132/120 |Functional bench PASS;not reliability acceptance |
|14 /28 |BOTH_BACKWARD /4000 |4000 |+2467/-2480 |+38/-37 |-902/+673 |156/121 |Functional bench PASS;not reliability acceptance |
|15 /30 |BOTH_FORWARD /3000 |809 |-338/+356 |-20/+24 |-1260/+1053 |108/102 |Functional bench PASS;not reliability acceptance |


Every trace complete1,dropped0,faults0;500ms tail. Seven deadline trials end reason4
at exact configured duration by firmware timestamps;gen15 is active STOP reason3.

Gen8 both encoders change in requested direction;running peaks6.0/7.285714RPM,
not steady-state tracking. Gen9 A running−2/post+2,total0 despite logical effort197,
CCR157;A peak running0.428571RPM and no sustained5RPM crossing. B running+185/post+18,
peak19.285713RPM. Operator saw only left wheel rotation. Therefore **dual startup/
movement FAIL** while independently verified PI computation,deadline and output
shutdown PASS. Fault flags remaining0 show **motion-monitor coverage gap**,not
successful detection of a stall fault.

Gen10 right-only diagnostic:operator saw A rotate,B stationary;A running−98/post−14,
peak27RPM,max logical197/CCR157,three blocked integral updates. It shows A can
operate individually,not why gen9 failed. Gen11/12 retries both moved per operator
and simultaneous encoder estimates exceed5RPM in the same running samples.
First5RPM times340/80ms and240/80ms;blocked updates1/0 and0/0. Two successes do
not resolve intermittent startup reliability.

No proven root cause:limited starting torque,initial rotor position,friction,
short supply transients or intermittent electrical issues remain possible.
No gain/PWM increase,mechanical diagnosis or firmware repair was performed.

## Tracking and mismatch — full recomputation

All100 active PI samples per wheel per4s trial,2000..3980ms inclusive;400 wheel
samples. Directional magnitude for error/tolerance/overshoot,population std,RMSE
against30RPM. Mean duty is absolute logical duty. Overshoot,max duty,first5RPM and
settling use all running PI samples. Settling=earliest sample from which all
remaining running samples are27..33RPM,with≥25 samples remaining;no interpolation.

| Metric | Forward A | Forward B | Backward A | Backward B |
|---|---:|---:|---:|---:|
|Signed mean RPM |29.618571 |29.511428 |-29.700000 |-29.515714 |
|Relative mean error % |1.271430 |1.628573 |1.000001 |1.614287 |
|Population std RPM |0.432390 |0.415604 |0.329192 |0.452158 |
|RMSE RPM |0.576584 |0.641427 |0.445385 |0.662556 |
|Overshoot % |1.428566 |1.428566 |1.428566 |1.428566 |
|Observed settling ms |1320 |1400 |1140 |1360 |
|Mean logical duty % |15.515000 |14.637000 |15.369000 |14.754000 |
|Maximum logical duty % |16.500000 |15.000000 |19.600000 |15.200000 |
|Within27..33 % |100.000000 |100.000000 |100.000000 |100.000000 |
|First estimated5RPM ms |200 |80 |300 |80 |


| Mismatch metric(directional A−B) | Forward | Backward |
|---|---:|---:|
|Mean RPM |0.107143 |0.184286 |
|Mean absolute RPM |0.287143 |0.330000 |
|Maximum absolute RPM |0.857143 |1.285715 |
|RMSE RPM |0.390447 |0.471429 |
|Mean absolute % of target |0.957143 |1.100000 |
|First5RPM difference ms |120 |220 |


All rounded values match supplied results within six-decimal precision. ±10% is
**provisional engineering/demo criterion**,not official assignment requirement.
These are encoder-estimator quantities using nominal1400CPR,not independent RPM
measurement. First5RPM is an estimator threshold,not mechanical startup instant.
Tracking agreement is not position synchronization,straight-line motion or ground
validation. Operator saw A start later in both4s directions;estimator differences
120/220ms are retained without calling them instrumented startup delays.

## Full PI/output audit

All**754 unique C-C records** and both wheel fields checked,including failed gen9.
All**1052 active PI updates** match exact binary32 operation boundaries of accepted
core:1037 accepted integral steps,15 blocked,zero integral-clamp events. Blocks:
gen9A11,gen10A3,gen11A1,others0. Separate controller histories/reset/enables/signs
and dynamic effort differences agree;no C-A zero-feedback plateau assumption.

Additional1418 available active/inactive100ms position endpoint pairs reconstruct
RPM with A normalization−1/B+1. Early/STOP-phase endpoints absent from20ms trace
are not invented;the full10ms raw history is not available. All frozen raw/estimator
fields also verify wrap representation,timing,validity,freshness and RPM/mps formula.

Electrical duty is−logical for A,same for B;every CCR equals
floor(800×abs(logical)/1000),duty≤200permille/CCR≤160. Applied field is normalized
signed CCR×1.25 when STBY commanded HIGH. This verifies **recorded registers and
command-equivalent effort**,not measured PWM/current/voltage waveform. PWM20kHz
remains configured only. Inactive B in diagnostic gen10 stays uncommanded/counts
fixed;shared STBY is not established independent high impedance for that channel.

Recorded control dt20ms;normal trace intervals20ms,gen15 has one9ms termination
transition interval. Max ages by gen8..15 are1,0,3,1,4,3,8,2ms. Both sample generations
advance before PI reuse. Shutdown clears both PI/I/duties/compares/authorization/
driver/STBY;counts/speed continue naturally for500ms tail(26 disabled records per
trial),not forced to0. No physical fault injection,precise jitter/WCET or STOP
latency is established by these timestamps or HOTPLUG access.

## Additional timing distinction — generation12 B count

Trace tail ends4078564ms with **B672**,consistent with running+192 and post-tail+18
from initialB462. Later frozen capture4165110ms reports **B670**,as does gen13
`before`;A stays−915. The86,546ms gap has no continuous trace. Thus there is an
additional **−2 count change outside the recorded500ms tail**. Both original
binary/JSON pairs are internally consistent. Reported late final670 is supported,
but must not replace the trace-tail672 or imply post-tail+16 within500ms.
Cause remains unresolved;no inference of mechanical motion,backlash,manual
repositioning,electrical noise or restart is made. This is an added observation
limit alongside startup reliability,not a silently corrected experimental value.

## Dual active STOP and final stationary

Gen15/run30 BOTH_FORWARD,requested3000ms,start4701632,termination4702441:
**809ms actual**,2191ms before deadline,reason3,end4702941,67records,500ms tail.
RUNNING frozen4701958 shows both enabled/STBY HIGH,encoder speeds≈15.857/17.571RPM.
Last running estimates≈23.571428both;termination≈23.142857both,PI/I/effort/
authorization cleared. Running counts−338/+356,post−20/+24,finalA−1260/B1053.
STOP-after4702778,observe02 4703578,final4711879 remain disabled. Sustained zero
estimated RPM after termination:A200ms/B180ms. These are not independently measured
mechanical stopping times;809ms and the9ms trace transition are not STOP latency.

MR_STOP3 differs from MC_STOP2. Actual operation writes level `mailbox.stop=1`,
no new request sequence,so ACK remains **7694=0x1E0E=(30<<8)|BOTH_FORWARD14**.
Both PI/reset/output and captured ACK agree with archived writes/source semantics.

Final STOP4785772;stationary01 4786577(ID84/seq168),stationary02 4789456(ID85/seq170).
CaptureΔ2879ms;raw timestampsΔ2880ms/288samples for both wheels,10ms average by
firmware time. All DISABLED,run30/ACK7694,positionsA−1260/B1053,valid/fresh0RPM,
PI/I/effort/CCR/driver/STBY0,faults0,no observed restart. This does not make
unrecorded intervals continuous monitoring or prove zero transient SWD interruption.

## Offline verification and unchanged state

```sh
python3 docs/testing/evidence/M7_2C_C_POWERED_DUAL/verify_archive.py --originals --artifacts --preservation
(cd tests/pi_bench && python3 test_helper.py)
git diff --check
```

Full evidence/artifact/preservation verifier and16 existing offline helper tests
PASS. Existing C-B pure binary32/codec helpers are reused;new traces/metrics and
mismatch recomputed independently of auxiliary analysis output. No comprehensive
build/regression/sanitizer rerun;those belong to later M7.2D.2349 task-entry files
unchanged outside five current-status/Git-audit documents,including483 firmware
files/173 build artifacts,accepted A/B/C-A/C-B originals/docs/metadata and IDE file.
No existing ignore rule edited;new330 RAM BINs remain ignored and explicitly
listed with previous338 C-B bins in the refreshed checkpoint allowlist.

## Retained configuration and ground-motion gate

Kp4,Ki10,target magnitude30RPM,cap200permille,PWM configured20kHz,encoder10ms,
window100ms,PI20ms unchanged for unloaded bench. Not globally optimized or validated
under load. Source ordinary-voltage observations and successful retries do not
establish current/thermal/transient margins or resolve startup failure.

Before powered ground motion,require as **pending,not implemented**:

- Resolve or adequately mitigate intermittent startup failure.
- Bounded startup/no-motion detection and persistent wheel-speed mismatch detection
  where appropriate.
- Global safe shutdown if one commanded wheel fails to move;explicit recovery/rearm.
- Further source/protection and loaded-motion assessment.

No M7.3/M7.4 implementation or ground-motion authorization. Entire M7.2 remains
in progress;stop at review before M7.2D,retaining failed gen9 and gen12 late-count
uncertainty. Git source/evidence remains uncommitted;no stage/commit/push in audit.
