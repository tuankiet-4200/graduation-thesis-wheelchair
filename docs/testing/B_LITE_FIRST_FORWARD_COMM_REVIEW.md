# First powered FORWARD — live recovery and power-transition correction

13December2026. Offline evidence/source review and host orchestration only.
Firmware, wire3/snapshotv3, candidate manifest and runtime protections unchanged.
No board access, rebuild, flash, reset or powered action by Codex. No repeated
Hand mapping/source-protection campaign. Operator's scoped existing-source
conditional admission remains as recorded; this is not a new powered safety PASS.

**Subsequent VM-switch capture has a different signature:**
[208-sample analysis](B_LITE_VM_SWITCH_POWER_REVIEW.md) shows software session+1/
comm_soft1 with continuous STM32 counters, not another observed STM32 reset.
Suspend the recovery/run sequence below; next action is the focused hardware
power-path/DMM check, not another reset/test loop. Earlier reset evidence remains
valid only for its recorded gap and is not retroactively attributed to this event.

## Confirmed evidence

All paths below are under `evidence/B_LITE/hardware/powered_bench/`.
Saved inventories/CLI hashes, raw88-word snapshot re-decode and34156-byte profile2
readback match current combined Hand Mount V2 manifest SHA256
`12cb340f838e79f7901e06ca31e65174fc0eb06a32e50dc22fb83395ac254204`.

| Capture | Samples | Session high:low | Accepted sequence / recovery | UART/parser/overflow | Fault / hold |
|---|---:|---|---|---|---|
| baseline-vm-off_00kttptk/capture_6e0iq7eu final |63 total |3337659186:527527581 |110 /1 |46/0/0 |0 /0; READY |
| first-forward_8hgo9yhp/capture_kpg35ory |1 |2053912167:1511111801 |0 /0 |0/0/0 |TRANSPORT2 /0 |
| first-forward_j0rwn_5l/capture_my0v5tgg |1 |2053912167:1511111801 |0 /0 |0/0/0 |TRANSPORT2 /0 |

Both failures have ICR state3=FAULT, downstream faults0, comm_soft0/resyncs0/hard1,
starts/generation/request0 and no PRESS or FORWARD cue. Outputs/authority/PI/duties/
STBY/CCRs0, inhibit1, feedback valid. No START was exercised and no downstream
first-fault record exists. `comm_hard` is a cumulative TRANSPORT latch count;
`comm_start_ms=0` is not the hard-fault timestamp. `comm_hold=0` specifically rules
out a soft hold as the immediate rejection reason.

Between failures RX+4557 bytes in6349ms (717.75B/s). Each failure alone has only
one sample; do not describe intra-capture progress. This cross-capture traffic
supports continuing RX service despite no accepted-source progress.

## Cause assessment

The successful baseline and first failure are separated by1936.53 host seconds
(about32min16s). New session high word, recoveries1→0, UART46→0 and diagnostic
request reset to0/first ack1 establish a newly initialized STM32 runtime after
the baseline. Ordinary Hand reset/session+1 renewal does not clear those globals.
The second failure stays in the same new runtime (next request/ack2); it is not a
second observed reboot. Current hard fault was latched in the new runtime and
remains present across the two attempts; it is not the cleared baseline fault
magically persisting through its successful recovery.

Operator confirms no intentional STM32 reset or logic power removal after baseline,
only VM ON; the earlier Hand USB unplug preceded Bridge recovery/baseline. This
supports an unintended restart/power interaction. **Brownout, VM switch causality,
exact restart trigger and Bridge fault origin are not uniquely proved**: no VM
transition marker, reset-cause flags or Bridge FIRST_FAULT/frame types were saved.
Uptime is already~22.8min at the first failed snapshot, so the0.4s capture does not
itself show the restart happening then. Capture commands are HOTPLUG identity/
diagnostic request only, with no reset/flash/halt. Thus idle communication loss
alone does not explain the reinitialized globals, and the data cannot isolate
the physical cause from a power/supply event elsewhere in the gap.

Bridge retained hard state remains a plausible reassertion source: existing source
sends HELLO every100ms plus LINK_FAULT every200ms when faulted, predicts735B/s and
rejects Hand commands. Local UART init/rearm/TX hard paths also exist without a
dedicated reason counter. Parser/capacity failures would increment parse_errors;
none are recorded here. Normal INVALID Hand reports can still advance source
sequence, so gesture INVALID alone cannot explain this no-source-progress state.
No unique firmware defect is confirmed; speculative firmware changes are unjustified.

