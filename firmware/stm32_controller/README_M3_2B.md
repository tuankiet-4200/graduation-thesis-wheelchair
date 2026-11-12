# M3.2B — USART2 adapter và loopback có kiểm soát

**Từ M3.3A:** dùng build `STM32_UART_DIAGNOSTIC_MODE=1` để chạy lại test UART
SAFE_RNG/epoch0. Image runtime mặc định chặn START loopback/FI. Hướng dẫn chuyển
build và kiểm trạng thái ở [README_M3_3A.md](README_M3_3A.md).

Mục tiêu: tích hợp UART IT có bộ đệm giới hạn và kiểm tra codec Revision 2 bằng
loopback PA2 → PA3. Chưa nối transport vào đường cấp quyền M2. `stm32_app.c`
giữ nguyên `FAULT_LATCHED / SAFE_RNG`, epoch 0, không grant, mock disabled.
Kết quả đã chạy và lệnh build nằm ở [RESULTS_M3_2B.md](RESULTS_M3_2B.md).

## Cấu hình và phạm vi

- Project hiện hữu `STM32_GPIO_Register`, STM32F407VETx, LQFP100; MCU thực tế
  STM32F407VET6 theo xác nhận người dùng. Linker FLASH 512 KB / SRAM 128 KB.
- HAL trong repository: 1.8.5, `USE_HAL_UART_REGISTER_CALLBACKS=0`, không DMA.
- USART2: PA2 TX, PA3 RX, AF7, asynchronous 115200–8N1, TX/RX, không flow control.
  Giữ IRQ priority **0/0** theo MSP/.ioc hiện hữu, HSI/SYSCLK/APB1 16 MHz.
- `.ioc`, `.cproject`, linked `Shared`, linker, startup, clock, MSP, SWD và PA5
  giữ nguyên. CubeIDE tự lấy ba file C mới dưới source entry `Core`; M1/M2 vẫn
  build từ linked folder `Shared`, không sao chép nguồn.
- `PROJECT_STATUS.md` và người dùng đã xác nhận M3.2B hardware loopback PASS.
  Không tự cập nhật file status.

**Cập nhật M3.2C:** Recovery đã được thu ngắn vùng PRIMASK; xem
[README_M3_2C.md](README_M3_2C.md)
cho contract hiện tại và fault tests. RESULTS_M3_2B giữ nguyên evidence lịch sử.

## API và ownership

| Lớp | Entry point / trách nhiệm |
| --- | --- |
| `uart_transport.h/.c` | Core không HAL: `ut_init`, `ut_send`, `ut_poll`, `ut_take_tx_event`, `ut_request_recovery`, `ut_snapshot`, `ut_rx_cut`, `ut_idle`, `ut_set_ingress` |
| ISR của core | `ut_rx_isr`, `ut_tx_tc_isr`, `ut_error_isr`, `ut_rx_arm_failed_isr`; chỉ được gọi từ một UART ISR tuần tự hoặc khi đã khóa IRQ |
| `stm32_uart2.h/.c` | Binding HAL riêng USART2, `stm32_uart2_init(&huart2)`, `stm32_uart2_step(now)`, RAM diagnostics và các weak callback overrides |
| IRQ hooks | `stm32_uart2_irq_begin/end` bao quanh `HAL_UART_IRQHandler(&huart2)` trong USER CODE |
| `usart2_loopback.h/.c` | Sáu fixture raw literal R2, điều khiển bằng debugger, chỉ nhận packet/event để đối chiếu |

Main là chủ duy nhất của parser M1, pending TX, loopback và M2. Không gọi API
main từ ISR hoặc đồng thời từ task khác. Callback packet chỉ tồn tại trong lần
gọi đó; bên nhận phải copy nếu muốn giữ. Parser mặc định chỉ nhận ingress
`PROTO_STM32_FROM_BRIDGE_UART`; CRC-16/IBM-3740, COBS, schema đều dùng M1 nguyên bản.

