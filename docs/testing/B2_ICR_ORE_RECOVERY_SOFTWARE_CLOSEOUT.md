# B2 — Persistent ORE recovery software closeout

**Hardware update —12/12/2026:** corrected33668-byte VM-OFF flash/readback PASS.
One corrected baseline:209 samples/24.933s, UART1→1 (delta0), RX49→49, seq0,
TRANSPORT2 and recoveries0 throughout after the one operator-confirmed K0.
**Limited observed PASS for absence of the callback storm; complete UART/RX/READY
recovery FAIL/BLOCKED.** Post-correction SR/RX-arm state was not captured, so this
does not prove all peripheral recovery or identify the original ORE trigger.
All sampled outputs remain safely inhibited. See the
[hardware closeout and single read-only next action](B2_ICR_ORE_RECOVERY_HARDWARE_CLOSEOUT.md).
The software/build record below describes its original completion state; candidate
manifest and artifacts remain unchanged. Full B2/powered gates remain OPEN.

12/12/2026, Asia/Bangkok. `develop`, HEAD `427a7ea2a1d909635b9d1dff4d144895f742d790`.
**Implemented / Host-tested / Target-built; corrected STM32 NOT FLASHED /
NOT HARDWARE-VERIFIED.** No board access, reset, flash, K0 or VM by Codex.

## Evidence, cause and scope

[Raw register verification](evidence/B2_ICR/ORE_RECOVERY/software_20261212_01/register_evidence_verification.json)
decodes and preserves all7 logs from `uart_registers_iS2SXr`: both SR0x1D8
(ORE1/RXNE0,PE/FE/NE0); BRR0x8B,CR1/2/3=0x200C/0/0,RCC_CFGR0; HAL ErrorCode8,
RxState0x20. Live status delta138ms/263 loops/264 callbacks/RX0. These non-atomic
reads strongly corroborate the already reproduced error→abort→re-arm mechanism.
Original ORE trigger remains unknown; this is not a claim that all physical
communication issues or B2-UART-SYNC-01 are resolved.

`HAL_UART_AbortReceive` in the installed STM32F4 HAL disables RX interrupts and
resets receive software state but does not clear SR hardware error flags. For
ORE/RXNE0 the IRQ skips DR; the former repair re-enabled the uncleared condition.
That recovery weakness existed in v2 as well. Hardware now supports that mechanism
in the observed stall, not a uniquely proven initial cause or Policy C regression.

## Exact firmware correction

Only **`firmware/stm32_controller/ICR/Src/icr_stm32.c`, `repair()` lines79–92** changes
in firmware. Sequence:

1. Retain TRANSPORT hard latch and apply existing output restriction.
2. Mask USART2 IRQ, attempt RX abort and keep its result.
3. Execute existing HAL `__HAL_UART_CLEAR_OREFLAG`: mandatory volatile SR→DR read,
   even when RXNE=0. The DR value is discarded; no receive callback/parser feed.
4. Discard ring/partial parser under the existing PRIMASK lock; keep rx_error true.
5. Re-arm only if abort succeeded; clear rx_error only if re-arm also succeeds.
   Re-enable USART2 IRQ. Failure keeps the latch/inhibit and false transport_ok;
   one repair attempt per main pass, no blocking retry loop or reinitialization.

Fresh receive proof and K0 eligibility are unchanged. A repaired UART does not
clear the fault, authorize, or resume. Session/deadline/STOP/Policy C, PI, Monitor,
encoder, clock, baud and pin parameters are unchanged. No diagnostic fields added:
snapshot staysv3/0xB2000003,88words/352bytes; wire protocol staysv2.

Test support changes: both ICR/B2 fake HAL shims implement the new clear macro;
`test_platform.c` adds abort/re-arm failure and ordering hooks; new
`test_uart_platform.c` checks actual B2 output gate, discard and recovery;
Makefile adds normal/sanitized UART targets. `tools/b2_policy_retest.py` accepts
explicit `--manifest` and forwards it to capture/evidence, preserving the original
default. One focused tooling regression checks this forwarding. No ESP dependency
changes; their exact flashed/readback-verified candidates are retained.

## Verification

[Selected test records](evidence/B2_ICR/ORE_RECOVERY/software_20261212_01/tests/selected.json),
[final UART/gate suite](evidence/B2_ICR/ORE_RECOVERY/software_20261212_01/uart_platform_final.json).
All listed modes PASS normal and ASan/UBSan; B2 also uses float-cast-overflow checks.

