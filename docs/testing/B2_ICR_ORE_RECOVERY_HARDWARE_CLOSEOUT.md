# B2 — ORE correction hardware observation and remaining RX blocker

**Post-ORE update —12/12/2026:** `rx_state_HZejaO` independently validates armed
USART2/HAL BUSY_RX/count1, error0, NVIC enabled, SR0xD0 twice/no ORE or RXNE,
rx_error0/head=tail49;294ms/+814 loops with RX/error deltas0. Runtime bridge/hand/
source proof all0. Latest `(type3,source1,bridge0,session0)` is **Hand-origin STOP**,
not Bridge-origin STOP (source2). Bridge can forward this safety STOP unchanged.
New-byte receive service and on-wire TX remain unverified. See
[bootstrap review and the single passive UART next action](B2_ICR_POST_ORE_BOOTSTRAP_REVIEW.md).
The previous selective STM32 bundle below is **COMPLETED; do not repeat it**.
No Bridge reset is requested before the one passive capture; no complete UART/B2 PASS.
The remaining sections preserve the original baseline-only assessment; the update
above and linked review describe the subsequent RX-state observation.

12/12/2026, Asia/Bangkok. `develop`, HEAD `427a7ea2a1d909635b9d1dff4d144895f742d790`.
**Limited observed hardware PASS: UART callback storm did not recur in the single
24.933s corrected baseline. Complete UART/RX/READY recovery FAIL/BLOCKED.**
No claim that ORE is currently clear, RX is armed, the original ORE trigger is
known, or all communication issues are fixed. Those peripheral states were not
read during this baseline. Full B2/powered acceptance and MOTOR-STARTUP-01 OPEN.

## Independent offline verification

[Machine verification](evidence/B2_ICR/ORE_RECOVERY/hardware_closeout_20261212_01/verification.json)
checks all209 snapshots against raw v3/88-word dumps,422 CLI command logs/hashes,
both complete STM32 readbacks, capture/operator manifests and candidate artifacts.
All evidence agrees with the operator report. The READY gate correctly ended the
one baseline; no second run, reset or K0 is proposed here.

Manifest SHA256 `2106cc3e3d56ff3820992c45a54ac6d3597babcf080a4daf8226ef49ecb147dd`.
STM32 VM-OFF BIN33668 bytes/SHA256
`c14ee44855e4aabd9089d6749bad9536ee0e6d6139b2bda68d74b2b3727fef8a`.
`flash_w756d00z` is FLASH/VERIFY/READBACK PASS; baseline readback is byte-identical
to the same artifact. Snapshot version alone is not the image identity.

| Field | First → last / observation |
|---|---|
| Samples/target ticks |209;115922→140855 =24933ms|
| UART errors |1→1;delta0,0 callbacks/s in this window; prior baseline1886.704646/s|
| RX bytes / sequence |49→49 /0 throughout|
| ICR state/fault |3/TRANSPORT2 throughout|
| Session hi/lo |3167652696/1787363912, unchanged|
| Recovery / START / generation |0/0/0 throughout|
| Parser / overflow / Policy C |0 throughout|
| STOP counter |1 throughout; event predates this capture|
| Feedback/output |feedback valid; auth/drive/PI/duty/STBY/CCRs0, inhibit1 throughout|
| First downstream record |first_valid0; no new downstream fault|

Logs contain one recovery cue; operator confirms exactly one physical K0 press.
No recovery counter change. This does not prove a K0 button defect: recovery still
requires current released VALID Neutral/source proof and transport_ok.

## Focused source findings

- STM32 `ICR/Src/icr_stm32.c:79–92,105–146`: error recovery re-arms RX with the new
  SR→DR sequence, while TRANSPORT remains latched. There is no early return that
  disables receive/parser/status service merely because fault2 is latched. An
  abort/re-arm failure keeps rx_error true; **zero new callbacks does not prove
  re-arm succeeded**. Disabled RX interrupt/error sources could also suppress the
  callback counter, so post-correction registers are required.
- `rx_bytes` counts dequeued main-loop bytes, before tuple/session admission. If
  wrong-session packets continued reaching and being processed by STM32, this
  count would normally progress while runtime rejection increased. Session mismatch
  alone is insufficient to explain the saved flat RX counter. Ring discard/errors
  can suppress counting, but were not instrumented as re-arm outcome in this image.
- Bridge `main/app_icr.c:124–139`: when its UART TX is idle and neither hard fault
  nor rf_hold is active, it sends HELLO every100ms even without fresh Hand reports.
  Therefore ordinary missing Hand synchronization alone does not explain complete
  silence from an otherwise servicing/healthy Bridge TX path.
