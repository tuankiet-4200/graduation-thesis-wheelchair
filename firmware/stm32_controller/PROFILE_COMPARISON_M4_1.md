# M4.1 DEBUG 6 — So sánh compiler O0 / Os có kiểm soát

**BUILD/HOST VERIFIED; CHƯA FLASH, CHƯA ĐO HARDWARE BẢN MỚI.**

Mục đích: so sánh cùng source, cùng profiler DEBUG4 và cùng runtime0 tại16 MHz,
chỉ thay optimization. Giữ patch recovery-storm, Safety5 ms, fault latches,
Grant/Epoch, atomic commit và hard motor-output inhibit. Không sửa thuật toán.

Đầu vào hardware do người dùng xác nhận: Debug O0/profile1 có UT41753 cycles,
UART73120 cycles, IRQ0, first HELLO93 ms, first deadline95 ms/interval9 ms,
FE seen0/recovery enter seen0; baseline không ESP32 traffic PASS. Đây không phải
kết quả của ELF Os mới, và chưa đủ để kết luận tốc độ/độ an toàn của bản Os.

## 1. Cấu hình

Audit cấu hình ban đầu từ `.cproject` và Makefiles thực:

| Cấu hình | Compiler C | Defines | Debug info |
| --- | --- | --- | --- |
| Debug hiện có | O0 | DEBUG, profile1, mode0 theo header default | g3 |
| Release hiện có | Os | profile0/mode0 theo header default, không DEBUG | g0 |

Release gốc không phải đối chứng cùng instrumentation. Hai cấu hình mới đều
clone Debug trong **project STM32_GPIO_Register hiện có**, giữ DEBUG/g3; không
thay thế hoặc đổi hai cấu hình cũ:

| Cấu hình mới | Optimization C | Profile | Runtime mode | ELF |
| --- | --- | ---: | ---: | --- |
| Profile_O0 | `-O0` | 1 | 0 | `Profile_O0/STM32_GPIO_Register_Profile_O0.elf` |
| Profile_Os | `-Os` | 1 | 0 | `Profile_Os/STM32_GPIO_Register_Profile_Os.elf` |

Cả hai dùng explicit `STM32_UART_PROFILE=1`,
`STM32_UART_DIAGNOSTIC_MODE=0`, DEBUG, USE_HAL_DRIVER, STM32F407xx. Defines áp dụng
cho compiler C và startup assembler; C++ settings cũng được chuẩn bị tương tự,
nhưng project hiện không có C++ translation unit.

GNU11, Cortex-M4, Thumb, FPv4-SP-D16/hard-float, g3, section splitting, Wall,
stack-usage/cyclomatic reports, cùng includes/source entries/linked Shared.
Không LTO, không NDEBUG hoặc fast-math mới. Linker cùng
`STM32F407VETX_FLASH.ld`, nano/nosys, static, gc-sections; chỉ khác tên ELF/map.
Startup assembly là cùng source/flags, không có optimizer C áp dụng cho assembly.
Makefiles Debug/Release gốc đều dùng cùng flash script/nano/nosys/hard-float,
gc-sections/static và nhóm thư viện `-lc -lm`. CDT headless không ghi nhóm này
tường minh trong cặp Profile; hai link commands Profile khớp nhau và kiểm binary
O0 với Debug bên dưới xác nhận ảnh flash-load không đổi ở đối chứng.
MCU STM32F407VETx/LQFP100, USART2 PA2/PA3, AF7/115200/8N1, HSI16 MHz và các
priority/initialization hiện có được giữ nguyên.

## 2. Files thay đổi trong lượt DEBUG6

- `.cproject`: thêm Profile_O0 và Profile_Os, output riêng; giữ Debug/Release cũ.
- `.settings/language.settings.xml`: thêm language-provider entries cho hai config.
- `.gitignore`: bỏ qua hai thư mục build mới.
- `PROFILE_COMPARISON_M4_1.md`: cấu hình, evidence và quy trình đo này.

Không đổi Core, common, HAL, `.ioc`, `.project`, linker/startup, ESP32, tests hoặc
PROJECT_STATUS.md. Các file dirty/untracked của M4.1 trước lượt này được giữ lại.
Headless có ghi scanner/env metadata; đã kiểm và phục hồi đúng cấu hình chủ đích,
giữ nguyên nội dung hai cấu hình Debug/Release trước task. Không tạo project mới.

## 3. Build và kiểm ELF thực tế

Đã chạy từ repository root bằng CubeIDE2.2.0 / ARM GCC14.3.1:

