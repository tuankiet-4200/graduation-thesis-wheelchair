# B1 — Integrated Control Runtime software closeout, 11/12/2026

**IMPLEMENTED / HOST TESTED / BUILT / NOT FLASHED / NOT HARDWARE TESTED.**
Software-only scope: no serial open, ST-LINK/device access, reset, flash or operator
hardware action. B1 communication/Safety is ready for software review; hardware
B1 remains pending. No B2/B3/B4 implementation and no physical safety claim.

A. Preservation checkpoint: `277d4c2808ea805b6dc410d36273b3fb15e14f79`, local
commit on `feature/demo-runtime`, message `Preserve M9 integration and diagnostic
baseline before runtime transition`. Starting branch/HEAD matched operator input
(`9cb448cf9207a9c22be73265051849882dacc8c2`), index empty. Classified24 tracked
modifications plus untracked M9 source/tests/docs/evidence. Explicit stage list,
no `git add -A`;4,620 files in preservation commit.28 binary/large raw files kept
archive-only and left in place; no untracked deletion/reset/clean/history rewrite.
Credential-key/filename and nonempty network-password scans found no matching
secrets in staged preservation inputs. No remote push.

Durable local archive:
`archives/m9_before_icr_20261211/m9_sources_tests_evidence_firmware.tar.gz`,
215,795,449 bytes, SHA256
`e9e00acdcaa6ac7147ccd496c9eec572e232d3e2b7c8c52b0b94c4be689de781`.
11,547 members individually verified against inventory. Latest M9 protected
manifest2,038 hashes and archived source213 hashes matched before transition.
Final comparison:6,015 historical artifact/raw-evidence files unchanged,24 old
STM32 profile blocks unchanged. Archive is intentionally local/ignored, not
preserved solely by a branch. Inventory/classification/archive hash:
[evidence preservation](evidence/B1_ICR/preservation/archive.json),
[inventory](evidence/B1_ICR/preservation/inventory.json),
[Git classification](evidence/B1_ICR/preservation/git_classification.json).

B. `develop` was created from that checkpoint; it is the active branch. Index is
empty, B1 implementation/docs/evidence remain **uncommitted** for operator review.
Remaining old untracked archive-only files are intentional and preserved.
`main` and the unrelated Voice branch were not changed. No push.

C. Actual architecture: periodic physical Hand state → allowlisted ESP-NOW →
bounded Bridge forwarding → UART COBS/CRC → independent STM32 validation/latest
command → single-owner Safety FSM → inhibited logical sink. No Grant per REPORT,
Atomic Closure, RX Clean Barrier, Work Budget or legacy M2 path in linked ICR
images. Each complete frame is handled independently. ISR only publishes bytes
and transport errors; no ISR command authority.64-byte processing slice and safety
checks between bytes/frames prevent unbounded communication work.
[Architecture/interfaces](../architecture/ICR_B1.md).

D. [Protocol v2](../protocols/ICR_B1.md):46-byte explicit little-endian raw,
49-byte UART maximum, CRC-16/IBM-3740 and COBS reused. HELLO/COMMAND_STATE/STOP/
STATUS/LINK_FAULT; STM32 session + Bridge boot + Hand boot, Hand sequence and
intent, command, dead-man/validity/qualified-press flags, source sample age and
echoed STM32 time beacon. Version1 untouched. Repeated sequence, old session,
wrong source, stale/invalid packets cannot extend freshness. No sequence wrap
inside a session; exhaustion requests STOP/session renewal. No synchronized clocks:
command must follow its echoed beacon, age at source<=40ms, beacon age at admission
<=120ms; source sample age at admission<=160ms, at beacon expiry<=200ms. Hidden
transport queues cannot legalize an old timestamp merely by receiving it now.

| B1 engineering setting | Value / limitation |
|---|---|
| Hand / IMU sample / STATUS |20ms / existing20ms /40ms |
| Press debounce / release |20ms / immediate STOP request; an in-flight radio frame cannot be recalled |
| Communication watchdog / beacon expiry |200ms /160ms; earliest restrictive deadline wins |
| RF/pending/UART residence / STM32 service-gap |<=20ms / gap>20ms faults |
| UART parser gap / work slice |10ms /64 bytes per loop |
| UART load,50Hz command |<=2450B/s,21.3% of11520B/s; opposite STATUS<=1225B/s |

