# V5.2 — Real Bridge STA/UDP bring-up, authority INHIBITED

Ngày 01/12/2026. Branch `feature/demo-runtime`, base `2c3b2dd`.
V5.1 PC checkpoint: `16db48ab75d24496ba17f5bcdaa3c67262192a66`.
Target thực trong project: **ESP32** (Bridge ESP32-CP2102-TypeC-D / ESP-32D),
ESP-IDF **v5.4.1**, existing FreeRTOS tick1000Hz. Không chọn GPIO mới.

[Protocol đầy đủ](../../docs/protocols/VOICE_UDP_V5_2.md).
Đây là mã firmware thật để bring-up Wi-Fi/UDP. Kết quả hiện có là host/build,
không phải đã flash hoặc chạy trên board.

## Source selection và isolation

`CONFIG_BRIDGE_UDP_BRINGUP` mặc định OFF, loại trừ RF_POLICY/bench và R3 isolation.
Profile chọn app_udp_bringup + bridge_wifi_sta + bridge_udp_observer +
voice_udp_protocol + voice_udp_listener. Không compile Bridge UART adapter,
Bridge control app hay boot-ID path vào entry point này. ELF đã kiểm tra không
có `br_*`, `bridge_uart_*`, `rl_*` hoặc `uart_driver_install`.

R3 production và R3 observation isolation vẫn chọn đúng source cũ; không sửa file
app/RF R3 hoặc fragment cấu hình cũ. CMake thêm dependency json ở mọi nhánh vì
ESP-IDF expand requirements trước khi CONFIG có giá trị; code json không được
link vào R3 nếu không dùng. Profile selector và hai build R3 được regression.
Không thay STM32, Hand, protocol UART, Grant/Epoch hoặc Safety FSM.

## Wi-Fi STA và RX-only ESP-NOW

- Credentials qua menuconfig vào **ignored build SDKCONFIG**, mặc định trống/HOLD;
  không hardcode, không log SSID/password, không tự erase NVS.
- NVS → netif → default event loop → default STA netif → Wi-Fi init, RAM storage,
  STA config/start, power save NONE. Không SoftAP, không ép channel.
- Event callbacks chỉ publish link/IP/generation và retry flag dưới mux ngắn.
  Main owner gọi connect với backoff2s, đọc IP/channel và log trạng thái.
- Disconnect/lost IP đóng UDP và invalidate session. GOT_IP mới mở lại listener;
  không replay START/KEEP, không authorization hoặc mode switch.
- UDP IPv4 port8765, configurable. Bounded JSON512 byte, nonblocking 4datagrams/tick,
  socket lỗi reset/backoff1s. Không heavy dependency mới; dùng json của SDK.
- Optional ESP-NOW observation RX cùng Wi-Fi instance, peer channel0. Nếu chưa có
  Hand MAC thì RF RX HOLD nhưng UDP vẫn được phép bring-up. Không gọi rl_init()
  vì adapter R3 cố định channel và sở hữu Wi-Fi init riêng.
- Callback không parse JSON/CRC hoặc log; queue overwrite zero-wait, main task
  tái sử dụng `go_receive/go_poll`. Control packet drop, không UART forwarding/TX.

AP quyết định channel. SDKCONFIG R3 Hand/Bridge hiện channel6. Để không sửa Hand,
dùng AP2.4GHz cố định6 và kiểm log channel thực. Không suy ra coexistence PASS từ
hai protocol đã init. Nếu AP khác6 cần thay AP hoặc task cấu hình Hand riêng.

## Build và cấu hình (không flash tự động)

Từ terminal Ubuntu. Dùng build mới, không ghi đè working SDKCONFIG R3:

```bash
. /home/kietnt/esp/esp-idf/export.sh
BRIDGE_ROOT=/home/kietnt/Projects/graduation-thesis-wheelchair/firmware/esp32_bridge
BRIDGE_BUILD="$BRIDGE_ROOT/build/v5_2_udp"
idf.py -C "$BRIDGE_ROOT" -B "$BRIDGE_BUILD" \
  -DSDKCONFIG="$BRIDGE_BUILD/sdkconfig" \
  '-DSDKCONFIG_DEFAULTS=sdkconfig.defaults;sdkconfig.v5_2_udp' \
  -DIDF_TARGET=esp32 menuconfig
```

