# M7.2C-B — Powered Single Motor PI Hardware Verification

08/12/2026 · **M7.2C-B — Conditional Hardware PASS (Single Motor Closed-Loop PI,
Unloaded Bench)**. Scope: separately operated individual motors,encoder-derived
closed-loop response,recorded output/deadline/STOP behavior and operator-observed
rotation. No simultaneous dual-motor,loaded tracking,ground-motion or entire M7.2
Hardware PASS. M7.2C-A VM-OFF Hardware PASS remains unchanged.

Branch `feature/demo-runtime`,starting/final HEAD
`a0a2ea8d4508c6de590d3f281aea9c7720b64a6f`. This task was strictly offline:
no ST-LINK/SWD,flash/reset/halt,motor command,VM enable,implementation change,
staging,commit or push. Accepted M7.2A/B/C-A remain uncommitted.

[Archive/provenance](evidence/M7_2C_B_POWERED_SINGLE/README.md) ·
[Full audit/metrics](evidence/M7_2C_B_POWERED_SINGLE/audit.json) ·
[Manifest](evidence/M7_2C_B_POWERED_SINGLE/manifest.json) ·
[Git hygiene and checkpoint inclusion audit](M7_2_GIT_HYGIENE_AUDIT.md).

## Identity, flash and boot

Exact existing tested powered ELF:
`firmware/stm32_controller/M72_PI_Powered_Bench/STM32_GPIO_Register_M72_PI_Powered_Bench.elf`.
SHA-256 `12a1b882f21ec2ad1dcd97ece66fda44ebeadce9382770685685bc2d8c9a6638`.
BIN SHA-256 `708045088042119b048e63d4d9a8e565cbc18a883c4ef2d27b2aba44d954834e`.
Logic ELF/BIN also retained and verified:
`aedaa60a477ad53b802436915426f31a9916559357a0bb858b3e852e10383df9` /
`a47cfe75d0abce5f3741b9b2002606d94779f45757fbd68f4f9e39cb581e2503`.
Offline nm/layout and ELF→BIN extraction match existing binaries;no rebuild.
Version0x00070202(459266),profile2,allow_vm1,snapshot536bytes,record176bytes,
capacity232,trace40928bytes agree with accepted source/artifacts and all observations.

Flash log `/tmp/m72-powered-flash.eX1fNZ.log` reports CubeProgrammer2.23.0,
SN `37FF71064E57343643E71443`,probe3.30V,device0x413,512KB,powered ELF name,
download verified and software reset successful. Per-operation ELF metadata
matches the exact local ELF. Identity attribution combines the user's confirmation,
metadata and flash log;the log itself does not embed SHA,no new MCU readback occurred.

| Boot/stationary | ID /publish seq | Capture tick ms | Both samples | Raw tick ms |
|---|---|---|---|---|
|Boot |1 /2 |11523 |1152 |11520 |
|Stationary1 |2 /4 |13568 |1356 |13560 |
|Stationary2 |3 /6 |16451 |1645 |16450 |

All state DISABLED,init1,faults0,positions0,valid/fresh0RPM,both PI disarmed,
I/duties/compares/applied0,driver disabled,STBY command LOW. Raw progression
2040ms/204 samples and2890ms/289 samples is10ms average by firmware time.
Operator reports acceptable static GPIO/supply voltage checks;exact numerical
GPIO/VM/supply readings were not provided. Do not substitute probe voltage:
376 RAM CLI records report3.30V365 times and3.29V11 times;flash separately3.30V.
No electrical waveform instrument measurements were supplied.

## Originals and full audit

All27 listed directories,one flash log and optional analysis helper are present.
**827 files /4,175,066bytes** preserved byte-for-byte with original paths/SHA:
826 hardware evidence files /4,167,230bytes plus auxiliary
`/tmp/m72_analyze_single.py`(7836bytes). Auxiliary code is archived but was not
executed or used instead of the independent verifier. No temporary evidence deleted.

**44 frozen snapshots** IDs1..44/publish sequences2..88 match original536-byte
binaries/JSON and request/before-frame-after sequence uploads. All281 RAM uploads
and95 RAM writes have successful logs,correct SN/HOTPLUG and mailbox/capture-only
writes. Archived CLI commands are parsed as data,never executed by this audit.

All13 trace binary/JSON pairs and header/payload/header uploads agree. Six
`previous_trace` acquisitions duplicate separately acquired traces exactly and
precede later ENABLE writes;all are retained. Seven unique trials contain
**31+51+4×226+68=1054 records**. Counting duplicate acquisitions gives2040,not2040
unique records. No missing listed file or inconsistent trial value was found.

