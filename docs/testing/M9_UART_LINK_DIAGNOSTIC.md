# M9 — UART link diagnostic, V5 unchanged

11/12/2026 Asia/Bangkok. **Cấu hình UART và steady-state communication được
xác minh trong cửa sổ quan sát; framing error liên quan thời điểm boot/console
chưa có electrical root cause. Không functional authorization hoặc timing PASS.**

[Evidence session](evidence/M9_UART_DIAGNOSTIC/session_20261211_01/README.md),
[summary](evidence/M9_UART_DIAGNOSTIC/session_20261211_01/summary.json),
[timeline](evidence/M9_UART_DIAGNOSTIC/session_20261211_01/timeline.csv).

## A. Expected vs actual configuration

| Đường UART | Expected từ accepted build/source | Actual evidence |
|---|---|---|
| Hand USB console | UART0 TX1/RX3,1152008N1,no flow control |115200 đọc được boot/application logs; termios xác nhận8N1,no flow control|
| Bridge USB console | UART0 TX1/RX3,1152008N1,no flow control |115200 đọc được boot/application logs trong các powered captures; có các prefix/capture undecodable riêng được giữ raw|
| Bridge→STM32 | Bridge UART2 TX17/RX16,1152008N1,no flow control,`UART_SCLK_DEFAULT`=APB theo IDF5.4.1 ESP32 |Có parsed GRANT/RF/REPORT traffic; không đọc live ESP UART2 registers hoặc đo waveform/bit rate|
| STM32 USART2 | PA2 TX/PA3 RX,AF7,1152008N1,OVER16,no RTS/CTS,PCLK1 nominal16MHz |RCC CFGR0/HSI/AHB÷1/APB1÷1; BRR0x8B,CR1 0x202C/0x20AC,CR2 0,CR3 1; PA2/PA3 modeAF,AF7|

BRR139 cho nominal16MHz: baud≈115107.914, sai số−0.07994% so với115200. CR1
khác bit TXE interrupt tại các live samples, không khác word/parity/oversampling.
PLL đang bật nhưng không là SYSCLK. USART SR/DR **không đọc** để tránh side effect.
HSI/ESP absolute clock accuracy chưa đo độc lập; không suy waveform từ config.
STM32 PA3 dùng GPIO_NOPULL trong source: trạng thái RX khi Bridge TX chưa được
khởi tạo là một giả thuyết cần đo, không phải root cause đã chứng minh.

Console UART0 và communication UART2 là hai peripheral khác nhau; hai giá trị
115200 được kiểm riêng, không suy một cái từ cái kia. Host chỉ thử115200 vì
ngay baud này đã có log nhận dạng; không tiếp tục thử các baud khác. Không gửi
byte console hoặc đổi firmware baud/clock. Actual termios8N1,no RTS/CTS; DTR/RTS
false, HUPCL true tại probe. Chưa đo control-line transitions để quy reset cho host.

## B. Firmware identities, USB mapping và Hand state

STM32 powered readback30996 bytes tại0x08000000 **byte-identical** V5 BIN:
`c0a9654444fa925e8bdf9f8fb8fc7efae7d72bbaddd727ccacb36fdfe89be6ea`.
RAM tag `M9_RX32_SAFETY_CHECKPOINT_VM_OFF_V5`. Không flash, rebuild hoặc V6.

| Board | By-path USB | MAC live / boot ELF digest prefix |
|---|---|---|
| Hand |`pci-0000:00:14.0-usb-0:4:1.0-port0`|`38:18:2B:2E:E9:D4` / `927c1c338…`|
| Bridge |`pci-0000:00:14.0-usb-0:2:1.0-port0`|`38:3E:51:CB:11:DC` / `3fbcb8bbc…`|

TTY numbering đảo sau reconnect (Hand ttyUSB0→USB1, BridgeUSB1→USB0); by-path/MAC
vẫn đối chiếu được. Hai CP2102 serial0001 không đủ phân biệt bằng by-id. Full
accepted ELF/BIN/config hashes không đổi; ESP live digest chỉ prefix, không full
ESP flash readback. CPU160MHz,IDF5.4.1 và control profiles khớp boot logs.

Ban đầu Hand cal0/INVALID POSE: reference pitch−70.5°,roll96.4°,51samples.
Source MAX_POSE_DEG60 từ chối abs(reference_pitch)>60; terminal calibration
failure không tự retry. Hand adapter không cấp valid REPORT từ trạng thái này.
Do đó HELLO/GRANT vẫn tiến triển nhưng REPORT0 không đủ để kết luận UART mất
REPORT: trong trạng thái đã log, Hand chưa tạo REPORT hợp lệ.

Operator cho phép một nhóm cold-start/contact inspection/Neutral; trả lời “da
xong”, không báo phát hiện dây lỏng/đấu nhầm. Không suy đã tìm/sửa contact defect.
Trong lượt này SWD4MHz rồi1MHz báo no core ID dù probe đọc3.29V; operator sau đó
xác nhận **quên cắm nguồn STM32**. Sau hoàn tất nguồn logic, cùng SWD4MHz đọc lại
được và V5 readback khớp. Giữ nguyên failed attempts; không quy lỗi debug auth/
firmware/SWD design từ MCU chưa có nguồn.

Hand sau chuẩn bị cal1/NEUTRAL,51samples,0restarts; powered run reference khoảng
−2.6°/−0.2°,Hand input neutral1,physical RELEASED/presses0. Real REPORT staged
tiến triển xác nhận post-Grant input đủ điều kiện. Cửa sổ steady có41/42 classifier
records Neutral/cal1 và1 INVALID/DWELL rồi trở lại Neutral; không tuyên bố mọi
mẫu liên tục Neutral. Không nới calibration guard để đạt kết quả.

