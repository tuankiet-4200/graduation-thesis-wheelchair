# M7.4C/D — isolated motion fault integration and operator runbook

2026-12-09. **INTEGRATION / HOST / BUILD VERIFIED; hardware verification PENDING.**
Branch `feature/demo-runtime`, HEAD `ab0494c6877bf87784436733383d42da0b1ad468`.
No device interaction/flash/reset/motor operation was performed by Codex.
M7.4B core/thresholds, PI gains/cap, timers/pins and all21 previous profiles are unchanged.
[Software results](evidence/M7_4CD_INTEGRATION/verification.json),
[build/artifact identity](evidence/M7_4CD_INTEGRATION/build.json),
[current power-protection correction/gate](../hardware/POWER_PROTECTION_STATUS.md).

## Integration

Two new profiles: **M74_Motion_Logic_Bench** (VM=0, synthetic injection permitted)
and **M74_Motion_Powered_Bench** (VM=1, synthetic injection compiled out). New
`M74MotionBench/{Inc,Src}` is a namespace-isolated copy of the accepted M73 adapter,
with small monitor/recovery additions; it reuses the unchanged MotionControl,
MotionMonitor, EncoderSpeed, SpeedControl and dual_hw drivers. Profile entries only
include the new adapter/monitor in M74. `.ioc` and clocks/timers/pin assignments are
unchanged. `.cproject` adds2 configurations and firmware `.gitignore` adds only their
build directories. Original M73 source, tools, artifacts and evidence stay intact.

Pipeline: fast STOP/revoke/deadline → acquire/normalize/estimate → motion_service
(including completion) → due20ms monitor → command → PI → final clock/STOP/request
recheck + monitor → paired output. Monitor begins once at accepted motion generation,
before PI/output arming. It uses real paired sample timestamps/IDs, normalized counts,
measured signed RPM, targets and current drive/authorization state. Repeated requests
cannot renew startup/lease/deadline. No monitoring while STOPPING or ordinarily off.

Monitor fault uses adapter `halt`: shared STBY LOW first, CCR1=CCR2=0, both PI stopped
(integrals/effort0), authorization revoked, `motion_fault` called, diagnostic reason
and wheel latched. Dedicated adapter source **1024**, normally combined with existing
MOTION512 on subsequent service. BAD_INPUT/BAD_TIME rejects instead map to existing
NORMALIZE/TIMING faults and require reset; they are not mislabeled motion faults.
Output apply additionally requires monitor not inhibited, authorization and permit.
Same-step priority remains STOP/revoke/deadline/completion before a new monitor event.

Recovery command20, using the same consumed sequence mailbox, can clear **monitor
faults only**. Require all outputs/PI off, no authority/permit, fresh paired feedback,
owner stationary≥200ms, no other fault source, no STOP, complete trace saved/ACKed.
Copies validate `mm_clear_fault` and existing `motion_reset_fault` before one commit;
failed recovery does not partially clear source masks. Consumed command/auth/run
watermarks remain. Success leaves DISABLED, authority0, monitor INACTIVE/inhibited;
a new ARM+START is mandatory. Raw/timing/config/ordinary timeout faults retain the
existing VM-disconnected MCU reset procedure. No production protocol/runtime change.

## Injection and diagnostics

Mailbox28 bytes: stop+0,request+4,duration+8,binding+12,revoke+16,trace_ack+20,
**injection+24**. Selector changes only at DISABLED, unauthorized, outputs off and
previous trace complete/ACKed; changes during motion fault/inhibit. All synthetic
counts pass through the actual counter/normalizer/estimator/motion/PI/monitor path,
without writing physical TIM counters. HAL read failures are not masked. Not a real
encoder electrical test. Injection never runs automatically at boot (selector0),
and no movement occurs without explicit ARM/START.

