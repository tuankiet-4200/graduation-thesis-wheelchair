# Một lượt power-cycle USB Hand — thay nút EN không với tới được

20/12/2026. Operator yêu cầu USB off5s/on vì ESP32 Hand lắp úp trong controller.
Được thay **thao tác vật lý**, không thay MPU mapping/firmware/deadline. MPU vẫn
đặt đúng Neutral; hướng PCB ESP32 không tự làm đổi axes của MPU. VM luôn rời.
[Calibration-latch finding](M10_HAND_CALIBRATION_LATCH_REVIEW_VI.md) giữ nguyên.

## Một command, không gõ xác nhận

Ban đầu giữ cả Hand và Bridge USB đang cắm. Hand chỉ dùng nguồn USB trong cấu
hình debug đã xác nhận; LM OUT+ rời logic rail. Đặt Hand/MPU ổn định đúng Neutral,
thả deadman trước khi bắt đầu. Không mở console Hand khác hoặc debugger halt/step.
Giữ USB Bridge đang cấp STM32 nguyên trạng; không cần mở/đóng console Bridge.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_usb_powercycle_20261220_01/run.sh
```

1. **ACTION — RUT USB HAND:** rút đúng đầu USB Hand **ở laptop** để không làm MPU
   chuyển động. Không rút cáp Bridge/STM32. Chưa cắm lại.
2. **WAIT:** launcher phát hiện cổng Hand mất rồi tự đếm đủ5s; không cần tự canh giờ.
3. **ACTION — CAM LAI:** cắm lại đúng cổng laptop cũ của Hand (by-path0:4); giữ MPU
   yên và deadman thả đến khi tự kết thúc. Không EN/BOOT/K0/Triple/press/tilt.

Không cho power bank hoặc nguồn thứ hai duy trì Hand trong lúc USB rời. Không
tháo controller để bấm EN. Không cần Wi-Fi/UDP/microphone hoặc new firmware.

## Launcher xử lý disconnect/reconnect thế nào?

- Snapshot central/HAL-RAM trước action; chưa mở Hand serial. Chờ by-path Hand
  biến mất thật, giữ absent≥5s. Cắm sớm thì giữ lỗi, không tạo cycle thứ hai.
- Sau reappearance, chờ filesystem permissions sẵn trong tối đa5s; preflight lại
  đúng by-path/fuser, cho phép ttyUSB đổi số. Mở **một descriptor mới một lần**;
  không dùng FD/tty stale. Serial EOF sau đó không tự reconnect/retry.
- Bridge0:2 USB node fingerprint được theo dõi xuyên suốt; không chiếm hoặc mở
  serial Bridge, không yêu cầu tắt Bridge console đang có. Bridge epoch và STM32
  tick đối chiếu trước/sau từ instrumentation đang deployed, không reset target.
- Hand RX10s dùng ordinary tolerant parser giữ mọi raw byte, không abort vì startup
  fragments/no LF/clean-window. Bản calibration console giữ cùng current proof.
- Mỗi action unplug/replug có60s operator wait, overall host observation180s.
  Chỉ là VM-OFF non-actuating orchestration; **calibration3000ms, RF120ms,
  source/proof160ms, UART/RX200ms, STOP/motion deadlines không đổi**.
- Không software reset, MODE/START/K0/STOP, USB hub reset, ROM query, flash hoặc build.
  Existing HOTPLUG snapshot request word giữ nguyên; extra reads là RAM544bytes,
  layout lấy offline từ đúng ELF, không peripheral DR/halt.

## Kết quả cần review

Ưu tiên thấy Hand `cal1/NEUTRAL/OK/need_neutral0`, raw released và current central
`HAND`, valid released flags1/command0/accepted_live1, packet-session match,
fresh RX/proof ages, output inhibited/STBY0/CCR0 và không START mới.
`CALIBRATION_AND_RELEASED_HAND_PROOF_OBSERVED` chỉ là input recovery, chưa motor PASS.

Nếu console không đủ rõ nhưng central nhận **fresh VALID released report** sau
cycle, giữ evidence và ghi riêng `IMPLIED_BY_CURRENT_VALID_HAND_PROOF`: deployed
hc_capture/publisher không thể tạo report này khi chưa calibrated/ready. Đây là
source-level inference, không giả tạo cal1 log hoặc bắt lặp power-cycle để lấy
console sạch. Không được suy calibration PASS khi chỉ có HELLO hoặc accepted_live0.

Bridge/STM32 continuity có trường riêng; USB node/epoch/tick là observed evidence,
không independent watchdog certification. Lỗi, Ctrl+C, cắm sớm/sai port hoặc proof
chưa có: giữ result/raw/events, không cycle/re-arm/START tự động. VM tiếp tục rời.

7 focused offline fake checks PASS: lifecycle chuẩn, tty renumber/udev grace,
cắm sớm, rút nhầm Bridge, unplug/replug timeout, exact assembled success/repeat
blocking và inferred-proof/changed-Bridge discrimination. Không actual USB/serial/
SWD execution bởi Codex. Existing EN proposal và mọi failed/success evidence giữ
nguyên; session USB mới chưa chạy. Không lặp F-01 hoặc direction/Triple campaigns.
