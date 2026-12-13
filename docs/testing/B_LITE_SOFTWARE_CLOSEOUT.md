# B-Lite software closeout — 12/12/2026

**Implemented / Host-tested / Target-built. NOT flashed / NOT hardware-verified.**
Branch `develop`, HEAD427a7ea2a1d909635b9d1dff4d144895f742d790; no staging/commit/push.
Operator's strategic pivot supersedes the old bootstrap diagnostic next actions.
No Logic Analyzer, extra wiring, controlled Bridge reset, repeated baseline or
physical board access occurred. The original physical UART/RF cause is unresolved.

## Implementation and retained safeguards

[Architecture](../architecture/B_LITE.md), [wire3 semantics](../protocols/B_LITE.md).
Hand publishes current state every20ms, even unbound/faulted/released/INVALID.
Bridge forwards latest source and STATUS without distributed binding/RF-hold
prerequisites. HELLO remains serviceable even under local RF suspension/hard fault;
a true native missing-callback lock still blocks radio TX safely. STM32 alone admits
current-token, fresh, increasing-sequence Hand reports and authorizes motion.
Initial ID binding/HELLO no longer renews the session; revoke/peer reboot/K0 does.
STOP is idempotent for an already stopped/unqualified session, preventing needless
session churn, and always revokes live/pending/qualified authority.

Raw46/CRC/COBS49 layout retained; byte0 version3 rejects mixed legacy semantics.
Original wire2/runtime remains selectable with `ICR_LITE=0`. Flag4 now explicitly
reports held/not release-qualified when ENABLE0. Fresh released VALID Neutral
qualifies READY; a separate latest-source release proof gates K0. Hand debounce,
release/Neutral/new press and first-direction ambiguity behavior remain required.
INVALID in RUNNING revokes; later VALID cannot resume. No cached command refresh.

Recoverable COBS/length/CRC/partial errors reject input and revoke once per unresolved
incident, keeping original freshness deadlines through session renewal. Repeated
garbage cannot extend those deadlines or churn sessions indefinitely; genuine
expiry hard-latches. Valid source can resynchronize communication, never restore
old authority. Capacity/schema/version/queue/UART/driver/integrity/LINK_FAULT remain
hard; faults never auto-clear. K0 needs fresh released Neutral, repaired transport
and unchanged stationary/backend gates. Native RF ownership/50ms deadline remains.

The ORE adapter repair function is byte-identical to the pre-task corrected version:
masked abort → SR/DR discard → queue/parser discard → checked rearm. Motor/PI/encoder/
Monitor/TB6612 sources, pins, clocks,1152008N1, channel6, gains4/10, cap200permille,
startup440ms, run bounds and output commit gates are unchanged. Snapshot remains
0xB2000003/88words/352bytes; addresses come from each new ELF. VM-OFF still forces
physical STBY/CCR0. Voice/UDP and M1–M8 source/evidence are retained, not integrated
or accepted on the new runtime.

## Changed modules

| Files | Purpose |
|---|---|
| `firmware/common/icr/icr_lite.c`, `icr.h`, `icr.c` | Opt-in pure-C runtime; shared validated codec, explicit wire version, current release proof |
| `firmware/esp32_bridge/main/app_b_lite.c`, main CMake | Small gateway entry; no application RF-hold/binding wait |
| `firmware/esp32_hand/main/app_icr.c` | Reuse real IMU/classifier/button app; correct Lite diagnostic identity/active intent |
| `firmware/esp32_components/icr/{CMakeLists.txt,Kconfig}`, both `sdkconfig.b_lite` | Explicit profile selection/public Lite definition; retain prior assigned and disabled SDK values |
| `firmware/stm32_controller/ICR/Src/icr_stm32.c` | Lite profile identity strings only; UART repair unchanged |
| `tests/icr_lite/*` | Core, actual Hand/Bridge entry and actual B2 gate regressions |
| `tools/build_b_lite.py` | Durable isolated builds/tests, RAM/disk gates, job1 and bounded IDE heap |
| `tools/b2_policy_retest.py`, focused helper tests | Four independent direction cases, optional chunked full ESP readback and explicit prior STM32 evidence; old defaults/guards retained |
| `tools/evidence_inventory.py`, `.gitignore`, project/docs/index | Read-only preservation inventory and targeted Git hygiene |

Pre-existing uncommitted B2 changes remain present and separately checkpointed.
Root STM32 `.cproject`/runtime profile, motor modules and ESP SDK bases were not
altered by this pivot; Lite is selected in isolated production build configurations.

## Verification

