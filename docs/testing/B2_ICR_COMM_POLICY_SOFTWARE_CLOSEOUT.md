# B2 — Minimal communication fault policy C software closeout

12/12/2026, Asia/Bangkok. **Implemented / Host-tested / Target-built. NOT flashed;
NOT Hardware-verified.** `develop`, HEAD427a7ea2a1d909635b9d1dff4d144895f742d790.
No board access, hardware capture, flash/reset, VM enable, B3, stage/commit/push.
Bounded diagnostic campaign remains CLOSED after Attempt1. Existing hardware
parser-error cause is still unknown; this is an approved policy adjustment.

## OOM recovery and evidence truth

Initial available RAM~2.8GiB, swap4GiB (~3.5GiB free), disk133GiB free. No remaining
build was visible in the tool's process namespace. No OS/swap configuration was
changed; no source/artifact/evidence was deleted. [Recovery audit](evidence/B2_ICR/COMM_POLICY/software_20261212_01/recovery_01/recovery_audit.json)
records old completed, stale-source and interrupted runs individually. The last
STM32 logs said Build Finished, but no ELF was archived and all old /tmp workspaces
were gone; these were not promoted to successful final candidates. Last ESP builds
were partial and last host run incomplete. Older successful records remain intact.

Preserved correct code and earlier normal/sanitizer results. Completed a small
session-exhaustion edge: STOP/HELLO-driven exhaustion during resync now closes the
transient hold instead of leaving a retry episode; added a targeted regression.
Consequently common-ICR-dependent suites were rerun on current code. Independent
Motion/Monitor/PI/Speed/driver tests were reused only after input/log SHA checks.

All recovery workspaces live on disk in `recovery_01/work/`; state/logs are flushed
before/after commands. Stages ran sequentially with **-j1**, nested make/ninja job
guards, a stage lock and IDE heap<=768MiB. Only isolated project-copy builder job
count changed; native CDT processing instruction and every functional flag remain
intact. Original .cproject/.ioc/configs are untouched. One clone-import and one
Ninja restat-wrapper setup failure were corrected; their logs/checkpoints remain,
separate from successful final builds. Resource readings are snapshots, not a
measured peak-RSS or proof of the original OS OOM cause.

## Actual implementation and scope

[Common runtime/codec](../../firmware/common/icr/icr.c), `icr.h`:
typed parser rejections and bounded incident state/deadlines. [STM32 UART adapter](../../firmware/stm32_controller/ICR/Src/icr_stm32.c),
`icr_stm32.h`: both negative parser paths route through the policy, inhibit before
continuing and retain positive reason/time diagnostics. `ICRMotion/Inc/icr_motion_hw.h`
and `Src/icr_motion_hw.c`: append policy diagnostics in snapshot v3, leaving the20
original downstream first_* fields unchanged. No Motion/PI/Monitor algorithm,
encoder mapping, clock, pin or RF parameter was changed.

| Class | Behavior |
|---|---|
|Bounded COBS/decoded length/CRC/partial gap10ms, isolated|Reject contents; synchronous output inhibit; revoke pending/active intent; rotate session once; no K0 solely for this incident |
|Second frame error before admitted source resync|Hard Transport latch; no soft retry loop |
|Capacity/internal/unknown negative; valid-CRC schema/version breach|Hard Transport latch |
|Queue/main gap, UART/rearm/overflow, TX failure, integrity, LINK_FAULT|Existing hard policy retained |
|Receive200ms or beacon160ms expiry|Source Timeout retained, admission120ms/sample40ms unchanged |
|Any already-latched fault|Never automatically clear/downgrade or churn session from later frame errors |

Saved pre-error last_rx/beacon proof remains active even though normal revocation
clears have_rx. STOP/HELLO/session renewal cannot erase or restart these deadlines.
With no previous admitted proof, the first incident has a200ms resync bound. Expiry
processing runs before admission; an already-expired source wins over later data.
A valid current-session/increasing-sequence/bounded-beacon COMMAND, even INVALID,
may finish link resync, but does not restore authority. Hand must release, establish
VALID Neutral and make a new press/intent before START. Held input can wait with a
healthy stream without an artificial human160ms reaction deadline. Corrupted
STOP is also inhibited immediately without admitting its contents; valid STOP
priority is unchanged. CRC checking distinguishes damaged header bits from a
valid-CRC unsupported schema. Diagnostic counters are preserved.

Shared common ICR is compiled by both ESP apps, so Hand/Bridge were rebuilt with
the unchanged accepted SDK configs. Bridge still hard-latches its own parser/RF
errors; Hand/Bridge app, GPIO, classifier and RF interruption policy did not change.
No end-to-end radio/physical-corruption fix is claimed.

## Host verification

[Sequential current-source suite records](evidence/B2_ICR/COMM_POLICY/software_20261212_01/recovery_01/tests/verification.json)
PASS normal + ASan/UBSan (float-cast checks on B2 platform targets):

- New core policy: **6869 checks per mode**, actual codec/Hand/Bridge/core fixture;
  includes idle/RUNNING/pending revoke, held round-trip, invalid source resync,
  stale/duplicate/delayed tuple, exact deadlines/wrap, repeated and sustained bad
  frames, hard classes, K0 and session exhaustion through STOP.
- Actual B2 UART/output gate:14 scenarios x2 VM profiles per mode;
  **176816 VM-OFF /176066 fake-powered checks per mode**. Checks STBY/CCRs before
  taking refreshed diagnostic metadata: immediate physical-register inhibition
  in fake HAL, corrupted STOP, same-slice STOP/cached movement, deadline, UART/queue,
  monitor440ms, K0 and all20 immutable first fields.
