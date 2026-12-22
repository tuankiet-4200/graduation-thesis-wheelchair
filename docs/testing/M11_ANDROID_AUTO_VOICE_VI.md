# M11 — Android offline và VOICE tự thực thi

## Trạng thái và phạm vi

Baseline trước M11: `1fedeb6d` (source), `65c4f691` (docs/evidence metadata).
Archive được giải nén và kiểm lại18139 files;75 historical payloads giữ nguyên.
Xem [baseline](M10_HAND_VOICE_BASELINE_FOR_M11_VI.md). Không sửa các PASS/FAIL/ABORT cũ.
Neutral4.3/−1.9 và outcome1/known1/actual1 mới nhất là xác nhận của operator;
raw được giữ lại chứa lần calibration32.8/11.1 trước đó, không đổi nhãn cho raw.

M11 đã triển khai PC tự thực thi và Android offline. Firmware mới chỉ cần Bridge và
STM32 để có QUERY_STATUS/MODE_REQUEST. **Chưa deploy, chưa hardware-validated M11.**
Hand783168/3e8efccb… vẫn giữ nguyên calibration/NVS, Triple Click, Backward13° và
continuous HAND. Các giới hạn VOICE4s/turn90°, Monitor/PI, STOP, authority, epoch,
UART/feedback/source deadlines không đổi. Obstacle vẫn0; IWDG và sensor vật lý deferred.

Bỏ `/confirm` là quyết định thay đổi so với đề bài ban đầu, còn chờ giảng viên chấp
thuận. Áp dụng cho mô hình không người; không suy ra chứng nhận xe chở người.
YMRL6R và các lần VOICE thực tế thành công trước đây được giữ nguyên phạm vi;
intermittent ACTIVE feedback silence và startup instability vẫn là hạn chế mở.

## PC bình thường

Chỉ dùng lệnh dưới sau khi cặp firmware M11 được phê duyệt/nạp/xác minh riêng.
Không dùng script cũ hoặc build cũ tự gửi query không được hỗ trợ rồi bỏ qua lỗi.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash tools/voice/scripts/run_ready_device_mic.sh
```

VM RỜI/cutoff OFF, đóng Android; Hand Neutral/thả, chọn VOICE bằng Triple Click.
Script xác minh Wi-Fi/powersave OFF, actual central VOICE stationary/output-off,
không authority; một idle STOP/ACK, rồi mở mic PAUSED. Chỉ gõ `/listen` khi sẵn sàng.
Không có prompt `/confirm`; phát ngôn cuối đầy đủ mới qua ARM/START tự thực thi.
`/stop`, spoken Stop, `/pause`, `/quit` giữ STOP. Dừng app/VM trước chuyển sang client khác.
Log vẫn ở `voice_normal_*/voice_events.jsonl`, network/central/STOP receipts và exit thật.

## Android

APK và SHA256 đầy đủ nằm trong manifest M11. Chép APK lên điện thoại arm64/API26+ và
mở file để cài (cho phép cài từ nguồn đó khi Android hỏi). Không cần PC trong vận hành.
Có thể dùng `adb install -r <APK>` riêng bởi operator; Codex chưa truy cập điện thoại.

1. VM RỜI. Đóng PC Voice. Nối Wi-Fi `wheelchair-b-lite`, giữ mạng dù không Internet.
2. Mở Wheelchair Control; chờ Connected + actual mode/state. Hand thả/Neutral, bánh dừng.
3. Chọn VOICE; chờ ACK thật, IDLE/output-off/no authority. Bấm STOP, chờ STOPPED/IDLE.
4. Bấm Start Listening, cấp quyền mic lần đầu; sau hộp quyền bấm Start Listening lại, chờ READY. VM vẫn rời; nói Stop để kiểm đường STOP.
   Không nói hướng khi VM rời vì utterance hợp lệ hiện tự ARM/START.
5. Powered test chỉ sau phê duyệt riêng: mô hình cố định/bánh nâng/không người/cutoff
   trong tầm tay. Nối VM khi mọi gate PASS, kiểm bánh vẫn đứng. Nói Forward → Stop;
   kiểm cả bánh quay/dừng và central STOPPED/IDLE. Tiếp tục Backward/Left/Right chỉ
   sau review/phạm vi operator đã chấp thuận; không tự thêm lượt khi bất thường.
6. Stop Listening, chờ off/stationary. Thử nút HAND/VOICE và Triple Click lúc đứng yên;
   UI phải cập nhật actual mode, không tự chạy. Dùng speech mới sau đổi mode.
7. Thử background/Stop Listening khi trong phạm vi powered được duyệt: không tự nối
   lại/chạy lại; muốn nghe lại phải bấm Start Listening. Cắt VM ngay nếu UNCERTAIN,
   BLOCKED bất ngờ, fault, âm thanh/feedback bất thường hoặc bánh không dừng.
8. Rút VM/cutoff OFF trước kết thúc. Giữ event logs cả thành công lẫn thất bại.

Không chạy PC và Android cùng lúc. Không coi software STOP thay cutoff vật lý.
Query là phép đọc, không dùng repeated STOP. Trong HAND, app không polling STOP.
Software mode change đi qua central stationary/output-disabled và fresh released
Hand proof khi rời HAND. Dữ liệu wire không chứa góc IMU Neutral độc lập; không tuyên
bố bit RF chứng minh bánh đứng. Operator vẫn đặt Hand Neutral; fresh release/Neutral/
press sau chuyển mode là đường Hand hiện hữu. Epoch đổi làm token calibration cũ
mất hiệu lực; không đổi firmware Hand để thêm UI.

## Giao thức tối thiểu

UDPv2 sourceVOICE: QUERY_STATUS giữ base header; MODE_REQUEST thêm modeHAND|VOICE.
Phản hồi B_LITE_CONTROL có actual mode/state/epoch/report và stationary/output_off/
authority/fault/hand_released. Không token movement trong query. UART giữ frame/version,
thêm các opcode đã dành; RESULT_STATUS age là bitfield riêng, không thay tuổi proof
HAND. QUERY không thay seq/RX/source proof/authority; timeout query không STOP HAND.
Physical gesture ưu tiên query đang chờ; mode replay dùng chung mode_seq, mỗi app
RPC có correlation nonce riêng. Actual MODE ACK mới được hiển thị mode đã chọn.

Không hỗ trợ new Bridge +old STM32 cho chức năng mới. Hai app firmware M11 phải được
triển khai như cặp tương thích; rollback cũng theo cặp. Hand giữ nguyên.

## Chuẩn bị deployment, chưa được tự chạy

Manifest: `docs/testing/evidence/M11/software_20261222_01/candidate_manifest.json`.
Chỉ app Bridge0x10000 và STM320x08000000. Bootloader, partition, NVS không đổi; không
erase-all. USB Bridge by-path0:2/MAC38:3e:51:cb:11:dc, ST-Link37FF71064E57343643E71443,
UID0053004F/30395119/35353239 phải đúng. Giữ nguồn STM32 hiện tại, không cấp thêm.

Offline review (không device IO):

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B tools/deploy_m11_candidate.py plan
```