ISR RX dùng một byte HAL static, copy `{byte, HAL_GetTick()}` vào ring **256
entry**, rồi rearm `HAL_UART_Receive_IT(..., 1)`. ISR không decode, log hoặc gọi
FSM. Main lấy tối đa **128 byte/lượt**, mở khóa giữa các lần lấy; codec và
callback packet chạy ngoài critical section. RX ring có cursor 32 bit và
generation tăng khi cursor wrap hoặc recovery. Cạn generation thì offline.

Các trường dùng chung được bảo vệ bằng save PRIMASK → disable IRQ → DMB và
DMB → restore PRIMASK. UART ISR không tự preempt; main không thể ghi đè vùng
ISR đang dùng. Không dựa riêng vào `volatile`; không có allocation, chờ mutex,
UART blocking, DMA hoặc FreeRTOS. Adapter phải là **chủ duy nhất** của HAL TX,
RX, abort/init và callback USART2; không xen thêm HAL call từ module khác.

## TX START / TC / FAIL và callback muộn

- Hai buffer **37 byte**: một active, một pending. `ut_send` encode/copy ngay
  vào pending, trả ticket `{transfer_id, application_generation, epoch, seq}`.
  Full pending hoặc thiếu credit terminal event trả `UT_BUSY`, không replace
  ngầm. Caller phải xử lý; đây chưa phải policy slot STOP/HELLO của Bridge.
- `ut_poll` chụp clock ngay trước `HAL_UART_Transmit_IT` khi IRQ đang khóa.
  Chỉ `HAL_OK` tạo **START**; `HAL_BUSY` giữ pending và không tạo issued time.
  Pending tuổi **≥20 ms** bị FAIL với `started=false`, không retry.
- TXE chỉ chuyển byte vào DR. HAL hiện tại bật TCIE sau byte cuối, rồi
  `UART_EndTransmit_IT` gọi `HAL_UART_TxCpltCallback` khi TC thật. Chỉ callback
  đúng transfer ID, ACTIVE, không fault và tuổi **<10 ms** tạo **TC**. Main
  xử lý chậm sau TC vẫn dùng timestamp TC đã ghi, không tự tạo timeout giả.
- FAIL riêng cho lỗi start, stream error, cancel hoặc thiếu TC từ 10 ms.
  Có cờ `started` để phân biệt trước/sau start. FIFO event **4 entry**, credit
  giữ đủ chỗ terminal cho cả active/pending; đầy thì ngăn enqueue/start.
  Nếu invariant FIFO bị phá, latch lỗi event, không ghi đè dữ liệu.
- Buffer active bất biến tới TC đúng, hoặc port xác nhận quiescence. Timeout
  chỉ quarantine buffer, không giải phóng nó. Không gửi lại token đã fail.
  Transfer ID 64 bit không reset/tái sử dụng trong một boot; cạn ID thì offline.

**HAL callback không có token.** Binding chụp `hardware_tx_id` ở đầu mỗi UART
IRQ, chỉ chấp nhận TxCplt trong handler có hooks. Callback ngoài handler mang
ID 0 và bị bỏ; core cũng loại ID sai/cũ/terminal. Không thể nhận diện một
callback tùy ý bị bên ngoài gọi giả bên trong IRQ bằng token HAL không tồn tại.
Tính đúng phụ thuộc ownership độc quyền, IT không DMA, không callback deferred
và quiescence trước lần tái sử dụng tiếp theo.

Recovery ở main (contract đã cập nhật M3.2C): disable USART2 IRQ và hủy hardware
ID trong khóa ngắn → mở global IRQ → `HAL_UART_Abort_IT` →
đợi cờ AbortCplt qua các lượt poll nếu cần → reset **riêng USART2** bằng RCC →
clear NVIC pending → `HAL_UART_Init` dùng nguyên `huart2.Init`, UART IRQ vẫn tắt →
khóa ngắn để reset ring/parser và rearm RX, chỉ khi thành công mới bật UART IRQ.
HAL 1.8.5 không DMA gọi AbortCplt đồng bộ trước
khi Abort_IT trả về; không có busy-wait. Reset loại shift register/TC cũ trước
TX mới. Nếu abort không hoàn tất trong 10 ms hoặc init/rearm thất bại, offline,
buffer vẫn quarantine. Core có API retry rõ ràng; binding M3.2B chưa có UI retry
offline, dùng reset MCU sau khi ghi nhận lỗi. Chưa xác minh abort/reset trên board.