```sh
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration /tmp/m4_1_debug6.in7tf1e1/configuration \
  -data /tmp/m4_1_debug6.in7tf1e1/workspace \
  -import /home/kietnt/Projects/graduation-thesis-wheelchair/firmware/stm32_controller \
  -cleanBuild 'STM32_GPIO_Register/Profile_O.*'
```

Cả hai compile/link **0 errors, 0 warnings**; không dùng lại object Debug/Release.
Mỗi config có38 C translation units và1 startup assembly. Audit actual command
lines xác nhận tất cả đều explicit profile1/mode0; commands C hai config chỉ
khác O0/Os. Source/object lists giống nhau, linker flags giống nhau. DWARF của
các C unit còn trong ELF cũng ghi đúng mức optimization và g3; linker GC có thể
loại whole unused units nên số C unit trong DWARF ít hơn số unit đã compile.

| Build thực | text | data | bss |
| --- | ---: | ---: | ---: |
| Profile_O0 | 55620 | 1048 | 8768 |
| Profile_Os | 32496 | 1048 | 8768 |

`g_uart_profile` có đúng một symbol D, size1032 B trong mỗi ELF. Đã trích `.data`
và kiểm initializer: version1, toàn bộ phần records còn lại bằng0. Đây là kiểm
**image ELF**, chưa phải quan sát RAM trên board. Ảnh flash-load binary của
Profile_O0 giống từng byte với Debug/profile1 hiện có, độc lập với debug metadata.
Build tag firmware vẫn `M3.3C_ATOMIC_INHIBIT_V1`; không dùng tag này để phân biệt
O0/Os. Dùng đường dẫn ELF và SHA256 dưới đây. Giảm text không phải phép đo speedup.

```text
Profile_O0  8cd60ae24ca4f3af7dc5aea21f6a2968f3d50193be05b3abbb5d96773a385922
Profile_Os  7ec058f8279566a47793b6f83af06f2d121d0c76ba38319224cc87b94a48a3bf
```

Build log, audit JSON, compile command database và host logs được giữ tại
`build/m4_1_debug6/` (ignored artifacts), xem
[audit.json](build/m4_1_debug6/audit.json) và
[target.log](build/m4_1_debug6/target.log).
Sau kiểm metadata/import, incremental build cũng PASS, ELF SHA không đổi.
Khi cần build lại bằng CLI, dùng workspace/configuration tạm riêng, tránh đồng
thời sửa cùng project trong CubeIDE. Không có flash command trong lệnh build.

## 4. Host regressions và sanitizer thực tế

Đã chạy từng lệnh sau, **mỗi suite exit0**:

```sh
make -B -C tests/protocol test sanitize 'CFLAGS=-std=c11 -Os -g3 -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror'
make -B -C tests/control test sanitize 'CFLAGS=-std=c11 -Os -g3 -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror'
make -B -C tests/stm32_app test sanitize 'CFLAGS=-std=c11 -Os -g3 -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror'
make -B -C tests/usart2 test sanitize 'CFLAGS=-std=c11 -Os -g3 -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror'
make -B -C tests/runtime test sanitize 'CFLAGS=-std=c11 -Os -g3 -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror'
make -B -C tests/grant_link test sanitize 'CFLAGS=-std=c11 -Os -g3 -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror'
make -B -C tests/rx_commit test sanitize 'CFLAGS=-std=c11 -Os -g3 -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror'
make -B -C tests/bridge test sanitize 'CFLAGS=-std=c11 -Os -g3 -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror'
make -B -C tests/uart_profile test sanitize 'CFLAGS=-std=c11 -Os -g3 -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror'
```

Force rebuild vì đổi host CFLAGS; không dựa vào executable cache O2 từ lượt cũ.
Host GCC15.2.0; normal effective Os. Sanitizer dùng SANFLAGS của harness với O1
ở cuối command (effective **O1**, không gọi là sanitizer Os), address+undefined,
fno-sanitize-recover=all; detect_leaks=0:halt_on_error=1,
UBSAN_OPTIONS=halt_on_error=1. Không ASan/UBSan report trong các ca đã chạy.

| Suite — mỗi normal và sanitizer | Actual PASS |
| --- | --- |
| M1 | 17 tests /1344177 checks |
| M2 | 24 /19108 |
| M3.1 app | 5 /150304 |
| USART2 | transport13/5784; binding5/2534; fault17/9733; negative/isolation6 PASS; runtime routing profile0 1/2635, profile1 1/2646 |
| Runtime | core14/51489; platform9 PASS; profile-deadline1/35 |
| Grant Link | 21 /52807 |
| Atomic RX | 27 /9484 |
| Bridge | core19/380; STM32 simulation3/28720 |
| Profiler | 8 /48 |

