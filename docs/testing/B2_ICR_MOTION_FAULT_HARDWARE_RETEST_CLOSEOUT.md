# B2 — Motion Fault Correction Hardware Retest Closeout

12/12/2026, Asia/Bangkok. **TARGETED MOTION FAULT CORRECTION — HARDWARE RETEST PASS**
for the bounded **FORWARD / VM-OFF / zero-feedback** case. Full B2 hardware
acceptance remains OPEN. This task was offline validation/documentation only:
no board access, flash/reset/VM, firmware change, rebuild, commit or push.

## Firmware and evidence integrity

Corrected STM32 VM-OFF33228 bytes, full SHA256
`489e70fc1ff6a1cf8729fe9fac43064ee1dd70527d52e33c58dd1f2e917168de`.
All5 sessions name the same immutable corrected software manifest SHA256
`b7b106c03fe62e54371dd1c10a3bca8d1cd222d7d6b8488ee81e81adc9802639`.
Flash log records download verification and operator programming reset; full
readback in every session matches the selected BIN. Schema0xB2000002/profile1,
78 words/312 bytes. Powered33396-byte image was not flashed/tested here.

| Operator session | Samples | Validated observation |
|---|---:|---|
| `motion_fault_retest_flash/flash_521s9s1f` |—|Flash/verify/readback PASS |
| `motion_fault_retest_baseline/capture_4ibkm3yg` |48|Initial RX0/IDLE; NOT a healthy communication baseline |
| `motion_fault_retest_bridge_reconnect/capture_yl8s43fk` |48|RX resumes, TRANSPORT2 remains latched; not active-reset safety evidence |
| `motion_fault_retest_k0/capture_gsadxkhr` |48|Recovery→READY with no START;38 settled samples support14/14 offline baseline checks |
| `motion_fault_retest_forward/capture_e2latys8` |145|2 RUNNING,114 faulted,29 idle/ready; expected Monitor440ms, no B2_MOTION |

All paths are under `docs/testing/evidence/B2_ICR/hardware/`.
Offline validator checked588 command-log SHA256s,597 recorded payload file hashes/
readbacks and decoded all289 snapshots from raw CLI words. Frozen request/ack,
manifest layout, version and JSON values match. All sampled snapshots have
output_inhibited1, STBY/CCR1/CCR2=0. Capture commands only perform identity reads
and diagnostic request writes; recorded programming reset belongs to operator flash.

[Machine verification and complete snapshot reference](evidence/B2_ICR/MOTION_FAULT/hardware_closeout_20261212_01/verification.json).
Operator's14-check report is supported by an explicitly recomputed14-condition
checklist on recovered K0 samples; the original external checker was not supplied.

## Recovery and post-flash availability

Initial baseline tick37639→52310 has RX0 despite initialized1. After operator's
Bridge reset, RX38073→80948, UART45 constant in that capture, parser/overflow0;
ICR TRANSPORT2 still latched, B2 faults0. K0 yields first READY at315322,
recoveries0→1, session high2864272144/low1720069866→1720069867, starts/generation0.
No automatic movement start. Settled RX continues with error deltas0.

Record this separately as **B2-UART-SYNC-01 OPEN**:
[post-flash UART/session synchronization limitation](B2_ICR_UART_SESSION_SYNC_LIMITATION.md).
Bridge reset followed by K0 recovered this run; the root cause and general
reliability are unresolved. No assertion that the initial no-RX state was valid
or that resetting Bridge while idle verifies reset safety from RUNNING.

## Corrected FORWARD outcome

| Field/event | Observed |
|---|---|
| Motion/Monitor START |391382 |
| RUNNING snapshots |391483 /391673 |
| Logical PI duty RIGHT/LEFT |150/150 then194/194permille |
| Targets / measured speeds |+30/+30RPM /0/0 |
| First monitor trip |391822 |
| Target startup elapsed |**440ms exactly** |
| First origin /stage /monitor reason |8 B2_MONITOR /4 /1 STARTUP_FAILURE |
| First Motion reason /state |2 STARTED /2 FORWARD, before propagation |
| First speed age /computed age |0 /0 |
| Final starts/request/generation |1 /1 /1 |
| Final refreshes/controls/PI enables |21 /20 /2 |
| Post-fault live state |ICR fault4, B2 fault mask8, Motion FAULT/live EXTERNAL14 |

ICR domain fault4 here propagates **Monitor mask8**, not B2_MOTION mask4.
No snapshot in this case contains B2_MOTION. First_* is identical across all114
faulted snapshots, proving original Monitor cause survives cleanup/propagation.
Current live EXTERNAL_FAULT14 is secondary and must not replace first_origin8.
After fault, command/auth/drive/PI mask/logical and electrical duty are all0,
starts/generation do not increase, and every sampled physical output register
remains inhibited. Periodic refresh did not restart Motion/PI/monitor startup.

Forward RX520331→606963 (+86632), UART45→45, parser0, overflows0.
Do not infer packet jitter/STOP latency from these counts or host SWD polling.
The440ms result uses latched target timestamps, not the host first-fault sample.

## Verdict and limits

Targeted correction Hardware Retest PASS: corrected FORWARD reaches START/PI/
refresh, stays safe in VM-OFF and reaches the expected zero-feedback startup
protection without reproducing the earlier unexpected B2_MOTION fault.
This supports the correction in the recorded case; it does **not** uniquely prove
the exact cause of the previous hardware fault whose original reason was erased,
nor prove every physical clock interleaving or eliminate all availability faults.

Full B2 NOT accepted: BACKWARD/LEFT/RIGHT, distinct dead-man/Neutral STOP,
communication loss/reconnect/reset/recovery and active Bridge/STM32 reset gates
still require evidence on this B2 path. Fault-safe-off in this FORWARD case is
not release-to-STOP or Neutral-to-STOP evidence. No powered motor/real closed-loop
feedback/physical stopping latency or ground-motion acceptance. MOTOR-STARTUP-01
and unrelated B1 issues remain OPEN; powered validation remains gated.

## Preservation and next phase

Last recorded target state tick415414: ICR fault4/B2 mask8, START1/generation1,
PI0/auth0/drive0, first_tick391822 and original Monitor record retained. The operator
asked to preserve this latch: **no K0, reset, flash, capture or board query was
performed during closeout**. This is the last recorded state, not a new live reading.
A future K0 must retain first_*; only the intentionally planned later MCU-reset
case clears it. Save/reference these current files before any continuation.

All1819 pre-existing B2 evidence files (including earlier failures/successes),
21 relevant code/config/test/helper inputs and original firmware remain unchanged.
Before/after source-preservation receipts, raw validation and new closeout hashes
are in `evidence/B2_ICR/MOTION_FAULT/hardware_closeout_20261212_01/`.
`develop`/HEAD427a7ea2/index unchanged; existing B2 implementation stays uncommitted.
Only documentation and offline closeout evidence were added/updated, no rebuild.

Next single step: operator begins the [remaining VM-OFF continuation runbook](B2_ICR_VM_OFF_CONTINUATION_RUNBOOK.md).
It consolidates mapping/STOP and loss/Hand-reset cases while keeping independent
criteria. It does not authorize powered testing or clear the current fault now.
