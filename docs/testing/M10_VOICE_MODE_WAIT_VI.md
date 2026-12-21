**21/12 closeout: hardware functional PASS, supersedes pending status below.**
[Raw correlation, limitations and HAND transition](M10_VOICE_MODE_WAIT_CLOSEOUT_VI.md).

# MODE_WAIT — PC-only, kiểm UX bằng app thường

Trạng thái: **SOFTWARE-VERIFIED / PENDING OPERATOR UX VERIFICATION**. Không có lần
thực thi hardware mới, không tuyên bố intermittent feedback silence đã được sửa.

## Thay đổi tối thiểu

`udp_transport.py` nhận diện đúng ARM đầu tiên bị từ chối: session/request/source
khớp, REJECT/REJECTED/WRONG_MODE/HAND/IDLE/active0/token rỗng, chưa có ARM grant,
chưa START, không có request đang chờ hay lịch sử mất dấu. `interactive.py` còn yêu
cầu owner khỏe, chưa BLOCKED/failed/paused, không có STOP hoặc ASR timeout xen vào.
Chỉ nhánh đó vào MODE_WAIT, xóa pending, bỏ client/context/token và chặn replay.
Socket đóng cục bộ: không gửi STOP/CLOSE gây gián đoạn HAND vì ARM này chưa được cấp
quyền. Không polling mạng, STOP hay ARM trong nền. STOP do người dùng vẫn có ưu tiên.

MODE_WAIT tiếp tục nghe **lệnh mới**, không khẳng định đã biết mode từ cache. Mỗi
lời nói mới + `/confirm ID` mới tạo một session và ARM mới. Chỉ actual central
AUTHORIZED/VOICE/IDLE + epoch/token hợp lệ mới qua được `DeviceSession.open()`;
central vẫn thực thi stationary/fault/output safety gate trước START. Nhận ARM rồi
vẫn kiểm STOP/worker health trước START. Không cần `/resume` cho từ chối mode rõ
ràng này. Khi vẫn HAND, xác nhận mới chỉ bị từ chối lại, không START.

Genuine UNCERTAIN, feedback silence, timeout, lỗi worker, grant không rõ, START
không rõ kết quả, fault/revocation hoặc BLOCKED có từ trước vẫn xử lý fail-closed.
MODE_WAIT không phải cơ chế phục hồi tự động cho các lỗi đó. Không đổi codec,
DeviceSession, ASR4 threads/2s, feedback148ms, UDP150ms, KEEP50ms, source300ms,
ARM500ms, UART120/160/200ms, motion limits hay firmware.

## Regression offline

60 test methods PASS: MODE_WAIT13; interactive33; protocol6; retained-feedback4;
4 cached native STM32/Bridge authority/mode/session tests. Native fixture là binary
đã lưu, không biên dịch firmware hay executable mới. Test13 dùng owner, decoder,
UDPClient và DeviceSession thật với datagram giả, có cả refusal confirm11 W4g3kf và
feedback gap OaBNA3. Trích đoạn fixture nhỏ có SHA256 nguồn, không phụ thuộc phục hồi
archive lớn để chạy test mới. Test bao phủ no-poll/no-START, fresh speech/confirm,
stationary rejection, STOP/worker race, START timeout, giữ BLOCKED, xóa context và
không replay. Kiểm wrapper app thường 2 methods/6 mock cases PASS; không tạo launcher mới.

Evidence: `evidence/M10_VOICE_TERMINAL_FIX/mode_wait_software_20261221_01/`.
Hai raw session12 files và archive pair được hash lại; không sửa ABORT/exit2,
không đổi kết quả hardware lịch sử. Firmware source diff rỗng.

## Một lượt UX ngắn, operator thực hiện sau phê duyệt

