# M4.1 — Actual results và handoff

Ngày13/11/2026; base commit `6cfbb7853d759d3a848a147272db2a5ca01cf3a6`.
M4.1 source thêm mới, không đổi tracked file hiện hữu, M1/M2/M3.3C hoặc
PROJECT_STATUS.md. Người dùng đã chọn Bridge `ESP32-CP2102-TypeC-D`, module
ghi `ESP-32D`, USB Type-C; target dự kiến triển khai **esp32** đã chốt theo lựa
chọn này. Chưa có chip/flash/serial enumeration hoặc pinout carrier đo độc lập.

| Mức bằng chứng trong lượt này | Trạng thái |
| --- | --- |
| IMPLEMENTED | Portable Bridge core, ESP-IDF reference project/adapter, diagnostics, docs |
| HOST TESTED | Bridge19 ca + real STM32-source integration3 ca, normal và ASan/UBSan PASS |
| ESP32 TARGET BUILT | **NOT BUILT**: không có ESP-IDF/compiler trong môi trường đã kiểm |
| STM32 TARGET BUILT | Không chạy lại; không sửa STM32. M3.3C build report trước là evidence riêng |
| FLASHED | Không flash board nào |
| HARDWARE VERIFIED | Không đo M4.1 physical UART, entropy, TX complete, timing hoặc reset |

## 1. Environment/target audit thực

```text
IDF_PATH=<unset>
IDF_TOOLS_PATH=<unset>
ESP_IDF_VERSION=<unset>
command -v idf.py                  (không có)
command -v xtensa-esp32-elf-gcc     (không có)
command -v riscv32-esp-elf-gcc      (không có)
/home/kietnt/esp                   <absent>
/home/kietnt/.espressif            <absent>
serial by-id / ttyUSB / ttyACM     []
idf.py --version                  zsh:1: command not found: idf.py (exit127)
idf.py build                      zsh:1: command not found: idf.py (exit127)
docker image ls --format '{{.Repository}}:{{.Tag}}'
  permission denied while trying to connect to the docker API at unix:///var/run/docker.sock
gcc --version
  gcc (Ubuntu 15.2.0-16ubuntu1) 15.2.0
```

`idf.py build` được thử từ `firmware/esp32_bridge/`; không đến bước CMake hoặc
compiler. Đã tìm idf.py/export.sh trong /opt, Projects, Downloads và kiểm shell
startup files; chưa tìm SDK. Không cài SDK, pull image hoặc sửa quyền Docker.
Không suy Docker image list từ daemon không truy cập được.

SDK **tham chiếu đọc**, không phải installed SDK: ESP-IDF v5.4.1 official
ESP32 UART header/driver, UART LL interrupt enum, RNG docs. Guard compile hiện
chỉ cho target esp32/v5.4.1/tick1000 Hz. Chưa có ELF/hash/size/target warning
report để công bố. Nếu SDK người dùng khác, phải audit bản thực trước đổi guard.

GPIO16/U2RXD và GPIO17/U2TXD hợp lệ trên module reference WROOM-32D/32U theo
datasheet §2.2. Board/module wording người dùng chưa đủ để xác nhận tất cả
carrier connections hoặc loại trừ PSRAM. `sdkconfig.uart2-proposed` ghi UART2,
RX16,TX17 **PROPOSED**; base pins vẫn -1, BOARD_CONFIRMED=n. Không gọi đây là
pin/wiring hardware PASS. GPIO0/1/3, boot straps và console không bị gán lại.

## 2. Files thêm mới

19 file mới; không sửa file tracked hiện hữu:

```text
firmware/esp32_bridge/CMakeLists.txt
firmware/esp32_bridge/components/protocol/CMakeLists.txt
firmware/esp32_bridge/components/bridge_core/CMakeLists.txt
firmware/esp32_bridge/components/bridge_core/bridge_core.c
firmware/esp32_bridge/components/bridge_core/include/bridge_core.h
firmware/esp32_bridge/main/CMakeLists.txt
firmware/esp32_bridge/main/Kconfig.projbuild
firmware/esp32_bridge/main/app_main.c
firmware/esp32_bridge/main/bridge_boot_id.c
firmware/esp32_bridge/main/bridge_uart_idf.c
firmware/esp32_bridge/main/bridge_uart_idf.h
firmware/esp32_bridge/sdkconfig.defaults
firmware/esp32_bridge/sdkconfig.uart2-proposed
firmware/esp32_bridge/README_M4_1.md
firmware/esp32_bridge/RESULTS_M4_1.md
tests/bridge/Makefile
tests/bridge/README.md
tests/bridge/test_bridge.c
tests/bridge/test_link.c
```