Host fake cycles không phải ARM WCET, không thực thi peripheral HAL trên board.
Không chạy ASan/UBSan trên bare-metal STM32. Build target thành công không đồng
nghĩa runtime Os đã hoạt động hoặc đáp ứng5 ms.

## 5. Nạp đúng ELF bằng STM32CubeIDE/ST-LINK — người dùng thực hiện

1. Refresh hoặc mở lại project trong CubeIDE để thấy hai config mới.
   Project → Build Configurations → Set Active → **Profile_Os**. Build Project;
   nếu từng thay flags thì Clean config này trước Build. Console phải có Os/g3,
   DEBUG, profile1, mode0 trên Core/Shared/HAL; không dùng Release gốc.
2. Trong Run → Debug Configurations → STM32 C/C++ Application, duplicate launch
   ST-LINK đang dùng thành `M4_1_Profile_Os`. Main: project STM32_GPIO_Register,
   C/C++ Application trỏ chính xác:
   `/home/kietnt/Projects/graduation-thesis-wheelchair/firmware/stm32_controller/Profile_Os/STM32_GPIO_Register_Profile_Os.elf`.
   Nếu launch có lựa chọn build configuration, chọn Profile_Os rõ ràng.
3. Giữ ST-LINK GDB server/SWD và reset settings đã được board xác nhận. Startup:
   kiểm mục load image/executable và symbols cùng trỏ ELF Os trên; không có image
   hoặc symbols Debug/Release cũ được load kèm. Không đổi clock hay pin để debug.
4. Kiểm hash ngay trước nạp:

   ```sh
   sha256sum firmware/stm32_controller/Profile_Os/STM32_GPIO_Register_Profile_Os.elf
   ```

   SHA phải khớp manifest của build đang dùng. Nếu vừa rebuild, lấy hash mới của
   chính ELF đó. Người dùng bấm Debug để download/verify flash; **Codex chưa làm**.
5. Đối chứng O0: dùng config/launch Profile_O0 và đường dẫn
   `Profile_O0/STM32_GPIO_Register_Profile_O0.elf`, cùng các lựa chọn khác.
   Không dựa vào basename hoặc build tag cũ để phân biệt hai image.
6. Optimization có thể làm local variables/stepping khó theo dõi; dùng globals
   volatile trong Expressions. Điều này không phải lý do tắt fault handling.

## 6. Quy trình hardware giống nhau cho cả hai cấu hình

Thực hiện ít nhất3 boot cho mỗi tổ hợp config × wiring; dùng cùng firmware ESP32,
nguồn/cáp/ST-LINK và cách quan sát. Giữ ESP32 đang chạy để Bridge boot ID không
đổi trong các lượt one-way nếu có thể; STM32 RNG seed mỗi boot có thể khác,
ghi seed/epoch thay vì giả lập hoặc ép seed cho giống nhau.

**A — baseline trước:** không ESP32 nối UART, PA2 nối PA3, không motor/driver.
Runtime mode0 không tự chạy bộ6 frame loopback; không ghi LB/FI command và không
chuyển mode1. Mục tiêu là RX có mức idle ổn định và cùng scheduler runtime.

**B — one-way:** tắt nguồn khi đổi dây, tháo PA2–PA3 jumper trước khi nối
ESP32 GPIO17 TX→PA3 RX, GND chung; PA2→GPIO16 vẫn tách. Không để hai TX cùng lái
PA3. Bật ESP32 ổn định trước, rồi reset STM32 cho mỗi lượt; không dùng ESP32 tắt
nguồn/PA3 thả nổi làm baseline sạch.

Mỗi lượt:

1. Full MCU reset chạy lại Reset_Handler/C startup/RAM init; không chỉ Terminate
   rồi attach vào MCU còn chạy. Có thể setup debugger ở main **trước HAL_Init**,
   kiểm image init version1 và first flags0; sau đó bỏ breakpoint/run-to-line,
   Resume và không halt/step trong cửa sổ đo. Làm giống nhau ở O0 và Os.
2. Chạy liên tục khoảng10 s theo stopwatch ngoài rồi halt **một lần**; ghi
   `runtime.tick_ms` thực tại capture để đối chiếu độ dài cửa sổ, không so raw
   counters từ các lượt dài khác nhau. Hạn chế live polling giống nhau; đóng
   peripheral view/DR watch. Không breakpoint tại HELLO, ISR, prepare/commit.