Every unique record was checked for identity,timing,feedback flags/age/sample
progression,PI arithmetic/signs/ranges,PWM conversion,inactive motor and shutdown.
All865 active PI updates match exact binary32 operation boundaries:864 accepted
integral steps,one conditional integration rejection(RIGHT_FORWARD4000ms),zero
integral-clamp events. This is dynamic feedback validation,not C-A's zero-feedback
plateau model. Additional1014 available100ms active-channel position endpoint pairs independently
reconstruct recorded RPM using A−1/B+1 and nominal1400CPR. Endpoint history missing
from20ms trace at the beginning/STOP phase is not invented;full10ms acquisition
history is not archived. All snapshot RPM/mps calculations also match raw estimator
fields and binary32 formulas.

## Seven trials

| Trial | Gen /seq | Requested /actual ms | Active initial → termination → final counts | Max logical /CCR | Records |
|---|---|---|---|---|---|
|RIGHT_FORWARD |1 /2 |100 /100 |0 → -1 → 0 |142 /113 |31 |
|RIGHT_FORWARD |2 /4 |500 /500 |0 → -131 → -149 |192 /153 |51 |
|RIGHT_FORWARD |3 /6 |4000 /4000 |-149 → -2598 → -2628 |199 /159 |226 |
|RIGHT_BACKWARD |4 /8 |4000 /4000 |-2628 → -159 → -132 |155 /124 |226 |
|LEFT_FORWARD |5 /10 |4000 /4000 |0 → 2482 → 2520 |149 /119 |226 |
|LEFT_BACKWARD |6 /12 |4000 /4000 |2520 → 42 → 7 |153 /122 |226 |
|RIGHT_FORWARD active STOP |7 /14 |3000 /823 |-132 → -461 → -482 |176 /140 |68 |


All complete1,dropped0,faults0,500ms tail. Six deadline trials terminate reason4
at exact requested duration by firmware timestamps. Max trace feedback ages by
trial are7,8,2,3,5,3,7ms. Inactive motor positions remain unchanged throughout each
recorded trial,PI disarmed,duty/CCR0. Shared STBY during active output does not
establish independent high impedance for the inactive channel.

**100ms trial is partial verification only:**operator saw no visible rotation.
A excursion−1..0 counts,initial/final0,peak |estimated RPM|≈0.428571,max logical142,
CCR113 and CCR-equivalent141.25permille support PI/PWM/deadline observations.
They do not establish sustained rotation or a proven mechanical cause.

**500ms trial:**operator observed rotation;A0→−131 at termination→−149 final,
peak running27RPM,post-termination net−18. Response is closed-loop but too short
for steady-state acceptance. For example,at200ms measured0/P120/logical179;
at400ms measured26.571428/P13.714287/logical107;at480ms measured20.142857/
P39.428574/logical139. Integral evolves independently;P/output decrease as measured
speed rises and adjust upward when speed decreases,matching the accepted PI formula.

For four4s powered trials,signed encoder changes agree with
RIGHT/A normalization−1 and LEFT/B+1. Running net counts are−2449,+2469,+2482,−2478;
post-termination net−30,+27,+38,−35. These are encoder-derived,not independent
vehicle displacement measurements. Both direction signs are validated in the
single-motor unloaded bench scope,not ground/chassis motion.

## Tracking metrics

Window2000–3980ms inclusive,all100 active PI samples per trial. Signed mean is
reported in normalized coordinates;error/RMSE/tolerance use directional magnitude.
Population standard deviation;mean duty uses absolute logical duty,not measured
waveform or quantized CCR-equivalent duty. Overshoot uses all running PI samples;
observed settling is earliest PI sample after which all remaining running samples
are27..33RPM,with≥25 samples remaining. No interpolation.

| Metric | RIGHT_FORWARD | RIGHT_BACKWARD | LEFT_FORWARD | LEFT_BACKWARD |
|---|---:|---:|---:|---:|
|Signed mean RPM |29.717143 |-29.562857 |29.515714 |-29.451428 |
|Relative mean error % |0.942858 |1.457144 |1.614287 |1.828573 |
|Population std RPM |0.285700 |0.484798 |0.418401 |0.383709 |
|RMSE RPM |0.402036 |0.652781 |0.639994 |0.669450 |
|Overshoot % |1.428566 |1.428566 |1.428566 |1.428566 |
|Observed settling ms |1120 |1380 |1320 |1360 |
|Mean logical duty % |15.506000 |15.277000 |14.646000 |14.756000 |
|Samples within27..33 % |100.000000 |100.000000 |100.000000 |100.000000 |


All values recompute to the supplied results within the stated six-decimal rounding.
All400 evaluation samples meet the **provisional engineering/demo ±10% criterion**;
it is not an official assignment requirement. Observed settling,overshoot and
speed are encoder-estimator quantities with nominal CPR,not independently measured
mechanical performance or globally optimized tuning.

## PI, output and termination checks

Independent RIGHT/LEFT state selection/reset and directional outputs agree with
source. Direction-constrained error=abs(target)−direction×measured;P=4×error,
I candidate uses actual20ms and Ki10,conditional anti-windup,finite clamping and
signed truncation. All865 recomputed P/I/raw/output/status values match exactly.
Only one candidate update was blocked in the4s RIGHT_FORWARD startup;no false
requirement for C-A's I≈78/duty198 plateau is applied to dynamic traces.