## Concrete host correction

The old first-forward helper correctly refused live TRANSPORT2; changing it to
ignore that fault or perform K0 while VM ON would be wrong. Its workflow limitation
was starting after VM had already been enabled and relying on a historical baseline
file: it could not observe the lost boot context/power transition, and its generic
"fault/hold" message hid the difference between hard TRANSPORT and comm_hold.

`tools/b_lite_powered_bench.py first-forward` now requires **--vm-off-confirmed**
and an interactive terminal, and runs one continuous capture:

1. Live VM-OFF recovery/source qualification using existing gates; one K0 cue only
   if eligible. Stable same-session READY≥2s; no motion allowed.
2. VM ON cue while Hand remains released/Neutral. Operator enables VM once and
   presses Enter to confirm; old queued input is flushed. No PRESS cue before
   confirmation. Nonblocking input permits snapshots during the transition.
3. Fresh live READY/source proof, Neutral press, verified intent and FORWARD using
   existing30/30/15s windows. The physical transition confirmation has its own30s
   operator window. Only one current firmware identity readback at capture start.
4. Existing brief pulse budget from actual START, physical RELEASE/CUT and safe
   ending. Context/counter rollback, session interruption or fault after VM ON cue
   aborts before further arming; no K0/retry while VM may be ON.

The changed runtime is never silently accepted using the old baseline. Counters
and before/after snapshots, VM ON cue/Enter confirmation and abort phase are saved.
Enter is an operator statement, not a VM voltage sensor; do not call it a measured
switch timestamp. Ordinary release STOP may retire the session and briefly hold
while already inhibited: host waits for resync/safe ending, without clearing a
hard fault or accepting another START. Active holds/errors still abort.

42 focused tooling tests PASS, including VM transition rollback, explicit
confirmation/no early press, deadlines, fresh intent/targets, merged events, normal
STOP retirement and hard-fault/extra-start rejection. Board/terminal inputs mocked.
No unrelated C/sanitizer or target campaigns needed for this Python-only change.
New orchestration is Implemented/Host-tested, **not Hardware-verified**.

## Exactly one next operator sequence

1. **Cut VM physically.** Leave all logic USB/power connected continuously. Keep
   the verified Hand mounting/Neutral, Dead-man and K0 released. No Hand retest,
   STM32 reset, reflash, separate baseline or new source-protection process.
2. Because the present state has no accepted source and sustained fault-pattern
   traffic, EN/RESET **Bridge UART-to-STM32 board once**, not Hand/MPU board. Wait2s.
   This is the only planned peer reset; the script sends no reset. If it cannot
   restore fresh source, the one recovery window stops without a reset loop.
3. Run in a normal interactive terminal, **VM still OFF**:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b_lite_powered_bench.py first-forward --vm-off-confirmed \
  --preflight docs/testing/evidence/B_LITE/hardware/powered_bench/preflight_20261213_01.json \
  --manifest docs/testing/evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json \
  --session docs/testing/evidence/B_LITE/hardware/powered_bench
```

4. VM OFF: K0 once only if cued, then WAIT released/Neutral. At **enable_VM** cue,
   enable motor VM once. If no idle twitch, press Enter while Dead-man is still
   released, place the free hand at cutoff and WAIT. No keyboard action is needed
   once the PRESS cue begins the gesture cycle. Do not change logic USB or reset.
5. If live checks permit, follow PRESS Neutral → verified intent → FORWARD. Release/
   cut on cue or independently after about1s actual wheel rotation, earlier on
   abnormality. No need to react to RUNNING within440ms. Retain latched evidence.

If VM ON causes a context reset/fault, **cut VM and stop**: the capture now contains
the discriminating before/after interval; do not repeat or bypass it to get motion.
If no source is restored while VM OFF, stop before enabling VM. If stable and
START occurs, this same attempt supplies the first powered evidence; return its
printed result/raw directory and observed motor directions/cutoff actions.

[Verifier, summaries, focused tests and preservation](evidence/B_LITE/powered_first_forward_comm_review_20261213_01/).
Full B2/powered/ground acceptance and MOTOR-STARTUP-01 remain OPEN. No commit/push.
