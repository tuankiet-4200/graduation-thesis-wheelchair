# M7.2C-A — VM-OFF Hardware Verification

08/12/2026 · **M7.2C-A — VM-OFF Hardware PASS**.
Scope: user-operated physical STM32 execution of PI logic with VM physically
disconnected, recorded zero output registers/commanded STBY and operator-reported
acceptable static GPIO checks. **Powered PI and full M7.2 Hardware PASS are not
established.** The audit performed no hardware interaction or firmware changes.

Branch `feature/demo-runtime`, starting/final HEAD
`a0a2ea8d4508c6de590d3f281aea9c7720b64a6f`. Accepted uncommitted M7.2A/M7.2B,
all historical evidence, existing firmware/build files and IDE metadata preserved.
[Implementation/ABI](M7_2B_PI_BENCH.md) ·
[Archive/provenance](evidence/M7_2C_A_VM_OFF/README.md) ·
[Full results](evidence/M7_2C_A_VM_OFF/audit.json) ·
[722-file manifest](evidence/M7_2C_A_VM_OFF/manifest.json).

## Artifact identity and acquisition evidence

Tested logic ELF:
`firmware/stm32_controller/M72_PI_Logic_Bench/STM32_GPIO_Register_M72_PI_Logic_Bench.elf`.
SHA-256 `aedaa60a477ad53b802436915426f31a9916559357a0bb858b3e852e10383df9`.
Matching BIN SHA-256
`a47cfe75d0abce5f3741b9b2002606d94779f45757fbd68f4f9e39cb581e2503`.
Both existing files match the supplied identities; offline ELF extraction matches
the BIN byte-for-byte. No rebuild/replacement. Existing powered ELF/BIN remain
prepared but **not M7.2 hardware-tested**:

- ELF `12a1b882f21ec2ad1dcd97ece66fda44ebeadce9382770685685bc2d8c9a6638`.
- BIN `708045088042119b048e63d4d9a8e565cbc18a883c4ef2d27b2aba44d954834e`.

Offline nm confirms existing536-byte snapshot and live status,20-byte mailbox,
4-byte request and40928-byte trace symbols at the M7.2B documented addresses.
All observations decode as version0x00070202(459266),profile1,allow_vm0. Capacity232,
record176bytes,header96bytes. ABI/source constants and actual STOP/deadline enums
were checked without compiling or invoking a device tool.

Original `/tmp/m72-logic-flash.mDlsr6.log` reports CubeProgrammer2.23.0,
SN `37FF71064E57343643E71443`,probe voltage3.30V,device0x413,512KB,logic ELF name,
download complete,verification successful and software reset performed. Original
per-operation ELF metadata matches the working ELF SHA. Attribution to this tested
ELF uses those records plus the user's identity confirmation; the flash log does
not embed its SHA and no new cryptographic MCU flash readback was performed.

The operator reports VM remained physically disconnected and physical static GPIO
voltage checks acceptable. Exact GPIO readings/waveforms were not supplied; no
numerical GPIO or oscilloscope measurement is inferred. Of328 archived RAM CLI
transactions,327 report probe3.30V and one(`m72_logic_BOTH_FORWARD_hjhjrqgs/cli_010.log`)
reports3.29V. These are probe reports, not VM or individual GPIO measurements.
The flash log separately reports3.30V. This variation does not contradict that log.

## Preservation and verification method

All27 listed source directories plus one standalone flash log are present:
**722 original files,2,311,179bytes**. Archive copies preserve names/bytes and
absolute source provenance; every copied file matches its source and SHA-256.
Composition:290 BIN,76 JSON,329 LOG,27 JSONL. BINs are original RAM evidence,
not firmware images; a scoped `.gitignore` exception includes only archive originals.
No temporary evidence was deleted.

Verified **36 frozen snapshots** with IDs1..36 and even publication sequences2..72.
Every536-byte binary exactly matches original decoded status JSON. Archived
request IDs and before/frame/after sequence uploads agree; guards show correct
ABI/profile. All241 RAM upload and87 RAM write transactions have successful CLI
records,correct selected SN/HOTPLUG and permitted RAM addresses; timing logs cover
all328 calls. Commands are parsed as data, never executed by the verifier.

There are **13 complete trace acquisitions**: seven unique trials plus six exact
`previous_trace` duplicates. All13 binary/JSON pairs and header/payload/header
uploads agree. Previous generations were saved before later ENABLE writes; their
bytes match separate acquisitions. All duplicates remain archived. Unique count
is seven,not13: **456 deadline records +66 active-STOP records =522**. Including
reacquired copies gives978 records,not978 unique observations.

