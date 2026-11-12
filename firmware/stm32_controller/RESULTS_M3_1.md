# M3.1 — Kết quả tích hợp và safe boot

Ngày: **12/11/2026 (Asia/Bangkok)**. Nền repo:
`0ef07cbd39dc4dea34a5beb0c86efc55c005ebbc`; thay đổi M3.1 chưa commit.

Baseline board build/flash/LED PA5 đã được **người dùng** xác nhận. Các số
dưới đây là kết quả build/static analysis/host tests Codex thực chạy, không
phải log chạy firmware M3.1 trên board.

## Build thực tế

- CubeIDE 2.2.0 tại `/opt/st/stm32cubeide_2.2.0`.
- ARM GCC: `GNU Tools for STM32 14.3.rel1.20251027-0700`, GCC 14.3.1 20250623.
- MCU xác nhận từ `.ioc`: STM32F407VET6, LQFP100.
- CubeF4 1.28.3 từ `.ioc`; HAL 1.8.5 từ version macros source đã commit.
- Giữ Cortex-M4, FPv4-SP-D16/hard ABI, Debug `-O0 -g3`, Release `-Os`.

Lệnh baseline (trước tích hợp):

```sh
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration /tmp/wheelchair-m31.2NMCPY/configuration \
  -data /tmp/wheelchair-m31.2NMCPY/workspace \
  -import /home/kietnt/Projects/graduation-thesis-wheelchair/firmware/stm32_controller \
  -build STM32_GPIO_Register/Debug
```

Lệnh M3.1:

```sh
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration /tmp/wheelchair-m31.2NMCPY/configuration \
  -data /tmp/wheelchair-m31.2NMCPY/integrated-workspace \
  -import /home/kietnt/Projects/graduation-thesis-wheelchair/firmware/stm32_controller \
  -build 'STM32_GPIO_Register/.*'
```

Baseline và build M3.1 đều exit **0**; Debug và Release M3.1 báo
`Build Finished. 0 errors, 0 warnings.`. Headless đã regenerate build files
từ dự án hiện có; không dùng Makefile baseline còn đường dẫn linker cũ.
Lần launcher đầu không truyền `-configuration` đã exit 15 do configuration
mặc định không cho ghi; chạy với thư mục `/tmp` như trên đã giải quyết.

Mỗi cấu hình có **28 object, trong đó 7 Shared object**, không trùng entry
trong `objects.list`. Build log xác nhận 7 source trỏ trực tiếp vào
`firmware/common/`; không có bản copy, duplicate symbol hoặc thay đổi API M1/M2.
Các API chưa dùng được linker GC loại khỏi ELF; không coi đó là runtime test.

SHA-256 của ELF đã build, để phân biệt với baseline:

```text
50b90faaf4400075e22d1613fff9a801d4e6e6df4474dac1ca5815c0468eba1c  Debug/STM32_GPIO_Register.elf
be6c833f371f5e6214563204e68f5de95076b4d924bacca51c28c6ea30fa1ee3  Release/STM32_GPIO_Register.elf
```

## Host test thực chạy

| Lệnh | Kết quả |
| --- | --- |
| `make -C tests/protocol test` | `RESULT: 17 tests passed, 0 failed, 1344177 checks` |
| `make -C tests/control test` | `RESULT: 24 tests passed, 0 failed, 19108 checks` |
| `make -C tests/stm32_app test` | `RESULT: 5 tests passed, 0 failed, 140281 checks` |
| `make -C tests/stm32_app sanitize` | `RESULT: 5 tests passed, 0 failed, 140281 checks` |

Không có ASan/UBSan diagnostic trong test app. Test kiểm init tường minh,
seed vô hiệu/fault, 10.000 step không cấp quyền, tick wrap/frozen và init lại.
Không có kiểm timing thực, MMIO hoặc LED thật trong host runner.

## Bộ nhớ và stack từ binary/compiler

`arm-none-eabi-size` thực tế, đơn vị byte:

| Binary | text | data | bss |
| --- | ---: | ---: | ---: |
| Baseline Debug | 4948 | 12 | 1572 |
| M3.1 Debug | 8188 | 12 | 3680 |
| M3.1 Release | 5184 | 12 | 3680 |