Không copy M1 sources: ESP-IDF CMake và host Makefile build trực tiếp cùng M1.
Không thêm REPORT/STOP/Hand simulator vào production, không có Wi-Fi/ESP-NOW,
motor, grant/epoch authority riêng hoặc debug command mở motion.

## 3. Actual host commands/output

Từ repo root, đã chạy mỗi suite normal và sanitizer (exit0):

```sh
make -C tests/bridge test sanitize
make -C tests/protocol test sanitize
make -C tests/control test sanitize
make -C tests/stm32_app test sanitize
make -C tests/usart2 test sanitize
make -C tests/runtime test sanitize
make -C tests/grant_link test sanitize
make -C tests/rx_commit test sanitize
git diff --check
```

New runner flags: C11,-O2,-g,-Wall,-Wextra,-Wpedantic,-Wconversion,-Wshadow,
-Werror. Sanitizer thêm -O1,-fno-omit-frame-pointer,-fsanitize=address,undefined,
-fno-sanitize-recover=all, ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 và
UBSAN_OPTIONS=halt_on_error=1. Không sanitizer diagnostic trong tested cases.

| Suite | Actual PASS/FAIL | Checks mỗi normal/sanitizer |
| --- | --- | ---: |
| Bridge core | 19/0 | 380 |
| Bridge + actual STM32 code | 3/0 | 28720 |
| M1 | 17/0 | 1344177 |
| M2 | 24/0 | 19108 |
| M3.1 | 5/0 | 150304 |
| USART transport | 13/0 | 5784 |
| USART binding (fake HAL) | 5/0 | 2534 |
| USART runtime routing (fake HAL) | 1/0 | 2635 |
| USART faults | 17/0 | 9733 |
| USART five negative cases | 5/0 | 48/51/111/919/382 |
| UART/runtime isolation | 1/0 | 18 |
| Runtime core | 14/0 | 51489 |
| Runtime mode0 platform eight cases | 8/0 | 30/10/8/8/14/50/26/41 |
| Runtime diagnostic platform | 1/0 | 12 |
| Grant Link | 18/0 | 36873 |
| Atomic RX | 27/0 | 9484 |

New runner actual output, giống nhau ở normal/sanitizer:

```text
RESULT: 19 bridge tests passed, 0 failed, 380 checks
TRACE simulated link: HELLO=4 atomic=4 PROBE=15 START/TC=16/15 mask=36 output=0
PASS HELLO crosses parser/RC/atomic gate before real-code PROBE
TRACE pending hardware blocks offer even after HELLO classification; closed atomic cut required
PASS HELLO classification does not bypass atomic closure
TRACE injected bootID/epoch resets, disconnect/silence/reconnect: no Hand, no authority or re-arm
PASS both board resets and link loss remain inhibited
RESULT: 3 bridge/STM32 host scenarios passed, 0 failed, 28720 checks
```

Trace dùng boot ID/seed, clock và wire-delay3 ms giả. START16/TC15 ở cuối
snapshot có transfer đang active, không phải mismatch/failure. Không giả có
hardware entropy hoặc đo baud/latency từ trace. Bridge host integration chỉ
verify source path HELLO/PROBE và safe inhibit, chưa positive REPORT commit.

Logs local giữ ở `tests/bridge/build/evidence/` (ignored), source inventory/hash
audit và transcript cùng thư mục. Build artifacts không thuộc danh sách source.

## 4. Quyết định và semantics đã audit

- HELLO exact26 byte raw/29 byte UART vector Revision2; TX chỉ từ codec M1.
  Startup request, cadence100 ms, một active+pending coalesced, không burst.
