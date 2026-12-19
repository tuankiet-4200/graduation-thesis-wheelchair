> **19December: F-01 ON HOLD. Session09 has ABORT during console RX, before mode/START.**
> Do not execute the historical session09 command below or prepare session10.
> [Timeboxed serial review / proposed RX-only scope](M10_SERIAL_ADMISSION_TIMEBOX_REVIEW.md).
> Independent power-off assembly may proceed; no powered ground approval.

# F-01 VM-OFF — một lệnh, bảy bước

**Chỉ dùng session09 bên dưới.** Session06/07 cùng ABORT và các receipt gốc được
bảo toàn. Session08 hết hạn ở VM OFF ban đầu trước IO;15 file preparation giữ nguyên,
không có ABORT.json/timeout traceback được lưu trong folder. Held-source, stationary Triple Click và các hướng bench đã đóng: không
lặp lại. Host checkpoint7cf2afed: SOFTWARE/MOCK VERIFIED, chưa có F-01 hardware PASS.

Firmware giữ nguyên: Hand diagnostic5b6f6d88/app f463b1d8…475ee56;
BridgeRF5a66b6413…488c; STM32F-01d839cf56…627a, STM32_OBSTACLE=0;
Voice indoorV3 nguyên bản. Không build/flash/reset/readback hoặc microphone.

## Một terminal

VM phải **NGẮT VẬT LÝ SUỐT PHIÊN**, kể cả khi có logical START. Đóng process serial/
capture/PC cũ; Hand thả deadman, đặt Neutral trên bàn. Máy tính đang ở Wi-Fi Home
(profile khác wheelchair-b-lite); launcher tự ghi nhận profile để quay về.
Nếu đang ở SoftAP thì về Home thủ công trước khi chạy. Không dùng terminal khác.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/f01_recovery_vmoff_20261219_09/run.sh
```

Chỉ làm theo **cue hiện tại**, không paste nhiều câu trả lời hoặc gõ trước.

| Bước/cue | Thao tác | Tự xác minh trước khi chuyển bước |
|---|---|---|
| **[1/7] Chuẩn bị / WAIT** | Nhập `VM OFF`, rồi `DEPLOYED RF5` khi từng câu hỏi xuất hiện. Câu thứ hai cũng cho phép một MODE VOICE ban đầu. Sau đó giữ thả/Neutral, không gõ | File identity/USB, console sạch/calibration, actual VOICE ACK, đủ7s output-off, Wi-Fi/powersave và connectivity STOP. Home profile tự đọc; không nhập tên |
| **[2/7] PENDING_CONFIRMATION** | Chỉ lúc cue này xuất hiện mới gõ **`/confirm 1` một lần**. **Không có Enter authorization trước đó.** Sau đó chỉ chờ, chưa bấm K0 | Đúng1 START, Forward+30/+30RPM, actual ACCEPTED/ACTIVE, Monitor startup fault đúng nguyên nhân/timing; output bị inhibit. PC exit2 dự kiến chỉ được nhận sau khi kiểm chứng fault |
| **[3/7] RECOVERY ADMISSION PASS** | Giữ deadman từ Neutral rồi nghiêng Forward. Chờ VERIFIED; khi hỏi, Enter một lần cho phép MODE HAND | Telemetry held/direction còn mới; actual HAND ACK/FAULT, fault vẫn latched và7s output-off |
| **[4/7] K0 BLOCKED** | Vẫn giữ deadman/nghiêng. Bấm/thả K0 **một lần**, rồi Enter | Recovery counter không đổi, fault/output-off vẫn giữ |
| **[5/7] Release / fresh proof** | Thả deadman, về Neutral, không gõ. **Chưa bấm K0**. Chỉ khi có **Fresh release proof PASS**, bấm/thả K0 một lần rồi Enter | Released/Neutral và genuine current-session proof; recovery đúng1, first cause còn, không restart, đủ7s output-off |
| **[6/7] Recovery PASS** | Enter một lần cho phép **MODE VOICE rồi ARM-only→STOP, không START** | Fresh actual VOICE ACK, settled, AUTHORIZED→STOPPED và output-off. Không cần gõ ARM ONLY |
| **[7/7] Đóng phiên** | Nhập `VM OFF` để xác nhận VM chưa từng được nối | Launcher đóng capture/console, về Home, lưu review; không Ctrl+C khi hoàn tất bình thường |

Chỉ có **một START mới** so với baseline; counter tích lũy có thể đã khác0 từ
phiên06. Không reset counter hay board.

Chỉ câu hỏi **VM OFF đầu tiên được chờ120s**, trước mọi IO. DEPLOYED RF5, mode,
K0 và VM OFF cuối vẫn35s. Không phải tự canh thời gian. PC giữ cửa sổ xác nhận10s; launcher giữ20s text/fault,
35s mỗi action và240s phase/300s capture. Sửa lỗi nhập không gia hạn các hạn này.
Gõ nhầm/Enter sai ở prompt không tác động sẽ được nhắc sửa. Dòng gõ trước cue bị
bỏ; phải nhập lại sau cue. EOF/timeout không bao giờ được xem là xác nhận.
**Sửa dòng nhập không có nghĩa bấm K0 hoặc lặp lại thao tác phần cứng.**

Boot/background được giữ trong file, không flood terminal. Raw serial, parsing,
timestamps, heartbeat và mọi health/authority/STOP/fault guard vẫn chạy.
Không dùng Whisper binary/model cho scope text-only;62 file nguồn V3 và transport
vẫn được pin, firmware và bảy readback đã xác minh vẫn được kiểm tra offline.

## ABORT

Sai START/output/ACK, telemetry stale/corrupt/reset, fault sai, recovery bất ngờ,
timeout hoặc cleanup failure: giữ VM ngắt, thả deadman, Ctrl+C **một lần** nếu
launcher còn chạy. Không retry, re-arm, K0 thêm, reset hoặc chạy movement khác.
`/stop`/`/cancel`/`/quit` trong bước START cũng dừng scope, không tạo một lần thử mới.
Giữ nguyên evidence để review; không tự sửa marker/ABORT.

Tất cả bằng chứng ở session09: raw console/CLI/snapshots, input_rejections,
operator_inputs, PC traces/exits, home_profile, ending/launcher_exit/offline_review.
Lỗi cleanup không biến thành PASS; Monitor fault mong đợi không che bất thường khác.

[Review đầy đủ và regression](M10_F01_STREAMLINED_REVIEW.md).
