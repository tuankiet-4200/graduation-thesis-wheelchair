# B2 — Persistent ORE correction: STM32-only VM-OFF retest

12/12/2026. **PREPARED ONLY; corrected STM32 NOT FLASHED/HARDWARE-VERIFIED.**
Branch `develop`. VM motor remains physically disconnected. Use this manifest
explicitly; the helper default still selects the previous Policy C candidate.

[New manifest](evidence/B2_ICR/ORE_RECOVERY/software_20261212_01/final_manifest.json),
SHA256 `2106cc3e3d56ff3820992c45a54ac6d3597babcf080a4daf8226ef49ecb147dd`.
Snapshot remains **v3/0xB2000003,88words/352bytes**; version alone cannot identify
the corrected image. VM-OFF BIN33668 bytes/SHA256
`c14ee44855e4aabd9089d6749bad9536ee0e6d6139b2bda68d74b2b3727fef8a`.
Powered candidate is not used in this hardware phase.

## 1. Verify locally, then flash only STM32

Before the hardware phase confirm once: VM physically OFF; logic power/UART/common
GND unchanged; glove calibrated Neutral; Hand/K0 released. Keep serial monitors
closed. No Hand/Bridge reset, flash or repeated readback. Their retained identities:

- Hand770688 bytes/SHA256 `396f6051e0bda99da9030dd3caa3f0cf4ff1f48ca0af5ef2a04c9ff1b728b2ca`.
- Bridge758048 bytes/SHA256 `a10dfde9553b0242188f8ac35c6ebb049f9b00c61892c94530326907fe9c3e41`.

Retain both `comm_policy_retest/flash_esp_yvv4layi/` and
`comm_policy_retest/bridge_chunked_readback_slsal78g/` for ESP full-readback proof.
The old outer ESP failure is not rewritten. New flash evidence covers only STM32.
Original STM32 latched/first-fault evidence is preserved offline; programming/reset
will initialize the new MCU image. K0 does not clear downstream first_* records.

Fresh terminal, device-free validation:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_policy_retest.py --verify-local \
  --manifest docs/testing/evidence/B2_ICR/ORE_RECOVERY/software_20261212_01/final_manifest.json
```

Expected exact artifact/configuration hashes PASS. Operator flash command:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_hardware.py --flash --phase vmoff \
  --manifest docs/testing/evidence/B2_ICR/ORE_RECOVERY/software_20261212_01/final_manifest.json \
  --session docs/testing/evidence/B2_ICR/hardware/ore_recovery_retest \
  --stlink 37FF71064E57343643E71443
```

Expected `FLASH/VERIFY/READBACK PASS` with33668-byte readback and exact VM-OFF hash
above. The generic STM32 helper never flashes ESPs. **Do not use `--flash-all` or
`--flash-esp-only` for this correction.** Failure/mismatch: preserve evidence and
stop; no automatic retry/reset/reflash. Codex has not executed this command.

## 2. One UART/RX/READY baseline

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_policy_retest.py --case baseline \
  --manifest docs/testing/evidence/B2_ICR/ORE_RECOVERY/software_20261212_01/final_manifest.json \
  --session docs/testing/evidence/B2_ICR/hardware/ore_recovery_retest
```

One90s capture; keep Hand released/Neutral throughout. At the single~10s cue, K0
once(~0.5s) **only if faulted**; no K0 when READY. No READY by the recovery gate
ends the case early. No gesture or reset is required; operator reads only the cue
and final result, not a continuous stream. Helper saves quiet snapshots/raw logs,
counter deltas and `assessment.json` automatically.

Baseline acceptance, assessed independently from flash PASS:

- Exact readback, profile1, inhibit1; STBY/CCR/duty/PI/authorization0, starts and
  generation unchanged. Feedback valid.
- RX and sequence progress over repeated samples; session establishment and at
  least30s settled READY. Original160/200ms freshness protection is unchanged.
- UART counter stops the previous re-arm-driven increase. Require delta0 through
  the settled30s READY window and overflow0 delta; preparation's cumulative UART
  count may be nonzero. Do not equate a cumulative nonzero value with a new error.
- Restored reception never auto-clears TRANSPORT or auto-STARTs; if a latch exists,
  fresh valid released Neutral plus the one K0 must recover it. No K0 proof is
  required if it boots/settles READY without a fault.
- Parser/Policy C deltas remain visible. An isolated correctly handled Policy C
  incident is not reclassified as integrity failure; persistent interruptions or
  a new hard fault still block availability/acceptance.

Continued~1887/s error growth, RX stall, failed READY, unexpected hard fault or any
output invariant violation: release/Neutral, keep VM OFF, preserve latch/evidence,
return results and stop. No second baseline, Bridge reset, register-clearing probe
or new diagnostic campaign. Do not claim the original ORE trigger was fixed.

## 3. Continue only after baseline acceptance

Retain accepted historical FORWARD/BACKWARD/LEFT mapping results. Resume RIGHT
with an independent Neutral/release/new press cycle:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_policy_retest.py --case right \
  --manifest docs/testing/evidence/B2_ICR/ORE_RECOVERY/software_20261212_01/final_manifest.json \
  --session docs/testing/evidence/B2_ICR/hardware/ore_recovery_retest
```

Use the existing fixed single-operator cues: start released/Neutral; K0 at~2s only
if a pre-existing fault needs recovery; press Neutral at5s; RIGHT/pitch+ at7s, hold
about1s then release/Neutral. RIGHT acceptance requires command4/Motion5,
right−30/left+30RPM logical targets and VM-OFF physical inhibit. Zero-feedback
startup440ms protection remains mandatory and is not a communication failure.

Then use the same explicit manifest/session arguments with `--case stops` and
`--case stm32-reset`. Exact action schedules and independent acceptance are in
[the functional runbook](B2_ICR_COMM_POLICY_RETEST_RUNBOOK.md#single-operator-right-and-independent-stop-cases).
Do not react to a RUNNING terminal snapshot inside440ms. Short predetermined STOP
cycles must actually terminate by release/Neutral; Monitor/INVALID preemption
leaves that criterion PARTIAL. The guarded STM32-reset case requires its own fresh
early START and timing margin; missed precondition means no reset/PARTIAL.

For loss/reconnect/held boot and active Bridge reset, use `--case loss` or
`--case bridge-reset` with `--active-fixture-confirmed` **only after a real
sustained-feedback arrangement/assistance is confirmed**, per the same runbook.
No synthetic encoder feedback, timeout extension, monitor bypass or assumed solo
fixture. Existing physical-reset cases are intentional separate safety actions;
the UART correction baseline does not authorize exploratory reset loops.
Every command must include this new manifest and `ore_recovery_retest` session.
No ESP reflashing/readback is required for those functional cases.

Each case retains its own verdict. Full B2 and powered validation remain blocked
until mandatory STOP/loss/reconnect/active-reset/recovery evidence is accepted.
MOTOR-STARTUP-01 remains OPEN; no B3 or powered testing in this phase.