| Selector | VM-OFF synthetic scenario | Fake-HAL activation/shutdown from START |
|---|---|---|
|0|Real timer inputs, no injection|No synthetic movement|
|1|Healthy7counts/10ms in requested direction|Startup succeeds; turn can complete|
|2|A remains0, B healthy|STARTUP_FAILURE, A mask1,440ms|
|3|Healthy then A stops at800ms|RUNNING_NO_MOTION, A mask1,1100ms|
|4|Healthy then B slows at800ms|MISMATCH, both mask3,1300ms|
|5|A wrong direction, B healthy|WRONG_DIRECTION, A mask1,120ms|

Times above are **software/fake-HAL observations**, not hardware PASS or measured
physical latency. At each trip fake-HAL observed CCR0/STBY0/authorization0/PI mask0.
Nominal synthetic CPR1400 is a fixture, not a new physical calibration. Selectors1..5
are preprocessor-excluded from powered firmware; a nonzero selector there faults
CONFIG. They cannot be used for powered fault injection.

ABI **0x00070401**: status528bytes, record336bytes, trace header208bytes,
capacity300, full trace101008bytes. Record retains first272bytes of the old record;
monitor suffix64bytes starts at record+272/status+464:
state,reason,status,wheel_mask,confirmed_mask,start_ms,trip_ms,off_ms,cycles,cycles_max,
injection,clear_count,clear_rejected,pi_enabled_mask,stationary_ms,reserved (16 uint32).
Motion fault reasons1 startup/2 no-motion/3 mismatch/4 wrong-direction. Status fields
are commanded states, not electrical feedback. `off_ms` is owner safe-off time in
software, not mechanical stop time. DWT cycle fields are observations, not WCET.

Use **frozen snapshots before/after every case**, then completed trace (includes500ms
tail) before ACK/recovery/new run. Live status is not atomic. Helper validates the
snapshot cookie and stable even publication counter, decodes version/layout, checks
selected ELF/geometry/profile and never retries motion. Data stay durably under
`firmware/stm32_controller/M74_Motion_Logic_Bench/hardware_evidence_20261209/`;
each action uses a unique directory with original BIN/JSON/CLI logs; trace also CSV.
Do not delete failed/partial captures or label repeated captures independent trials.

## Software/build verification

Normal + ASan/UBSan/float-cast-overflow: VM0 **24390 checks**, VM1 fake-HAL **3909 checks**;
5 offline helper/decoder/gate tests. Core16groups/2600checks per mode and actual C
234case/936check replay per mode still pass. Control25tests/22132checks, old motion
10cases/1100checks, original M73 logic26906/powered-physical22281 checks per mode pass.
Old checkers hardcode21 profiles, so unchanged old test binaries were built/run
explicitly; the new isolation checker verifies all21 accepted configuration XMLs
and tracked firmware are unchanged, then verifies the two additions. No historical
verification script was weakened or edited. No rebuild of old firmware profiles.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
make -C tests/motion_fault_bench test sanitize
M74_WORK="$PWD/firmware/stm32_controller/M74_Motion_Logic_Bench/rebuild_$(date +%Y%m%d_%H%M%S)"
python3 tools/build_m74_bench.py --work "$M74_WORK" --export-dir "$M74_WORK/artifacts"
```

Build script snapshots current source to a separate workspace; CubeIDE2.2.0/GNU14.3
builds only two new profiles. BINs are extracted from actual ELF using objcopy.
A different existing published artifact is never overwritten; use a versioned
export directory or archive reviewed outputs before an intentional firmware revision.
Current both builds: **0 errors/0 warnings**. Logic text30424,data12,bss110088;
powered text30336,data12,bss110088. About20.5KiB SRAM headroom to128KiB before dynamic
runtime usage, not a peak-stack measurement. Host adapter context6336B includes
monitor296B; snapshots2×528B, trace101008B. No new performance investigation.
Artifact full SHA-256 and actual addresses are in build.json/elf_logic.json/elf_powered.json.

## Stage A — operator only, VM physically OFF

Prerequisites: physically disconnect motor VM, verify STBY external10kΩ pull-down,
common ground and SWD/3.3V arrangement; no dual-source backfeed. Keep wheels lifted.
Synthetic scenarios do not require touching encoder wires/counters or manually
turning the gearbox. The operator performs all flash/reset/wiring operations.
Do not connect VM or use the powered profile in Stage A.

### Prepare and flash only after confirming these prerequisites

The following are commands for the **operator**, not commands already executed:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
export M74_CLI='/opt/st/stm32cubeide_2.2.0/plugins/com.st.stm32cube.ide.mcu.externaltools.cubeprogrammer.linux64_2.2.500.202603051304/tools/bin/STM32_Programmer_CLI'
export M74_ELF="$PWD/firmware/stm32_controller/M74_Motion_Logic_Bench/STM32_GPIO_Register_M74_Motion_Logic_Bench.elf"
python3 tools/m74_motion.py inspect --profile logic --elf "$M74_ELF"
sha256sum "$M74_ELF"
# After physical VM-OFF confirmation, list probes and select the actual serial:
"$M74_CLI" -l
printf 'Verified ST-LINK serial: '; read -r M74_SN; export M74_SN
printf 'Type VM_OFF to authorize your flash/reset: '; read -r M74_READY
[ "$M74_READY" = VM_OFF ] && [ -n "$M74_SN" ] && "$M74_CLI" -c port=SWD sn="$M74_SN" mode=NORMAL -w "$M74_ELF" -v -rst
```

