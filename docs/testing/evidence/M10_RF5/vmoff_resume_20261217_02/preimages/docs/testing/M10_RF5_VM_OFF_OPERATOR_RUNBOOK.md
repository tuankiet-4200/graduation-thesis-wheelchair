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

**Actual deployment update17December:** Hand identity PASS; Bridge prior write
completed but readback FAIL/INCOMPLETE, original deployment ABORT preserved; STM32
not executed. Do not rerun original deployment/C0 wrappers or clear ABORT. Follow
[the separate readback recovery](M10_RF5_BRIDGE_READBACK_RECOVERY.md), then its
identity-gated app-start/STM32/C0 handoff. Only after recovered identities PASS
continue the A/B/C steps below from B. Verification session itself remains unused.

# M10 RF5 — consolidated VM-OFF operator session

17December2026 · **OPERATOR DEPLOYMENT + ONE VM-OFF SESSION APPROVED;
PREPARED/MOCK-VERIFIED, NOT EXECUTED.** Continue from
[the exact deployment instructions](M10_RF5_OPERATOR_DEPLOYMENT_RUNBOOK.md) using
only the reviewed images. After all3 board identity PASS records, its
`terminal_c0_from_deployment.sh` wrapper completes the C0 below with the actual7
readbacks. Do not run C0 twice. No Codex hardware execution. Keep VM physically
disconnected throughout.
No rider, wheel/fixture secured, no touching encoders during the fault stimulus.

Primary worktree:
`/home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01`

Fresh prepared session:
`docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_01/`

All commands below are self-contained from a fresh terminal. Execute each block
in its named terminal and stated order; do not paste all blocks into one terminal.
The scripts pin candidate artifacts,7 identity images,62 V3 files, M10.1 helpers,
operator code, model/Whisper binary and their own script hashes. Do not edit them
or reuse consumed markers. No serial remapping, board reset, retry or extra START.

## C0 — Home Wi-Fi, before B/A

Have all7 readback files produced by the separately approved verified deployment:
Hand app/bootloader/partition, Bridge app/bootloader/partition, STM32 app. C0 hashes
these existing files; it performs **no new flash readback**. Supply their absolute
paths at the prompts and attest that they describe the connected boards. Do not
substitute build artifacts for deployment evidence. The mock tests substitute files
only inside an explicitly mock-only session, never in this real prepared session.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_01/terminal_c0_preflight.sh
```

Enter `VM OFF`, the7 existing deployment readback paths, `DEPLOYED RF5`, and the
exact current Home NetworkManager connection name when prompted. Both Bridge
usb0:2 and Hand usb0:4 must exist and be free; no Codex USB probe was performed.
Expected: `PREFLIGHT PASS. No device command sent.` Any absent/busy USB, pin/hash/
readback mismatch or missing attestation aborts before the mode command. Preserve
that failure; do not remove markers or blindly rerun.

## B — one persistent Bridge + read-only Hand USB console

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_01/terminal_b_console.sh
```

Keep B open across both phases. DTR/RTS are false before opening; no reset command.
After5s it sends one `mode voice`. Expect actual `MODE_RESULT … outcome=10 selected=4
state=0 …` within5s, not merely an echo. Hand must reach valid calibrated Neutral.
All raw USB bytes/monotonic receive records are saved. C sends later declared mode
requests through B's exclusive atomic request files; do not type separate mode
commands into another serial program. Fixed console budget1200s, no extension.

## A — ordinary button/mode capture, START ceiling0

After B's initial actual VOICE ACK:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_01/terminal_a_idle.sh
```

A uses HOTPLUG snapshot/companion reads and only diagnostic request-RAM writes,
with the **new linked addresses/schema**, no identity read/halt/reset. Fixed300s
capture budget; pair delivery≤1s, tick/schema/profile/feedback/CCR/authority/service-
gap/integrity/START guards remain. Any START in this phase aborts. Wait≥5s current
output-off/stationary telemetry before C1. VM remains physically disconnected.

## C1 — one Wi-Fi switch and connectivity STOP

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_01/terminal_c1_connect_stop.sh
```

