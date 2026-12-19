# Serial admission session09 — time-boxed offline review

19December2026. Timebox bắt đầu08:21:23UTC, hạn08:51:23UTC. Dừng sớm khi bằng chứng
không đủ định vị; không kéo thành campaign mới. **ROOT CAUSE UNRESOLVED.**
Không source/firmware/baud/guard change, build, reset, flash, readback hoặc hardware
execution bởi Codex. Không chuẩn bị F-01 session10 hoặc lặp session09 ABORT.
[Data so sánh](evidence/M10_SYSTEM/serial_timebox_20261219_01/comparison.json),
[inventory09](evidence/M10_SYSTEM/serial_timebox_20261219_01/session09_inventory.json).

## 1. Session09 được giữ nguyên

35 file gốc đã hash-index; raw .bin tái tạo đúng từ78 timestamped RX chunks.
First ABORT của B08:20:19.764090Z giữ nguyên:
`RuntimeError: Console corruption/reset after initial5s open transient window: hand/corrupt_bytes`.
Console exit1/plannedfalse, initial_ackfalse. Home cleanup exit0/after_aborttrue là
NetworkManager cleanup riêng, không logical device STOP hay movement.

Không có console TX/mode request, actual VOICE ACK, STM32 capture hoặc UDP client;
fault.once không có. Initial VM/deployment attestations đã nhập đúng; lỗi không
phải nhập `/confirm 1`. Board đã được mở/configure để đọc, nhưng **không gửi MODE
hay START**. Không suy trạng thái motor mới từ việc không có telemetry central.
Giữ operator VM-OFF attestation; không tạo PASS hoặc ending/recovery marker giả.

## 2. Baud edge có thực sự chạy không?

**Có ở cấp API/host driver readback.** Cả Hand/Bridge lưu:
`single_open_explicit_baud_edge_v1`, sequence[57600,115200],1serial-open,
0flush/0UART payload bytes, requested DTR=false/RTS=false. Source pin của initializer
trong09 và Held-source04 giống nhau và khớp file hiện tại.

`open_console` kiểm tcgetattr57600 ngay sau open, bỏ HUPCL, đổi115200, kiểm lại
115200/8N1/raw/no flow rồi mới trả port và ghi metadata. Nếu bước đầu/final không
khớp thì không có receipt setup này.09 Hand opened667.593007698, transition
667.595047184, ready667.595317409 (host monotonic seconds); đây là timestamps host,
không phải MCU tick. Không có bypass hay lần reopen trong helper này.

Final kernel/pyserial settings09 giống Held-source04:115200/8N1, raw, no flow,
DTR/RTS requestedfalse. **Điều đó không đo actual wire baud hoặc CP210x decoder
state**, cũng không chứng minh cấu hình/ownership suốt RX, vì receipt chỉ lúc mở.

## 3. So sánh raw, không chỉ terminal display

| Session / role | Raw bytes | Non-text | Kết quả quan sát |
|---|---:|---:|---|
| F-0109 Hand |27592|16996|Chỉ8 byte00/0c/70/7c/80/8c/f0/fc;0CONTROL_INPUT; corruption vẫn có~5.209s sau open |
| F-0109 Bridge |11907|2479|Bad chỉ trong hai chunk đầu (~0.030s sau open), rồi có boot/app text đọc được |
| Held-source01 Hand |16208|10395|Cùng8-value alphabet, không readable calibration, vượt5s |
| Held-source01 Bridge |15951|9266|Cùng8-value alphabet, không readable logs |
| RF5 VM-OFF03 Hand/Bridge |13518/14642|8759/8741|Cùng dạng8-value; initializer lịch sử chưa có baud-edge metadata |
| Held-source04 Hand/Bridge |55922/4994|0/0|Cùng opener baud-edge hiện tại; fresh Neutral/actual ACK và scoped hardware PASS đã đóng |
| F-0106 Hand/Bridge |48045/5211|0/0|Serial/admission đã tốt; campaign ABORT do host target expectation khác |
| F-0107 Hand/Bridge |33120/5420|0/32|Bridge có32NUL đầu; Hand đọc được. Admission PASS; campaign sau đó lỗi prompt |
| Successful diagnostic Triple Hand |55464|0|Readable/calibration/ACK; opener115200 cũ không có edge metadata |