[Final host stage](evidence/B_LITE/software_20261212_01/tests/verification.json):
normal and ASan/UBSan/float-cast-overflow PASS. Lite core11cases/2608checks per mode:
periodic state, all six startup orders, four directions, ambiguity/INVALID, STOP,
freshness, all peer resets, stale/duplicate/version rejection, genuine timeout/K0,
held boot and no automatic restart. Actual production Bridge7 cases and Hand3 cases
PASS per mode, including unbound publishing and HELLO during RF suspension/fault.
Actual B2 physical output gate8 cases×2 profiles per mode PASS; unchanged B2 backend
13cases/2764checks per mode PASS. Legacy ICR core/platform/RF/Policy C, actual Hand10
and Bridge21 scenarios, B2 Motion/platform/communication/first-fault regressions
PASS normal+sanitizers. No unrelated M1–M8 historical sweep.

[SR/DR model](evidence/B_LITE/software_20261212_01/srdr/attempt_01/verification.json)
PASS normal+san: old repair10000 callbacks; retained correction clears stale ORE,
no re-trigger without input, clean RX resumes; discarded/error bytes cannot escape,
recurring errors and abort/rearm failures remain inhibited/latched. This models
register side effects, not real hardware timing or proof of physical RX recovery.

[Helper tests](evidence/B_LITE/software_20261212_01/host/09_tooling.json):26 PASS,
mocked subprocesses only. Both hardware helpers' explicit-manifest `--verify-local`
PASS offline. Build source/config/log/artifact hashes and Lite compiler definitions
verified by [seal script](evidence/B_LITE/software_20261212_01/seal.py).
The [operator tooling supplement](evidence/B_LITE/software_20261212_01/operator_tooling_manifest.json)
records the final release-before-K0 cues after held no-resume observation; the
initial25-test helper record in the firmware seal remains historical. No firmware
artifact/hash changed for this final operator-cue regression.
Early fixture/preparation failures and their logs remain alongside final PASS;
the initial STM32 preparation assertion was corrected before compilation.

## Production identities

Sequential `-j1` builds PASS. STM32 compiler warnings0. ESP compiler warnings0;
retained SDK BT Kconfig `visible if` warning and configure-time CMake deprecation
are third-party notices, not changed application diagnostics. Only new Lite SDK
option differs from the accepted base; existing enabled/disabled settings checked.

| Candidate | BIN bytes | SHA256 |
|---|---:|---|
| STM32 VM-OFF | 33672 | `478ca812af61b79182d2660fdcbc6dc99cf8e88d1419a0526f2b881a05d55f08` |
| STM32 powered, gated | 33836 | `e7beb1820bcd7f7edcaf3ed914b9fded3f675b2d3169e4640f2ee74a4bb61a68` |
| Hand | 770720 | `b04278a54e459292fd43db208666a31c1be42776719051ec61e77c1645050acf` |
| Bridge | 756784 | `fe7c2e0c7502f3dd58376ce8e0d28e28de9799e3bfcd4c8125235c3020a1a50a` |

[New manifest](evidence/B_LITE/software_20261212_01/final_manifest.json), SHA256
`f0196c2d592b2fe0625790e6e405076c6d4372f15b494f35be818654accffcb8`,
contains ELF/BIN/map/config/flasher/boot/partition hashes, source inputs, snapshot
layout/addresses, build profiles and linked test evidence. No old artifact or
manifest replaced. All three boards changed dependencies and were rebuilt.
RAM/swap/disk checked per stage; no concurrent target builds/heavy suites, OS/swap
changes or artifact deletion. The isolated work directories/checkpoints remain.

## Acceptance limits and next action

Historical B1 conditional and targeted B2 direction/Motion evidence keep their
recorded scope. No B-Lite hardware PASS, full B2 acceptance, powered/ground safety,
new encoder/PI acceptance or Voice integration is claimed. MOTOR-STARTUP-01 OPEN.
Active loss/Hand/Bridge/STM32 reset and independent STOP evidence must meet their
actual RUNNING preconditions; startup protection cannot be waived to obtain PASS.
No additional equipment is required by the new baseline; unavailable practical
real-feedback arrangements remain an explicit active-test blocker.

[Hygiene/preservation result](B_LITE_REPOSITORY_HYGIENE.md),
[retention policy](EVIDENCE_RETENTION.md), [campaign index](EVIDENCE_INDEX.md).
Exactly one next phase: operator-led VM-OFF acceptance using the
[new runbook](B_LITE_HARDWARE_RUNBOOK.md), starting with:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_policy_retest.py --verify-local --manifest docs/testing/evidence/B_LITE/software_20261212_01/final_manifest.json
```

Then follow its all-board flash/readback and one baseline gate; if UART bytes still
do not progress, stop and record a transport blocker, not another speculative fix.