Trong Wheelchair Bridge, xác nhận UDP bring-up ON; nhập SSID/password AP2.4GHz,
port8765 và actual Hand STA MAC nếu test observation. SSID tối đa32 byte;
password empty cho AP open hoặc8..63 byte cho WPA2 threshold. Không commit generated
SDKCONFIG hoặc đưa credentials vào shell history/report. Fragment defaults chỉ
áp dụng lúc tạo mới; không override SDKCONFIG đã tồn tại.

```bash
idf.py -C "$BRIDGE_ROOT" -B "$BRIDGE_BUILD" \
  -DSDKCONFIG="$BRIDGE_BUILD/sdkconfig" -DIDF_TARGET=esp32 build
```

Môi trường task không có `/dev/ttyUSB*`, `/dev/ttyACM*` hay serial-by-id; không
có AP credentials do user cung cấp. Codex không flash/reset/open monitor. Sau
approval flash riêng, user dùng đúng Bridge port đã xác nhận và build trên;
không dùng image `v5_2_udp_compile` vì đó là fixture SSID/MAC giả chỉ để compile.
Để STM32 UART disconnected và không motor trong bring-up. Không cần đổi pin.

## Serial identification và flash/monitor handoff

Chỉ liệt kê port, không mở thiết bị/reset/flash:

```bash
. /home/kietnt/esp/esp-idf/export.sh
python3 -m serial.tools.list_ports -v
python3 - <<'PYPORT'
from pathlib import Path
for path in sorted(Path('/dev/serial/by-id').glob('*')):
    print(path, '->', path.resolve())
PYPORT
```

Ở lượt checkpoint 01/12/2026, pyserial chỉ liệt kê32port ttyS0..ttyS31 với
desc/hwid n/a; không có ttyUSB*, ttyACM* hoặc serial-by-id trong môi trường
Codex. Không có port mang identity USB/ESP32 để gán làm Bridge.
Khi có board: cắm riêng Bridge đã được user xác nhận (ESP32-CP2102-TypeC-D), so
sánh danh sách trước/sau và đối chiếu USB serial/by-id. CP210x descriptor chỉ là
gợi ý loại USB-UART, không đủ phân biệt Hand/Bridge nếu cùng loại. Không mặc định
`/dev/ttyUSB0` là Bridge. Giữ Hand firmware/profile như hiện tại.

**Chỉ chạy các lệnh dưới sau explicit approval flash**, không phải bước tự động
của checkpoint. Điền actual port đã xác nhận; chưa có giá trị hợp lệ trong task:

```bash
. /home/kietnt/esp/esp-idf/export.sh
BRIDGE_ROOT=/home/kietnt/Projects/graduation-thesis-wheelchair/firmware/esp32_bridge
BRIDGE_BUILD="$BRIDGE_ROOT/build/v5_2_udp"
BRIDGE_PORT='/dev/serial/by-id/REPLACE_WITH_VERIFIED_BRIDGE'
test -c "$BRIDGE_PORT"
```

Trước flash, đã nhập Wi-Fi credentials cục bộ qua menuconfig và build đúng
V5.2 như phần trên. SDKCONFIG trong build/ bị Git ignore; fragment commit không
có SSID/password hoặc đường dẫn máy. Không dùng root sdkconfig đã tracked để
nhập secrets. Build mới từ sdkconfig.defaults +sdkconfig.v5_2_udp tái tạo được
profile trống/HOLD; không cần lấy SDKCONFIG cũ từ /tmp hay copy cấu hình R3.

```bash
idf.py -C "$BRIDGE_ROOT" -B "$BRIDGE_BUILD" \
  -DSDKCONFIG="$BRIDGE_BUILD/sdkconfig" -DIDF_TARGET=esp32 \
  -p "$BRIDGE_PORT" -b 115200 flash
idf.py -C "$BRIDGE_ROOT" -B "$BRIDGE_BUILD" \
  -DSDKCONFIG="$BRIDGE_BUILD/sdkconfig" -DIDF_TARGET=esp32 \
  -p "$BRIDGE_PORT" monitor --monitor-baud 115200 --no-reset
```

`--no-reset` là option có trong ESP-IDF5.4.1, tránh reset lúc monitor startup.
Flash vẫn là thao tác thay đổi firmware/reset board và cần approval riêng.
Thoát monitor bằng Ctrl+]. Nếu mở monitor sau boot, có thể bỏ lỡ GOT_IP log;
kiểm periodic `udp_obs channel=...` và IP từ AP DHCP lease theo actual Bridge
STA MAC. Nếu cần capture boot log/reset để xác nhận IP trong lượt hardware đã được
approval cho reset, mở lại monitor với reset mặc định (không --no-reset):