Chỉ sau phê duyệt deployment riêng:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_m11_candidate.py deploy
```

VM phải RỜI. Đóng Voice/serial/debugger, nhập DEPLOY M11 khi đã duyệt. Khi ACTION Bridge:
giữ BOOT, nhấn/thả EN, đợi1s rồi thả BOOT, Enter. Connector manual đã dùng trước đây;
38400/8N1, một ROM MAC, stub, app-only write/verify và full byte/SHA256 readback.
Chỉ PASS mới reset app và tiếp STM32 UID/write/full byte readback. Một ABORT dừng cả
chuỗi, không tự retry/reflash/rollback. Nếu readback lỗi, giữ receipt và ưu tiên
read-only continuation; không ghi lại app đã verify vì lỗi transport.

Rollback chỉ sau review/phê duyệt: dùng đúng Bridge816880/9885f881… và STM39316/
98503027… trong manifest, app-only trên cùng offsets, verify identity lại; phục hồi
PC bằng baseline checkout riêng nếu cần, không reset checkout đang dirty. Không
rollback Hand hoặc NVS, không sửa kết quả deploy Bridge MD5 lịch sử thành SHA PASS.

## Build/test evidence

216 PC tests,11 Android owner tests,28 native control executions with sanitizer và
3 exact deployment mock tests PASS. Native Voice session/UART/output/HAND regressions
PASS. Linux JNI nhận Forward từ retained PCM/VAD, kiểm cache/stale/silence/length/
in-flight cancellation PASS; không phải xác minh trên điện thoại.

Bridge chỉ có warning BT Kconfig visible-if đã tồn tại; STM32 không warning.
Whisper CMake standalone ARM feature probe không mang cross-target, nên cảnh báo CPU
ARM trên compiler host; lệnh compile NDK thực và ELF đã xác minh AArch64/armv8-a.
Không sửa upstream để che warning. APK Release đã verify chữ kýv2 và model SHA256.
ASR2s giữ nguyên; nếu điện thoại không đáp ứng thì fail closed, chưa có phone PASS.

Full SHA256, source/config/build receipts, rollback và phạm vi test:
`evidence/M11/software_20261222_01/candidate_manifest.json`, `test_results.json`.
Archive M11 có inventory và đã được giải nén/rehash; originals còn nguyên tại chỗ.

Source checkpoint M11: `4278ef702da8399c916d29332e973c69a15ca6a6`. Final payload archive:
`archives/m11_android_auto_voice_20261222_02/manifest.json` (restore/rehash PASS).

| Artifact | Bytes | SHA256 |
|---|---:|---|
| Bridge | 818288 | `72e4c6b770b184b885d8754cb32f4e77af9023395c2ffc12d6b2fabc593e5a9f` |
| STM32 | 39788 | `61bf144cb808afb4a57a4a6abdcf109deb4f2fed8c87db9b6019f1d2e5ee39b7` |
| APK | 73797008 | `f2428d7648cc5367248585f28ccef9f1b751078d88f95673b68dac71c3d1e910` |
