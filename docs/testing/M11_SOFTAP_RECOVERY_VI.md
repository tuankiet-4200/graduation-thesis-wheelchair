**Current outcome:** correlated observation o_kcg9pw đã hoàn tất; không chạy lại
capture hoặc restart. Xem [review/timeline và kiểm điện ngắn](M11_SOFTAP_CORRELATED_REVIEW_VI.md).
Các lệnh observation/restart dưới đây chỉ còn là preparation lịch sử.

**Superseded for the current failure:** operator đã EN và rút/cắm USB nhưng AP vẫn
mất. Không thực hiện lại bước restart bên dưới. Dùng [một lượt RX/Wi-Fi không reset
thêm](M11_SOFTAP_FAILURE_OBSERVATION_VI.md); Android validation tạm dừng.

# M11 — Khôi phục SoftAP rồi kiểm Android1.2 (VM OFF)

23 December: operator xác nhận APK1.2 installed/SHA PASS, nhưng SSID không hiện
trên cả phone và laptop. Chưa có boot/power log mới để xác định Wi-Fi task, reset,
power hay RF; không kết luận lỗi ASR hoặc firmware. Deployment03/readback,
APK1.2, log ASR cũ và ABORT giữ nguyên. Không build/nạp/readback firmware lại.

## Khôi phục ngắn, không mở serial

M11 dùng `espnow_link.c` APSTA, channel6, `WIFI_PS_NONE`, SSID wheelchair-b-lite,
**max_connection=1**. Nhánh bridge_wifi_sta.c không được chọn trong ICR Lite.
Android không có API tắt SoftAP. Mở serial từng gây reset ngoài ý muốn; không dùng
console, SWD hoặc deployment launcher lần này. Scan không xác định nguyên nhân
board mất AP, nhưng đủ quyết định có cần lần restart đã được duyệt.

1. **VM rút vật lý, cutoff OFF.** Hand thả deadman, giữ Neutral theo reference đã lưu;
   không calibration lại. Đóng PC Voice/console/debugger. Android Stop Listening,
   không nói hướng. Giữ nguồn logic hiện tại, không thêm nguồn target.
2. Lưu một scan đọc-only. Không mở UART/USB serial, không gửi UDP:

```bash
(
set -euo pipefail
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
m11_ap_review=$(mktemp -d "$PWD/docs/testing/evidence/B_LITE/hardware/m11/softap_restore_XXXXXX")
date -Iseconds > "$m11_ap_review/host_time.txt"
nmcli --wait 15 -f IN-USE,SSID,BSSID,CHAN,SIGNAL,SECURITY device wifi list --rescan yes > "$m11_ap_review/scan_before.txt" 2>&1 || {
  cat "$m11_ap_review/scan_before.txt"
  printf 'STOP — scan không thành công; chưa kết luận AP mất. Evidence: %s\n' "$m11_ap_review"
  exit 1
}
cat "$m11_ap_review/scan_before.txt"
printf 'Evidence: %s\n' "$m11_ap_review"
)
```

3. Nếu SSID đã hiện, **bỏ qua restart**. Nếu vẫn không hiện trên cả hai thiết bị:
   **chỉ nhấn/thả EN của ESP32 Bridge một lần**, không giữ BOOT. Chờ khoảng10s rồi
   mở danh sách Wi-Fi trên phone. Không rút USB Bridge vì nó đang cấp5V STM32;
   không reset Hand/STM32. Đây là restart application, không vào bootloader.
   Nếu SSID vẫn mất: dừng, VM rời; không EN lần2, không reflash hay bắt đầu ASR.
   Báo LED nguồn Bridge và kết quả sau đúng một lần EN; chưa đoán crash/power cause.
4. Chỉ phone kết nối AP; laptop không chiếm client slot. Nếu laptop tự nối AP,
   ngắt đúng connection này (không sửa profile/powersave):