```bash
idf.py -C "$BRIDGE_ROOT" -B "$BRIDGE_BUILD" \
  -DSDKCONFIG="$BRIDGE_BUILD/sdkconfig" -DIDF_TARGET=esp32 \
  -p "$BRIDGE_PORT" monitor --monitor-baud 115200
```

Lệnh này tác động DTR/RTS/reset lúc startup; chưa chạy trong checkpoint.
Không đoán IP hoặc tự reset trước approval.

Expected log signatures (chưa phải hardware evidence):

```text
voice_udp: V5.2 INHIBITED UART=OFF STM32_AUTH=NOT_IMPLEMENTED NO-MOTOR
bridge_sta: IP=<DHCP IPv4> channel=<actual AP channel> generation=...
voice_udp: UDP IPv4 port=8765 ... authority always INHIBITED
```

Nếu credentials trống, firmware báo HOLD và không mở UDP. Nếu Hand đang dùng
channel6, AP cần fixed channel6 để kiểm coexistence mà không sửa Hand. PC và
Bridge phải reach được nhau trên AP/LAN, không client isolation chặn UDP.

## Ubuntu PC commands sau khi user xác nhận firmware đã flash

Đọc IP và channel từ log `bridge_sta`, kiểm `V5.2 INHIBITED UART=OFF`. Từ Voice repo:

```bash
cd /home/kietnt/Projects/graduation-thesis-voice
export PYTHONPATH=tools/voice
BRIDGE_IP='REPLACE_WITH_IP_FROM_BRIDGE_LOG'
python3 -m voice_control --text 'Forward.' --udp "$BRIDGE_IP:8765"
```

Nhập `/confirm 1` trong10s. Kết quả mong đợi: OPEN receipt
ACK/NOT_AUTHORIZED/INHIBITED, CLI ERROR/REJECTED; không START hay motion success.
Đây là expected inhibited behavior, không phải ASR/confirmation failure.

```bash
python3 -m voice_control --text 'Stop.' --udp "$BRIDGE_IP:8765"
```

Mong đợi STOPPED/LOCAL_ONLY, không cần confirmation; **không** STM32 STOP PASS.
Để kiểm START/KEEP schema trực tiếp, dùng explicit non-executing fixture:

```bash
PYTHONPATH=/home/kietnt/Projects/graduation-thesis-voice/tools/voice \
  python3 -B /home/kietnt/Projects/graduation-thesis-wheelchair/tests/voice_udp/probe.py \
  --host "$BRIDGE_IP" --port 8765 --inhibited-test
```

Probe dùng PC codec gốc, OPEN rồi4START dummy token/KEEP/CLOSE và STOP cuối;
chỉ chấp nhận inhibited/idle/no-token responses. Đây là fixture tự động, không
bằng chứng human confirmation. Các lệnh với board này **chưa chạy trong task**.

## Host verification đã thực chạy

Từ firmware repo:

```bash
make -C tests/voice_udp test sanitize
```

Đặt `IDF_PATH` và `VOICE_ROOT` nếu checkout/SDK ở vị trí khác. Host build dùng
cJSON source của SDK đang cài, không copy/vendor/download thư viện.

- Protocol C: kiểm5message,4movement payload, version/identity/source/schema,
  malformed/truncated/oversize, duplicate keys/numeric syntax, duplicate/ID reuse,
  watermark eviction, stale/expired/wrap clock, peer binding, reset/STOP/CLOSE,
  escaped ASCII và5000 bounded noise inputs. Không có UART/control implementation
  để link; mọi response idle/no-token.
- STA/ESP-NOW SDK mocks: actual C init/poll/callback với AP channel6→11,
  disconnect/lost IP/GOT_IP, nonblocking retry/backoff/error, observation valid,
  duplicate/CRC/stale, control drop và queued pre-disconnect invalidation.
- Python ↔ C thật qua UDP loopback: actual V5.1 codec, transport, CLI và probe;
  all5commands, wrong source/peer, errors,512/513byte, duplicate/stale, reconnect,
  listener restart và link reset. Không fake STM32 trong ca này.
- R3 regression:12suites normal +ASan/UBSan:
  bridge_isolation, protocol, hand, bridge, espnow, observation_rf, gesture,
  mpu6050, control, demo_runtime, rx_commit, grant_link.
- V5.1 regression:72/72 Python PASS trước checkpoint, Voice tree sạch sau commit.

Kết quả cuối (exit0):

