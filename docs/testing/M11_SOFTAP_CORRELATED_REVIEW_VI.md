**Latest operational finding23December:** Hand must staypowered. Operator reproduced
HandOFF/APmissing andHandON/APreturn, includingindependentHandpower; nofurtherRF/scan/
reset/NVSerase campaign. [RestoreM11 andresumeAndroid1.2](M11_HAND_POWER_RESTORE_ANDROID_VI.md).
PriorrawFAIL/ABORToutcomes remain unchanged; internalRFcoexistence mechanismunproven.

**Latest decision:** directedscan uFB9r1 only returned associated5320MHzBSS;
exit0 did not establish channel6 coverage. Stop further scans/captures. Use the
[Bridge-only application A/B proposal](M11_SOFTAP_AB_RECOVERY_PROPOSAL_VI.md), pending
explicit approval. No source/firmware defect or RF failure claimed from that scan.

# M11 — Kết quả correlated SoftAP o_kcg9pw

Session raw: evidence/B_LITE/hardware/m11/softap_correlated_o_kcg9pw/.
Review riêng: evidence/M11/softap_correlated_review_20261223_01/analysis.json.
Đã kiểm tất cả hash trong result, helper identity, và dựng lại bridge.bin từ RX chunks.
Không sửa bất kỳ file session gốc. CAPTURE_COMPLETE chỉ là thu xong, không AP PASS.

## Timeline so với serial_open_begin

| Sự kiện | Thời gian host tương đối |
|---|---:|
| Scan trước mở: không SSID/BSSID | −4.7905 → −0.0001s |
| Open begin / end | 0 → +0.0028s |
| Nhận POWERON_RESET / SPI_FAST_FLASH_BOOT | +0.0237s |
| Wi-Fi STA+AP log | +0.7411s (device715ms) |
| DHCP192.168.4.1 log | +0.7619s (device729ms) |
| Actual Bridge bootID2286e14d139fd3d9 | +0.7826s |
| BT_READY | +0.8032s (device766ms) |
| Scan khi port còn mở: không SSID/BSSID | +6.0187 → +10.8244s |
| Port close begin / end | +20.0177 → +20.0187s |
| Scan sau close: không SSID/BSSID | +22.0190 → +26.8245s |

Open bắt đầu2026-12-22T17:39:40.467584Z =00:39:40.467584 Asia/Bangkok23December.
4914byte/26chunks, zero bad_bytes; một ROM reset line, một complete app startup.
BootID mới khác bản paste trước571801eefcb4af98. Log pacing theo uptime và khoảng
flash-load cho thấy boot mới rất sát open, không chỉ một dump backlog tức thì.
Không đo điệnEN/nguồn nên không khẳng định driver đã kéoEN hay nguồn tụt.
Settings trên cùngdescriptor tại0/5/10/15s:115200/8N1/no flow, requestedDTR/RTSfalse,
exclusive. CP2102/cp210x đúng0:2; không ghi nhận USB-path disappearance trong mẫu0.5s.
Không có thêm byte sau+0.8031s đến close, không panic/watchdog/FIRST_FAULT/reset lặp.
Không lấy UART silence làm proof main-loop vẫn sống hoặc CPU không reset âm thầm.

## Ranh giới và quyết định

Reset gắn với open rất có khả năng, nhưng **không giải thích đủ mấtAP**: scan đã
không thấyAP trướcopen, và scan5.2–10s sauBT_READY vẫn không thấyAP khi chưaclose.
Do đó serialclose không phải điều kiện cần gây mấtAP. Không có bằng chứng reset
storm liên tục hoặc sustained UART corruption trong capture sạch này.

Ranh giới hẹp nhất: firmware/driver báo AP/PHY/DHCP/ESP-NOW startup thành công, nhưng
SSID và APBSSID38:3e:51:cb:11:dd không được host phát hiện. Scan còn liệt kê cácAP khác
channel6; cùngphone cũng không thấyAP theo operator. Không đủ chỉ vào Android ASR,
NetworkManager-only lỗi hay M11 regression. Main/Wi-Fi task sauinit, RF/antenna,
EN và nguồnESP32 vẫn chưa tách được. Nguồn logic USB Bridge còn cấpSTM32 nên đây là
một nhánh cần kiểm trước, không phải root cause đã chứng minh.

SourceAPinit/app_loop giữ nguyên M10→M11; boot ELF/build/segment khớp M11 đã chấp nhận.
PHY log lưu calibration mới không đủ kết luận NVS hỏng; không eraseNVS/flash/rollback.
Không thay safety deadlines hoặc mode/authority protections. Giữ firmware/APK hiện tại.

## Bước ngắn tiếp theo — không thêm capture/restart