Full audit covers every unique record,including all76 RIGHT_FORWARD records,
not only the12 previously selected manually. Checks include source enums,ACK and
parameter writes,run identity,generation,count/capacity,timestamps,all PI terms,
feedback validity/age/sample progression,sign mapping,limits,VM0 output invariants,
post-termination reset and later stationary snapshots. No listed file is missing;
no inconsistent binary/JSON or claimed trial value was found.

## Safe boot and stationary baseline

| Frozen observation | ID /seq | tick_ms | Both raw samples | Both raw timestamp ms |
|---|---|---|---|---|
|Boot |1 /2 |7867 |786 |7860 |
|Stationary1 |2 /4 |9816 |981 |9810 |
|Stationary2 |3 /6 |12684 |1268 |12680 |

All DISABLED,init1,stationary1,faults0;both positions/deltas0,speed valid/fresh0RPM,
PI disabled,I/duty0,driver disabled,STBY command0,CCR1/CCR2 and applied duty0.
Untouched boot mailbox is STOP1/request0/duration100/target30/binding0. Boot
`reason=3` reflects the default asserted STOP level,not an initialization fault.

Raw sample timestamps/samples progress1950ms/195 and2870ms/287,exact10ms average
by firmware time. Capture ticks have their own phase; their differences are not
substituted for raw sample timing. This establishes execution between HOTPLUG
accesses,not zero transient debugger interruption or an instrumented clock period.

## Seven-trial matrix

| Trial | Gen /run seq | Targets RIGHT/LEFT RPM | Logical plateau | Electrical plateau | Requested /actual ms | Reason | Records | Max trace age ms |
|---|---|---|---|---|---|---|---|---|
|RIGHT_FORWARD |1 /2 |+30 /+0 |+198 /+0 |-198 /+0 |1000 /1000 |4 |76 |6 |
|RIGHT_BACKWARD |2 /4 |-30 /+0 |-198 /+0 |+198 /+0 |1000 /1000 |4 |76 |1 |
|LEFT_FORWARD |3 /6 |+0 /+30 |+0 /+198 |+0 /+198 |1000 /1000 |4 |76 |8 |
|LEFT_BACKWARD |4 /8 |+0 /-30 |+0 /-198 |+0 /-198 |1000 /1000 |4 |76 |2 |
|BOTH_FORWARD |5 /10 |+30 /+30 |+198 /+198 |-198 /+198 |1000 /1000 |4 |76 |1 |
|BOTH_BACKWARD |6 /12 |-30 /-30 |-198 /-198 |+198 /-198 |1000 /1000 |4 |76 |9 |
|BOTH_FORWARD active STOP |7 /14 |+30 /+30 |+198 /+198 |-198 /+198 |3000 /785 |3 |66 |5 |


All trials:complete1,dropped0,faults0;tail500ms. Physical compares and recorded
applied duty are0 in **all522 records**; STBY authorization bit is never set.
RUNNING authorization3 means supervisor authorization plus **logical** driver
enable,not energized physical output. After termination authorization0,driver
and both controllers disabled. Inactive wheel PI/effort stays0 in each single-wheel
trial. Both raw positions and normalized measured speeds remain0 throughout.
These observations distinguish controller instance selection/reset; identical
zero-feedback dual responses do not demonstrate unequal-load tracking.

Direction mapping is logical and exactly once: RIGHT/A positive→negative
electrical duty(A_REVERSE),negative→positive(A_FORWARD); LEFT/B electrical duty
has the normalized sign. No physical rotation or powered direction test in M7.2.

## Full PI arithmetic and anti-windup

The verifier recomputes every observed active-wheel update using explicit binary32
operation boundaries of the accepted core. All **470 active-wheel updates** across
333 control cycles match:130 accepted integral increments and340 rejected increments.
Four individual trials each have49 active updates; each dual deadline trial98;
active STOP trial78. START has enabled/reset state before the first PI update;
26 disabled records per trial include termination and the500ms tail.

With target magnitude30RPM,measured0,Kp4,Ki10,dt20ms:

- Direction-constrained error30RPM gives P=120permille,including backward trials.
- Binary32 increment=6.000000476837158permille(approximately6).
- Thirteen accepted updates give I=78.00000762939453;recorded P+I rounds to198.0,
  signed logical duty±198.
- Next candidate I≈84 would give candidate output≈204>200. Conditional integration
  rejects that step and retains I≈78/output198 for subsequent updates.
- Integration-blocked bit is asserted; integral-limited remains0 and actual-output
  saturation is **PI_SAT_NONE=0**,since accepted output198 remains below200.
  No requirement for `saturation=1` is imposed;1 is the core's lower-saturation
  enum,not evidence of upper-cap attainment.

The inactive controller remains disarmed with zero effort. Termination resets
both PI diagnostics/integral/duty while preserving run diagnostics and encoder
sampling. No gains or algorithm changed; Kp4/Ki10 remain provisional and untuned.

