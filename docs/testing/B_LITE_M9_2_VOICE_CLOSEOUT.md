# M9.2 Voice-to-B-Lite adapter — software closeout

**Latest14December:** Voice source-session/publisher UDPv2 implemented/host-tested/
Bridge-built, new candidate NOT FLASHED. STM32/Hand retained exactly.
[Current closeout/manifest](B_LITE_M9_2_VOICE_SESSION_CLOSEOUT.md),
[current retest](B_LITE_M9_2_VOICE_SESSION_RETEST_RUNBOOK.md).
Earlier proof-chain correction/next-action paragraphs are historical.


**Latest14December:** Bridge+PC KEEP correction implemented/host-tested/one Bridge
build PASS; new Bridge NOT FLASHED. STM32/Hand sources/artifacts retained exactly.
[Current closeout/manifest](B_LITE_M9_2_VOICE_KEEP_CORRECTION_CLOSEOUT.md),
[single conditional powered retest](B_LITE_M9_2_VOICE_KEEP_RETEST_RUNBOOK.md).
Earlier pending correction/approval below is historical; powered acceptance remains OPEN.

**Latest powered result:** power-save-off trial enabled profile2/STBY/PWM/PI, B
visibly rotated/+67 encoder counts; A had no forward progression/visible rotation,
startup issue separate/OPEN. Source-beacon expiry at2039717 ended START2039514
after203ms;113ms ACK blocked the next KEEP. Current Bridge BUSY/exact rotating-token
contract prevents PC-only pipelining. Host8 cases/222 checks normal+sanitizer and6
PC tests PASS characterize blocker/safety handling; no timing correction implemented.
VM-OFF acceptance retained, powered Voice/physical STOP/full B2/MOTOR-STARTUP-01 OPEN.
No production firmware/PC change, target build, flash or hardware access.
[Review/minimum Bridge+PC correction needing separate approval](B_LITE_M9_2_VOICE_KEEP_CONTRACT_REVIEW.md),
[single conditional retest](B_LITE_M9_2_VOICE_KEEP_RETEST_RUNBOOK.md).
Skip historical reflash/retry instructions below.


**Latest remaining-batch result:** scoped M9.2 VM-OFF gates now PASS, including
expiry revocation, fresh-proof logical STOP before deadline and source exclusion.
Do not repeat completed VM-OFF cases. [Updated hardware closeout](B_LITE_M9_2_VOICE_VM_OFF_HARDWARE_CLOSEOUT.md),
[existing first powered Voice section3](B_LITE_M9_2_VOICE_NEXT_SESSION_RUNBOOK.md).
No powered/physical/cross-source active STOP or microphone acceptance is implied.
Older pending-batch/first-FORWARD-only statements below retain their historical scope.


**Subsequent operator hardware update:** exact VM-OFF STM32/Bridge deployment and
scoped FORWARD/two KEEP/central STOPPED ACK/inhibited ending are now verified.
Independent STOP first cause overlaps source expiry; powered profile remains
undeployed. [Hardware closeout](B_LITE_M9_2_VOICE_VM_OFF_HARDWARE_CLOSEOUT.md),
[next batch before switching Wi-Fi](B_LITE_M9_2_VOICE_NEXT_SESSION_RUNBOOK.md).
Original software-stage statements/manifest below retain their historical scope.


13 December2026. **Implemented / host-tested / target-built; NOT FLASHED and NOT
hardware-verified.** The operator's new M9.2 request superseded the M9.1 stop point.
No board/serial/SWD access, firmware flash, real motor command, commit, tag or push.
Current deployed hardware remains the exact M9.1 checkpoint; new software identities
below are candidates. Existing Hand4/4 and independent Dead-man STOP acceptance,
original failures and late idle incident remain preserved in their original scope.

## Actual changes and decisions

- PC sibling repo: explicit `B_LITE_DEVICE` response/client profile, correlated
  terminal COMPLETED/LIMIT/REVOKED/FAULT handling, truthful device output labels,
  send-time KEEP scheduling. Default MOCK_ONLY remains compatible. `Command`,
  `Intent`, `Parser` AST, audio.py and shared grammar match baseline16db48ab exactly.
  Recognition/confirmation10s/STOP bypass are reused. No ASR/model reconstruction.
