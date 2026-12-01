# V5.3 — ESP-NOW observation + Wi-Fi UDP, NO-MOTOR

01/12/2026, feature/demo-runtime, base V5.2 bf86d54, ESP32 / ESP-IDF5.4.1.
Không redesign, không STM32/Grant/Epoch/UART control hoặc đổi classifier/pins.

## User-confirmed hardware baseline

Đây là bằng chứng user cung cấp, không phải Codex chạy lại/thu raw capture.
V5.2 UDP HARDWARE PASS; V5.3 coexistence vẫn NOT VERIFIED.

| Board / test | Kết quả user xác nhận |
|---|---|
| Hand STA MAC | 38:18:2B:2E:E9:D4 |
| Bridge STA MAC / Hand peer | 38:3E:51:CB:11:DC |
| Hand boot log | ready local=38:18:2b:2e:e9:d4 peer=38:3e:51:cb:11:dc channel=6 |
| Hand MPU6050 | WHO_AM_I=0x68, đọc được sample |
| Gesture calibration/state | cal=0 / INVALID, calibration chưa PASS |
| Bridge AP / channel / IP | FPT Telecom /7 /192.168.1.192 |
| V5.2 UDP | port8765; probe PASS; rx/reply/bad/reject=8/8/0/5; send_errors=0 |
| Isolation / RF | UART_FORWARD=0; ready=0 do chưa cấu hình Hand MAC |

Hai MAC đã đối chiếu với peer trong ignored R3 SDKCONFIG cũ. IP là DHCP address
của lần đo, phải xác nhận lại trong current log. Không có password trong commit.

## Minimal change và actual firmware

- Mới [Hand overlay](../../firmware/esp32_hand/sdkconfig.v5_3_coexist): chỉ
  CONFIG_RF_POLICY_CHANNEL=7, không đổi R3 fragment/default6.
- tests/voice_udp/{Makefile,test_idf.c}: giữ mock AP6, thêm AP7; kiểm sai source
  MAC/destination MAC, length/channel; không nới validation.
- Bridge app_udp_bringup.c: append malformed/reorder/seq/state/status vào logger
  1Hz; không đổi callback, codec, authorization hoặc UART behavior.
- Tài liệu này: build, user-operated hardware run và rollback.

Hand channel/peer định nghĩa trong esp32_components/espnow_link/Kconfig:
CONFIG_RF_POLICY_CHANNEL và CONFIG_RF_POLICY_PEER_MAC. rl_init() trong
espnow_link.c set Wi-Fi channel và peer channel cùng giá trị. Hand main/app_main.c
vẫn hp_sample STOP/neutral; observation gửi qua slot RF rảnh sau control, theo
cadence hiện hữu >=200ms/attempt; không cần GRANT để gửi observation.

Bridge main/bridge_udp_observer.c dùng CONFIG_BRIDGE_UDP_HAND_MAC, kiểm source MAC,
local destination MAC và actual AP channel. Peer channel0 theo STA/AP. go_receive
vẫn kiểm CRC/schema/session/sequence/sample-age/queue-age. Control bị drop;
Bridge không app RF TX/GRANT/UART. START/KEEP INHIBITED; STOP LOCAL_ONLY.

## Config riêng, bảo toàn rollback

Trong task đã tạo Hand/Bridge build/v5_3_coexist/sdkconfig từ working R3/V5.2.
Hand chỉ đổi channel6→7; peer38:3E:51:CB:11:DC giữ nguyên. Bridge chỉ điền
HAND_MAC38:18:2B:2E:E9:D4, giữ AP credentials cục bộ. Không thay config gốc.
Script tái tạo từ verified configurations; nếu destination có sẵn thì giữ nguyên:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 - <<'PY'
from pathlib import Path
root=Path.cwd()
for module,base in [('esp32_hand','d4_2a_r3'),('esp32_bridge','v5_2_udp')]:
    app=root/'firmware'/module
    dst=app/'build/v5_3_coexist/sdkconfig'
    if dst.exists():
        print(module,'preserving existing V5.3 config'); continue
    text=(app/'build'/base/'sdkconfig').read_text()
    if module=='esp32_hand':
        for key in ('RF_POLICY_ENABLED','RF_OBSERVATION_ENABLED','HAND_MPU6050_ENABLED',
                    'HAND_GESTURE_ENABLED','HAND_GESTURE_MAPPING_VERIFIED'):
            assert f'CONFIG_{key}=y' in text,key
        overlay=[s for s in (app/'sdkconfig.v5_3_coexist').read_text().splitlines() if s.startswith('CONFIG_')]
        assert overlay==['CONFIG_RF_POLICY_CHANNEL=7']
        assert 'CONFIG_RF_POLICY_CHANNEL=6' in text
        assert 'CONFIG_RF_POLICY_PEER_MAC="38:3E:51:CB:11:DC"' in text
        text=text.replace('CONFIG_RF_POLICY_CHANNEL=6',overlay[0])
    else:
        assert 'CONFIG_BRIDGE_UDP_BRINGUP=y' in text and 'CONFIG_BRIDGE_UDP_ESPNOW_RX=y' in text
        lines=text.splitlines()
        assert sum(s.startswith('CONFIG_BRIDGE_UDP_HAND_MAC=') for s in lines)==1
        text='\n'.join('CONFIG_BRIDGE_UDP_HAND_MAC="38:18:2B:2E:E9:D4"'
                       if s.startswith('CONFIG_BRIDGE_UDP_HAND_MAC=') else s for s in lines)+'\n'
    dst.parent.mkdir(parents=True,exist_ok=True);dst.write_text(text)
    print(module,'new ignored V5.3 config created')
