# Powered baseline — bounded boot communication recovery

13 December 2026. Offline saved-evidence review and minimal host-tool correction.
No board access, reset, flash, firmware modification/build or physical observation
by Codex. Hand Mount V2 logical Hardware PASS4/4 remains accepted. Powered motion
is BLOCKED until a new successful profile2 VM-OFF baseline and physical gates pass.

## Verified findings and exact enum meanings

Current combined manifest remains
`evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json`, SHA256
`12cb340f838e79f7901e06ca31e65174fc0eb06a32e50dc22fb83395ac254204`.
Operator deployment `hardware/powered_bench/deployment/flash_zjlx6x42` is
FLASH/VERIFY/full READBACK PASS: powered STM3234156 bytes, SHA256
`849f71505b561a0295e77b8e787ff938513d9ef29564fc9482f193ca294b66ff`.
The failed baseline identity matches it exactly. **No reflash is needed.**

`hardware/powered_bench/baseline-vm-off_jp_te2pq/capture_nsk4j3ou` contains234 frozen
snapshots over30399 target ms: tick52329→82728, RX38110→60209 (+22099,726.96B/s).
All rows re-decode identically from saved raw CLI dumps. Inventories, CLI hashes,
full readback and current manifest match. UART1 unchanged, parser0/overflow0;
sequence0, recoveries0, resyncs0, same session3337659186:527527580 throughout.
comm_soft1/comm_hard1 and comm_start_ms4 are historical/current counters, not new
events during capture. Feedback valid; starts/generation/request0 and all
authorization/drive/PI/duties/STBY/CCRs0, inhibit1 throughout. No downstream B2
fault or first downstream fault record (first_valid0). Nothing authorizes motion.

Exact `firmware/common/icr/icr.h` enums:

- State:0 IDLE,1 READY,2 RUNNING,**3 FAULT**.
- Fault:0 OK,1 LINK_TIMEOUT,**2 TRANSPORT**,3 EXHAUSTED,4 MOTION.
- Packet type:1 HELLO,2 COMMAND,3 STOP,4 STATUS,5 LINK_FAULT.
- `comm_hard` is the number of newly latched TRANSPORT events from any caller;
  it is not a Bridge FIRST_FAULT reason or a separate fault enum.

## Why K0 was not cued; what the capture does not establish

`tools/b_lite_powered_bench.py:Capture` required stationary≥200ms, a recoverable
existing fault and `policy.progressed(s,self.initial)` before its K0 cue.
`progressed` means same session, advancing accepted sequence and RX bytes. Every
saved sequence is0, so this predicate is false in every row despite RX progress.
No K0 cue is correct for this evidence; RX bytes alone are not fresh Hand proof.
The updated helper replay also times out without K0. Forcing a K0 instruction
would not supply the missing firmware recovery prerequisites.

`icr_lite.c:icr_receive` updates source sequence/timestamps only after command
schema, Hand/Bridge identity, current session, beacon age and sequence validation.
HELLO is diagnostic only. LINK_FAULT hard-latches TRANSPORT. While hard-latched,
valid released/Neutral source reports can still rebuild `released/source_released`
proof. `icr_recover` additionally needs a real K0 edge, repaired transport, fresh
receive≤40ms/beacon≤120ms and both release proofs. `b2_recover` retains feedback/
Monitor/motion requirements and rejects reset-only CONFIG/DRIVER/SEQUENCE faults.
None of those runtime checks was changed or bypassed.

Strong source-supported hypothesis: **Bridge retained a hard fault through the
STM32-only deployment/reset**. In `esp32_bridge/main/app_b_lite.c`, UART queue,
driver/event, hard schema, RF integrity and TX failures call `fail`. Once latched,
`icr_bridge_receive` rejects commands; periodic HELLO continues every100ms and
LINK_FAULT every200ms.49-byte frames predict735B/s, close to726.96B/s observed.
The Bridge fault has no STATUS/K0 auto-clear path. STM32 keeps sending STATUS even
while TRANSPORT is latched; the B-Lite Hand uses it as clock/session context and
does not suppress reports merely because STM32 is faulted.