| Verification | Kết quả |
|---|---|
| Protocol C normal +ASan/UBSan/LSan | 5575 checks PASS mỗi run |
| STA/ESP-NOW SDK mocks normal +sanitizers | 138 checks PASS mỗi run |
| Python V5.1 ↔ real C listener/CLI/probe | 11/11 tests PASS |
| Existing12host suites, normal +ASan/UBSan | Tất cả PASS |
| V5.2 default blank config/HOLD build | PASS, app0x51e80 |
| V5.2 full code fixture build | PASS, app0xbd130 |
| R3 production /isolation builds | PASS, app0xba5c0 /0xb3420 |
| ELF source-isolation check,4images | PASS |
| Flash /real Wi-Fi UDP /RF coexistence | NOT RUN /NOT VERIFIED |

Full code fixture nằm riêng `build/v5_2_udp_compile`, dùng SSID
`V52_BUILD_ONLY_NOT_REAL_AP` và MAC synthetic; không phải cấu hình để flash.
Default profile credential trống chỉ init HOLD; fixture build bảo đảm compiler
kiểm đầy đủ STA/ESP-NOW path. ELF fixture có esp_wifi_connect/esp_now_init/go_receive,
không br_*/bridge_uart_*/rl_*/uart_driver_install. Hai R3 ELF không có vudp_*/cJSON_*.
Chỉ còn BT Kconfig visible-if warning đã có trước. Không nâng cấp SDK/dependency.
`git diff --check` và local documentation links PASS.

File manifest V5.2:

- Sửa main/CMakeLists.txt và main/Kconfig.projbuild.
- Mới main/app_udp_bringup.c; main/bridge_wifi_sta.{c,h};
  main/bridge_udp_observer.{c,h}; main/voice_udp_protocol.{c,h};
  main/voice_udp_listener.{c,h}.
- Mới sdkconfig.v5_2_udp và README_V5_2.md trong Bridge project;
  docs/protocols/VOICE_UDP_V5_2.md.
- Mới tests/voice_udp/{Makefile,check_sources.cmake,host_server.c,idf_shim.h,
  test_protocol.c,test_idf.c,test_codec.py,probe.py}. build artifacts ignored.

Logs ngoài Git: `/tmp/v5_2_host.log`, `/tmp/v5_2_regression/*.log`,
`/tmp/v5_2_build.log`, `/tmp/v5_2_compile_build.log`,
`/tmp/v5_2_r3_production_build.log`, `/tmp/v5_2_r3_isolation_build.log`,
`/tmp/v5_2_symbols.log`.

Lượt checkpoint cùng ngày đã chạy lại `make -C tests/voice_udp test sanitize`
và12suites regression ở trên: tất cả exit0, vẫn5575/138checks và11Python tests.
Build mới `build/v5_2_checkpoint_clean` được sinh chỉ từ hai fragment defaults,
không copy ignored SDKCONFIG: PASS0x51e80. Build fixture/R3 production/isolation
lần lượt PASS0xbd130/0xba5c0/0xb3420. Không source behavior change ở lượt này;
chỉ bổ sung hướng dẫn hardware và xác minh checkpoint. Logs mới:
`/tmp/v5_2_checkpoint_host.log`, `/tmp/v5_2_checkpoint_regression/*.log`,
`/tmp/v5_2_checkpoint_build_{clean,fixture,r3,isolation}.log`,
`/tmp/v5_2_checkpoint_ports.log`. Không log/generated SDKCONFIG nào được commit.

## Hardware checklist và blockers

Chưa flash; chưa có Wi-Fi/UDP hardware PASS hoặc RF coexistence PASS. Cần user
cung cấp/cấu hình AP2.4GHz và Bridge port, rồi approval flash riêng. Sau đó:

1. Kiểm log STA IP/channel, không reboot loop; UDP port mở sau GOT_IP.
2. Chạy PC OPEN/fixture/STOP trên đúng IP; lưu responses, không motion success.
3. Với Hand đã ở channel AP, giữ từng pose và đối chiếu observation counters;
   chạy UDP đồng thời >=30s, kiểm RF available/seq/CRC/duplicate/stale và không reset.
4. Mất AP/IP/reconnect và listener reset: session cũ bị reject, không replay.
5. Kiểm UART disconnected/no-driver, không suy ra real STM32/motor safety từ host
   hoặc logging. Không tuyên bố đã đo RF latency hay physical stop timing.

Next task là hardware bring-up/coexistence có log. Sau đó review source binding,
UART adapter, physical HAND/OFF/VOICE và STM32 authorization riêng; không triển
khai Voice authority, Grant/Epoch changes hoặc motor control trong V5.2.