PY
```

Các working SDKCONFIG cũ phải tồn tại; không dựng lại wiring/calibration từ phỏng
đoán. SDKCONFIG_DEFAULTS không override một SDKCONFIG đã tồn tại. Bridge config
dưới build/ có password thật, được Git ignore; không cat/commit hoặc ghi vào logs.
Giữ old SDKCONFIG/ELF/BIN để rollback, không clean/reset/merge source.

## Build và review

```bash
. /home/kietnt/esp/esp-idf/export.sh
HAND_ROOT=/home/kietnt/Projects/graduation-thesis-wheelchair/firmware/esp32_hand
BRIDGE_ROOT=/home/kietnt/Projects/graduation-thesis-wheelchair/firmware/esp32_bridge
HAND_BUILD="$HAND_ROOT/build/v5_3_coexist"
BRIDGE_BUILD="$BRIDGE_ROOT/build/v5_3_coexist"
idf.py -C "$HAND_ROOT" -B "$HAND_BUILD" \
  -DSDKCONFIG="$HAND_BUILD/sdkconfig" -DIDF_TARGET=esp32 build
idf.py -C "$BRIDGE_ROOT" -B "$BRIDGE_BUILD" \
  -DSDKCONFIG="$BRIDGE_BUILD/sdkconfig" -DIDF_TARGET=esp32 build
```

Thay build bằng menuconfig với cùng arguments nếu cần review:
Hand policy/observation ON, bench OFF, channel7, peer=Bridge STA;
Bridge UDP_BRINGUP/ESPNOW_RX ON, HAND_MAC=Hand STA, port8765;
Bridge RF_POLICY/bench/isolation OFF. SSID/password nhập cục bộ cho AP hiện tại,
không dùng root sdkconfig tracked. Không sửa router hoặc Hand R3.

## Port và lấy MAC từ hardware

```bash
python3 -m serial.tools.list_ports -v
ls -l /dev/serial/by-id/
HAND_PORT='/dev/serial/by-id/REPLACE_WITH_VERIFIED_HAND_PORT'
BRIDGE_PORT='/dev/serial/by-id/REPLACE_WITH_VERIFIED_BRIDGE_PORT'
```

Không mặc định ttyUSB0 là board nào; cắm riêng từng board và đối chiếu by-id.
Trong môi trường Codex chưa thấy ttyUSB*/ttyACM*/serial-by-id nên không gán port.
Hand boot log có STA=... trước peer validation và ready local/peer/channel sau init.
Hai MAC đã được user xác nhận; nếu cần đối chiếu lại, esptool4.13.0 của SDK hỗ trợ:

```bash
python3 -m esptool --chip esp32 --port "$HAND_PORT" read_mac
python3 -m esptool --chip esp32 --port "$BRIDGE_PORT" read_mac
```

Lệnh không ghi flash nhưng ROM connect thường reset board: chỉ user chạy sau
approval reset/ROM access, Codex không chạy. Firmware không override base/interface
MAC; ESP-IDF ESP_MAC_WIFI_STA dùng base MAC, không lấy SoftAP/BT MAC làm peer.

## Flash riêng và khởi động bench

Chỉ user chạy sau approval flash/reset, không motor, không nối STM32 UART:

1. Flash Hand channel7 rồi giữ Hand tắt trong lúc đưa Bridge lên.
2. Flash Bridge có actual Hand MAC; kiểm associated AP7, UDP8765 và RF ready1.
3. Bật/restart Hand một lần sau Bridge, capture cả hai monitor. Giữ glove cố định
   khi calibration; không sửa classifier nếu vẫn cal0/INVALID. Bridge-first giảm
   nguy cơ gửi vào receiver chưa ready và vướng RF50ms timeout hiện hữu.

```bash
idf.py -C "$HAND_ROOT" -B "$HAND_BUILD" \
  -DSDKCONFIG="$HAND_BUILD/sdkconfig" -DIDF_TARGET=esp32 \
  -p "$HAND_PORT" -b 115200 flash
