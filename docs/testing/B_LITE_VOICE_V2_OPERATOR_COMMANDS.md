# Voice V2 VM-OFF — lệnh operator đã được duyệt

Đã được operator phê duyệt trong hội thoại, đồng thời xác nhận Hand/Bridge/STM32
không nạp lại firmware từ lần xác minh trước. Phê duyệt lưu ở
`evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/operator_authorization.json`.
Chưa chạy phần cứng. Bản preflight/runbook ban đầu giữ nguyên như hồ sơ chuẩn bị;
receipt phê duyệt mới bổ sung trạng thái hiện tại, không biến ACK cũ thành admission.

VM ngắt vật lý suốt phiên; Hand thả dead-man/Neutral. Chuẩn bị đủ ba terminal
trước khi chuyển Wi-Fi. Các script là block lệnh đã có trong runbook, thêm `set -e`
và môi trường cho từng lần gọi; hai helper giữ nguyên byte. Bước kết thúc tách
safe tail và trở về Home để đóng A/B trước. Không chạy cả tài liệu thành một batch.

**Thứ tự: C0 → B → A → C1 → C2 → C3 → C4 → đóng A/B → C5 → review.**
Capture A có ngân sách cố định300s; chuẩn bị sẵn các block trước khi bắt đầu A.
Không gia hạn, khởi động lại capture hoặc thử lại khi lỗi. Mic giữ cấu hình hiện
tại; yên lặng đến READY. Mọi ABORT/fault/reset/panic sau ACK/mode loss/telemetry
failure đều dừng phiên; không clear/reset/re-arm. Không đổi firmware/deadline.

## C0 — Terminal C, còn ở FPT Telecom

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/terminal_c0.sh
```

Nhập `PREPARED` khi điều kiện vật lý đúng. Đây là xác nhận sẵn sàng tại chỗ của
phiên đã duyệt. Chờ `PREPARED. Stay Home`.

## B — Terminal B, mở console một lần

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/terminal_b.sh
```

Chờ `FRESH ACTUAL VOICE ACK PASS`; giữ B mở. Nếu không có ACK/lỗi, dừng.

## A — Terminal A, snapshot STM32

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/terminal_a.sh
```

Giữ A/B chạy; chờ ít nhất5s mẫu hiện tại, rồi sang C1 ngay. HOTPLUG snapshot-only,
không reset/flash/readback; chỉ ghi request RAM diagnostic đã có.

## C1 — Terminal C, gate → chuyển SoftAP → UDP STOP

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/terminal_c1.sh
```

Script tự nạp môi trường Voice, kiểm admission5s, chuyển sang wheelchair-b-lite
và kiểm powersave off. Chỉ nhập `PASS` nếu actual central STOPPED, VOICE/IDLE,
active0/token rỗng, exit0. Sai/lỗi thì FAIL/dừng, không sang C2.

## C2 — Terminal C, mic pending/cancel và idle spoken STOP

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/terminal_c2.sh
```

Yên lặng đến READY → nói Forward một lần → thấy PENDING → gõ đúng `/cancel`.
Sau đó nói Stop khi idle; cần STOP xác nhận từ thiết bị thật, không phải LOCAL.
Gõ `/quit`; cần exit0. Nhập PASS chỉ nếu đủ các kết quả. Không `/confirm` ở C2.

## C3 — Terminal C, đúng một Forward + timer STOP

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/terminal_c3.sh
```

Enter bắt đầu ghi → nói Forward → Enter kết thúc. Kiểm transcript/intent FORWARD,
gõ `/confirm ID` đúng ID hiển thị trong10s. Sai thì cancel/dừng, không thử lại.
Cần actual STM32 ACCEPTED rồi STOPPED/IDLE/active0/token rỗng/exit0, mới nhập PASS.
Timer gửi STOP200ms sau START send, không phải cam kết độ trễ STOP. Không đợi spoken
STOP sau START; Monitor440ms và mọi guard giữ nguyên. Fault thì giữ FIRST_FAULT/dừng.

## C4 — Terminal C, settled output-off tail

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/terminal_c4_tail.sh
```

Chờ thông báo `Fresh settled output-off tail`. Sau đó Ctrl+C A, rồi Ctrl+C B.
Nếu abort ở bất cứ bước nào: kết thúc PC/A/B, giữ nguyên evidence, không retry;
vẫn giữ VM ngắt và trở về Home bằng C5. Không chạy C4 để đánh dấu hoàn tất khi lỗi.

## C5 — Terminal C, sau khi A/B đã đóng, trở về Home

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/terminal_c5_home.sh
```

## Offline review — Terminal C, Home, VM vẫn ngắt

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/offline_review.sh
```

Giữ nguyên output/lỗi và toàn bộ thư mục. Review script kiểm file/mẫu và tạo
inventory, không tự cấp Hardware PASS. Cần đối chiếu console/PC/raw STM32, đúng một
START, ACCEPTED/STOPPED, start_ms/stop_ms/proof và tail; ACK không tự chứng minh STOP
chủ động thay vì proof expiry. Ctrl+C kết thúc có thể giữ raw FAIL/INTERRUPTED;
không sửa status. Powered Voice/active spoken STOP/physical motion chưa được duyệt.
