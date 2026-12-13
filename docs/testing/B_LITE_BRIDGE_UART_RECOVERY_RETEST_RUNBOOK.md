# Bridge-only UART recovery — shortest operator retest

**Execution update:** Bridge flash/MAC/full readback PASS (`flash_bridge_1kaew5vt`).
Valid VM-OFF `vm-on-check_tpnov5ld` times out in IDLE with five soft/resync events,
no hard fault or powered START. Do not repeat the deployment/power/reset/Hand
sequence or proceed to FORWARD commands below. Follow
[current offline findings and one read-only RAM bundle](B_LITE_VM_OFF_READY_SOFT_INCIDENT_REVIEW.md).
Extra470uF removed, VM-GND10kohm bleeder/0V recorded separately. Historical
instructions/evidence below are preserved; no new hardware PASS is inferred.

13 December2026. New Bridge software PASS, hardware pending. Current candidate:
`docs/testing/evidence/B_LITE/BRIDGE_UART_RECOVERY/software_20261213_01/final_manifest.json`.
Hand Mount V2 and STM32 powered/VM-OFF images are unchanged. Prior Hand4/4 and all
failed captures are preserved; no repeat of Hand mapping or old boot campaigns.
Firmware must not be changed during this hardware phase.

## 1. One Bridge deployment, VM physically OFF

Keep Hand released at the accepted Neutral, K0 released, STM32/Hand USB unchanged.
VM must be physically OFF for all ROM/write/readback operations. Close an existing
Bridge console cleanly before flashing; do not let another process own its port.
The helper checks expected Bridge MAC `38:3e:51:cb:11:dc` before any write.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_policy_retest.py \
  --flash-bridge-only \
  --manifest docs/testing/evidence/B_LITE/BRIDGE_UART_RECOVERY/software_20261213_01/final_manifest.json \
  --bridge-port /dev/serial/by-path/pci-0000:00:14.0-usb-0:2:1.0-port0 \
  --esp-baud 38400 \
  --esp-timeout 300 \
  --esp-read-chunk 32768 \
  --session docs/testing/evidence/B_LITE/hardware/powered_bench/bridge_uart_recovery_retest
```

Expected: `bridge flash/MAC/full readbacks PASS`, followed by evidence path. Exact
offsets0x1000/0x8000/0x10000 and every complete SHA256 are checked.32KiB is a maximum
readback chunk, not a partial-readback acceptance. ROM operations may reset Bridge
as part of deployment; no STM32/Hand reset/flash/readback is sent. A write PASS
alone is not full readback PASS. On any failed MAC/write/chunk/hash: stop, preserve
the unique directory, VM OFF; no automatic retry or reflash of other boards.

## 2. One live recovery→powered FORWARD capture, only after deployment PASS

Wait6s released/Neutral after Bridge's final boot; no Hand reset/recalibration or
manual Bridge/STM32 reset. Retain the accepted fixture (both wheels clear), common
GND/decoupling/STBY pull-down, fuse and reachable independent cutoff. Existing
source/fuse conditional acceptance/unknowns remain scoped, not newly certified.
VCC remains powered before VM. Start VM physically OFF:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b_lite_powered_bench.py first-forward \
  --vm-off-confirmed \
  --preflight docs/testing/evidence/B_LITE/hardware/powered_bench/preflight_20261213_01.json \
  --manifest docs/testing/evidence/B_LITE/BRIDGE_UART_RECOVERY/software_20261213_01/final_manifest.json \
  --session docs/testing/evidence/B_LITE/hardware/powered_bench/bridge_uart_recovery_retest
```

| Cue | Operator action / independent acceptance |
|---|---|
| WAIT / WAIT SOURCE | Released Neutral; VM OFF. Up to30s for accepted source and READY. RX bytes alone are not source proof |
| K0, **only if explicitly cued** | Old STM32 hard latch is not auto-cleared by a Bridge update. One press/release (~0.5s), VM OFF, then WAIT. No K0 if already READY; no reset loop |
| LIVE VM-OFF recovery PASS / ENABLE_VM | READY/source proof saved. Switch only VM ON once; keep released/Neutral, watch idle wheels, then Enter. Up to30s preparation, not a firmware timeout |
| PRESS | Only after unchanged live context remains READY: press/hold Hand at Neutral. Up to30s; at least5s preparation; WAIT for verified intent |
| FORWARD | Lower fingertips naturally within15s. Observe actual wheel motion; do not try to react to a RUNNING snapshot within440ms |
| RELEASE/CUT or abnormality | Release and physically cut VM with free hand, then Neutral. Independently cut after about1s actual rotation or earlier on cue/abnormality, even if host/audio stalls |
| DONE | Keep VM OFF; return printed evidence plus actual wheel direction/idle twitch/cutoff observations. No second press/retry |

The helper injects no motion command; only physical fresh Hand input can START.
Source/session change, communication hold/new error/fault, unexpected authority,
output invariant failure or deadline cuts the attempt short. **No K0 or reset with
VM ON.** Capture termination cannot physically cut VM. If failure, cut and stop;
do not repeat VM-switch, stable-boot or recovery sequences.

## Acceptance and limits

- Deployment: exact MAC + write verification + all three complete readback hashes.
- Communication: current candidate live source/sequence progress and READY; sampled
  idle STBY/CCRs/authority/PI/duty/intent/command0. New Bridge hard fault or absent
  accepted source is FAIL; no powered continuation. Historical baseline/Hand
  acceptance is preserved only for exact unchanged peers, not new-Bridge PASS.
- If a natural line incident occurs, successful STOP/revoke/resync plus a new
  release/Neutral/press is required. Existing Bridge logs name `UART_RECOVERY` and
  `UART_RESYNC`; STM32 snapshot alone cannot identify the originating UART event.
  If no incident is observed, error-path hardware coverage is **NOT EXERCISED**,
  even if ordinary communication/first FORWARD succeeds. Do not inject corruption,
  add wiring or run a separate reset/error campaign just to manufacture this proof.
- First pulse: fresh intent/new START, both targets+30RPM, bounded outputs, actual
  forward wheels and normalized positive encoder feedback/Monitor confirmation,
  then safe inhibited ending. A sampled startup failure is not powered PASS; stop.
- This neither completes independent release/Neutral STOP, active loss/no-resume,
  reset/recovery safety nor full B2. Those stay OPEN for subsequent contained
  bench acceptance. No ground demo/Voice transition yet; MOTOR-STARTUP-01 OPEN.

Host proof and identities: [software closeout](B_LITE_BRIDGE_UART_RECOVERY_CLOSEOUT.md).
No Codex board access/flash/reset/commit/push.