idf.py -C "$BRIDGE_ROOT" -B "$BRIDGE_BUILD" \
  -DSDKCONFIG="$BRIDGE_BUILD/sdkconfig" -DIDF_TARGET=esp32 \
  -p "$BRIDGE_PORT" -b 115200 flash
# Hai terminal riêng, Bridge trước Hand; monitor mặc định reset startup:
idf.py -C "$BRIDGE_ROOT" -B "$BRIDGE_BUILD" \
  -DSDKCONFIG="$BRIDGE_BUILD/sdkconfig" -p "$BRIDGE_PORT" monitor --monitor-baud 115200
idf.py -C "$HAND_ROOT" -B "$HAND_BUILD" \
  -DSDKCONFIG="$HAND_BUILD/sdkconfig" -p "$HAND_PORT" monitor --monitor-baud 115200
```

Thêm --no-reset nếu attach giữ uptime/counters (có thể bỏ lỡ boot log). Ctrl+] thoát.
Không reset tùy tiện trong cửa sổ đo; đánh dấu reset/reconnect chủ động. Giữ
boot log liên tục để nhận ra reboot; counter restarts ở voice_udp chỉ là socket
restart, không phải board reset counter.
Expected signatures sau flash, KHÔNG phải log V5.3 đã thu:

```text
rf_m42b: ready local=38:18:2b:2e:e9:d4 peer=38:3e:51:cb:11:dc channel=7
hand_m42b: ... NEUTRAL MOCK ONLY
bridge_sta: IP=<current DHCP IPv4> channel=7 ...
voice_udp: V5.2 INHIBITED UART=OFF STM32_AUTH=NOT_IMPLEMENTED NO-MOTOR
udp_obs: ready=1 channel=7 accepted/duplicate/stale=... available=1 ... malformed/reorder=... seq=... state=INVALID status=0
```

Banner V5.2 giữ nguyên vì reuse inhibited entry point. ready1 chỉ RF initialization;
accepted tăng mới chứng minh valid receipt. available1 nghĩa observation hợp lệ
còn fresh, KHÔNG gesture-ready/motion-ready. cal0/INVALID/status0 được truyền trung
thực; có thể kiểm transport nhưng chưa kết luận gesture labels PASS.

## Simultaneous run và PASS/FAIL

Cửa sổ normal >=30s: capture baseline hai board, quan sát RF10s, chạy5probe
(~5s), tiếp tục quan sát ít nhất15s. Giữ Hand truyền, PC cùng LAN:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
BRIDGE_IP=192.168.1.192 # chỉ dùng khi current Bridge log vẫn xác nhận IP này
export PYTHONPATH=/home/kietnt/Projects/graduation-thesis-voice/tools/voice
for trial in 1 2 3 4 5; do
  python3 -B tests/voice_udp/probe.py --host "$BRIDGE_IP" --port 8765 --inhibited-test || break
  sleep 1
done
```

Mỗi probe8datagrams: OPEN,4START,KEEP,CLOSE,STOP. OPEN phải ACK/NOT_AUTHORIZED/
INHIBITED; START/KEEP REJECT/REJECTED/INHIBITED; CLOSE ACK/CLOSED/OK;
STOP ACK/STOPPED/LOCAL_ONLY. Không có STM32 execution/stop acknowledgement.

| Phép thử | PASS cần evidence | FAIL / chưa xác minh |
|---|---|---|
| Baseline | Đúng hai MAC, Hand7/Bridge AP7, RF ready1 | khác channel, HOLD hoặc init failure |
| Đồng thời >=30s | accepted/seq tăng trong lúc5probe đều PASS, no spontaneous reboot/RF fault | accepted đứng, resets, RF50ms timeout/fault, UDP timeout |
| Normal counters | RF malformed/reorder/duplicate/stale và bad_peer/length/channel delta0; UDP bad/send_errors delta0 | counter tăng: lưu log và chẩn đoán, chưa gán clean PASS |
| UDP accounting | Nếu chỉ5probe, no reset: delta rx/reply40/40, reject25 là expected inhibition | thiếu reply, bad tăng, status khác inhibited |
| Isolation | UART_FORWARD0, stateIDLE/active0/no token; STOP LOCAL_ONLY; Hand neutral mock | AUTHORIZED/ACCEPTED/CONTINUING hoặc UART control/motion output |
| Hand silence riêng | accepted ngừng, available về0; logic300ms, chỉ quan sát log1Hz | availability không hết hạn khi không có packet mới |
| Hand restart riêng | boot/session mới được nhận, accepted tăng lại, không movement authority | không recover hoặc replay thành movement |