- Extended extracted-HAL model: old repair produces10000 callbacks from one stale
  ORE/RXNE0. Corrected repair clears it;10000 no-input IRQ calls add no callbacks.
  Clean RX resumes. Actual RX callback discards error bytes; repair drops DR/queued
  bytes and partial parser.1000 recurring errors and100 abort +100 re-arm failures
  remain latched. This models register side effects, not physical timing.
- Actual B2 adapter/output gate:4 cases ×2 VM variants ×normal/sanitized =16 runs,
  **416940 checks**. Tests start through real authorization, verify STBY/CCRs off
  on UART error, discard queued movement/partial parser without acceptance, prevent
  held restart/K0 without proof, keep failed abort/re-arm bounded, then permit
  K0 only with fresh released Neutral and a later fresh-action START.
- ICR15 groups/37674 checks per mode; actual STM32 adapter4022 per mode; existing
  RF interruption regressions PASS. Policy C6869 checks per mode unchanged.
- B2 Motion13 cases/2764 checks per mode; platform20886 VM-OFF/20787 fake-powered
  per mode; all14 communication policy cases ×2 variants per mode PASS.
  First downstream fault/age/440ms/recovery473 checks per mode PASS.
- **21 tooling tests PASS**; exact new-manifest local validation PASS.

Initial test-scaffolding compilation lacked the newly used HAL macro; an initial
unit assertion also sampled stale10ms diagnostics. Shims and test cadence were
corrected; no additional firmware change. Failed attempts and prior unit versions
are preserved. The final UART suite adds queued/partial-discard assertions after
the full regression stage and reruns its entire normal/sanitized2-profile set;
other production/test inputs remain unchanged. No unrelated historical campaign,
Hand/Bridge build, or physical test was rerun.

## Production artifacts

[New manifest](evidence/B2_ICR/ORE_RECOVERY/software_20261212_01/final_manifest.json),
SHA256 `2106cc3e3d56ff3820992c45a54ac6d3597babcf080a4daf8226ef49ecb147dd`.

| Candidate | BIN bytes | SHA256 | Disposition |
|---|---:|---|---|
| STM32 VM-OFF | 33668 | `c14ee44855e4aabd9089d6749bad9536ee0e6d6139b2bda68d74b2b3727fef8a` | New target build; operator retest required |
| STM32 powered | 33828 | `b674a09044a00ebf532c9ab674c180eac248a8d2bcf9e72d5a89855d0258275e` | New target build; powered testing BLOCKED |
| Hand | 770688 | `396f6051e0bda99da9030dd3caa3f0cf4ff1f48ca0af5ef2a04c9ff1b728b2ca` | Retained exact production image, existing full readbacks |
| Bridge | 758048 | `a10dfde9553b0242188f8ac35c6ebb049f9b00c61892c94530326907fe9c3e41` | Retained exact production image, existing full/chunked readbacks |

Both STM32 builds PASS sequentially with nested make forced`-j1`,768MiB IDE heap,
CubeIDE2.2.0/ArmGNU14.3;0 compiler warnings/errors. Separate persistent build dirs,
ELF/BIN/MAP hashes, source/config identities, schema and commands are recorded in
the manifest/build records. Selected-ELF disassembly confirms ordered peripheral
loads at SR offset0 then DR offset4 after abort in both images. Original project config unchanged; only isolated clone
parallelization changed optimal→1. RAM/swap/disk/processes checked before work;
no OS/swap changes or artifact deletion. Initial available RAM~3GiB, free swap~2.5GiB,
disk133GiB. No overlapping heavy stages.

## Preservation, limitations and next step

All previous firmware/evidence/artifacts, including old failed attempts, are
preserved; new namespace:
`docs/testing/evidence/B2_ICR/ORE_RECOVERY/software_20261212_01/`.
`preservation_before.json` / `preservation_after.json` record scope/integrity.
Source diff versus this task's start changes exactly one firmware file. Existing
dirty working tree remains; no stage/commit/push, branch/HEAD unchanged.

The corrected image has no hardware result yet. Original ORE trigger and broader
UART/RF availability limitations remain open. Historical accepted direction cases
retain their scope; RIGHT, independent STOP, loss/reconnect and active reset safety
still require evidence. Full B2 acceptance/powered validation are not granted;
MOTOR-STARTUP-01 remains OPEN. No B3.

**Exactly one next step:** operator executes the
[STM32-only VM-OFF retest runbook](B2_ICR_ORE_RECOVERY_RETEST_RUNBOOK.md), accepting
restored RX/READY baseline before any remaining functional cases. Software phase stops.