3. Lưu các Expressions dưới đây, ELF SHA/config/wiring, thứ tự cấp nguồn và
   Bridge boot ID. Không ghi0 vào counters hoặc sửa globals để chạy lại;
   reset MCU cho lượt kế tiếp.
4. Baseline kỳ vọng không errors/recoveries/HELLO, timing không fault; đây là
   expected, **chưa phải PASS của build mới**. One-way phải kiểm HELLO đến và
   output luôn safe; lấy số timing thật, không mặc định Os sẽ PASS.
5. Nếu deadline xuất hiện, giữ fault latch/epoch invalidation, ghi frozen data;
   không clear fault hay thay limit để hoàn thành phép đo. PA5 vẫn là LED baseline.

Expressions để copy/mở toàn struct:

```c
g_uart_profile.version
g_uart_profile.core_hz
g_uart_profile.first_hello
g_uart_profile.first_fe
g_uart_profile.first_recovery
g_uart_profile.first_deadline
g_uart_profile.irq
g_uart_profile.bank[g_uart_profile.last_index]
g_stm32_runtime_status.mode
g_stm32_runtime_status.runtime
g_stm32_runtime_status.work
g_stm32_runtime_status.first_deadline_work
g_usart2_status.counters
g_stm32_grant_status
g_stm32_app_status
```

Sau init, expected version1/core_hz16000000/runtime mode0. Bắt buộc motor_enabled0,
motor_output_inhibited1, left/right_setpoint0; không có quyền RUN. Epoch có thể
nonzero từ RNG trước fault; khi TIMEBASE fault phải invalid0 theo logic hiện có.
RX ready hoặc HELLO không có nghĩa peer/session đã sẵn sàng. Đường reverse đang
tách nên phép đo không chứng minh ESP32 nhận PROBE hoặc giao tiếp hai chiều.

Chỉ đọc frozen spans khi `first_deadline.valid=1` và previous_uart_valid1;
kiểm `first_hello.service_sequence` có trùng frozen uart.sequence không. Lưu
span_cycles, span_irq_cycles, span_calls, ut_path, outer và first-event seen/ms.
Live bank phải publish_seq chẵn; nếu halt ở seq lẻ, resume rồi lấy lại hoặc dùng
frozen record đã valid, không diễn giải bản publish dở.

## 7. So sánh và giới hạn phép đo

Thống kê chung cho mọi lượt, không phụ thuộc có fault hay không:
`work.max_uart_cycles`, `work.max_poll_cycles`, `runtime.max_safety_ms`,
missed_deadlines/time_faults, RX/HELLO/errors/recoveries, cùng cửa sổ thời gian.
Cycles/16000 ra ms CPU-active tại16 MHz; không phải wall clock độc lập. DWT halt
và ISR/SysTick/hook overhead vẫn là giới hạn của profiler như DEBUG4.

**Nếu Os không miss deadline:** first_deadline.valid0 là kết quả đúng. Profiler
hiện tại không giữ riêng profile HELLO đầu khi không có fault, và hai live banks
sẽ bị vòng idle ghi đè. Không lấy UT ở live bank sau10 s làm UT của HELLO đầu;
không so frozen HELLO O0 với một vòng idle Os. So max UART với max UART cùng
cửa sổ trước; UT/GL chỉ so khi có record thật đúng sequence. Muốn giữ thêm
first-HELLO-completed record cần một thay đổi diagnostic chung cho cả hai build
ở bước sau; lượt này giữ nguyên profiler đã review.

Không đặt watchpoint lên first_hello.seen để dừng giữa measured step. Nếu dùng
hardware watchpoint first_deadline.valid để lấy đúng frozen fault record, nó chỉ
dừng sau khi copy đã hoàn tất; runtime public status có thể chưa publish xong.
Đó là một quy trình phụ khác, không trộn với series10 s ở trên.

Os có thể giảm cả thời gian app lẫn overhead của chính profiler. Nếu timing tốt
hơn, đó là kết quả của toàn build được tối ưu, chưa tách chi phí thuật toán và
observer overhead. Không suy speedup từ text size hoặc host fake timing, không
coi test ngắn là ARM WCET/physical safety. Chưa đo stack watermark/IRQ worst-case.

Chưa flash/đo Os, chưa kết luận root cause cuối cùng hoặc hardware PASS. Không
commit/push, không sửa PROJECT_STATUS.md, không bắt đầu M4.2.