Expected: current5s admission; connected `wheelchair-b-lite`; retained profile
powersave2 and actual `Power save: off`; UDP STOP confirms central STOPPED/IDLE.
No setting is changed to hide a failure. Existing UDP deadline0.15s is retained.
No passive pcap recorder is needed in this minimal session. Failure latches ABORT.

## C2 — single persistent mic process, no confirmations

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_01/terminal_c2_pc_idle.sh
```

Requires≥260s remaining A budget:140s PC bound +120s closure reserve. It uses the
unchanged V3 microphone/runtime and M10.1 first-abnormality policy. Type the following
**interactively**, only at the corresponding cue. `/gate …` is consumed by the
operator supervisor; `/pause`, `/resume`, `/quit` pass unchanged to V3. Any `/confirm`
is forbidden here. Do not prequeue commands. Wait≥7s output-off/settled after each
physical action/mode change before its gate; a premature gate fails closed.

| Order | Physical action / speech | Input / required evidence |
|---|---|---|
|1|Wait READY; say **Forward** once|At Forward pending, immediately type `/pause`, never confirm. Expect canceled pending, confirmed STOP and PAUSED. Keep quiet |
|2|One short Neutral click, then quiet released gap>350ms and settled7s|`/gate single`; no Hand mode request, no central MODE change, no START |
|3|Two short Neutral clicks, then quiet gap>350ms and settled7s|`/gate double`; same rejection |
|4|Ordinary Neutral press/hold≥1s, release; do not tilt; settled7s|`/gate hold`; central STOP counter advances, no mode request/START. This is logical release behavior, not a new physical stop-latency measurement |
|5|Three60–250ms presses with80–350ms gaps, Neutral throughout; third release HIGH≥20ms|Wait actual Hand/Bridge matching gesture+attempt CONFIRMED HAND and central MODE_RESULT; settled7s; `/gate triple_hand` |
|6|Remain released/Neutral|`/gate setup_held`; B explicitly selects VOICE once, actual ACK required |
|7|While VOICE, hold Neutral then tilt Hand; no release/new press|After settled7s, `/gate held_ready`; B requests HAND once. Keep held through actual ACK/new epoch |
|8|Keep held/tilted, observe zero START for≥7s|`/gate held_checked`; then release and return Neutral. No fresh movement press |
|9|New deliberate Triple Click from released Neutral|Actual CONFIRMED VOICE + central ACK, settled7s; `/gate triple_voice` |
|10|Keep quiet|Type `/resume`; wait LISTENING; then `/gate resumed`. No old pending/audio, ARM or START may return |
|11|No more speech/movement|At DONE cue type `/quit`. Supervisor saves7s settled tail and idle completion |

The held-source case uses an explicit console-mode transaction through B, not a
race against subsecond Triple Click acknowledgement. No stale packet is injected
on hardware; native replay/source/session tests supply that branch evidence. Live
scope is coordinated pending cancellation, held-source revocation and no restart.
Automatic idle PC mode synchronization remains unavailable; pause/resume is mandatory.

Expected: `IDLE PHASE COMPLETE`. A idle exits intentionally and preserves its ending
record. **Keep B open.** Do not switch Home or connect VM. No direction test has run.

## A — new independent F-01 capture, no board restart

Only after A idle has exited:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_01/terminal_a_fault.sh
```

New fixed300s segment. First counters must equal the final idle counters: a START
in the segment gap aborts. All raw files/markers are separate. This solves capture
budget logistics without lengthening runtime deadlines or resetting boards.