```bash
if nmcli -t -f NAME connection show --active | rg -qx 'wheelchair-b-lite'; then
  nmcli --wait 10 connection down id wheelchair-b-lite
fi
```

   Trên phone chọn wheelchair-b-lite, giữ mạng dù không Internet. Mở APK1.2;
   Listening vẫn OFF. Chờ **Connected · actual central feedback** và actual IDLE.
   UNKNOWN/STALE/FAULT không phải readiness. Nếu controller còn BLOCKED/UNCERTAIN,
   dừng và giữ log; không dùng Recover speech để bỏ transport/fault latch.
5. **Kiểm binding qua central, không ARM/START:** Hand luôn thả/Neutral.
   Bấm HAND đúng một lần, chờ actual **HAND / IDLE** và vài update trạng thái.
   Sau đó bấm VOICE đúng một lần, chờ actual **VOICE / IDLE**. Không nhấn lại nếu
   REJECT/timeout. Mỗi MODE phải ACK thật, không lấy nhãn nút làm kết quả.

   Source icr_lite.c: MODE_REQUEST cần context fresh, stationary, no intent,
   no authorization/ARM authority và no fault; từ HAND cần fresh accepted
   released-Hand proof (RX<200ms, beacon<160ms). Android còn yêu cầu output-off
   trước mode request. Actual MODE gắn Bridge identity mới và revoke authority cũ.
   Vì vậy HAND→VOICE ACK kiểm được Hand RF→Bridge→UART→central, binding và release
   gate; không chỉ thấy SSID/UDP ping. Không coi đây là readback identity hay đo
   số boot-ID trực tiếp. Nếu Hand proof không đạt, central từ chối; không K0,
   clear fault hoặc reset thêm để vượt gate.
6. Bấm **STOP đỏ một lần**, chờ **STOPPED** rồi fresh **VOICE / IDLE**, Connected.
   Query thật phải stationary/output_off=true, authority/fault=false; app chỉ mở
   speech preparation nếu các điều kiện này đạt. Mode/STOP refusal hoặc timeout:
   dừng, VM rời, lấy logs; không tiếp mic hoặc tự retry.

## Android1.2 — chỉ sau readiness

VM vẫn rời, không nói Forward/Backward/Left/Right vì app tự ARM/START khi nhận hướng.
Bấm Start Listening; chờ warm/profile rồi microphone READY. Không nói trong
calibration. Nói **Stop** hai lần có khoảng nghỉ; chờ STOPPED mỗi lần. Sau đó Stop
Listening. Không gọi đây là active spoken STOP hoặc phone-ASR PASS trước review.
ASR_ERROR chỉ dùng explicit Recover speech · VM OFF khi worker đã thoát và proof
mới đủ; genuine BLOCKED/UNCERTAIN/FAULT thì dừng.

Lấy log bằng ADB có sẵn; không install/build lại, không clear log/data:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
m11_phone_review=$(mktemp -d "$PWD/docs/testing/evidence/B_LITE/hardware/m11/android_12_softap_XXXXXX")
.m11-deps/android-sdk/platform-tools/adb -d pull /sdcard/Android/data/org.thesis.voice/files/sessions "$m11_phone_review/"
printf 'Evidence: %s\n' "$m11_phone_review"
```

Review tách MODE_REQUEST/ACK, hand_released, output-off/noauthority, STOP ACK và
ASR_PROFILE/SELECTED, ASR_BEGIN/END/queue timings. Chưa có phone performance conclusion
bằng host tests. Nếu mạng chưa trở lại thì không ASR; không thêm RF/serial campaign.
Powered validation cần readiness và phê duyệt riêng.

## Preparation outcome

Source-only review, shell syntax checked; không hardware access/reset bởi Codex.
Không sửa firmware/Android/runtime deadline, không helper/framework mới. Retained
M11 deployment receipts kiểm hash offline, không đọc lại flash. Next result pending
operator; không ghi AP/binding/ASR hardware PASS từ việc chuẩn bị.