- Bridge hard fault emits a LINK_FAULT notification and suppresses normal HELLO/
  forwarding. RF interruption can emit STOP, set rf_hold and wait for fresh changed
  STM32 session status; these are existing paths, not new findings of an RF fault.
  The current baseline has no Bridge first-fault/hold/TX observation.
- A specific conditional bootstrap wait is possible: STM32 init has bridge0;
  STOP revokes without binding its sender as the bridge; Bridge accepts STM32 STATUS
  only when status.bridge equals its own boot ID. If rf_hold suppresses HELLO in
  that state, session synchronization cannot bootstrap through those paths.
  **Runtime bridge0, latest packet/source and Bridge rf_hold were not captured**;
  this is a source-supported hypothesis, not the proven cause or a proposed fix.
- RX49 equals one nominal49-byte frame and STOP1 is compatible with an earlier
  STOP, but the snapshots do not include last_packet or sender. Do not infer that
  a Bridge STOP or the bootstrap wait actually occurred from those counters alone.

Conclusion: the observed storm is suppressed, but the remaining RX stall is not
uniquely explained yet. The next discriminating observation must first establish
whether STM32 is listening/servicing and whether any previously parsed packet
provides concrete Bridge/session context. No firmware change is justified now.

## Previous single operator action — completed

Keep VM physically disconnected, Hand released/Neutral, preserve the current latch.
Run **one selective read-only HOTPLUG bundle** using existing ST-LINK:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B2_ICR/ORE_RECOVERY/hardware_closeout_20261212_01/observe_rx_once.sh
```

**Prepared only; not executed by Codex.** Nine fixed reads,5s timeout per command,
no retry. Saves raw logs, timestamps/hashes and automatically prints/writes
`summary.json` in a new `ore_recovery_retest/rx_state_*/` directory. Reads selected
USART SR/control, NVIC enable/pending, HAL handle and ICR/RX-state RAM. No DR read,
snapshot-request write, halt, K0, reset, flash, serial-console opening or ESP access.
The script checks the frozen candidate manifest locally before reading hardware.
Lengths are bytes; SR is4bytes and control starts at0x40004408, excluding DR0x40004404.
Addresses/layout are derived offline from this exact corrected ELF, not an old image.
Reads are live/non-atomic; use consistent patterns, not one transient bit as proof.
Return this bundle and stop; no repeated baseline or automatic Bridge reset.

| Expected result | Decision supported by this observation |
|---|---|
| RxState READY/0x20, RXNEIE/EIE absent, NVIC USART2 disabled, or rx_error1 |RX/re-arm/IRQ path is inactive or recovering at the sampled instant. Investigate that STM32 path before blaming Bridge; a transient snapshot alone does not prove a persistent software defect.|
| RXNE1 at both SR reads, RX counter flat, IRQ enabled/pending |Unread data is present but main RX progress is absent; strongest evidence for receive/IRQ servicing blockage. Exact blocking cause still requires the saved handle/control context.|
| RxState BUSY_RX/0x22, RxXferCount1, UE/RE/RXNEIE/EIE and NVIC enabled, rx_error0; RXNE/error bits0, RX flat |Receive appears armed, with no pending data sampled. Bridge suppression/not transmitting or a missing physical signal remains; this does **not** prove wire silence or distinguish those two by itself.|
| Above armed/no-data pattern plus runtime.bridge0 and latest packet STOP3/source Bridge2/nonzero packet.bridge |Corroborates the conditional bootstrap-wait hypothesis. Does not directly prove Bridge rf_hold or exclude wiring; no automatic reset/correction.|
| Latest packet LINK_FAULT5/source Bridge2 |Concrete evidence of a Bridge-origin hard-fault notification; retain it. Does not reveal its first cause or authorize clearing the latch.|
| RX progresses, rejected rises or fresh source proof stays absent |Shift focus to packet tuple/session/freshness admission using saved context. Received bytes alone do not authorize motion or satisfy recovery.|
| New SR errors/callback growth or inconsistent transient fields |Remaining UART/input problem or insufficient observation; preserve logs, no root-cause claim or retry.|

With existing ST-LINK alone, an armed/no-pending result cannot uniquely separate
Bridge software silence from an absent electrical signal. No passive analyzer or
UART adapter is assumed owned; this limitation is preserved instead of declaring
communication recovered. No additional operator action is requested by this task.

## Preservation and scope

Updated PROJECT_STATUS and the correction closeout. All firmware, build outputs,
manifests and earlier evidence are unchanged; only offline verification/layout and
this single observation preparation were added. No firmware tests/rebuild needed:
the only executable checks here decode evidence/local ELF and validate shell syntax.
Working-tree changes from earlier tasks remain; develop HEAD/index unchanged,
no stage/commit/push. No board access/flash/reset/K0/VM by Codex. B2 baseline and
powered validation remain BLOCKED; no RIGHT or remaining functional cases yet.
