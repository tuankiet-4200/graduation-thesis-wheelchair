# Final Hand V2 — one Hand-only deployment and VM-OFF revalidation

13December2026. Prepared software phase complete; **not executed by Codex**.
Keep VM physically disconnected throughout. Do not change final mounting. Keep
old-mount4/4 PASS, all orientation/failed captures and current STM32/Bridge firmware.
No peer flash/reset/readback repetition, manual encoder test or communication campaign.

**Final verified status13December:** Hand full readback, Neutral/button and all four
logical directions **Hardware PASS4/4** on the final mounting. RIGHT completed in
`right_w5aht6tr/capture_8ek43w6a`. **No further Hand test/flash/readback is required.**
The commands below are historical deployment/revalidation instructions; do not
repeat them. Continue directly to [powered bench physical preflight](B_LITE_POWERED_BENCH_RUNBOOK.md).
[Final hardware closeout](B_LITE_HAND_MOUNT_V2_HARDWARE_CLOSEOUT.md).

<details>
<summary>Historical completed Hand deployment/revalidation — do not repeat</summary>

## 1. Verify the new candidate locally — no device access

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_policy_retest.py --verify-local \
  --manifest docs/testing/evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json
```

Expected full artifact/config hash PASS. New Hand770784 bytes/SHA
`de743027cc15e32ae51e738a38a8ddfbed1ac6405e46f2664eb2c43f55e62761`.
STM32 VM-OFF33984/powered34156 and Bridge756784 retain exact parent identities.

## 2. Operator flashes only Hand, once

<details>
<summary>Historical initial write command — already completed; do not repeat</summary>

Glove mounted in comfortable actual Neutral; Dead-man released, VM disconnected,
no competing console. Keep Hand still through final boot/calibration. Low-baud
recovery settings are reused;115200 console baud differs from this57600 ROM rate.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_policy_retest.py --flash-hand-only \
  --manifest docs/testing/evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json \
  --esp-baud 57600 --esp-timeout 300 \
  --session docs/testing/evidence/B_LITE/hardware/comm_recovery_retest/final_hand_mount_v2_revalidation
```

Requires exact Hand MAC `38:18:2b:2e:e9:d4`; offsets0x1000/0x8000/0x10000 from exact
flasher_args; SHA256 of complete bootloader/partition/app readbacks. Expected
`HAND MAC/FLASH/FULL READBACK PASS`, completed ESP list only`hand`. Each subprocess
is bounded300s; no automatic retries. This mode never invokes STM32 or Bridge.
Failure/mismatch/wrong MAC: keep VM OFF, preserve printed partial directory and
stop. Do not switch to `--flash-all` or `--flash-esp-only`.

After the **last readback/reset**, hold actual comfortable Neutral, fully still and
button released for **8s**. Calibration is automatic on this Hand boot; no extra
Hand/Bridge/STM32 reset or K0 to fix a classifier failure. Native raw Z can remain
negative; corrected HG coordinates, not native sensor axes, establish Neutral.

</details>

## 3. Neutral/button qualification — already PASS; no repeat

The20s `hand_console_20261212_194937_q7lhc761` capture has40/40 NEUTRAL/cal1/
need_neutral0, raw1/db1/q1 released proof followed by raw0/db2/WAIT_DIRECTION/
intent1 and a released ending. Earlier `jqu3lkxc` supplies Neutral observations;
its operator-missed cue is not counted as completed button procedure. Raw console
fields are diagnostic samples; VALID/ENABLE wire flags are not directly logged.

## 4. RIGHT only — one state-driven independent case

VM **physically disconnected**, current firmware unchanged, comfortable calibrated
Neutral, Dead-man released. No manual wheel rotation, reset or reflashing. Close
any competing ST-LINK capture. This command performs STM32 identity readback and
frozen diagnostic snapshots; only the existing snapshot-request word is written.
It does not flash, reset, authorize motion or access ESP serial ports.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_policy_retest.py --case right \
  --manifest docs/testing/evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json \
  --session docs/testing/evidence/B_LITE/hardware/comm_recovery_retest/final_hand_mount_v2_revalidation
```

Follow the audible/text cues. There is no fixed direction/release timeline:

| Cue | Operator action | Maximum host wait |
|---|---|---:|
| WAIT | Keep released/Neutral; no K0 if no hard fault |30s to READY |
| HARD FAULT: K0 ONCE | Only on this explicit eligible cue: released/Neutral, K0~0.5s once, then WAIT. Firmware recovery gates remain mandatory | Within same30s READY window |
| READY / PRESS DEAD-MAN | Press and keep held at comfortable Neutral. Allow≥5s preparation; continue waiting until actual new intent is verified |30s from press cue |
| Fresh Neutral intent VERIFIED / RIGHT | Lower the **right hand edge** naturally; keep Dead-man held until RELEASE cue |15s to coherent START + targets |
| START + targets SAVED / RELEASE | Release Dead-man and return Neutral; keep released. Do not press K0 to clear expected startup Monitor |30s to safe ending |
| DONE | Keep released/Neutral. Return the printed evidence directory for offline verdict | Normal early capture completion |

The helper does **not** release after1s from the tilt cue. It cues release only
after a new START/generation/request with current verified intent/session, command4,
motion_state5, authorization/drive1, PI mask3 and right/left targets−30/+30RPM.
Source RX/accepted sequence must progress, and VM-OFF STBY/CCRs remain0. If this
short VM-OFF RUNNING window is missed, the case stops PARTIAL; it never infers PASS
from a cue or START counter alone. All88-word v3 raw snapshots and command logs
are retained in a unique `right_*/capture_*` directory, with events and assessment.

For a **recoverable communication incident before START**, follow RELEASE/Neutral,
WAIT for resynchronization, then the next NEW press cue for **RIGHT again**. There
are at most **two retries**, recorded with snapshots; a continuing hold is not a
new retry. No K0 solely for a soft incident. Changed/cached intent/session cannot
be reused. A third incident, new hard fault after press, wrong mapping, unsafe
output, unexpected START or expired window stops the case. No other direction
starts automatically. At most270s overall;30/30/15/30s are **operator windows**,
not changes to firmware freshness limits or the440ms startup protection.

An expected zero-feedback startup Monitor fault after saved correct mapping may
remain latched at the safe ending. No K0 is requested after the mapping goal.
Snapshot output inhibition does not itself prove physical release or independent
STOP causation: report whether you actually ended released/Neutral and followed
any retry cues. This is **mapping-only** acceptance, not a STOP/loss/reset test.

If RIGHT is independently accepted, new-mount mapping reaches4/4 and the next
step is [controlled powered bench physical preflight](B_LITE_POWERED_BENCH_RUNBOOK.md).
This command does not authorize VM. Source/fuse/current-limit/cutoff/fixture gates,
essential bench STOP/fault acceptance and MOTOR-STARTUP-01 remain OPEN. Preserve
old-mount4/4 PASS separately. Do not rerun FORWARD/BACKWARD/LEFT or old STOP attempts.

</details>