Không mở serial Bridge, SWD hay arm trace. Chuẩn bị mô hình không người, cố định,
bánh nâng; cutoff trong tầm tay. Ban đầu VM rời, Hand Neutral/thả, chọn VOICE khi
đang đứng yên. Dùng wrapper app thường đã có:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && bash tools/voice/scripts/run_ready_device_mic.sh
```

1. Chờ actual `VOICE / STOPPED / IDLE` ACK và mic READY. Nếu readiness lỗi, giữ VM rời,
   dừng lượt. Chỉ sau PASS mới tự nối VM/bật cutoff và xác nhận bánh vẫn đứng yên.
2. Nói **Forward**, nhập đúng `/confirm ID` đang hiển thị. Sau khi bánh quay, nói
   **Stop**; chờ STOP confirmed và bánh dừng.
3. Khi đứng yên, chuyển **VOICE → HAND** bằng gesture hiện có, Hand thả/Neutral.
   Trong lượt kiểm UX này không dùng `/pause`: mục đích là kiểm từ chối mode qua
   lệnh mới, không kiểm pause/resume. Không thử chuyển mode khi đang chạy.
4. Nói **Forward**, `/confirm ID` mới. Kỳ vọng **MODE_WAIT — HAND selected; no START**,
   không quay bánh. PC không tự gửi STOP/ARM để polling HAND. Mode chưa rõ/timeout
   phải BLOCKED, không được xem là MODE_WAIT PASS.
5. Chuyển đứng yên **HAND → VOICE**. Không `/resume`, không xác nhận lại ID cũ.
   Nói **Forward mới**, `/confirm ID mới`; kỳ vọng `VOICE authority verified by STM32`
   rồi ACTIVE. Nói **Stop** ngay sau khi bánh quay, chờ STOP confirmed và bánh dừng.
6. Cắt/rút VM rồi `/quit`. Giữ evidence directory app in ra. Tổng dự kiến đúng
   **2 START**, nhánh HAND chỉ ARM bị từ chối. Không có START tự động khi đổi mode.

Bất kỳ UNCERTAIN/BLOCKED bất ngờ, chuyển động ngoài dự kiến hoặc feedback bất thường:
cắt/rút VM ngay; `/stop` hoặc `/quit`; không retry/resume. Gửi evidence để review.
`voice_events.jsonl` giữ MODE_WAIT/MODE_READY, CONFIRM_RESULT, response thực,
TRANSPORT_END request trace/feedback diagnostics, STOP origins/worker diagnostics;
readiness/network/exit giữ trong cùng `voice_normal_*`. Không có pcap/SWD mặc định;
không suy ra chặng mất gói hay exact central motion time từ PC logs đơn lẻ.

## Quyết định dự án và công việc sau lượt UX

VOICE có functional evidence cho demo không người có kiểm soát; acceptance theo
quyết định mới của operator chờ review lượt MODE_WAIT này. Intermittent feedback
silence vẫn là **unresolved reliability limitation**, nhất là OaBNA3; phải tiếp tục
fail-closed khi tái diễn. Một lượt PASS không sửa hay chứng minh hết lỗi đó.

Sau UX PASS và local checkpoint chọn lọc, bỏ HOLD triển khai HAND Phases2–5; không
chờ độ tin cậy VOICE hoàn hảo. Chưa sửa firmware trong task PC-only này. Chuẩn bị
implementation theo thiết kế đã duyệt, không mở campaign mới:

- Phase2: `hand_gesture` + Hand `app_icr.c`: 2 click + lần nhấn thứ3 giữ3s, đo ổn định
  IMU, không đòi Neutral cũ; lưu reference NVS có version/integrity; lỗi không ghi đè
  reference tốt, reference thiếu/hỏng inhibit; calibration không được gây chuyển động.
- Phase3: common `triple_click`/Hand app và tests: chuyển toggle sang release thứ4,
  tách gesture calibration; giữ STOP-release, central ACK/replay/stationary authority.
- Phase4: Neutral12°, entry F/L/R14°, riêng Backward13°, max60°; Neutral40ms và
  direction dwell120ms giữ nguyên. INVALID vẫn revoke/STOP, fresh rearm bắt buộc.
- Phase5: STM32 `icr_motion`/`motion_controller`: bỏ cap30s chỉ HAND F/B, vẫn fresh
  deadman/proof/authority và mọi monitoring; HAND turn90° và VOICE4s giữ nguyên.

Review phần mềm/test focused rồi xin build/deploy firmware riêng. Không rebuild,
flash/reset/readback trong task này. Obstacle physical và IWDG tiếp tục deferred;
STM32_OBSTACLE=0, không tuyên bố có obstacle protection.
