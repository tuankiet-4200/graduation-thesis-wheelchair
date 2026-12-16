# Voice V2 — một recovery lỗi USB trước truyền lệnh

Evidence gốc trong `voice_pc_v2_vmoff_20261216_01` ghi Errno2/cổng không tồn tại,
ACK=false; không có local_tx, console RX/ACK, capture hay pc start artifacts.
Script dừng tại serial.open trước lần ghi mode duy nhất. Phân loại OPERATOR SETUP
FAILURE BEFORE TRANSMISSION, không phải firmware/Voice runtime failure. Không có
wire trace riêng; kết luận dựa vào error, thứ tự code và mandatory start artifacts.

Giữ nguyên toàn bộ file gốc, gồm console_once/ABORT/error/ended và C0 home_ready.
Một child `pretx_usb_recovery_01` có guard riêng, không xóa/bỏ qua ABORT gốc.
Không có recovery tự động lần hai. Hash PC58 file/artifact/receipt/dependency và490
file phiên trước đã kiểm lại offline. C0 home_ready tái dùng nguyên byte. B recheck
validity/Home/powersave và sự tồn tại by-path trước một lần mở cổng; không remap.
USB target ttyUSB1/fuser rỗng là xác minh do operator cung cấp, không phải Codex mở cổng.

VM ngắt vật lý; Hand released/Neutral; vẫn ở Home Wi-Fi. Không chạy lại C0.
**Chỉ dùng các lệnh recovery dưới đây cho B/A/C.** Hai helper không đổi; deadline,
fault/STOP guards, capture300s, Forward timer STOP200ms và Monitor440ms giữ nguyên.
Đọc đủ lệnh trước khi bắt đầu A/chuyển Wi-Fi.

## Terminal B — resume đúng một lần

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/pretx_usb_recovery_01/terminal_b.sh
```

Chờ `FRESH ACTUAL VOICE ACK PASS`; giữ B mở. Lỗi thì giữ evidence/dừng, không retry.

## Terminal A — chỉ sau ACK PASS

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/pretx_usb_recovery_01/terminal_a.sh
```

Giữ A/B chạy; chờ ít nhất5s mẫu hiện tại. Capture có ngân sách cố định300s.

## Terminal C — C1 gate, một lượt SoftAP và UDP STOP

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/pretx_usb_recovery_01/terminal_c1.sh
```

PASS chỉ khi actual central STOPPED/VOICE/IDLE/active0/token rỗng/exit0.

## Terminal C — C2 mic idle

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/pretx_usb_recovery_01/terminal_c2.sh
```

Yên lặng đến READY; Forward → PENDING → gõ đúng `/cancel`; nói Stop khi idle,
cần device STOP confirmed; `/quit`/exit0. Không `/confirm` ở bước này; PASS chỉ đủ kết quả.

## Terminal C — C3 một Forward xác nhận tường minh

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/pretx_usb_recovery_01/terminal_c3.sh
```

Enter ghi → nói Forward → Enter dừng ghi; kiểm FORWARD rồi `/confirm ID` đúng ID
trong10s. Sai thì cancel/dừng, không thử lại. Cần actual ACCEPTED → STOPPED/IDLE/
active0/token rỗng/exit0 rồi PASS. Timer200ms là thời điểm gửi STOP, không bảo đảm
độ trễ STOP. Không đợi spoken STOP khi active. Fault giữ FIRST_FAULT, không clear.

## Terminal C — C4 safe tail

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/pretx_usb_recovery_01/terminal_c4_tail.sh
```

Chờ Fresh settled output-off tail, rồi Ctrl+C A và Ctrl+C B.
Nếu lỗi ở bất kỳ bước nào: dừng PC/A/B, giữ VM ngắt; không chạy C4 đánh dấu hoàn tất.

## Terminal C — C5 về Home sau khi đóng A/B (cả khi abort)

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/pretx_usb_recovery_01/terminal_c5_home.sh
```

## Terminal C — offline inventory/review

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/pretx_usb_recovery_01/offline_review.sh
```

Script kiểm thêm hash của failed setup attempt gốc. Giữ cả parent và child; raw
FAIL/INTERRUPTED không được đổi thành PASS. Inventory không tự cấp nghiệm thu;
đối chiếu đúng một START, ACK/ACCEPTED/STOPPED, proof/timing/counters/output-off tail
offline trước khi kết luận. Powered operation không được duyệt. Không firmware
change/build/flash/reset/readback/HAND retest/mic optimization.
