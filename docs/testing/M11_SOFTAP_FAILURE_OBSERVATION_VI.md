**Current outcome:** correlated observation o_kcg9pw đã hoàn tất; không chạy lại
capture hoặc restart. Xem [review/timeline và kiểm điện ngắn](M11_SOFTAP_CORRELATED_REVIEW_VI.md).
Các lệnh observation/restart dưới đây chỉ còn là preparation lịch sử.

# M11 — SoftAP không hiện sau restart: một lượt RX/Wi-Fi tương quan

## Dữ liệu và giới hạn

Operator: EN một lần và sau đó rút/cắm USB Bridge không khôi phục SSID trên cả
phone/laptop. Capture20s có ROM POWERON_RESET garbled/truncated, sau đó một startup
đủ SPI_FAST_FLASH_BOOT/app0x10000/STA+AP/DHCP192.168.4.1/ESP-NOW/M9.2SoftAP/BT_READY.
Đã nhận bản paste terminal từ operator: đó là text decode(errors="replace"), không
phải raw byte file và không có timestamp từng lần read. Constructor serial/settings
không có trong phần paste. Không suy ra reset count từ số chuỗi ROM bị lặp.
Một startup đọc được có bootID571801eefcb4af98, kết thúcBT_READY ởuptime761ms.
Bản paste khớp accepted M11: ELF prefix aebff89da/buildDec22 17:17:08 và6segment sizes;
đã kiểm app descriptor của pinned binary offline. Nhãn M9.2/projectname cũ không có
nghĩa chạy nhầm M10. ROM dateJul29 2019 là build stamp cố định, không phải wall time.
PHY thông báo lưu calibration mới do checksum/outdated rồi Wi-Fi init thành công;
không đủ để kết luận NVS hỏng hoặc yêu cầu erase. Không có panic/watchdog sauBT_READY
trong text giữ lại; silence sau761ms không chứng minh app vẫn sống hoặc đã hang.
File scan đã lưu: softap_restore_E0fhMA/scan.txt, không có SSID; không có timestamp
receipt chung với capture nên chưa tự xác lập được quan hệ open/close/scan.

- POWERON_RESET có thể liên quan nguồn hoặc EN; không tự chứng minh brownout/5V hỏng.
  Nguồn tụt sâu có thể khởi động lại mà không giữ được Brownout log. Không có USB
  disconnect cũng không loại trừ EN/nguồn ESP32 bị ảnh hưởng.
- Dòng boot bị lặp/truncated có thể là backlog/framing hoặc nhiều reset thật. Cần
  chunk timestamps, thứ tự log/uptime/bootID để tách; RX time không phải generation time.
- esp_wifi_start/DHCP/ESP-NOW success và BT_READY chỉ chứng minh initialization đã tới
  đó; không đo được beacon vẫn phát hoặc main/Wi-Fi task còn chạy sau đó. BT_READY
  không phải heartbeat. Chưa có bằng chứng panic/watchdog/M11 runtime failure.
- Source espnow_link.c, app_b_lite.c và main/CMakeLists.txt byte-identical giữa baseline
  M10 1fedeb6d, M11 4278ef70 và current files. M11 chỉ thay voice/control protocol ở
  Bridge, không thay APSTA/channel6/powersave-none/khởi tạoAP hoặc vòng lặp app.
  Tương tác runtime vẫn chưa loại trừ; source comparison không phải runtime PASS.
- USB Bridge đang cấp5V STM32. Rút/cắm USB vừa qua có thể đã power-cycle cả STM32;
  không coi đó là Bridge-only restart. Không firmware nào được nạp lại trong recovery.
- max_connection=1 giới hạn association; nó không tự giải thích SSID mất khỏi scan.

## Chỉ một lần quan sát, không reset thêm

VM rời/cutoff OFF, Hand thả/Neutral. Đóng PC Voice, Android app, console và debugger.
Giữ nguyên nguồn và cáp; bảo đảm EN/BOOT không bị giữ. Không thao tác nút/rút USB
trong lượt này. Lệnh không chạm Hand hoặc SWD, không gửi MODE/ARM/START/K0/mic.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/observe_m11_softap_once.py
```

Enter xác nhận VM đã rời. Chương trình tự lưu scan trước mở port, mở đúng Bridge0:2
một lần ở115200/8N1/no flow (DTR/RTS yêu cầu false trước open; HUPCL off), giữRX20s,
scan khi port đang mở, đóng rồi scan sau close. Không baud57600 staging/flush/reopen,
không reset API. DTR/RTS điện thực tế vẫn có thể glitch khi driver open/close, nên
không hứa thao tác này bảo đảm không có reset. Chính tương quan đó cần được đo.

Raw bridge.bin +chunk hex/wall/monotonic timestamps, partial lines, settings cùng
file descriptor mỗi5s, USB presence changes, ownership preflight và scan command
start/end/exit và exact AP BSSID38:3e:51:cb:11:dd được giữ trong softap_correlated_<unique>/. Overall bounded55s gồm
ba scan; không đổi bất kỳ runtime/control deadline. Capture error vẫn lưu result;
không chạy lại tự động. DONE chỉ là capture complete, không AP/binding/readiness PASS.
Không khởi động ASR hoặc nối VM dù SSID tình cờ trở lại trong lượt này.

## Cách đọc kết quả, không suy diễn

- Boot chỉ quanh open, AP thấy trong lúc giữ port nhưng mất sau close: tập trung
  USB-UART/DTR/RTS/close. Chỉ là tương quan; không chứng minh điện áp EN cụ thể.
- Nhiều boot sequence/uptime quay về0 trong lúc descriptor không đổi, hoặc USB path
  biến mất: tập trung nguồn/EN/USB; phân biệt chip reset với USB re-enumeration.
- Startup đủ nhưng scan khi giữ port lẫn sau close không thấyAP: boundary sau AP
  init và trước host detection, chưa tách được Wi-Fi beacon failure/runtime hang
  hay nguồn/RF. Cần xem panic/boot/RX progression thật, không kết luận M11 regression.
- Nếu không có RX hoặc scan lỗi/timeout: chưa đủ dữ liệu; không gọi absence/PASS.
- No-reset logs trong20s không chứng minh board không reset ngoài window. Không có
  log periodic cũng không đủ chứng minh CPU còn chạy. Không thêm campaign/reflash
  trước review. Nếu còn nghi nguồn, một đo5V tại rail logic có thể hữu ích hơn reset,
  nhưng chưa yêu cầu tháo phần cứng hoặc thay dây trong lượt này.

Preparation: 6 focused mock tests PASS; không hardware IO bởi Codex. Review và source
hash comparison: evidence/M11/softap_correlated_preparation_20261223_01/review.json.
M11 artifacts, Android1.2, deployment readbacks, ABORT và archive giữ nguyên.