Electrical duty=−logical for A,same logical for B. Every recorded CCR equals
floor(800×abs(logical)/1000),≤160;logical magnitude≤200. Applied field equals
normalized signed CCR×1.25 while STBY commanded HIGH,zero after shutdown. These
are **recorded registers/command-equivalent values**,not measured terminal voltage,
current,PWM duty or20kHz waveform. All4s maxima remain within cap;largest CCR159.

At termination,shared authorization/driver/STBY clears,PI/I/logical/electrical/
applied/compares all zero. Encoder sampling and estimated speed continue;speed
and position are not forced to0. Each trace has26 disabled records including
termination and500ms tail. Early post-stop snapshots need not yet satisfy the
200ms stationary qualifier;disabled outputs do not mean immediate mechanical stop.

## Powered active STOP and final stationary

Generation7/run14 RIGHT_FORWARD,target+30/0,requested3000ms. Start1143737,
termination1144560,actual823ms,2177ms before deadline,end1145060;reason3,
68records,complete1,dropped0,faults0. RUNNING capture1144091 showsA≈23.571428RPM,
PI enabled,logical102,CCR81,driver/STBY HIGH;B inactive.
At terminationA−461,estimated speed≈24.428572RPM,PI states/effort/authorization
cleared. STOP-after1144908,observe02 1145726 andfinal1158649 remain disabled.
FinalA−482/B7;A running net−329,post-termination−21. Sustained zero estimated RPM
starts180ms after termination in the trace;this is not independent mechanical
stopping time.823ms is run duration,not STOP processing latency.

Source enum MR_STOP3 versus MC_STOP2;actual operation writes `mailbox.stop=1`,
no new request/sequence. ACK stays **3594=0xE0A=(14<<8)|RIGHT_FORWARD10**,not the
C-A BOTH_FORWARD ACK3598. Archived writes and subsequent frames agree.

Final STOP1228037;stationary captures1228923(ID43/seq86) and1231783(ID44/seq88),
separated2860ms. Both raw timestamps advance2860ms/286 samples;positionsA−482/B7
unchanged,valid/fresh0RPM,both PI/I/duty/applied/CCR0,driver/STBY LOW,faults0,
run14/ACK3594 retained. Sampling continues,no restart observed. Unrecorded gaps
are not continuous physical monitoring. HOTPLUG execution between accesses does
not prove zero transient interruption. Host CLI64.71..417.78ms is not STOP latency.

## Verification and unchanged state

Actual relevant tests (offline only):

```sh
python3 docs/testing/evidence/M7_2C_B_POWERED_SINGLE/verify_archive.py --originals --artifacts --preservation
(cd tests/pi_bench && python3 test_helper.py)
git diff --check
```

Full evidence/PI/metrics/artifact/preservation verifier PASS;16 existing mocked
helper/decoder tests PASS. No firmware build or comprehensive regression/sanitizer
rerun;M7.2B build/host results remain historical.1509 task-entry files unchanged
outside four current-status documents,including483 firmware files/173 existing
build artifacts,all accepted tests/tools,C-A evidence/documentation and unrelated
IDE metadata. No existing `.gitignore` modified;new scoped exception is only a
text proposal.338 new RAM evidence BINs remain ignored by root `*.bin`,but exist
in archive and are fully manifested/verified;the Git audit identifies the exact
future inclusion prerequisite without applying it.

## Provisional gain decision and next gate

Retain Kp4,Ki10,target magnitude30RPM,cap200permille,encoder10ms/window100ms,
PI20ms,PWM20kHz. **Provisionally accepted for individual unloaded bench only**;
no tuning or implementation change. Not optimized globally or validated under load.
No independent RPM accuracy,instrumented PWM/STOP latency,loaded tracking,
simultaneous dual-motor PI,ground motion or physical fault-injection claim.

Next **M7.2C-C — Powered Dual Motor PI Testing**,not authorized or implemented here.
Minimum practical prerequisites before a separately approved bounded trial:

- Review source current capability/protection coordination,battery/BMS limits,
  fuse/switch/wiring and actual LM2596 module for simultaneous startup and operation;
  record dynamic current/voltage sag/thermal observations. Static voltage and these
  individual trials do not establish simultaneous capability or margin.
- Confirm both wheels lifted/unloaded,wiring/common ground/STBY pull-down intact,
  immediate accessible power cut and latest disabled/stationary state.
- Preserve exact flashed artifact/configuration and complete single-wheel evidence;
  agree one short bounded trial and STOP/evidence procedure before enabling VM.

Supplier-advertised battery protections do not prove discharge-current threshold
or path adequacy. Retain existing source-protection gate and M6.3C deviation.
No simultaneous motor movement is authorized by this report or task.