Expected Logic ELF SHA256: `912095470242fe6b8de7808bf6c52c8efa29b5361fb48cafa4ddba944099991b`.
BIN SHA256: `e5ce5a6bcbf809fdadc076a8bb7a09c264dbf2b2be807c5d3cc7e990b5f7dddf`.
On failure stop/report; do not select another profile or automatically retry.

### Boot and frozen diagnostics (each is an explicit HOTPLUG action)

```sh
python3 tools/m74_motion.py boot --profile logic --sn "$M74_SN" --vm-off-confirmed
python3 tools/m74_motion.py capture --profile logic --sn "$M74_SN" --vm-off-confirmed
```

Require version0x70401,allow_vm0,init_state1,motion DISABLED0,selector0,faults0,
permit/driver/STBY bits0,CCR1/2=0,both PI off and fresh encoder/speed initialization.
`boot` verifies untouched mailbox; run it only before the first mailbox modification.
Review two tick timestamps for progression; do not infer zero SWD interruption.
Addresses from **this actual working Logic ELF only**:

| Symbol | Address / bytes |
|---|---|
|g_m74_input|0x20018ee8 /28|
|g_m74_snapshot_request|0x20018ac0 /4|
|g_m74_snapshot|0x20018ac8 /528|
|g_m74_status|0x20018cd8 /528|
|g_m74_trace|0x20000030 /101008|

`inspect` discovers addresses with actual arm-none-eabi-nm; do not reuse this table
with a rebuilt ELF. Helper accesses are always `-c port=SWD sn=... mode=HOTPLUG`;
no halt/reset/flash occurs in the helper. Snapshot request is the only write needed
for diagnostics. Read live status only for troubleshooting, never as atomic evidence.

### One-wheel startup failure, latch, invalid clear and valid recovery

Run commands individually; review their JSON/output before continuing. Snapshots
are automatically retained by each action. No multi-case automatic movement loop.

```sh
python3 tools/m74_motion.py inject --profile logic --sn "$M74_SN" --vm-off-confirmed --scenario 2
python3 tools/m74_motion.py FORWARD --profile logic --sn "$M74_SN" --vm-off-confirmed --stationary-confirmed --duration-ms 2000
python3 tools/m74_motion.py capture --profile logic --sn "$M74_SN" --vm-off-confirmed
python3 tools/m74_motion.py trace --profile logic --sn "$M74_SN" --vm-off-confirmed
python3 tools/m74_motion.py try-clear --profile logic --sn "$M74_SN" --vm-off-confirmed
python3 tools/m74_motion.py clear --profile logic --sn "$M74_SN" --vm-off-confirmed
python3 tools/m74_motion.py capture --profile logic --sn "$M74_SN" --vm-off-confirmed
```