## C3 — exactly one manually confirmed logical Forward, expected Monitor fault

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_01/terminal_c3_f01.sh
```

This is the separately declared F-01 phase, **not a powered direction rehearsal**.
The microphone process is already closed. Keep VM physically disconnected; zero
encoder feedback is intentional. Do not use the200ms timer-STOP test option here:
that would stop before the intended440ms Monitor stimulus. No runtime timer changes.

1. At prompt type `ONE MONITOR START VM OFF`. Wait text Forward
   `PENDING_CONFIRMATION`, then type **`/confirm 1` exactly once**. Expect central
   ACCEPTED/ACTIVE, +1 START/generation, signed Forward targets+18000/+18000mRPM,
   then the specific first Monitor startup fault (origin8/stage4/reason1,
   trip-start440–460ms). Source feedback must remain valid until that fault; UART/
   parser/overflow/hard counters may not increase. Missing ACTIVE sample or any
   UNCERTAIN/LIMIT/other fault is incomplete/ABORT, never an automatic retry.
2. Expected actual text exit is **2**, transport FAULT. It is retained as
   `EXPECTED_MONITOR_FAULT_STIMULUS`, not rewritten to exit0/normal runtime success.
   Require output-off/current stationary fault tail.
3. When prompted, make one Triple Click in FAULT. Actual Hand request and UNKNOWN/
   refused result must be logged, with no central MODE change or clear. Type
   `FAULT CLICK DONE`. A mere unrecognized gesture or silence does not pass.
4. Hold Hand tilted without release; type `HELD`. B requests recovery HAND once.
   Require actual HAND ACK while FAULT/first cause remain latched. Press/release
   K0/PE4 once while Hand remains held; recovery must be rejected. Type `K0 BLOCKED`.
5. Release Hand, return Neutral, wait fresh released/accepted proof; type `RELEASED`.
   Only then press/release K0 once; type `RECOVERED`. Require exactly one recovery,
   fault cleared, output-off, first cause retained, no new START.
6. Triple Click once now to **QUERY the same unknown gesture**, higher attempt;
   this must return STATUS HAND, not toggle. Type `QUERY HAND`. The corrected Hand
   permits released proof while UNKNOWN but still blocks movement until this
   reconciliation. Do not repeat the query if ACK is lost.
7. B selects VOICE once after settling. At prompt type `ARM ONLY`: one explicitly
   requested fresh central AUTHORIZED round trip followed by STOP, no START.
   Existing transport is used; nonce/trace/STOP response are saved. Require7s final
   settled off tail and still exactly one total START. No new speech confirmation.

Expected: `F-01 PHASE COMPLETE`; A fault exits intentionally. Counter/first-cause,
mode/gesture IDs, raw PC/console/STM32 data still require offline correlation.
Do not infer synchronized clocks, physical movement, obstacle protection or full
fault/reliability acceptance from this proposed logical session.

## C4 — explicit ending; VM never connected

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_01/terminal_c4_finish.sh
```

Type `VM OFF` to attest VM remained disconnected. B closes its owned serial ports;
C4 waits≤6s for both A endings and B's closure record. Expected closure records,
no ABORT. Do not invent a disconnection timestamp: VM was never connected.

## C5 — Home and offline inventory

After A/B have exited:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_01/terminal_c5_home_review.sh
```

Expected Home connection activated; hashes and raw capture endings inventoried.
Additional read-only review, including after ABORT:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_01/offline_review.sh
```

This inventory is not an automatic acceptance. Review actual START/targets, Monitor
first cause, restricted/valid K0, matching mode/gesture/query records, fresh ARM and
settled outputs; retain all raw failures/interruptions. No second campaign merely
to obtain a clean historical verdict.

## Abort, no retry

Keep/disconnect VM physically first if its isolation is in doubt. Press Ctrl+C in
C to invoke existing PC fail-closed STOP/cleanup. If C is available:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_01/abort.sh
```

A/B observe durable ABORT and close; interrupt any still-running A/B. PC cleanup
is bounded6s then killed if stuck, preserving raw exit; controller's unchanged
communication guards remain. Do not clear faults, reset, rearm, reconnect VM,
remove markers or retry. After all processes close, C5 can return Home and review
without clearing ABORT. Never use normal C4 completion to disguise an abort.