VM vẫn rời, cutoffOFF; không mở serial, không nhấnEN/BOOT hoặc thay nguồn/dây.
Nếu chânBridge dễ tiếp cận, dùng đồng hồ đang có đo DC so vớiGND tại:

- 5V: ghi số đo thật; có thể có sụt qua đườngUSB/diode theo board.
- 3V3: kỳ vọng gần3.3V.
- EN: bình thường phải HIGH gần3.3V; EN thấp có thể giữchip reset dù CP2102 vẫn hiện.

Không tháo mô hình nếu không tiếp cận chân; báo không tiếp cận được thay vì chọc đo
khó. Không chạm chập các chân. Đây là một kiểm trạng thái tĩnh, không đòi đo timing.
EN thấp với3V3 bình thường ưu tiên nhánh reset/USB-UART; rail thấp ưu tiên nguồn/tải.
Cảba bình thường chỉ loại được mứcDC bất thường, không loại trừ transient hoặc chứng
minh lỗifirmware. Chưa có cơ sở yêu cầu đổicáp, eraseRFcal hay nạp lạiM10.

Chưa có correction firmware/hardware nào được chứng minh; không gọi thêm một lần
restart là recovery đã có căn cứ. Chỉ chọn thay đổi nhỏ khi nhánhEN/nguồn được xác
định hoặc có bằng chứng Wi-Fi runtime cụ thể. Android1.2 ASR tạm dừng đến khiAP và
actual central binding/off readiness phục hồi. Khôngpoweredtest.

## Operator DC readings —23December follow-up

5V=4.70V;3V3=3.21V;EN=3.21V. Đây là số đo đồng hồ dooperator báo, không waveform.
3V3 trong dải cấp ESP32, EN HIGH so với rail. Không có bằng chứng EN đang bị giữ thấp
hoặc DC supply ngoài dải.4.7V trên node5V tự nó không chứng minh lỗi nguồn; đồng hồ
không loại trừ transient. Không đổi dây/nguồn hoặc kết luận brownout từ các số này.

Một bước phân biệt còn hữu ích, không serial/reset: directed probe bằng kernel `iw`
trên2437MHz/channel6, đúngSSID, bỏ qua định dạng/cache scanNetworkManager. `flush`
chỉ xóa cache scan kernel, không xóa connection profile/NVS/evidence. Syntax được
kiểm với installed iw help; command chỉ được syntax-check, không chạy bởi Codex.

VM vẫn rời; không cần app/console/debugger. Không lặp observer hoặc nhấnEN. Lệnh
sau là một scanbounded12s; chỉ `sudo` cho tác vụ Wi-Fi host, không đụng board:

```bash
(
set -u
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 || exit 1
m11_rf_check=$(mktemp -d "$PWD/docs/testing/evidence/B_LITE/hardware/m11/softap_directed_XXXXXX") || exit 1
printf 'Evidence: %s\n' "$m11_rf_check"
sudo -v || exit 1
sudo -n timeout -k 2s 12s iw dev wlo1 scan freq 2437 flush ssid wheelchair-b-lite > "$m11_rf_check/scan.txt" 2>&1
m11_rf_exit=$?
printf '{"actual_exit":%d}\n' "$m11_rf_exit" > "$m11_rf_check/exit.json"
if [ "$m11_rf_exit" -ne 0 ]; then
  cat "$m11_rf_check/scan.txt"
  printf 'STOP — scan lỗi/timeout; chưa kết luận AP mất, không retry.\n'
  exit "$m11_rf_exit"
fi
if rg -ni -A18 '^BSS 38:3e:51:cb:11:dd([ (]|$)' "$m11_rf_check/scan.txt"; then
  printf 'Đã thấy BSSID Bridge qua driver; VM vẫn RỜI, chưa cho phép motion.\n'
else
  printf 'Không thấy BSSID Bridge trong directed channel6 scan. Giữ VM RỜI, không reset.\n'
fi
)
```

Nếu đúngBSSID hiện: ưu tiên nhánh discoverability/scan-cache; chưa gọi AP stable hoặc
bindingPASS. Có thể nối phone với SSID này rồi cầnactual central HAND→VOICE/idleSTOP
readiness trước microphone, không khôi phục movement tự động.
Nếu scan thành công nhưng vẫn khôngBSSID: nghiêng sang Bridge AP/RF không khả dụng,
không còn chỉ là NM display/cache. Chưa tách driver/task,RF path hoặc transient;
không reset/reflash tự động. Lỗi busy/permission/timeout là UNKNOWN, không absence.
Không tiếp tục chuỗi capture lớn; dùng kết quả này để chọn một correction có căn cứ.