Wait until trace complete before trace/clear; if not ready, retrieve later in a new
capture directory, without another START. Required: reason1/mask1 nominally at START+440ms (first eligible evaluation,440..490ms
under the accepted≤50ms owner gap),
FAULT7/adapter1024 (often1536), global outputs/PI/authorization off, unchanged first
fault identity. `try-clear` explicitly holds STOP, so clear remains blocked; it tests
STOP priority, not the sub200ms stationary boundary (covered by host tests). `clear`
saves and ACKs complete trace, releases STOP/revoke, sends a new sequenced command20,
and verifies DISABLED/faults0/no authority. No auto ARM. After valid recovery, allow
fresh200ms dwell to rebuild before any new ARM. A denied clear stays off; report it.
A new movement command while fault latched is also rejected by firmware (host tested);
the normal helper refuses it before writing. Do not bypass that guard just for a test.

### Remaining compact VM-OFF cases

Repeat the explicit sequence above with selector3,4,5, saving each unique complete
trace before clear/new case. Expected reason/mask and host timing are in the table;
actual device timestamps must be reviewed before claiming PASS. No VM connection.
Then select1 and verify healthy startup and automatic turn completion:

```sh
python3 tools/m74_motion.py inject --profile logic --sn "$M74_SN" --vm-off-confirmed --scenario 1
python3 tools/m74_motion.py TURN_LEFT --profile logic --sn "$M74_SN" --vm-off-confirmed --stationary-confirmed --duration-ms 3000
python3 tools/m74_motion.py capture --profile logic --sn "$M74_SN" --vm-off-confirmed
python3 tools/m74_motion.py trace --profile logic --sn "$M74_SN" --vm-off-confirmed
python3 tools/m74_motion.py ack-trace --profile logic --sn "$M74_SN" --vm-off-confirmed
python3 tools/m74_motion.py stop --profile logic --sn "$M74_SN" --vm-off-confirmed
```

Require monitor RUNNING observed in trace, automatic COMPLETED4 after encoder-derived
crossing, no monitor fault, settling→DISABLED and no residual permit/output. A real
physical angle or real encoder motion is not demonstrated by synthetic counts.
For explicit active STOP, one optional healthy forward run with `--captures 1
--stop-after-capture 1` verifies STOP only if the saved pre-STOP frame actually shows
active permit; otherwise report coverage missing. Do not extend deadlines to obtain it.
Electrical check: measure STBY LOW with VM disconnected; CCR0 is a register command,
not an oscilloscope waveform. Keep latest before/active/trip/final/recovery frames,
full unique trace and operator observations, including failures/partial trials.

## Stage B — separate gate, NOT authorized by Stage A preparation

Only after Stage A evidence is reviewed and operator explicitly confirms a reviewed
source-protection arrangement, dual-source readiness, wheels lifted, real encoders,
power-cut procedure and unloaded readiness. Current **no external fuse** correction
means source adequacy remains a real blocker, not a checkbox assumed true. VM nominal5V,
VCC3.3V,common ground/STBY pull-down and VM dynamic/source capability must be reviewed.
Before loaded/ground operation install the fuse and verify supply; no ground motion.

Then separately flash the powered ELF (VM disconnected during flashing); its helper
requires `--stage-a-verified --powered-ready --source-protection-confirmed
--dual-source-confirmed` for device access. Minimum proposed trials: one bounded
straight run with active STOP, one representative automatic pivot completion.
Preserve exact ELF/BIN identity and unique records; no exhaustive M73 repetition.
Synthetic injection is intentionally unavailable in VM1; do not circumvent it or
stall/disconnect a running motor. A powered monitor fault-shutdown trial is **not
prepared/authorized** here. Minimal present alternative: VM-OFF injected monitor
fault with electrical off verification plus healthy powered non-interference trials;
this leaves powered monitor-trip physical latency unverified. Review a separate
bounded restrictive-only injection if that coverage is later required.

Hardware acceptance/results stay PENDING until actual operator evidence is reviewed.
Source thresholds remain unloaded bench candidates; Gen9 cause/startup asymmetry,
Gen12,loaded tracking,source dynamics,physical angle,production integration and
encoder-versus-body/slip limitations remain. No M8/M9/ground feature implemented.