- Driver FIFO accepted bytes ≠ local TX complete ≠ peer ACK. TX done chỉ sau
  API idle/TX_DONE; same UART chỉ có app writer. Stable active storage tới
  completion hoặc full reset. Partial/BUSY không retry frame từ đầu.
- Core RX256/budget128, driver RX512/event32, errors/quarantine/resync bounded.
  Counter `uart_errors/uart_overflows` do adapter; host br_fault không chứng
  minh actual peripheral errors. No-peer300 ms là diagnostic, không fault hay
  motion timeout. Queue HELLO coalesce khác stream overflow mất dữ liệu.
- Fatal overflow/error/uncertain TX: offline, discard pending, no further TX;
  driver close+full reset sau1 s, boot ID mới. `recovery_requested` ghi yêu cầu,
  không tự công bố recovery hardware PASS. Logs/counters bắt đầu lại theo boot.
- M2 đã có bootstrap đúng cho PROBE dưới mask36; không production STM32 change.
  Identity classification trước cut là hành vi hiện hữu; offer vẫn bị chặn
  tới atomic closure. Không sửa nó để tạo impression HELLO ACK (wire không có).
- Permanent motor inhibit giữ, UART ready/HELLO không clear TRANSPORT/GUARD,
  không Hand binding/neutral/armed freshness hoặc automatic re-arm.
- SAR ADC entropy source tạm thời là alternative chính thức cho RF entropy;
  đã disable trước ADC/I2S/RF users, không fallback yếu. Chưa đo health/entropy.

## 5. Hardware handoff và việc còn thiếu

Chưa có ESP-IDF build, actual serial, carrier schematic/header confirmation,
flash capacity/power-plan verification. **Không flash trước independent source
ZIP review và build thật.** [README_M4_1](README_M4_1.md) ghi exact build/flash/
monitor commands và staged A–E với expected/acceptance; các expected chưa đo.

Sau prerequisites: `idf.py set-target esp32`, dùng proposed UART2 profile,
menuconfig review rồi bật BOARD_CONFIRMED sau kiểm header, `idf.py build`.
Người dùng tự flash/monitor đúng by-id port. Tháo PA2–PA3 jumper; PA2→GPIO16,
PA3←GPIO17 và common GND chỉ sau xác nhận map. Logic3.3V; không nối power rails
khi chưa có verified plan, không motor. Giữ STM32 M3.3C runtime0.

STM32 Expressions mấu chốt:

```text
g_stm32_grant_status.rx_hello
g_stm32_grant_status.hello_seen
g_stm32_grant_status.bridge_id
g_stm32_grant_status.offers
g_stm32_grant_status.starts
g_stm32_grant_status.completions
g_stm32_grant_status.commit.attempts
g_stm32_grant_status.commit.accepted
g_stm32_grant_status.commit.rejected
g_stm32_grant_status.commit.reason
g_usart2_status.counters.hal_errors
g_usart2_status.counters.last_hal_error
g_usart2_status.counters.recoveries
g_usart2_status.counters.tx_start
g_usart2_status.counters.tx_tc
g_stm32_app_status.state
g_stm32_app_status.active_faults
g_stm32_app_status.motor_output_inhibited
g_stm32_app_status.motor_enabled
g_stm32_app_status.left_setpoint
g_stm32_app_status.right_setpoint
g_stm32_runtime_status.runtime.missed_deadlines
g_stm32_runtime_status.runtime.time_faults
```

Expected B: boot ID khớp, PROBE tăng, STM32 state5/mask36/inhibit1/output0;
không cần/muốn clear fault để pass. Stage A standalone, B paired UART, C Bridge
reset/new ID, D STM32 reset/new epoch, E disconnect/reconnect đều phải ghi actual
logs/counters/wiring/ELF-build context và timing faults; không live-refresh RNG.

Remaining: IDF adapter chưa compiled/tested (host suites không compile adapter),
exact byte timestamps chưa có, event queue saturation snapshot không chứng minh
mọi event-loss detection, true TX electrical completion và entropy chưa đo.
WCET/PRIMASK/IRQ/stack watermark và nguyên nhân7 ms STM32 vẫn mở. Chưa có
ESP-NOW/Hand/REPORT/ACK/re-arm hoặc motor tests. Dừng ở M4.1, không mở M4.2.