These are software engineering settings, not measured hardware acceptance. SDK
radio/TX ownership timeout50ms remains unchanged; no STM32 IWDG configured or
invented. M6/M7 timing/PI thresholds remain intact.

E. Safety states IDLE/READY/RUNNING/FAULT. New released Neutral then new physical
Neutral press establishes intent; held-at-boot/reconnect never does. Waiting
Neutral before direction is allowed; Neutral after movement requests STOP and
revokes. STOP bypasses sequence/session conflicts, has a sticky Bridge slot,
clears pending movement and rotates session. Old periodic state cannot resume.
Timeout/transport fault latches reason and safe-off; repaired link + fresh disabled
Neutral + debounced K0/PE4 can clear it. Recovery renews session, returns IDLE,
never START. Mode change revokes; B1 rejects VOICE. Repeated same intent updates
state without another start. Software never starts PWM, PD2 always driven LOW;
no sensor CLEAR fixture authorizes real outputs.

F. Reused MPU6050/calibration/classifier/orientation, momentary button primitive,
ESP-NOW callback/TX transport, CRC/COBS and UART framing algorithm. V2 has a small
size/schema-specific parser; v1 parser is preserved unchanged. New publisher
replaces Grant-dependent Hand Policy only in ICR. New Bridge owner replaces
Grant forwarding; new STM32 runtime replaces the legacy communication/Safety path
only in its isolated profile. M7 Motion/Motion Monitor and M8 interfaces were
read to document future seams; their implementation is untouched.

G. Main file groups changed:

| Board/common | Files / purpose |
|---|---|
| Common | `firmware/common/icr/icr.[ch]`: codec/parser, Hand publisher, sticky Bridge forwarding, runtime/FSM |
| Hand | `main/app_icr.c`, CMake selection, `sdkconfig.icr_b1`; MPU task exposes existing calibrated mailbox when ICR enabled; GPIO21/22/27 and verified mapping unchanged |
| Shared ESP-NOW | `espnow_link.[ch]`, `rf_tx.c`, new `esp32_components/icr`: conditional46-byte raw capacity/API; malformed allowlisted transport loss faults; legacy capacity/defaults unchanged |
| Bridge | `main/app_icr.c`, CMake selection, `sdkconfig.icr_b1`; UART2 TX17/RX16,1152008N1, no TX ring/replayed movement; no Wi-Fi/UDP Voice |
| STM32 | `ICR/Inc`, `ICR/Src`, new `.cproject` profile, USER CODE branches in generated main/IRQ; ring overflow/error recovery and K0; clock/MSP/pin/peripheral configuration outside USER CODE unchanged |
| Verification/docs | `tests/icr`, `tools/verify_icr_b1.py`, protocol/architecture/status/roadmap/AGENTS/traceability/runbook and B1 evidence |

H. Final host verification:
[record](evidence/B1_ICR/software/host_cy7390so/verification.json).

| Suite | Final result per normal and ASan/UBSan mode |
|---|---|
| New ICR behavior |10 groups /4,939 checks PASS, including full handshake/held reconnect/four directions/STOP/seq/freshness/intent/faults |
| Actual STM32 adapter, fake HAL |1,717 checks PASS: ring overflow, partial parser, stale bytes,64-byte slice, ISR error/rearm, K0 and permanent STBY-low |
| Actual ESP-NOW raw adapter, fake SDK |4 distinct cases PASS: copied STOP/raw send45, overflow32, malformed length20, timeout/late callback36 checks |
| Reused protocol |17 groups /1,344,177 checks and observation8 groups /401,532 checks PASS |
| Reused Hand/RF |Policy + real transport mocks, legacy observation OFF/ON scenarios PASS |
| Reused gesture / MPU6050 |16 groups /6,155 and7 groups /197,210 checks PASS |

All timestamps/measurements here are synthetic software fixtures. Callback
ownership/queue/IRQ interleavings are host tests, not proof of physical races or
measured timing. No unrelated full historical motion regression was run.