## RX lỗi, timestamp và điểm chốt dành cho M3.3

M1 loại malformed/CRC/schema/COBS/truncated/oversized và resync bằng delimiter
hoặc gap **≥10 ms**. Main dùng timestamp **tại callback RX**, không gán cùng
thời gian poll cho cả burst. Không expire partial theo clock hiện tại khi ring
còn byte hoặc SR/NVIC còn RX/lỗi/IRQ pending. Oversize giữ `discard_partial`
tới delimiter hoặc idle gap; parser discard rỗng sau gap không tự chặn gate.

ORE/FE/NE/PE, ring overflow, mất byte hay rearm lỗi latch fault, dừng rearm,
disable USART2 IRQ chống error storm và yêu cầu recovery ở main. Không publish
packet khi đã quan sát fault; recovery bỏ backlog và restart M1 từ discard. RxCplt
kiểm tra `huart.ErrorCode` **trước rearm**: Receive_IT sẽ xóa ErrorCode, làm mất
ORE nếu rearm sớm. `hal_errors` đếm thông báo callback, một lỗi vật lý có thể
được ghi cả từ RxCplt lẫn ErrorCallback. `last_hal_error` giữ bitmask gần nhất.

`ut_rx_cut()` snapshot `{generation,cursor,bytes_pending,parser_partial,
discard_partial,stream_fault}` dưới cùng khóa. `bytes_pending` gồm ring,
RXNE/error trong SR, NVIC pending và handler đang chạy; chỉ đọc SR, không lấy
DR khỏi HAL. `faults_latched` sticky qua recovery để không nhầm sửa peripheral
với ACK/phục hồi Safety. Không có motion permission nào được sinh từ cut này.

M3.3 còn phải nối TX events theo đúng token M2 **trước** xét REPORT/deadline,
đóng batch RX, prepare/validate rồi kiểm lại cursor/generation/hardware pending,
fault và clock ở một atomic gate ngắn ngay trước commit. Snapshot hiện tại và
callback packet không phải atomic commit; ISR có thể tới sau lần snapshot.
Không cấp grant/refresh timeout từ một slice còn backlog. Cần latch RX_BACKLOG
10 ms trong scheduler M3.3, đo loop ≤5 ms, duration critical section, IRQ/RX
timestamp jitter và xử lý STOP. Chưa triển khai scheduler hoặc RNG ở M3.2B.

## Kiểm tra PA2 → PA3 trên board — người dùng thực hiện

1. Ngắt nguồn trước khi nối dây. Đối chiếu header **PA2/PA3** trên đúng board;
   nối một jumper PA2 trực tiếp PA3. Không nối VCC vào hai chân. Rút ESP32,
   USB-UART hoặc nguồn phát UART khác khỏi PA2/PA3; giữ SWD và nguồn board
   theo baseline đã xác minh. Không cần nối GND ngoài cho hai chân cùng board.
2. Build **Debug** trong CubeIDE bằng cấu hình hiện hữu; người dùng tự flash
   `Debug/STM32_GPIO_Register.elf` qua cấu hình ST-LINK/SWD đang dùng. Không
   regenerate `.ioc`, không đổi clock/pin, không enable PWM/motor.
3. Reset, Resume tới main loop, Halt và thêm Expressions `g_stm32_app_status`,
   `g_usart2_status`, `g_usart2_loopback_command`. Halt khi đọc snapshot nhất
   quán; tránh breakpoint trong ISR hoặc đang chạy bài test.
