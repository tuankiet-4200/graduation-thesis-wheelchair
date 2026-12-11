# B1 ICR hardware closeout — 11/12/2026

**FLASHED / WRITE VERIFIED / PARTIAL HARDWARE VERIFIED / B1 ACCEPTANCE FAIL.**
Đã dừng trước Hand functional trials vì TRANSPORT fault tái phát sau recovery.
VM motor ngắt vật lý theo operator; không cấp PWM/STBY, không powered test.
Không sửa firmware source, rebuild, candidate, retry K0, stage/commit/push.

A. Firmware identities / flash: đúng các artifact trong
[final_manifest_v2](evidence/B1_ICR/software/final_manifest_v2.json). Nhận diện bằng
MAC + USB by-path, ST-LINK serial, không dựa riêng ttyUSB.

| Board | Identity | App BIN bytes / SHA256 | Flash result |
|---|---|---|---|
| Hand | MAC38:18:2B:2E:E9:D4, USB port4 |769760 / `d4079e6ddd771a311ce04e60b36bebe9d74fad9582a4a5dbcff5455294b8dcca`|PASS, esptool write-data hash verified; boot ELF prefix `bf90991ed` matches|
| Bridge | MAC38:3E:51:CB:11:DC, USB port2 |756208 / `81a80a32925c6ba7549f2a28a065442f3e5ee8286914605306b9c546ab4e00ef`|PASS, esptool write-data hash verified; boot ELF prefix `0e27353fa` matches|
| STM32 | ST-LINK37FF71064E57343643E71443 |9824 / `2632ab35f2b46e12fdf0cfbb2afacdbeaba07b3b6c0acba1bf3c0f22fad9acba`|PASS, verified download + byte-identical BIN readback at0x08000000|

Mỗi board flash một lần; reset ROM/boot thuộc identity/flash đã được cho phép.
ESP không thực hiện full-flash readback; dùng write verification và boot identity.
Hai console mở một lần/board,115200,DTR/RTS false trước open, không intentional
reset trong capture. Không kết luận port-open không có tác động startup.
Esptool có crystal-estimation warning; ESP boot có4MB physical flash/2MB image
header warning. Giữ raw warning, không đổi setting hay chẩn đoán nguyên nhân từ đó.

B. Safe boot/output inhibit: snapshot đầu tick11973 IDLE, no authority/command,
không UART RX trước khi mở console. Toàn bộ60 snapshots giữ inhibit1, command0,
authorized0, starts0. GPIO PD2 mode output, ODR/IDR LOW; TIM4 clock OFF, PD12/13
input. Đây là quan sát register/live state, không phải đo waveform/điện áp ngoài,
physical STOP latency hay powered motor safety.

C. Communication: sau ổn định console, Hand calibration `cal=1`, Neutral/OK,
mapping VERIFIED. Boot IDs Bridge `c0351e60550726fd`, Hand `5906a4d8784e6909`
khớp tuple STM32. Cửa sổ baseline4693ms: accepted+233, seq+233, rx_bytes+13671,
rejected+0, UART/parser/overflow delta0. Mean accepted-update interval≈20.14ms
bằng firmware clock, không phải đo jitter/latency độc lập.35 UART notifications
đã có ở giai đoạn startup/console và latch TRANSPORT vẫn giữ; không quy nguyên
nhân electrical hoặc control-line cụ thể. Luồng ban đầu hoạt động, sau đó ngừng;
không đạt durable integration PASS.

D. FORWARD/BACKWARD/LEFT/RIGHT: **NOT RUN**. Chưa gửi hướng dẫn nhóm gesture khi
pre-functional snapshot phát hiện fault. Không có physical Hand press hoặc
logical movement START trong lượt này. GPIO27 mới có operator wiring confirmation
và disabled-state evidence; nhấn/nhả chức năng chưa hardware verified.

E. Dead-man/release-to-STOP/Neutral-to-STOP/STOP precedence: **NOT RUN on hardware**.
`stops=0`, `starts=0`; không chuyển kết quả host thành hardware PASS.

F. Timeout/reset/reconnect/held-at-boot/previous-session rejection: **NOT RUN** dưới
dạng safety trials độc lập. Các reset khi nhận diện/flash không là bài kiểm reset
khi RUNNING. Có session renewal trong handshake và recovery, nhưng không chứng
minh đầy đủ replay/reset/no-auto-resume của Hand. Không fault injection mới.