Silence/restart là phase riêng sau cửa sổ normal. Khi Hand tắt, UDP vẫn phải PASS.
Không yêu cầu accepted=Hand TX vì logs latest-only/windows không đồng bộ. Nếu
RF fault latch, giữ FIRST_TIMEOUT/log rồi restart có kiểm soát; không nới timeout
hoặc thêm auto retry để có PASS. Với cal0, chỉ kết luận transport coexistence PASS
khi đủ evidence; calibration/classification vẫn NOT PASS. Không suy ra physical safety.

## Rollback

Giữ đúng ROOT/PORT đã xác nhận, user flash sau approval; không git reset/rebase:

```bash
# Hand R3 channel6, config cũ không sửa:
idf.py -C "$HAND_ROOT" -B "$HAND_ROOT/build/d4_2a_r3" \
  -DSDKCONFIG="$HAND_ROOT/build/d4_2a_r3/sdkconfig" -p "$HAND_PORT" -b 115200 flash
# Bridge working V5.2 AP7, Hand MAC trống như baseline ready0:
idf.py -C "$BRIDGE_ROOT" -B "$BRIDGE_ROOT/build/v5_2_udp" \
  -DSDKCONFIG="$BRIDGE_ROOT/build/v5_2_udp/sdkconfig" -p "$BRIDGE_PORT" -b 115200 flash
# Hoặc R3 standalone observation channel6 (không UDP, UART=OFF):
idf.py -C "$BRIDGE_ROOT" -B "$BRIDGE_ROOT/build/d4_2a_r3_isolation" \
  -DSDKCONFIG="$BRIDGE_ROOT/build/d4_2a_r3_isolation/sdkconfig" -p "$BRIDGE_PORT" -b 115200 flash
```

Hand6 +Bridge V5.2 AP7 khôi phục baseline trước coexistence, không kỳ vọng RF liên
thông. R3 isolation6 mới nhận Hand6 nhưng không UDP. Không chọn R3 production/UART
cho bench STM32-disconnected. Production vẫn giữ source/config và build regression.
Rebuild V5.2 từ source mới chỉ có thêm logger fields; muốn byte-for-byte old image,
dùng artifact bf86d54 nếu đã lưu; không khẳng định task đã lưu bản image cũ.
Source checkpoint bf86d54 vẫn còn trong Git; không ghi đè nguồn để rollback.

## Software verification và giới hạn

Kết quả thực chạy từ repository, tất cả exit0:

| Verification | Kết quả |
|---|---|
| Protocol C, normal +ASan/UBSan/LSan | 5575 checks PASS mỗi run |
| STA/ESP-NOW mock AP6 và AP7, normal +sanitizers | 163 checks PASS mỗi channel/run |
| Python codec/CLI/probe ↔ C UDP loopback | 11/11 PASS |
| 12 regression suites, normal +ASan/UBSan | PASS |
| Hand V5.3 channel7 /Hand R3 channel6 | BUILD PASS, app0xbc2f0 /0xbc2f0 |
| Bridge V5.3 actual MAC /V5.2 | BUILD PASS, app0xbd230 /0xbd210 |
| Bridge R3 production /isolation | BUILD PASS, app0xba5c0 /0xb3420 |
| Original4SDKCONFIG SHA256 | Unchanged |
| New SDKCONFIG deltas | Hand chỉ channel; Bridge chỉ Hand MAC; cả hai ignored |
| V5.3 Bridge ELF | STA/ESP-NOW/UDP present; Bridge UART/control absent |
| diff whitespace /local doc links | PASS |
| V5.3 flash /hardware coexistence | NOT RUN /NOT VERIFIED |

Host command: `make -C tests/voice_udp test sanitize`. 12regression suites:
bridge_isolation, protocol, hand, bridge, espnow, observation_rf, gesture,
mpu6050, control, demo_runtime, rx_commit, grant_link; chạy test +sanitize.
ESP-IDF5.4.1/esp32 giữ SDK BT Kconfig visible-if warning đã có trước.
Không nâng SDK/dependency hoặc thay RF timeout. Logs ngoài Git:
/tmp/v5_3_host.log, /tmp/v5_3_regression/*.log, /tmp/v5_3_*_build.log.
Không flash/reset/monitor/read_mac hoặc gửi real UDP probe trong task.

V5.3 hardware capture chưa có; calibration cal0; RF50ms timeout và validation giữ
nguyên. AP có thể đổi channel làm fixed Hand7 lệch kênh; task không sửa router.
MAC allowlist/CRC không phải crypto. Không motor/encoder/control hay WCET claim.
