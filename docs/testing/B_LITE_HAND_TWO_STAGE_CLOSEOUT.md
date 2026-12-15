# HAND RF4 two-stage — software closeout15/12/2026

**SOURCE/166 FOCUSED HOST EXECUTIONS/TARGET BUILDS PASS. Chưa flash hoặc
hardware-validated. Deployment cần phê duyệt riêng; powered HAND vẫn bị chặn.**

Hand build completed once: **772608 bytes**, SHA256
`f5dfbd47b07f862af4a60e8a2fb478f66fa37883b1618f5fa4b05d79bd468550`.
First Bridge build completed once:811296 bytes,
`83b87b393e1a57d6f9b2710b0ed3c0fd9166cffe5ccf3e62f9c041a6f90b2c8a`.
**That Bridge artifact is rejected for deployment**, for the FAULT/K0 issue below.
Corrective Bridge build đã được operator duyệt riêng và đã PASS: **811344 bytes**,
SHA256 `d17b297147e03b3f443e7e9ecb009b12225634109a205a5d295e113c61f4e1a3`.
Tổng build: Hand1, Bridge2 (1 rejected +1 corrected), STM320. Hand không build lại.
No hardware was accessed; no flash/reset/commit/push or STM32 build occurred.

## Architecture và trust contract

[RF4 specification and source-loss proof](../protocols/B_LITE_HAND_RF4.md).
Hand–Bridge uses4 locally timed challenge entries/TTL120ms, exact boot/session,
strict sequence, CRC/MAC/channel and genuinely post-challenge sensor acquisition.
Repeated/reordered challenges and repeated reports never turn arrival into source
age. Calibrated transitional samples are fresh but restrictive, not motion grants.

Bridge validates RF source freshness and forwards each new report at most once,
with genuine cached STM32 proof. Current-time RF check occurs after copying the
proof into the outgoing packet; old queued commands cannot obtain later proof.
No cached-direction KEEP publisher exists. RF latest-state publication uses20ms
Hand/40ms Bridge slots, no catch-up/packet retry/callback TX ownership. MAC callback
timing cannot grant authority or be attributed to a new packet. SDK NO_MEM drops
one publication; true source expiry still revokes and requires fresh release.

STM32 Option C38092, wire3/UART120/160/200/queue20, output/PWM/PI/Monitor,
Hand30s/Voice4s, V2 Neutral/stationary/intent gates and Voice UDPv2 remain exact.
New RF4 Hand+Bridge pair is incompatible with old RF3 peers. V1 remains preserved
fallback, not selected architecture or an automatic rollback.

## Bound

Lost-STOP bound: **308ms**, conditional software model. Source sample follows
challenge issue; every UART packet must pass the120ms issue-time gate, and its
genuine central proof was already copied before that gate. Central expiry remains
beacon+160; packet queue/wire delay consumes that same lifetime. Pending data, old challenge, duplicate/new sequence from one challenge, callbacks, API stalls
and source recovery cannot move the proof's origin past this gate.

Assumptions: each monotonic timer rate0.99..1.01; two-ms margin at both thresholds;
central service/inhibition≤20 local-ms. `ceil((122+162+20)/.99)=308`. Healthy delivered
STOP budget191ms additionally accounts for Bridge service20, UART pending20,
wire5 and central service20. Full derivation handles delayed/rejected UART frames,
proof age, clocks and scheduling. Model1188 timing schedules gives max307ms;
normal/sanitizer results are **not measured physical STOP latency or STM32 WCET**.
CPU hangs outside the model and mechanical stopping are not certified.

## Focused results

- 2 codec/lease/bound runs,1306 checks each; expiry/replay/reorder/wrap/session,
  source-before-challenge and fixed issue-time leases.
- 24 actual Hand app runs: natural four directions/recovery, calibrated transition,
  lost/duplicate/reordered challenges, sensor staleness, RF congestion/callback loss,
  Bridge reset,30s publisher operation and fresh reauthorization.
- 30 corrected actual Bridge app runs: source loss/lost STOP, stale/replayed reports,
  queued RF/UART, proof expiry, STOP/release, OFF/VOICE exclusion and FAULT/K0.
- 14 actual RF adapter runs:1000 absent-callback sends;2000 delayed/duplicate callback
  notifications; prolonged NO_MEM; bounded32-buffer pressure model;8-entry RX
  overflow; RX/STOP service; sticky unexpected-peer/API integrity faults.