This explains a plausible blocked path after retaining ESP state across STM32
deployment. It does **not** uniquely prove the Bridge flag, packet types, its
FIRST_FAULT reason or the physical boot trigger: those were not captured. Local
hard transport/TX paths also exist. One historical UART callback does not identify
its error bits or establish the origin of the later hard latch. This capture
shows continuing RX service, not the old ORE storm or a frozen UART. No legacy
UART/ORE campaign or firmware correction is justified here.

## Minimal tooling correction — separate from this episode

A focused host reproduction confirmed an independent eligibility bug: after a
legitimate session transition **before** K0, the helper still compared sequence/RX
with its initial session and could suppress K0 despite fresh current-session
reports. The old code fails the new focused regression; corrected code passes.
Use a recovery reference rebased on session change, then require another observation
with accepted sequence AND RX progress in that same session. The30s window is not
reset, K0 is still cued once, existing fault/feedback/stationary/output checks remain,
and firmware is final authority. A once-only WAIT SOURCE cue explains missing proof.
**This bug did not cause the saved failure: its session never changed and sequence
never progressed.**29 focused powered-tool tests PASS; no firmware regressions or
target build were needed. New recovery orchestration remains not hardware-verified.

## Exactly one bounded operator procedure — VM physically disconnected

1. Keep Hand and K0 released, glove at the unchanged verified Neutral; VM physically
   disconnected. No Hand recalibration/test, STM32 reset or reflash. Close competing
   captures. The previous failed evidence stays intact.
2. Press/release **EN/RESET on Bridge once**: the ESP32 wired by UART to STM32,
   **not** the Hand/MPU6050 board. Wait2s. This clears only the suspected volatile
   Bridge/driver/RF hard state and causes a new Bridge identity. New STATUS context
   revokes old Hand intent; no movement can resume automatically. STM32's existing
   hard latch remains and still needs fresh-source proof plus K0.
3. Run the existing bounded baseline once:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b_lite_powered_bench.py baseline-vm-off --vm-off-confirmed \
  --manifest docs/testing/evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json \
  --session docs/testing/evidence/B_LITE/hardware/powered_bench \
  --stlink 37FF71064E57343643E71443
```

4. Stay released/Neutral. If fresh source resumes and the helper explicitly cues
   K0, press/release K0 **once** (~0.5s), then WAIT. No K0 if already READY; no
   Dead-man/gesture or extra reset. Capture closes after stable READY≥2s/source
   progress, or stops after the30s admission window. Do not repeat on failure.

| Observed result | Decision |
|---|---|
| Accepted sequence/RX progress returns; K0 cue appears; recovery increments and final fault0/READY≥2s; all outputs/starts0 | Baseline gate can PASS. Session renews after successful K0; update preflight to the new successful operator_result path, then finish physical preflight |
| Already READY with source progress; no K0 cue | No K0 required; accept only normal stable baseline gate |
| RX progresses but sequence stays0; WAIT SOURCE/no K0 | Fresh-source proof still absent. Stop at deadline, preserve new evidence, keep powered motion BLOCKED; no second Bridge reset/cold boot or speculative fix |
| K0 cued/performed but fault remains or new error/hard fault appears | Stop; firmware prerequisites/recovery not established. Preserve snapshots, no extra K0/reflash |
| Unsafe output, unexpected authority/START or wrong profile | Stop immediately, keep VM physically OFF and preserve evidence |

Cumulative UART1/comm_hard1 need not return to0; assess deltas and current state,
not historical counters. Resync may increase only after current valid reports;
do not require every counter to be zero. The recovery is one targeted availability
attempt, not proof that the physical trigger or powered safety is resolved.

[Saved verifier, raw-evidence summary, host reproduction/tests and preservation](evidence/B_LITE/powered_baseline_boot_review_20261213_01/).
Full B2/powered safety and MOTOR-STARTUP-01 remain OPEN. No commit/push.