G. Fault/recovery và **đính chính K0**:

- Yêu cầu ban đầu: một K0 press/release, Hand nhả và glove Neutral. Operator
  sau đó xác nhận thực tế **hai lần bấm K0**, superseding báo cáo “một lần”.
  [Correction gốc](evidence/B1_ICR/hardware/session_20261211_01/operator_k0_correction.json)
  được lưu thêm; không ghi đè original report/raw snapshots.
- Tick144322: PE4 LOW, debounced button HELD, recoveries1, READY/fault0,
  session `16858809921280605035→16858809921280605036`.
- Tick145432: PE4 HIGH/button RELEASED. Tick145812: PE4 LOW/button HELD lần nữa,
  vẫn READY/fault0, recoveries1, cùng session; authorization/command/starts0.
  Raw samples phù hợp hai thao tác operator xác nhận. Timestamps là thời điểm
  sampling, không phải thời điểm cạnh chính xác.
- `recoveries=1` đếm recovery thành công, **không đếm số lần bấm vật lý**.
  Đã quan sát recovery và không tự START trong tình huống hai lần bấm này;
  không ghi PASS cho quy trình “đúng một lần bấm”.
- Sau đó accepted tiếp tục đến last_rx169346/seq1245. Trước functional, snapshot
  tick195728 đã FAULT/TRANSPORT, session `16858809921280605037`; last validated
  packet là **LINK_FAULT type5/source BRIDGE2**, Bridge ID đúng phiên.
  Parser timestamp cuối169363, không phải fault-trip timestamp được freeze.
- Snapshot cuối tick240608: accepted7114, rejected85, rx_bytes423458,
  uart_errors35, parser_errors0, overflow0, recoveries1, starts0/stops0,
  ring empty/rx_error0. Từ snapshot trước functional đến cuối counters RX giữ
  nguyên, xác nhận stream đã ngừng. Safe-off vẫn giữ.

Triệu chứng → TRANSPORT fault tái phát sau recovery, latest LINK_FAULT từ Bridge.
Kiểm tra → raw consoles, live tuple/state, delta UART/parser/ring và snapshots K0.
Kết quả → nhận frame LINK_FAULT, output OFF; không có lỗi UART STM32 mới.
Kết luận → B1 bị chặn; **chưa xác định điều kiện nào bên trong Bridge phát fault**.
Hai lần K0 là deviation đã ghi nhận, không phải root cause được chứng minh.
Fix → **không thực hiện** trong task HARDWARE-ONLY; không retry hoặc diagnostic mới.

H. Timing/limitations: period/timeout theo B1 software contract, không áp M9 Work
Budget/Atomic Closure. Max observed slice9≤64; không là WCET/watchdog proof.
60 HOTPLUG observations không halt/reset/write target; repeated runtime reads
được lưu cùng nhau. Publication counters có thể odd/thay đổi trong live reads;
không coi toàn struct/ISR counters là atomic snapshot. Có agreement giữa hai
runtime copies ở các snapshot then chốt; không có exact fault-edge/STOP timing.
Không đo physical motor stop hoặc powered acceptance.

I. Evidence/Git:
[evidence directory](evidence/B1_ICR/hardware/session_20261211_01/verification.json)
chứa actual argv/exit codes/timestamps, raw flash/readback, raw consoles,
ELF-derived layouts,60 snapshots, delta baseline, original/corrected operator
observations và reproduction scripts. Consoles đã đóng sau stop.
6,015 historical artifact/evidence files được kiểm lại,57 B1 artifact entries
trong các attempt records còn đúng hash; selected software manifests và68 live
source/config/test inputs nguyên vẹn. Nhánh `develop`, HEAD vẫn
`277d4c2808ea805b6dc410d36273b3fb15e14f79`, index trống; implementation vẫn chưa
commit, không push. PROJECT_STATUS cập nhật trạng thái; bản trước closeout đã copy.

J. **Verdict: FAIL / BLOCKED trước functional acceptance; không chuyển B2.**
MOTOR-STARTUP-01 vẫn OPEN, không đổi PI/cap/startup/motor/sensor/Voice.
**Đúng một bước tiếp theo:** operator/ChatGPT review evidence LINK_FAULT này trước
khi quyết định task sửa lỗi riêng. Không tiếp tục hardware trong lượt này.
