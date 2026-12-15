# Một lần kiểm capture influence — HAND, VM ngắt vật lý

Không deploy/rebuild/rollback. Giữ đúng Hand771360/STM3237524 và Bridge cũ.
Toàn bộ ở **Home Wi-Fi**, không UDP/Voice. Một comparison khoảng2 phút; không
phải motion test hoặc hardware acceptance. Không nhấn dead-man/không nghiêng hướng.

1. Vì lần trước đã latch startup fault, operator thực hiện **một controlled cold
   boot cả3 board** khi VM ngắt vật lý, Hand nhả/Neutral/yên. Xác nhận USB không
   giữ nguồn ngược khi định cold boot. Không reset/clear-fault thử vận may.
2. Terminal B mở console bằng block mục2 của
   [runbook đã có](B_LITE_HAND_V2_RESPONSIVENESS_RUNBOOK.md). Sau≥5s **và Bridge
   readiness**, gõ `mode hand`; phải actual MODE_RESULT outcome10/selected1/state0.
   Giữ B mở đến cuối. Nếu không ACK hoặc có hard fault, dừng, VM giữ ngắt.
3. Đóng mọi capture/debug khác. Terminal C không cần chạy; không lặp Hand serial
   vì lần vừa rồi đã có40 rows calibrated Neutral. Giữ Hand nhả/Neutral, VM ngắt.
   **Terminal A**, chạy đúng một lần:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/readiness_review_20261215_01/compare_capture.py
```

Script đọc đúng candidate/full identity và frozen snapshot/companion:

- Một endpoint snapshot trước quiet.
- Chờ60s **không gọi SWD**; không chạm nút/tay/boards/terminals.
- Một endpoint snapshot sau quiet.
- Polling60s theo cơ chế cũ (88+29 words/ACK, interval0.20s), tự kết thúc.

Không cần nhìn terminal liên tục, không có thời điểm thao tác gấp. Script không
gửi command/motion/flash/reset; chỉ đọc và ghi snapshot request như helper cũ.
Snapshot requests không phải motion activation. Nó dừng nếu thấy authorization/
START/output/fault hoặc không đúng HAND released valid input; không tự retry.

Giữ VM ngắt cả khi script đã xong. Không làm gesture sau COMPLETE. Nếu cần ngắt,
giữ raw FAIL/INTERRUPTED và ghi operator interruption riêng. Terminal B đóng sau
khi A đã xong. Không tự tiến sang powered hoặc flash để sửa theo tỷ lệ đếm.

Gửi folder `capture_influence/compare_*` script in ra và log B. `comparison.json`
có delta accepted/RX/rejected/soft/STOP, duration trong STM clock, latest cause/
time và service max. Các subfolders giữ raw CLI/snapshots/companion/status gốc.

Diễn giải có giới hạn: hai endpoint SWD có thể ảnh hưởng boundary; latest comm_at
cho biết incident cuối nằm sát endpoint hay trước nó. Source phải thực sự tiến
(`source_progressed=true`), không coi im lặng là ổn định. Quiet vẫn lỗi nghĩa SWD
polling không phải điều kiện cần; quiet tốt/live xấu là bằng chứng observer effect
cần đối chiếu, không chứng minh duy nhất physical/RF cause hay reliability PASS.