- Bridge: existing strict bounded UDP JSON decoder/listener feeds the new
  `voice_b_lite.c/.h` single-owner adapter. Peer/session/request/token correlation,
  one outstanding UART request, STOP priority,20ms queue and120ms result wait.
  Only actual matched STM32 RESULT generates authorization/STOP confirmation;
  no local ACK or inferred STATUS success. Invalid/missing correlation never ACKs.
- STM32: UART-only MODE/VOICE_REQUEST/RESULT types6/7/8, retained46-byte wire3
  layout. USB console `mode hand|off|voice` requests exclusive selection; STM32
  first revokes, then checks stationary/no-fault prerequisites. Default HAND.
  Nonselected movement cannot renew source proof; STOP from both is restrictive.
  OPEN gives explicit quiescent Voice readiness; START consumes a new PC confirmed
  request, KEEP preserves its command/active ID. Timeout/reset/mode change/STOP
  cannot replay or resume. Existing Motion/Monitor/PI/output gate is reused.
- Wi-Fi: existing `rl_init` is the sole initializer, STA identity for ESP-NOW plus
  channel6 SoftAP `wheelchair-b-lite`,192.168.4.1:8765. No external router association
  or roaming; no Hand retune/rebuild. Ordinary nonselected RF TX unavailability
  does not revoke Voice. RF integrity/capacity/driver faults remain global.
- Timing: device KEEP50ms, mock100ms. A production seam test demonstrates that
  100ms with echoed previous-response proof expires at160ms before the next KEEP.
  Adjusting only sender cadence preserves admission120/expiry160/receive200/sample40/
  queue20ms. Never refresh cached commands with newer STATUS. Fake500ms lease is
  unused. RTT is not added to the send period and missed periods create no bursts.
- Motion remains bounded4s and turns target90 degrees once. Backend completion
  reports COMPLETED;4s bound reports LIMIT; no repeated START/PI/Monitor restart.
  The CLI remains one utterance with local `/stop` while ACTIVE. Optional
  `--vmoff-check stop|loss` automates STOP200ms or silence/query250ms **only for
  physically disconnected VM**, preserving explicit confirmation and deadlines.

[Exact contract](../protocols/B_LITE_VOICE.md). New Bridge/STM32 must be deployed
as a matching pair: old STM32 rejects new UART message types. Hand-facing COMMAND,
STOP and STATUS are unchanged; the new types are never sent over ESP-NOW.

## Focused verification

| Verification | Actual result |
|---|---|
| PC tests | 67/67 PASS:10 new device methods (including2 CLI subcases),57 affected core/UDP regressions; actual loopback with production C parser/adapter/ICR/Motion and host encoder/output IO |
| Voice C seam | 12 cases /4278 checks each, normal and ASan/UBSan/float-cast-overflow PASS |
| Actual STM32 UART + backend + output gate | VM-OFF24838 /powered24730 checks each, normal and sanitizer PASS; peripherals fake |
| Retained HAND/core/backend/Bridge paths | 150 successful test executions, normal/sanitizer; includes four directions, source expiry, UART recovery, startup440ms, sticky faults and PI/output restriction |
| Existing strict UDP parser | 5575 checks each normal/sanitizer PASS |
| Retained Hand byte compatibility | 14 admitted COMMAND/STOP/STATUS frames identical against pinned2f39dd5b source; exact retained Hand artifact hash verified |
| Target builds | Bridge then STM32 VM-OFF then powered, isolated configs, all nested make/ninja-j1; all PASS |
| Build warnings | STM320; Bridge only pre-existing ESP-IDF BT Kconfig `visible if` warning, no C compiler warnings |
| Artifact/provenance verification | Full local image/config hashes, unchanged Hand source/artifact, unchanged Motion/Monitor/PI/pins, both repo source hashes, serial-build timestamps PASS |

Coverage includes source competition, Hand STOP during Voice, Voice STOP in HAND/OFF,
mode revocation before settling admission, stale/duplicate/delayed proof, altered
KEEP command, queued residence expiry, lost START/KEEP ACK, no replay, central reset,
terminal turn/limit and hard-fault preservation. A pending OPEN followed by STOP
while UART is busy now returns REVOKED, never a stale AUTHORIZED. Mismatched result
intent/connection/request remains pending until a correct reply or bounded timeout.

The initial software namespace01 is retained, including failing PC/fixture logs,
initial successful builds and both newly reproduced ACK regressions. It is
superseded by namespace02 after corrections, never overwritten as final evidence.
The fake72-test Voice baseline remains historical, separate from current67 tests;
audio/ASR/model benchmarks were not rerun.