4. Trước test: app state `SF_FAULT_LATCHED` (**5**), reason `SAFE_RNG` (**12**),
   epoch/reserved_grants/armed/motor_enabled/left/right = **0**. UART
   initialized/ready = **1**, offline = **0**, loopback_state = `LB_IDLE` (**0**),
   counters TX/RX/lỗi = **0** khi không có nguồn RX bên ngoài. PA5 vẫn nháy
   mỗi 500 ms. Quan sát PA5 là một kiểm tra board riêng, không suy ra từ host.
5. Khi đã Halt, ghi `g_usart2_loopback_command = 0x4C423232`, rồi **Resume
   liên tục khoảng 1 giây**, sau đó Halt. Không step qua từng byte; dừng CPU
   giữa frame có thể tạo ORE, gap hoặc timeout và làm bài test FAIL.
6. So sánh bảng dưới. Lưu ảnh/log Expressions, build/commit + working diff,
   wiring, expected/actual. Chỉ ghi hardware PASS nếu đủ bằng chứng thật.

| Expression sau reset sạch + một lượt test | Expected |
| --- | ---: |
| `g_usart2_loopback_command` | 0 (đã consume) |
| `g_usart2_status.loopback_state` | `LB_PASS` = 2 |
| `.loopback_error` | `LB_ERROR_NONE` = 0 |
| `.loopback_verified`, `.loopback_mask` | 6, `0x3F` |
| `.loopback_tx_start`, `.loopback_tx_tc` | 6, 6 |
| `.loopback_rx_bytes` | 173 |
| `.counters.tx_queued`, `.tx_start`, `.tx_tc` | mỗi trường 6 |
| `.counters.rx_bytes`, `.rx_packets` | 173, 6 |
| `.counters.rx_rejected`, `.rx_overflow`, `.rx_arm_errors` | mỗi trường 0 |
| `.counters.hal_errors`, `.tx_fail`, `.stale_callbacks` | mỗi trường 0 |
| `.counters.recoveries`, `.recovery_failures`, `.tx_event_overflow`, `.faults_latched` | mỗi trường 0 |
| `.ready`, `.offline`, `.rx_pending`, `.parser_partial`, `.parser_discard_partial`, `.tx_state` | 1, 0, 0, 0, 0, `UT_TX_IDLE` = 0 |
| App state/reason/epoch/armed/motor và hai setpoint | giữ nguyên safe như bước 4 |

Thứ tự fixture: HELLO (29 byte UART), GRANT RUN (30), REPORT FORWARD (31),
STOP_REQUEST (21), ARM_EDGE (31), neutral REPORT (31), tổng **173 byte**.
GRANT chỉ là fixture với `application_generation=0`. Khi loopback xử lý GRANT,
ingress tạm đổi để nhận chính frame phát; sau test trả về ingress STM32 bình
thường. Không gọi `sf_offer_grant`, `sf_tx_*`, `sf_receive_raw`, boot_complete,
ACK hoặc đường output. Có đủ RX khớp literal và TC mới tính một fixture đạt.
Timeout 100 ms/frame chỉ là giới hạn chẩn đoán test, không đổi TTL protocol.

Ca âm tùy chọn: tắt nguồn, tháo jumper rồi reset/test lại. TX TC vẫn có thể
thành công nhưng không có RX echo; expected `LB_FAIL=3`, error
`LB_ERROR_TIMEOUT=5`, verified=0 sau khoảng 100 ms, app vẫn safe. RX PA3 thả
nổi có thể tạo nhiễu; nếu có lỗi khác, ghi actual thay vì ép expected timeout.
Muốn hủy một lượt đang chạy, ghi `0x53544F50` rồi Resume: FAIL/CANCEL=7 và
recovery transport. Reset MCU để lấy counters sạch trước bài test tiếp theo.

Loopback không chứng minh liên lạc ESP32, ESP-NOW, cấp Grant/Epoch thật, Safety
runtime có ARM/RUN, motor hoặc encoder. Trước M3.3 phải xác minh timing và
recovery trên board, đánh giá stack watermark, IRQ priority 0 so với SysTick,
RNG/timebase và hoàn thiện atomic gate. Không có ngưỡng đo thực nào được suy ra
từ host simulation hoặc build.
