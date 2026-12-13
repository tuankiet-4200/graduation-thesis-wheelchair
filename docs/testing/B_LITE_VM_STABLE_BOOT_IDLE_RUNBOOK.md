# B-Lite — stable VM before MCU restart, idle-only

**Execution closeout: FAILED.** `idle-vm-on_bwyj0247/capture_5dney64s` stopped at
its first snapshot with an already latched TRANSPORT2, sequence0 and UART/parser/
overflow0. Do not repeat this sequence or proceed to FORWARD. Next is the
[focused offline Bridge fault-policy review](B_LITE_VM_STABLE_BOOT_FAILURE_REVIEW.md),
not another helper/power/reset/capture campaign. Historical preparation below
is preserved; its NOT EXECUTED label refers to the preparation checkpoint only.

13 December2026. Prepared/Host-tested, **hardware NOT EXECUTED**. One operator-led
boot trial replaces another VM edge while READY. No firmware/manifest/timeout
change, K0, motion, Hand retest, build or reflash.

## Supply-order decision

**Do not apply VM with TB6612 VCC unpowered.** The
[Toshiba application note §1(2), page3](https://faculty-web.msoe.edu/johnsontimoj/Common/FILES/TB6612FNG_application_note_en_20160916.pdf)
specifies VCC before VM, VM off/discharged before VCC off, and STBY LOW during
power transitions. Retained [wiring](../hardware/M6_STM32_MOTOR_BRINGUP_AUDIT.md)
uses STM32 3V3 for TB VCC; unplugging STM32 USB then applying VM reverses that order.
A pull-down does not establish permission to reverse the supply sequence.

Keep STM32 USB/regulator powered, apply VM at STBY LOW, then restart Bridge and
STM32 by their reset buttons, retaining TB VCC. Keep all USB logic powered and
Hand released/Neutral. This tests application startup after VM settles without
rewiring supplies or assuming another3V3 source. If RESET/NRST cannot be identified
or TB VCC is not retained through it, keep VM OFF. RESET/NRST is not K0.

## Exactly one procedure

1. VM OFF; Hand powered/released/Neutral, K0 released. Keep all three USB logic
   supplies and GND/control wiring connected. Existing DMM: confirm TB VCC about
   3.3V and STBY about0V. Keep the accepted secure fixture, wheels fully clear,
   fuse, decoupling, external STBY10k pull-down and reachable independent cutoff.
2. Close the OUT+ VM switch once. Wait at least5s; confirm driver VM about5V stable
   and STBY still LOW. Any twitch, STBY HIGH, rail anomaly or heating: **cut VM and
   stop**, do not continue to reset. No button press/gesture.
3. With VM steady and all USB still connected, press/release **Bridge EN/RESET
   once** (UART board, not Hand); wait3s. Then press/release identified **STM32
   RESET/NRST once**, keeping its regulator/TB VCC powered; wait6s released/Neutral
   for communication. No K0, USB unplug or Hand reset/recalibration. Bridge restarts
   first so any retained Bridge latch is retired before STM32's new runtime. Both
   endpoints stay supplied, avoiding driving UART into an intentionally unpowered
   peer. This is the requested deliberate startup, not a repeated recovery loop.
4. Run below. Remain released/Neutral, free hand at cutoff; no K0/reset/VM toggle/
   press/gesture during capture. No reaction to RUNNING is needed: none is allowed.
5. On completion/failure, cut VM first, retain logic until VM discharges, return
   printed evidence directory plus actual VM/VCC/STBY readings and idle wheel
   observation. Failure: STOP, no retry/reset.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b_lite_powered_bench.py idle-vm-on \
  --vm-on-confirmed \
  --preflight docs/testing/evidence/B_LITE/hardware/powered_bench/preflight_20261213_01.json \
  --manifest docs/testing/evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json \
  --session docs/testing/evidence/B_LITE/hardware/powered_bench/vm_stable_boot_idle
```

## Cues, acceptance and evidence

`WAIT` (READY at most30s) → `READY with VM ON` (10s continuous observation) →
`IDLE VM-ON PASS`. Full capture bound50s including identity overhead. No press,
direction, K0 or automatic motion continuation exists. Any hard fault stops
immediately, even if source reports progress; it is never automatically cleared.

- Current manifest/preflight, full STM32 powered identity readback, profile2/
  snapshot0xB2000003; initialized and feedback valid, stationary at least200ms.
- Same session/runtime, accepted sequence/RX progress. No new UART/parser/overflow/
  soft/hard incident or recovery-counter change. Initial soft hold may naturally
  resync before READY without K0; new session retirement is rejected. After READY,
  any hold/loss/resync fails, without restarting the observation window.
- Every sampled row: intent/command/authority/drive/PI/duties/STBY/CCRs/START/
  generation0, output inhibited. No new START, including before READY.

Reuses HOTPLUG capture/readback; only existing diagnostic request word is written.
No flash/erase/reset/UART opening/command injection. Explicit `--vm-on-confirmed`
is required; VM-OFF and chained-motion options are rejected. Unique
`idle-vm-on_*/capture_*` saves raw snapshots/CLI logs/readback and inventories.
`VM_idle_check.json` and `operator_result.json:VM_idle_check_pass` are distinct from
VM-OFF baseline, OFF→ON check and motion completion. Software does not measure VM
voltage, physical STBY, the boot edge, or short startup glitches.

## Prior results and next stage

355 saved raw snapshots/inventories/readbacks independently revalidated: original
`first-forward_8wac09wl` (208) and relocated-switch `j6vuk1qt` (119)/`zlpwh9aw` (28).
All final events: session+1/soft hold, fault0, continuous STM32 counters, UART/
parser/overflow deltas0. No observed STM32 reboot. Final saved RX/beacon ages
33/132,35/96,49/148ms, below200/160ms; specific soft caller/electrical cause unknown.
In j6vuk1qt, index11 also records a soft retirement/resync at1.837s, BEFORE
ENABLE_VM3.907s. VM closure is operator-correlated with the final aborts, but not
the only captured context for retirement. This startup variant is not a claimed
fix for a proven electrical defect.

After idle PASS and actual readings/quiet wheels agree, propose one bounded
FORWARD using the same VCC-first/stable-VM startup, fresh Neutral/release/new press
and existing state-driven first-pulse protection. Review idle evidence first;
**do not run the old `first-forward` command**, which requires VM OFF and would
reintroduce the switch edge. A direct VM-already-ON motion entry is not enabled by
this idle-only task. No extra Hand retest/build/reflash is required.

65 focused tooling tests PASS with devices/terminal mocked; local candidate and
recorded preflight verification PASS. Tooling Implemented/Host-tested, not
Hardware-verified. Preserve old Hand4/4/failed evidence and scoped fuse/source
acceptance/unknowns. Full B2/powered safety/active STOP/loss/reset acceptance and
MOTOR-STARTUP-01 remain OPEN. [Offline verification/tests](evidence/B_LITE/vm_stable_boot_idle_prep_20261213_01/).