- 16 current Voice native production-UART/Monitor/PI runs, normal/sanitized.
- 4 retained V2 core/gesture suite runs and76 retained V2 host-platform runs
  covering stationary transitions, true expiry/loss/fault/encoder/settle/output.

Total166 top-level host executions for corrected behavior; normal and ASan/UBSan
as recorded in logs. Scripted peripheral timing is not RF/hardware validation.
Physical source-loss latency, powered RF4 gestures and hardware acceptance remain
OPEN. Existing baseline gate remains zero-new-incident; it is not weakened.

## FAULT/K0 corner case and build budget

After the initial two target builds, review found that the first Bridge stopped
issuing challenges for a central FAULT. That prevented the new-session released-
Neutral source proof needed by existing K0 recovery. Fault/output inhibition was
safe, but recovery would be stuck. A focused host run against the **exact first
Bridge source clone** reproduces the failure; preserve that artifact/evidence.

The correction is confined to Bridge app: project only session/boot/beacon binding
metadata into RF challenge with non-authorizing marker0. Real central STATUS,
fault state and UART proof are unchanged. Fresh released input now reaches central
in FAULT, manual K0 clears only under retained gates, and held input still cannot
restart. Both normal/sanitized corrected host paths pass. **Hand code used by its
existing772608-byte build is unchanged; no Hand rebuild is necessary.**

User budget ban đầu một build mỗi board đã dùng. Operator sau đó duyệt thêm đúng
một Bridge build; build này hoàn tất trong namespace riêng
`two_stage_faultfix_20261215_01`. Không lặp Hand/STM32. First Bridge artifact stays
rejected and preserved. Chỉ warning Bluetooth Kconfig `visible if` cũ, không C
warning; effective SDK options giữ nguyên, target flags RF4/V2 đã kiểm.
[Final manifest](evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01/final_manifest.json)
chỉ chọn Bridge đã sửa. Existing local artifact/provenance validators PASS cho cả
hai deployment stages. Đây là correction tương thích được host chứng minh,
không phải một RF diagnostic campaign.

## Exact changed modules and retention

Existing firmware changed:

- `firmware/esp32_hand/main/app_icr.c`: RF challenge/latest publisher, post-sample gate.
- `firmware/esp32_bridge/main/app_b_lite.c`: RF lease/source gate, proof projection,
  UART submission check, mode/STOP/session invalidation and fault-input recovery.
- `firmware/esp32_components/espnow_link/espnow_link.c` and `include/espnow_link.h`:
  opt-in immutable latest policy; callbacks aggregate only; legacy APIs rejected
  within that policy; bounded RX and genuine integrity failures retained.
- `firmware/esp32_components/icr/CMakeLists.txt`: RF4 source and explicit app selection.

New shared source: `firmware/common/icr/hand_rf.c` and `hand_rf.h`.
No common `icr.c/icr_lite.c`, STM32 firmware, classifier/calibration, Voice source,
PC or hardware configuration changed. Tests add RF4 codec/lease, actual Hand/Bridge
app harnesses, RF adapter scenarios, minimal fake SDK constant and Make targets.

All old artifacts/raw/failures and original manifests remain at original paths.
Inventory21643 original files;34 retained artifact records verified; V1 tag
`demo-hand-interactive-v1` and36340466-byte archive SHA verified. STM Option C BIN
38092 SHA `1bfef6812cfd4ce18af778609ea82a28e7548d3b69043e16b54783f220e5e647`
and old Hand771360/Bridge806384/Stackfix/callback candidate are preserved.

[Evidence namespace](evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01/),
[corrective host characterization](evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01/fault_fix_characterization.json).

## Operator sequence, cần deployment approval riêng

[Runbook](B_LITE_HAND_TWO_STAGE_RUNBOOK.md): separate deployment approval, manual
Hand-only then Bridge-only existing MAC/flash/full-readback helpers, VM physically
disconnected; actual HAND ACK and one120s released-Neutral baseline, offline exact
identity/counter/output gate. Only reviewed baseline PASS plus separate powered
approval permits one secured unloaded raised-wheel V2 rehearsal. No new first-
incident campaign, board reset loop, extra helper or Voice hardware test.

Runbook commands and final manifests are **not executable deployment authorization**;
corrective Bridge build đã PASS, nhưng cặp firmware chưa flash/hardware-verified. Powered HAND
remains blocked. Existing motor A issue/full B2/ground/standalone/physical loss and
30s/90° acceptance are not claimed closed by these software results.