## C. Framing error và recovery evidence

HAL last error4=`HAL_UART_ERROR_FE` tại **STM32 USART2 RX**, chiều Bridge TX17→PA3.
`ut_error_isr()` tăng notification counter và latch RX_HW; recovery cause bit0
đếm RX_HW episodes. Cùng FE có thể đi qua RxCplt và ErrorCallback;50 notifications
không tự là50 lỗi vật lý độc lập. Không sửa cách đếm trong task này.

| Cửa sổ | Firmware duration | ΔHAL / Δrecovery | ΔREPORT / ΔGRANT completed |
|---|---:|---|---|
| Functional session trước |23782ms|50 / 25|0 / 1098|
| Pre-control quiet, chưa có valid calibration |91300ms|0 / 0|0 / 4336|
| Powered baseline→sau mở console/ESP boot |20410ms|50 / 25, đều RX_HW|706 / 923|
| Planned steady, giữ nguyên console mở |20385ms|**0 / 0**|**765 / 951**|
| Sau startup→final, cùng epoch |129625ms|**0 / 0**|**4963 / 6051**|
| Pre-close→sau đóng console |22450ms|0 / 0|839 / 1050|

Powered baseline tick109238 có HAL0/recovery0 trước khi mở captures; boot logs
Hand/Bridge xuất hiện ngay quanh opening, đến tick129648 có50/25 và epoch đổi.
Từ đó tới final tick259273 giữ50/25,epoch`7b6a9b8377b291aa`,REPORT9818/Grant12011.
Không có host reset command hoặc console TX byte; boot/reset transitions vẫn
được quan sát thực tế. Bridge pre-control có fault8/RF rồi SW_CPU_RESET: source
`app_main()` chủ động restart khi offline. Điều này không chứng minh nguyên nhân
của mọi lần Hand/Bridge boot hoặc quy được reset cho DTR/RTS/HUPCL.

Final RX_BACKLOG0,overflow0,recovery failures0,TIMEBASE0; backend inhibited1,
unarmed,permit0,setpoints0 ở cả9 valid snapshots. Safety HAL max5ms;
DWT max80523cycles≈5.0326875ms tại nominal16MHz,over-max6: **DWT OPEN**, không
timing PASS và không sửa historical V5 Test A FAIL. Không physical STOP latency
measurement; ACK/ARM/RUN và direction/STOP/reconnect verification không thực hiện.

## D. Đã loại trừ hoặc chưa có bằng chứng

- Không thấy mismatch trong accepted baud/8N1 configs; actual STM32 registers phù
  hợp. Không có bằng chứng phải đổi baud/clock/parity hoặc firmware.
- Wrong tty-number assumption được tránh bằng by-path/MAC; console không phải
  communication UART.115200 có thể decode đúng hai console hiện tại.
- Counter increase trước đây là thật, nhưng không phải lỗi liên tục mọi cửa sổ.
  Không gọi accumulated50/25 là active recovery khi các counter đứng yên.
- Không có repeated-BUSY/deadline/recovery-failure evidence để quy D2. Pre-control
  có1 CANCEL episode quanh peer/session transitions, không chứng minh D2 defect.
- RX_BACKLOG/overflow/TIMEBASE không giải thích FE trong các snapshots này.

## E. Root-cause assessment

**Chắc chắn cao:** Hand invalid POSE giải thích không có valid REPORT trước
đối chứng; nguồn logic STM32 thiếu giải thích failed SWD reads được operator xác
nhận. Sau correct Neutral/power, cùng firmware truyền REPORT hai chiều.

**Đã khoanh vùng, chưa chứng minh root cause điện:** FE increment nằm trong cửa
sổ có console opening/ESP boot và hết tăng khi steady. Leading hypothesis là
peer boot/USB-console lifecycle gây RX transient trước UART2 ổn định, có thể gồm
TX idle/high-Z/bias hoặc control-line reset. Không có waveform/pin measurements
để chọn cơ chế cụ thể. Power/contact/pose chuẩn bị cùng một nhóm nên không suy
contact reseating là nguyên nhân sửa FE. Console raw undecodable cũ không được
đổi nhãn thành baud mismatch đã xác nhận.

## F. Correction/next step

**Chưa có căn cứ sửa firmware, D2, baud, clock hoặc calibration threshold.**
Đề xuất đúng một task tiếp theo: functional V5 VM-OFF, mở/ổn định console và
calibration trước, chốt UART baseline khi peer đã ổn định rồi mới local ACK theo
authorization hiện hữu; giữ capture xuyên suốt, dừng nếu RX_HW/recovery tăng.
Không thực hiện task đó tại đây. Nếu startup/console transitions cần được bảo
đảm về điện, cần diagnostic riêng trước khi chọn bias/control-line correction.
Không powered motor acceptance; MOTOR-STARTUP-01/D2/DWT limitation OPEN.

## G. Evidence, preservation, Git

Lưu expected identities/config/source snapshots, live safe registers/decode,
termios/USB inventory, raw captures (kể cả undecodable), boot/POSE/Neutral logs,
actual commands, missing-power correction, counters/timestamps và scripts dùng.
Host probe attempt01 có lỗi JSON serialization sau capture115200; raw giữ riêng,
host-only fix metadata rồi capture lại. Không sửa firmware từ lỗi host logger.

Original/V2–V5/software/hardware/functional manifests PASS;205 source inputs,
2029 protected artifacts/configs và23 historical profiles nguyên trạng. Branch
`feature/demo-runtime`,HEAD `9cb448cf9207a9c22be73265051849882dacc8c2`,index trống;
working tree giữ các M9 changes đã có. Chỉ docs/evidence mới, không stage/commit/
push. Captures/processes đã đóng. Kết thúc diagnostic, không tự mở implementation.