## Feedback and timing observations

Recorded PI cycle elapsed is20ms for333 active control cycles. Six deadline
traces have75 intervals of20ms each. Active STOP trace has64 intervals20ms plus
one5ms transition interval; that5ms is **not STOP processing latency**. Termination
at a non-PI tick is consistent with independent supervisor STOP handling.

Both feedback paths remain valid/fresh,zero position/speed,100ms estimator window;
all36 raw frozen observations show10ms gap and raw tick=10×sample count.
Every trace sample satisfies `sample_count×10=tick_ms-age_ms`;both sample generations
advance before the next PI cycle. Max ages are6,1,8,2,1,9ms for the six deadline
trials and5ms for active STOP. No moving encoder waveform,independent RPM accuracy
or physical encoder fault injection is established by stationary feedback.

## Active STOP and final stationary

Generation7/run14 requested3000ms;start862230,termination863015,end863515ms.
Actual RUNNING duration785ms,2215ms before deadline;reason3,66records,500ms tail.
RUNNING frozen tick862537 shows both PI enabled,I≈78,logical+198/+198,
electrical−198/+198,compares0. STOP-after tick863353 and next observation864125
show both controllers/effort/integral reset,authorization cleared,driver/STBY0.
Final trial capture877161 remains disabled with no restart observed.

Source enum: **MR_STOP=3**,MR_DEADLINE=4. Command **MC_STOP=2**,MC_DISABLE=3 are a
separate enum namespace. Actual active STOP and final STOP write `mailbox.stop=1`;
they do not submit a new request word or increment sequence. Therefore ACK remains
**3598=0x00000E0E=(14<<8)|BOTH_FORWARD14**,last/run sequence14. Archived writes and
all following frozen frames agree. ACK is not misread as an unacknowledged STOP.

Final STOP tick1068041;stationary01 tick1068899,ID35/seq70;stationary02 tick1071818,
ID36/seq72. All three DISABLED,run14,ACK3598,reason/run_reason3,stationary1,
faults0,both PI/I/logical/electrical/applied/CCR0,driver/STBY0,positions0 and valid/
fresh0RPM. CaptureΔ**2919ms**;raw timestampΔ**2920ms**,sampleΔ**292** for each wheel,
confirming10ms raw average. Sampling continues while disabled. No restart is
observed in the captured tail and later snapshots; unrecorded gaps are not a
continuous physical monitoring claim. Host transaction elapsed64.67..217.13ms,
run duration785ms and snapshot intervals are not STOP response latency.

## Tests and unchanged-state checks

Actual offline checks for this task:

```sh
python3 docs/testing/evidence/M7_2C_A_VM_OFF/verify_archive.py --originals --artifacts --preservation
(cd tests/pi_bench && python3 test_helper.py)
git diff --check
```

Archive/ABI/transport/arithmetic verifier PASS;16 existing offline helper/decoder
tests PASS. No full firmware rebuild or comprehensive host/sanitizer rerun was
needed for this evidence/documentation-only task. Historical M7.2B30-suite/19-build
results remain historical,not newly executed results.

779 task-entry files unchanged outside four permitted current-status documents,
including483 firmware files,173 existing ELF/BIN/MAP/LIST files,accepted tests/tools,
all existing historical evidence and unrelated IDE metadata. Exact hashes are in
[preservation.json](evidence/M7_2C_A_VM_OFF/preservation.json). Logic/powered ELF+BIN
were checked offline using nm and ELF→BIN extraction,without compiler or probe.
Git index stays empty;HEAD unchanged;accepted M7.2A/M7.2B remain uncommitted.

## Limitations and next gate

VM-OFF Hardware PASS is limited to physical STM32 logic execution,recorded
register/command state and the operator's static checks. It is not powered
closed-loop stability,mechanical STOP behavior,instrumented latency/PWM waveform,
independent RPM accuracy,physical fault handling,ground motion or tuned gains.
Live status is not atomic;only coherently frozen archived frames support this audit.
No new hardware interaction,ST-LINK,SWD read/write,flash/reset/halt,motor command,
VM enable,firmware edit,commit or push occurred during this audit.

Next stage **M7.2C-B — Powered Single Motor PI Testing**,not implemented/performed
here. Retain Kp4,Ki10,target magnitude30RPM,PWM cap200permille. Start only after
separate physical power/protection/wiring/stationary/power-cut review with a bounded
**100ms single-wheel** trial. No simultaneous powered trials are authorized.
Battery advertised protections and reported fuse/switch/capacitor do not establish
complete path adequacy;source/LM2596 startup,sustained current,sag and thermal
capability remain unverified. Preserve the source-protection gate and M6.3C
procedural deviation. Full M7.2 remains in progress pending powered evidence.