- Existing ICR15 groups/37674 checks; Hand10 scenarios; Bridge21 scenarios;
  B2 Motion13 cases/2764 checks; platform20884/20785 checks per mode PASS.
  First-cause/age fault473 checks per mode and1200 clock-read phase runs PASS.
- [Unchanged standalone module evidence](evidence/B2_ICR/COMM_POLICY/software_20261212_01/recovery_01/reused_independent_tests.json):
  Motion1100, Monitor2600, PI1956944, Speed15468 and driver2957/3149 checks per
  normal/sanitized mode verified/reused, not rerun unnecessarily.
- [Operator tooling](evidence/B2_ICR/COMM_POLICY/software_20261212_01/recovery_01/operator_tests.json):
  9 mocked operator tests +10 legacy diagnostic host-compat tests and generic
  helper checks PASS. Includes no-device local verification, strict88-word schema,
  fresh-START-only reset, stale-observation refusal, no-fixture refusal and no
  reset in other cases. Reset calls in these tests are mocks, not board actions.

All16 mandatory safety requirements are covered by the cases above: no bad frame
START/refresh, no held/stale resume, fresh-action restart, retained timeouts,
repeated-error hard escalation, STOP precedence, sticky faults/K0/boot, unchanged
Motion/PI safeguards and immutable first diagnostics. These are software tests;
no physical safety or motor stopping latency is inferred.

## Candidate identities and configurations

[New manifest](evidence/B2_ICR/COMM_POLICY/software_20261212_01/final_manifest.json)
contains full ELF/BIN/MAP/config/bootloader/partition hashes, exact build records,
original/effective build configuration hashes and diagnostic layout addresses.

|Target|BIN bytes|Full SHA256|
|---|---:|---|
|STM32 VM-OFF|33636|`bfb1c9c0a4b744c28678ab0e54b903774a35cd7f8e3662600015aa95c959b9a5`|
|STM32 powered|33804|`4955cbc80f62d8f6c9d76614ef4ef3f50626b84f43b47f991f7d709777dfd2de`|
|ESP32 hand|770688|`396f6051e0bda99da9030dd3caa3f0cf4ff1f48ca0af5ef2a04c9ff1b728b2ca`|
|ESP32 bridge|758048|`a10dfde9553b0242188f8ac35c6ebb049f9b00c61892c94530326907fe9c3e41`|

STM32 CubeIDE2.2.0/GNU Arm14.3 builds:0 compiler warnings/errors. ESP-IDF5.4.1/GNU
Xtensa14.2: no application compiler warnings/errors; two known SDK Bluetooth
Kconfig visible-if warnings per board, also present in accepted B1, retained in
logs. Hand SDK config SHA473a761e023a8d5dce263f2f8ee3e06161e2157eebba8867827e2db27f534638;
Bridge5e6b8b410a218e56ed8477797407358020dfc73e72dd05cbc37253290a0a797c unchanged.
Isolated build parallelism does not alter production pin/timer/clock/PI parameters.

Diagnostic schema **0xB2000003 /88 words /352 bytes**; wire v2 remains46-byte raw
COBS+CRC. Ten appended policy fields precede ack: comm_hold, comm_saved_rx,
comm_start_ms, comm_rx_ms, comm_beacon_ms, comm_soft, comm_resyncs, comm_hard,
parse_reason, parse_ms. Positive parse reasons1/2/3/4 are COBS/length/CRC/partial;
5/6/7 capacity/schema/internal and unknown are hard. comm_hard counts policy
hard escalations, not every unrelated UART hard fault. K0 preserves first_*;
only MCU init/reset clears it. Never use an old manifest/RAM layout with v3.

## Retest and limits

[Concise operator runbook](B2_ICR_COMM_POLICY_RETEST_RUNBOOK.md) and
[operator helper](../../tools/b2_policy_retest.py) provide local verification,
MAC-guarded flash/full readback, baseline90s, RIGHT25s, independent STOP40s and
bounded loss/reset cases. No new corrupt-frame injection/diagnostic campaign.
Only natural frame incidents are hardware observations; absence means NOT OBSERVED,
not a fabricated policy hardware PASS. Do not repeat accepted F/B/L mapping.

Cues require no continuous terminal monitoring. STM32 reset is explicitly selected,
one-shot, gated by this case's fresh early START and an observation-delay budget;
no eligible sample means no reset/PARTIAL. Reset timing/returned link must still
prove the active precondition. Loss/Bridge reset require confirmed sustained real
feedback/physical arrangement; helper refuses without it and refuses to cue an
active action unless new-generation Monitor RUNNING is sampled. Legitimate manual
encoders are allowed, but moving too early prevents stationary arming and turning
only one wheel is insufficient. No reliable solo fixture is presumed owned.
No timeout increase, monitor bypass or synthetic feedback is permitted.

The physical parser-error cause and recurring post-flash UART/session issue remain
OPEN. New policy reduces the necessity of K0 for an isolated bounded frame, not
corruption frequency; frequent incidents may still block demo availability.
Full B2 needs RIGHT, independent dead-man/Neutral STOP, loss/reconnect/held recovery
and active Bridge/STM32 reset evidence. Powered validation stays BLOCKED and
MOTOR-STARTUP-01 OPEN. Powered candidate was neither flashed nor tested.

## Evidence and stopping point

Old failed/successful firmware and hardware evidence, including closed Attempt1,
remain byte-identical. Before/after preservation receipts, stage checkpoints, job
invocations and final Git status are in `COMM_POLICY/software_20261212_01/recovery_01/`.
The original dirty working tree is preserved; index empty, branch/HEAD unchanged.
No old build artifact was deleted. Original PID-namespace/resource limitations are
recorded; no current board state is inferred from old snapshots.

**Next single step:** operator reviews this candidate and executes the VM-OFF
production retest runbook. Software phase stops here; no powered test or B3.