Final [manifest and source provenance](evidence/B_LITE/M9_2_VOICE/software_20261213_02/final_manifest.json),
[verification logs](evidence/B_LITE/M9_2_VOICE/software_20261213_02/),
[offline finalizer](evidence/B_LITE/M9_2_VOICE/software_20261213_02/finalize_manifest.py).
Tests for the Bridge console/SoftAP on a real RTOS/radio remain hardware-pending;
component seams and retained Hand entry point were tested with host shims.

## Firmware artifacts

All paths below are in `evidence/B_LITE/M9_2_VOICE/software_20261213_02/`, except
retained Hand, whose original path/config/provenance is referenced by the manifest.
ELF/map, ESP bootloader/partition/config/flasher arguments and STM32 symbol/snapshot
addresses are included in build receipts. Do not deploy the earlier namespace01.

| BIN | Bytes | SHA256 |
|---|---:|---|
| `bridge/artifacts/wheelchair_bridge_m4_1.bin` |823440|`f396d212db71dde63970daeee816ae1157f89790f3105e3b602af4bd00bf23dd`|
| `vmoff/artifacts/STM32_GPIO_Register_ICR_Motion_VMOff.bin` |35384|`5defbb5972d0d079523328e83be5ac5b53e2d99da33a602f8f56812325efa582`|
| `powered/artifacts/STM32_GPIO_Register_ICR_Motion_Powered.bin` |35556|`63774c7000fbd1647ccc30438ce0e9b09f74ca044db13538947bc91cf7c1cdd3`|
| Retained Hand Mount V2, unchanged |770784|`de743027cc15e32ae51e738a38a8ddfbed1ac6405e46f2664eb2c43f55e62761`|

## Reproduction and next operator step

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
make -j1 -C tests/icr_lite voice voice_sanitize voice_platform voice_platform_sanitize
make -j1 -C tests/icr_lite test sanitize backend backend_sanitize platform platform_sanitize apps apps_sanitize bridge_recovery bridge_recovery_sanitize
python3 -B tests/icr_lite/check_hand_compat.py
make -j1 -C tests/icr_lite build/voice_host_server
cd /home/kietnt/Projects/graduation-thesis-voice
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools/voice:tools/voice/tests \
M92_HOST_SERVER=/home/kietnt/Projects/graduation-thesis-wheelchair/tests/icr_lite/build/voice_host_server \
python3 -B -m unittest test_device test_core test_udp -v
```

Only local loopback sockets are required; a sandbox that denies sockets needs a
loopback-capable test environment. No real IP/serial port is used by these tests.
Build reproduction uses the existing `tools/build_b_lite.py` with a **new** output
namespace, stages `bridge`, `vmoff`, `powered` in that order; retain this evidence.

Next is [the operator Voice VM-OFF runbook](B_LITE_M9_2_VOICE_VM_OFF_RUNBOOK.md),
starting with this device-free check:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_hardware.py --verify-local --phase vmoff \
  --manifest docs/testing/evidence/B_LITE/M9_2_VOICE/software_20261213_02/final_manifest.json
```

The runbook contains exact deployment/readback, USB mode, bounded PC and snapshot
commands. It schedules no powered motion. A real turn/4s completion cannot be
manufactured with VM OFF/absent encoder motion: unchanged startup440ms correctly
faults, so these remain host-only until a separately admitted powered bench.

## Limits retained

No physical RF/UDP/UART timing, new firmware hardware behavior,90-degree accuracy,
continuous operation beyond4s, active spoken STOP or powered Voice PASS is claimed.
The open bench AP and existing unencrypted ESP-NOW are not sender authentication.
Voice hard-fault recovery UI/K0 workflow is not added: stop with VM OFF and review
before explicit repair/reset; no automatic clearing or reset is performed.
Documented external Whisper executable/tiny.en paths are absent locally; no
replacement/download/rebuild is attempted. Initial integration can use existing
text/WAV/mic entry points once the operator supplies installed ASR paths.

Active Hand communication loss/reconnect is still **PENDING / DEFERRED**, not
closed by Voice software tests. Ground/standalone/full B2 and MOTOR-STARTUP-01
remain OPEN. No change to pins, gains4/10, cap200, startup440ms, hard latches,
Motion/Monitor/PI source, snapshotv3 or any M9.1 original evidence.
