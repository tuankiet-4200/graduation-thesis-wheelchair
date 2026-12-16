# Voice V2 — continuation sau lỗi chuẩn bị thư mục PC

Lỗi C1 đã được xác minh xảy ra tại mkdir pc/udp_stop vì thiếu parent pc, trước
started.json/Popen; không có PC Voice client hay UDP request từ lần gọi đó.
B thực tế đã ACK, A có63 snapshot không START/output/fault và counter deltas0.
ABORT và capture FAIL/INTERRUPTED giữ nguyên; đây là lỗi chuẩn bị host evidence.

251 file trước đó được hash-inventory và giữ nguyên. Continuation duy nhất:
`voice_pc_v2_vmoff_20261216_01/tooling_continuation_01`. Parent pc tạo sẵn; launcher
cũng bảo đảm parent tồn tại, còn từng pc/udp_stop, pc/mic_idle, pc/forward giữ
mkdir exclusive để chặn lần gọi thứ hai. session_support/firmware/PC Voice/VAD giữ nguyên.

Không chạy lại C0. Hash C0/source/dependency/artifact được kiểm lại. Vì B/A cũ đã
đóng dưới ABORT, phải mở B một lần, ACK mới, A mới rồi admission5s hiện tại.
**Giữ kết nối wheelchair-b-lite hiện tại**; B/A không cần Home/Internet và C1
không kết nối lại AP nếu đã ở đó. Không dùng lệnh thư mục cũ hay xóa marker/ABORT.

VM vẫn ngắt vật lý; Hand released/Neutral. Đọc sẵn đủ lệnh dưới đây. Thứ tự:
**B → A → C1 → C2 → C3 → C4 → đóng A/B → C5 → review offline**.
Capture A300s cố định, không gia hạn/retry. Gate, deadline, fault handling và
200ms timer STOP giữ nguyên; không đợi spoken STOP khi active vượt Monitor440ms.
Chưa chạy phần cứng trong continuation này. Dry-run dùng script thật trong fixture
thư mục tạm; các biên serial/ST-Link/nmcli/iw/mic/UDP/terminal được mock, không tạo
hardware acceptance. Xem offline_dry_run.json và audit thư mục trong continuation.

## Terminal B — resume đúng một lần

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/tooling_continuation_01/terminal_b.sh
```

Chờ `FRESH ACTUAL VOICE ACK PASS`, đợi thêm1s cho heartbeat ACK cập nhật; giữ B mở. Lỗi thì giữ evidence/dừng, không retry.

## Terminal A — chỉ sau ACK PASS

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/tooling_continuation_01/terminal_a.sh
```

Giữ A/B chạy; chờ ít nhất5s mẫu hiện tại. Capture có ngân sách cố định300s.

## Terminal C — C1 gate, một lượt SoftAP và UDP STOP

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/tooling_continuation_01/terminal_c1.sh
```

PASS chỉ khi actual central STOPPED/VOICE/IDLE/active0/token rỗng/exit0.

## Terminal C — C2 mic idle

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/tooling_continuation_01/terminal_c2.sh
```

Yên lặng đến READY; Forward → PENDING → gõ đúng `/cancel`; nói Stop khi idle,
cần device STOP confirmed; `/quit`/exit0. Không `/confirm` ở bước này; PASS chỉ đủ kết quả.

## Terminal C — C3 một Forward xác nhận tường minh

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/tooling_continuation_01/terminal_c3.sh
```

Enter ghi → nói Forward → Enter dừng ghi; kiểm FORWARD rồi `/confirm ID` đúng ID
trong10s. Sai thì cancel/dừng, không thử lại. Cần actual ACCEPTED → STOPPED/IDLE/
active0/token rỗng/exit0 rồi PASS. Timer200ms là thời điểm gửi STOP, không bảo đảm
độ trễ STOP. Không đợi spoken STOP khi active. Fault giữ FIRST_FAULT, không clear.

## Terminal C — C4 safe tail

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/tooling_continuation_01/terminal_c4_tail.sh
```

Chờ Fresh settled output-off tail, rồi Ctrl+C A và Ctrl+C B.
Nếu lỗi ở bất kỳ bước nào: dừng PC/A/B, giữ VM ngắt; không chạy C4 đánh dấu hoàn tất.

## Terminal C — C5 về Home sau khi đóng A/B (cả khi abort)

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/tooling_continuation_01/terminal_c5_home.sh
```

## Terminal C — offline inventory/review

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/tooling_continuation_01/offline_review.sh
```

Script kiểm thêm hash của mọi evidence setup USB và lần lỗi tooling trước. Giữ cả parent và child; raw
FAIL/INTERRUPTED không được đổi thành PASS. Inventory không tự cấp nghiệm thu;
đối chiếu đúng một START, ACK/ACCEPTED/STOPPED, proof/timing/counters/output-off tail
offline trước khi kết luận. Powered operation không được duyệt. Không firmware
change/build/flash/reset/readback/HAND retest/mic optimization.
