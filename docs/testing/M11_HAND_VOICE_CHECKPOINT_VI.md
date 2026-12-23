# M11 — checkpoint HAND/VOICE thực dụng, 24/12/2026

Operator quyết định giữ **target30RPM, PWM cap30%, Kp4/Ki10**, không tiếp tục tăng
tốc độ/PWM trong mốc này. Không build, flash hoặc truy cập hardware để checkpoint.
M12 cảm biến trước/sau để sau; chưa bắt đầu implementation mới.

## Phạm vi được ghi nhận

- Hand corrective784128byte / `df235263…7d1c9`: full application byte/SHA256 PASS;
  preservation span856064byte PASS cho bootloader/partition/NVS/tail. Final read-only
  session10 ghép198chunk post-write đã xác minh +11chunk mới, không phải all-live
  full readback trong một session.
- STM32 corrective cap30/40196byte / `98f1ba93…56b0527`: full live readback PASS.
  Bridge Mode Release819472byte / `2a948daf…fcf148f` giữ nguyên.
- [Acceptance và hashes đầy đủ](evidence/M11/final_regression_20261223_01/deployment_acceptance_20261224.json).
- Operator xác nhận HAND chuyển động, stationary HAND↔VOICE hoạt động hai chiều,
  VOICE nhận lệnh. Cap30 chạy nền nhanh hơn chút và vượt mấp mô nhỏ trước đó không
  vượt được. Đây là **operator-observed functional results**; chưa gán số đo tốc độ,
  góc quay, dòng/nhiệt hoặc STOP latency từ lời nhận xét.
- [Ground observation](evidence/M11/final_regression_20261223_01/operator_ground_cap30_20261224.json)
  và [functional report](evidence/M11/final_regression_20261223_01/operator_functional_update_20261224.json)
  giữ scope riêng. Idle capture `idle_3dl8oolx` output-off/zero START PASS nhưng
  accepted_live0 ở thời điểm đó; không đổi thành fresh Hand-proof PASS.
- Android bounded-speech APK1.5 và nguồn/test tương ứng được giữ. Latest operator
  report không thay thế ADB installation identity hay new ACTIVE spoken STOP log.
  Retained Android session28accepted/10active spoken STOP và các kết quả VOICE
  trước vẫn giữ đúng firmware/app/scope gốc.

Kiểm tra source/artifact pins hiện tại PASS; reuse80native và73JUnit kết quả đã có,
không gọi là newly built/executed. Chạy mới20host tests tập trung recovery/ROM/cache
PASS; không hardware, không target/APK rebuild. Xem [audit](evidence/M11/checkpoint_20261224_01/).
Source commits local: `0b9eac9a` (firmware/host tooling/tests), `9639d06e`
(Android bounded speech). Build manifests giữ nguyên build-time provenance/hash.

## Retention và Git

Theo [EVIDENCE_RETENTION](EVIDENCE_RETENTION.md) và [archive policy](M9_2_VOICE_GIT_ARCHIVE.md):
source/tests/tools/docs, manifests và scoped PASS/ABORT/identity records vào Git;
raw chunk/sector/generated test payload giữ nguyên path và có local verified archive.
Không xóa, di chuyển, untrack file đang tracked, reset/clean, rewrite history hay push.

[Archive](../../archives/m11_hand_voice_checkpoint_20261224_01/manifest.json):6541file,
693300022byte trước nén;463059514byte nén. Full temporary restore, SHA256/mode và
rehash original PASS;30archive cũ và75historical payloads nguyên vẹn. Ignore rules
chỉ các closed chunk/sector directories và exact generated outputs đã indexed;
PASS/ABORT/pins/results/manifests vẫn visible. Cache/toolchain/build work trees chỉ
inventory path/size, không claim là newly verified artifact. File gốc vẫn tại chỗ.

Git clone cần mang archive chain và toolchain/dependencies tương ứng. Kiểm độc lập:

```sh
python3 -B docs/testing/evidence/M9_2_VOICE_GIT_INTEGRATION/session_20261216_01/verify_archive.py \
  --inventory archives/m11_hand_voice_checkpoint_20261224_01/inventory.json \
  --report /tmp/m11_checkpoint_restore_review_new.json
```

Verifier giải nén vào thư mục tạm và không overwrite. Source/docs pre-checkpoint
trong archive là lịch sử; Git source/docs tại checkpoint là authoritative. Khi
restore payload cho clone, dùng thư mục trống rồi phục hồi các path còn thiếu,
không ghi đè source/docs đã commit bằng bản trước checkpoint. Đây là local archive,
không phải remote/off-machine backup. Build provenance cũ giữ nguyên source hashes;
không sửa manifest để giả rằng artifact đã build tại commit mới.

## Các giới hạn vẫn mở

Intermittent VOICE feedback silence/startup/transport uncertainty chưa được chứng
minh loại bỏ; fail-closed/STOP/fault/identity/freshness/no-restart giữ nguyên. Không
làm sạch bất kỳ FAIL/ABORT/INTERRUPTED nào. Chưa có current/stall/thermal qualification
cho tăng cap40/50, measured ground90° accuracy hoặc whole-system safety acceptance.
IWDG/CPU-hang và F-01 hardware scope vẫn deferred/incomplete theo quyết định trước.
STM32_OBSTACLE=0: **không có bảo vệ vật cản đang hoạt động**.

Bước sau checkpoint: tổng hợp số đo/báo cáo còn thiếu khi cần cho thesis; tích hợp
hai cảm biến trước/sau khi operator bắt đầu M12. Không mở lại broad campaign hay
đổi PI/PWM chỉ để làm đẹp historical verdicts.