Debug tăng text 3240 B và bss 2108 B. `control_context` có size 2032 B;
`g_stm32_app_status` 56 B trên target. Cột bss từ `size` tính cả vùng NOBITS
dự trữ heap/stack của linker; linker vẫn giữ heap 512 B, stack 1024 B.
`_end=0x20000870`, `_estack=0x20020000`; không dùng CCM trong lớp app.

`-fstack-usage` thực tế (frame riêng, không phải tổng call chain):

| Hàm | Debug | Release |
| --- | ---: | ---: |
| main | 16 | 32 |
| stm32_app_init | 80 | 32 |
| stm32_app_step | 16 | 8 |
| sf_init | 2064 | 32 |
| mock_motor_init | 1072 | 24 |
| mock_motor_apply | 24 | 24 |
| sf_reset (không gọi/bị GC khỏi ELF) | 3128 | 1096 |

Đường init Debug `main → stm32_app_init → sf_init → mock_motor_init →
mock_motor_apply` cộng 3256 B, chưa gồm ISR/exception hoặc helper libc. Mức
stack linker 1024 B là minimum reservation, không giới hạn cứng ở 1024 B.
Khoảng SRAM khả dụng còn lớn nhưng **chưa đo stack watermark/maximum thực**.
M3.1 không dùng heap; phải đánh giá lại stack/heap/IRQ trước full runtime,
không suy ra từ build rằng stack cho mọi đường M2 đã được chứng minh.

## Kiểm thay đổi phần cứng và tính độc lập

- So sánh byte sau khi bỏ nội dung USER CODE cho thấy phần Cube-generated
  `main.c` giữ nguyên; clock/init không thay đổi, CRLF được giữ.
- `.ioc`, linker FLASH/RAM, startup, HAL config/driver, MSP/IRQ, debug config,
  `firmware/common/` và `PROJECT_STATUS.md` không đổi so với HEAD.
- Hai `HAL_Delay(500)` trong bài thử PA5 được thay bằng tick nonblocking,
  giữ cấu hình PA5 và chu kỳ 500 ms/mức. Không thêm GPIO khác.
- App mới chỉ ghi RAM và gọi M2; không có HAL/LL/MMIO, UART, RNG, timer/PWM,
  encoder hoặc driver output access. Không thêm enable clock/peripheral motor.
  Đây là kiểm tra source/build; chưa có trace thanh ghi trên board.
- Thay đổi env-hash tự sinh của IDE được trả về nguyên trạng; không giữ cấu
  hình môi trường máy audit trong repo.
- `main.c` giữ CRLF của baseline. Kiểm whitespace bằng
  `git -c core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol diff --check`.

## Tệp tạo/sửa

Sửa:

```text
firmware/stm32_controller/.project
firmware/stm32_controller/.cproject
firmware/stm32_controller/Core/Src/main.c
```

Tạo:

```text
firmware/stm32_controller/Core/Inc/stm32_app.h
firmware/stm32_controller/Core/Src/stm32_app.c
firmware/stm32_controller/README_M3_1.md
firmware/stm32_controller/RESULTS_M3_1.md
tests/stm32_app/Makefile
tests/stm32_app/test_stm32_app.c
```

Log cục bộ được ignore tại [build/m3_1/](build/m3_1/): `baseline-build.log`,
`target-build.log`, `m1-host.log`, `m2-host.log`, `app-host.log`,
`app-sanitizer.log`. ELF/map/objects/stack reports nằm trong Debug/Release.

## Mức xác minh và phần còn lại

| Mức | Trạng thái |
| --- | --- |
| Code tích hợp | Đã viết |
| Build/link target Debug/Release | PASS thực chạy |
| Host regression / safe-boot tests | PASS thực chạy |
| Flash M3.1 | **Không thực hiện** |
| Safe boot, LED, SWD observation M3.1 trên board | **Chưa xác minh** |
| UART/RNG/timebase protocol/full scheduler | **Chưa triển khai** |
| Motor/encoder hoặc an toàn vật lý | **Chưa kiểm** |

Không có incompatibility bắt buộc sửa M1/M2 được phát hiện khi compile/link.
RNG/transport chưa có; intentional `SF_NOT_READY / SAFE_RNG / epoch=0` giữ
unarmed. Hướng dẫn người dùng build/flash/quan sát safe boot, lưu ý stack và
debug snapshot ở [README_M3_1.md](README_M3_1.md). Không flash, commit hoặc push.