Failures are retained with commands/logs in separate attempt directories:
initial strict C warning in a test; LeakSanitizer ptrace restriction (ASan/UBSan
then PASS with `detect_leaks=0`, consistent with existing suites); a bootstrap test
incorrectly requiring every stale HELLO to be accepted (fixed test expectation,
firmware rejection correct); Bridge initial dependency omission; STM32 initial
legacy fatal handler reference. First Hand firmware built, but an overly broad
symbol checker mistook Espressif `rc_*` rate-control symbols for legacy RX commit;
scanner now checks exact RX commit APIs. No failed logs were replaced.

I. Three final firmware builds **PASS**, link checks PASS. STM32 CubeIDE2.2.0,
GNU ARM14.3.rel1; ESP-IDF5.4.1 and installed Xtensa compiler versions/hashes in
[final manifest](evidence/B1_ICR/software/final_manifest_v2.json).
STM32 build:0 errors/0 warnings. ESP builds: no compiler warnings; existing SDK
Kconfig warning for `BTDM_CTRL_CONTROLLER_DEBUG_MODE_1` unsupported `visible if`
retained (one Hand/one Bridge occurrence in final build logs). Feature flags,
ELF/BIN/map, bootloader/partition, sdkconfig/config header and artifact hashes
archived separately by attempt. STM32 final build source hashes match live files. A guarded empty translation
unit excludes ICR from legacy Shared-folder discovery; strict no-include-path
host compilation passed. Older successful builds/manifests are retained as
pre-guard provenance; final selected identities are only in final_manifest_v2.json.

| Final profile | BIN bytes | App BIN SHA256 |
|---|---:|---|
| Hand ICR (`hand_lgoap4tt`) |769760|`d4079e6ddd771a311ce04e60b36bebe9d74fad9582a4a5dbcff5455294b8dcca`|
| Bridge ICR (`bridge_n51c9nkz`) |756208|`81a80a32925c6ba7549f2a28a065442f3e5ee8286914605306b9c546ab4e00ef`|
| STM32 `ICR_Communication` (`stm32_fh6n4o7q`) |9824|`2632ab35f2b46e12fdf0cfbb2afacdbeaba07b3b6c0acba1bf3c0f22fad9acba`|

ELF SHA256 respectively:
`bf90991ed159a90b19471515dc0fe4edf95f9c1c201480b26d4e525ddb8987b9`,
`0e27353fa628aca99f2138c9b45a303ca0e812e72cc1e6ba2a178fcd6d39b940`,
`0404884884bf27649163f17aad5d8f139294c1e93f36dcdf03a6e60691450019`.
No images flashed. No Claim of Hardware/Integration Test PASS.

J. [Requirements mapping R-01–R-11](REVIEW_CHANGELOG.md#icr-transition--operator-decision-11122026)
uses the preserved traceability table because original Phiếu XLSX/PDF is not
locally accessible. Communication/control/validity/STOP/fault/recovery are kept;
Motor/Encoder/Obstacle/Voice/system experiments remain B2–B5. English Voice differs
from original Vietnamese; six distance commands absent from current Voice scope;
independent measuring wheel/AS5600 excluded by prior operator decision, hence no
independent slip/discrepancy measurement. No100% official-requirements claim.

K. Evidence: `docs/testing/evidence/B1_ICR/preservation` and `software` only.
Final manifest includes commands/exit codes/log hashes,17 attempt records,
68 live source/config/test files hashed and snapshotted, compiler versions,
selected firmware/config hashes and preservation checks. Reproduce host/build via
[verification README](../../tests/icr/README.md); finalization script is preserved
alongside manifest. Artifact directories in final records are canonical identities;
old M9 evidence remains untouched.

L. [Future hardware runbook](B1_ICR_HARDWARE_RUNBOOK.md) groups preparation/three
correct flashes, VM physically disconnected, safe boot/calibration/session,
four directions/hold/release/Neutral, loss/reset of each board, held reconnect,
K0 fault recovery/no START and raw evidence. It has not been executed.

M. No remaining software build/test blocker found within B1 scope. Hardware
latency/cadence/real UART/RF/reset behavior and electrical output inhibition are
unverified; configured timing is not hardware acceptance. MOTOR-STARTUP-01,
real obstacle hardware, Voice and powered model integration remain open. Motor
parameters20kHz/cap200‰/Kp4/Ki10/startup440ms/track0.120m remain unchanged, no boost.

**Exactly one next step:** operator and ChatGPT review the B1 software result
before authorizing a separate VM-OFF hardware verification task. Stop here.