Thời gian ở bảng là relative theo từng open/firstRX của session, không trừ clocks
qua các ngày. Hand09 nhận20980byte trong giây đầu và vẫn có payload bad mỗi giây
sau, không chỉ một byte rác đầu. Repeated chunks/fragments có thật nhưng không đủ
chứng minh stale-only backlog, decoded live traffic hay một loại lỗi vật lý duy nhất.
Không hợp lý để quy tất cả là lỗi render console; bad bytes nằm trong raw file.

Năm retained RX diagnostic windows:4PASS,1INCOMPLETE; cửa sổ cuối cùng có bad byte
chỉ~0.021s từ firstRX, các PASS không có bad. Do đó dữ liệu cũ **không** chứng minh
cần tăng allowance5s để chấp nhận09. Không nới initialization hoặc post-admission
guard. Bảng đầy đủ nằm trong retained_rx_diagnostics.json.

## 4. DTR/RTS, reset, port ownership và giới hạn chứng cứ

Installed pyserial3.5/source được đọc, không mở port. Thứ tự là os.open→configure→
DTR→RTS; requestfalse trước open không thể bảo đảm không có electrical pulse từ
kernel/USB-UART khi mở. HUPCL-off không đo sự kiện dây EN/IO0. Driver request state
không phải waveform; một số EINVAL/ENOTTY ioctl errors được pyserial bỏ qua.
`exclusive=True` dùng advisory flock, không là proof loại trừ mọi non-cooperating
owner liên tục. Không có midstream fuser/process/termios hoặc electrical trace để
kết luận tiến trình khác đã đổi cấu hình hay reset. **Không coi các khả năng đó là
root cause và không tự disable ModemManager/driver.**

Retained by-path Hand0:4→ttyUSB0, Bridge0:2→ttyUSB1 nhất quán; diagnostic cũ nhận
CP210x10c4:ea60 với USB serial0001 trùng nhau. Không remap hoặc chọn board bằng
serial0001/tty number.09 không có readable Hand reset/calibration; boot fragments
của Bridge và repeated POWERON records ở session khác không chứng minh09 có bao
nhiêu reset hoặc nguyên nhân reset. Không có bằng chứng firmware panic/defect mới.
[Installed API review](evidence/M10_SYSTEM/serial_timebox_20261219_01/installed_api_review.json).

## 5. Verification và quyết định

Exact retained09/held01 raw replay vẫn bị policy hiện tại từ chối; successful04 raw
không lỗi.5 focused connection tests PASS (mock API/old failed raw/late corruption,
reset/stale guards). Không chạy lại full campaign mock; không có software repair
hoặc physical root-cause PASS được suy từ các tests này.

**Tạm hoãn F-01 để tiếp tục phần độc lập** là hợp lý: soát wiring/cơ khí, ảnh power
topology, continuity khi tất cả nguồn tắt, chuẩn bị rail/logic-power measurements
theo checklist/approval hiện có. Không cần F-01 PASS để sắp xếp dây hoặc đo kích
thước bánh. Mọi actual hardware operation vẫn operator-only và theo approval.

Không đóng F-01 recovery, XSTOP hoặc active loss/no-restart bằng lời ghi limitation.
**Không duyệt powered ground**, không bỏ STOP/authority/fault/communication guards
để demo qua serial issue. IWDG/CPU-hang vẫn deferred theo roadmap, không mở task đó.

## 6. Đề nghị operator tiếp theo — chỉ sau approval riêng

Một lượt **RX-only30s**,0MODE/START/UDP/SWD, không calibration/movement test:

1. VM ngắt, Hand thả/Neutral trên bàn, đóng monitor khác. Dùng đúng by-path và
   opener hiện tại, mở mỗi cổng một lần, không reset/reopen/baud sweep/flush.
2. Giữ raw/timestamps; quan sát settings **trên chính descriptor đang mở** lúc
   open và giữa đoạn bad, cùng process ownership chỉ đọc (tách own PID khỏi PID khác).
   Nếu cần đối chiếu EN/UART bằng analyzer thì phải được duyệt riêng; không suy
   mức EN từ biến dtr. Không chạy `stty -F`/console thứ hai có thể gây thêm open.
3. Tự đóng đúng30s, giữ exit/settings/raw kể cả lỗi; review trước bước sau. Không
   chuyển diagnostic thành official readiness PASS hoặc chạy F-01 ngay vì đọc sạch.

Đây là đề nghị phạm vi, **chưa có approval/execution hay launcher mới**. Nó bổ sung
đúng bằng chứng đang thiếu thay vì thêm full F-01 campaign. Nếu chưa muốn diagnostic,
tiếp tục lắp ráp nguồn-tắt; F-01 giữ PENDING/BLOCKED và ground không được admit.
