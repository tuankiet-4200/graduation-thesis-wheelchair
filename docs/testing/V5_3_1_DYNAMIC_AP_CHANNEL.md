# V5.3.1 — Dynamic AP channel, ESP-NOW observation + UDP

01/12/2026, feature/demo-runtime, base98042ed, ESP32 / ESP-IDF5.4.1.
UART_FORWARD=0, STM32_AUTH=NOT_IMPLEMENTED, NO-MOTOR. Không flash bởi Codex.

## Checkpoint hardware — cập nhật 02/12/2026

**BASIC RF COEXISTENCE HARDWARE PASS** và **HAND POWER-DISCONNECT /
OBSERVATION RECOVERY HARDWARE PASS**, theo kết quả người dùng xác nhận trong
yêu cầu ngày 02/12/2026. Hai board đã build, flash và thử V5.3.1 thực tế.
Codex chỉ ghi nhận bằng chứng này, không chạy lại board/monitor/UDP trong phiên
đóng checkpoint. Không có raw serial capture, thời lượng chính xác hoặc hash
ELF của lượt hardware được cung cấp; không tự dựng lại các dữ liệu đó.

| Thiết lập đã xác nhận | Giá trị |
|---|---|
| Hand STA MAC | `38:18:2B:2E:E9:D4` |
| Bridge STA MAC | `38:3E:51:CB:11:DC` |
| AP chung | `FPT Telecom` |
| BSSID quan sát | `20:BE:B4:46:11:59` |
| Channel STA thực tế, cả hai board | 4 |
| Hand ESP-NOW peer channel | 0, theo channel hiện tại của STA |
| Bridge UDP | port 8765 |
| Isolation | `UART_FORWARD=0`, không chuyển lệnh tới STM32 |

Không hardcode channel 4 hoặc 7 vào ESP-NOW peer trong profile này. Channel 4
là số đo của lượt thử, không phải cấu hình bắt buộc. Không lưu mật khẩu Wi-Fi.

### A–C. Alignment, Hand RX và đồng tồn tại UDP

- Hand và Bridge cùng kết nối AP và hoạt động trên channel 4.
- Bridge nhận observation ESP-NOW thật từ Hand; `accepted` tăng, có trạng thái
  `NEUTRAL`, `status=3`. Đây là observation, không phải lệnh điều khiển motor.
- Trong cùng khoảng thử, UDP `rx/reply` tăng **48/48 → 80/80** và ESP-NOW
  `accepted` tăng **1723 → 1852**. UDP bad packets = 0; send errors = 0.
- **Năm phiên PC UDP inhibited-probe PASS** theo xác nhận người dùng.
  Không suy diễn delta UDP 32/32 thành số gói của toàn bộ năm phiên vì không
  có cửa sổ counter/raw capture đồng bộ cho từng phiên.
- `UART_FORWARD=0` trong lượt thử.

Kết luận: Bridge nhận ESP-NOW observation đồng thời xử lý PC Wi-Fi UDP trên
hardware. **Basic coexistence PASS** không tương đương đạt toàn bộ tiêu chí RF
nghiêm ngặt ở phần kế hoạch bên dưới, không chứng minh ổn định dài hạn, chuyển
AP/channel khi reconnect, hoặc tích hợp STM32/motor.

### D. Rút nguồn USB Hand rồi cấp lại, Bridge giữ chạy

| Giai đoạn | Bằng chứng người dùng xác nhận |
|---|---|
| Trước rút Hand | `accepted` 5 → 30; `available=1`; `NEUTRAL` |
| Hand mất nguồn | `accepted` dừng ở 31; `seq=604` không đổi; `available=0`; Bridge tiếp tục chạy |
| Hand được cấp nguồn lại | `accepted` tăng trở lại từ 35; sequence khởi động lại trong session Hand mới rồi tăng; observation mới đưa `available` về 1 |
| Toàn bộ phép thử | `UART_FORWARD=0` |

Kết luận: **Hand power-disconnect / observation recovery hardware PASS**.
Đây là power-cycle riêng Hand, không phải thử router/AP mất mạng, Bridge reset,
khôi phục Grant/Epoch STM32, tự re-arm hoặc phục hồi chuyển động. Không đo chính
xác thời gian hết freshness hay latency khôi phục từ counter/log này.

### Giới hạn còn mở

- ESP-NOW `stale` tăng theo thời gian; `available` đôi lúc dao động 0/1 dù
  `accepted` vẫn tăng. Chưa xác định nguyên nhân, không sửa RF trong checkpoint.
- Chưa hardware-test ổn định dài hạn, AP/router disconnect/reconnect hoặc
  phone hotspot. Không mở thêm task RF để chặn bước chuẩn bị M6.1.
- Khi attach `idf_monitor --no-reset` từng thấy một đợt output lặp/trông sai
  định dạng. Lượt sau không dùng `--no-reset` không thấy lại triệu chứng.
  Đây là quan sát monitor/serial chưa giải quyết, **chưa xác nhận lỗi firmware**.
- START/KEEP vẫn `INHIBITED`; STOP vẫn `LOCAL_ONLY`. Chưa chứng minh STM32 cấp
  quyền chuyển động hoặc motor thật hoạt động qua V5.3.1.

Các kết quả host/build ngày 01/12 bên dưới là bằng chứng riêng, không được nâng
thành hardware PASS. Phiên đóng checkpoint 02/12 chỉ sửa tài liệu; không sửa RF.

## Hardware evidence ban đầu và mục tiêu — lịch sử 01/12/2026

User xác nhận Hand38:18:2B:2E:E9:D4 đã flash V5.3 channel7, MPU6050/calibration
PASS. Bridge38:3E:51:CB:11:DC đã init STA/observer/UDP, IP192.168.1.192, nhưng
router FPT Telecom chuyển sang channel4: ready1/accepted0 do khác channel.
V5.2 UDP hardware đã PASS8RX/8reply/0malformed. Đây là evidence user cung cấp,
không phải test V5.3.1 do Codex chạy. Tại ngày 01/12 V5.3.1 RF/hardware còn
NOT VERIFIED; checkpoint 02/12 ở trên thay thế trạng thái đó trong phạm vi đã nêu.

Mục tiêu: cả hai STA cùng AP2.4GHz, ESP-NOW peer channel0 theo driver/AP, không
cần đổi router hoặc rebuild chỉ để đổi channel. SSID giống nhau chưa bảo đảm
cùng AP trong mesh/multi-BSSID: đối chiếu BSSID/channel được log ở cả hai board.

## Thiết kế và isolation

- Component mới ap_sta: STA init, credentials tham số từ Kconfig, RAM storage,
  không erase NVS, không log SSID/password. Callback chỉ publish facts/generation;
  poll retry connect tối đa một lần/2s, không chờ block. GOT_IP mới cho online;
  driver cung cấp channel/BSSID. Không gọi esp_wifi_set_channel.
- Hand flag HAND_AP_STA_OBSERVATION chọn app_ap_observation +hand_ap_tx thay
  app_main cũ. Không khởi tạo Hand policy/Grant/ARM/REPORT/control authority.
  IMU/classifier/publication, observation schema/CRC/age/cadence giữ nguyên.
- hand_ap_tx dùng peer.channel=0, WIFI_IF_STA và configured Bridge MAC; tái sử
  dụng rl_tx core/ticket/buffer ownership. Một physical send đang xử lý; callback
  zero-wait tagged queue. Không đăng ký RX control/GRANT. Không application UDP/TCP
  trên Hand; DHCP/netif là phần STA bình thường.
- Mất Wi-Fi: không chuẩn bị/gửi observation mới, vẫn xử lý terminal callback
  cũ khi offline. Reconnect chỉ lấy publication hiện tại qua age gate; không giữ
  packet chuẩn bị, command, token hoặc authority để replay. Boot/seq observation
  tiếp tục; quality READY không phải movement authorization.
- Timeout50ms, callback sai/trùng/drop hoặc send API error giữ fault/HOLD; không
  clear ownership không chắc chắn khi reconnect. Cần restart Hand có kiểm soát
  nếu fault đã latch. Không đổi policy R3 hoặc giả định reconnect chữa mọi lỗi RF.
- Bridge flag BRIDGE_AP_STA_RECOVERY dùng ap_sta thay STA manager V5.2, cùng
  UDP/observer hiện có. Mỗi generation mới invalidate RF freshness/queued samples
  và UDP session, kể cả reconnect nhanh cùng channel. ESP-NOW không deinit/reinit
  tùy tiện. Source/destination MAC/channel/CRC/schema/age validation giữ nguyên.
- START/KEEP vẫn INHIBITED, STOP LOCAL_ONLY. Không STM32/UART/motor change; profile
  cũ mặc định không bật các flag mới, entry points/initialization vẫn giữ nguyên.

## Tạo profile riêng từ cấu hình đã xác minh

Trong task đã tạo build/v5_3_1_ap cho cả hai board; Hand và Bridge dùng cùng AP
credentials từ Bridge V5.3, đúng peer MAC. Không đổi working configs/images cũ.
Script sau tái tạo nếu destination chưa tồn tại; không overwrite cấu hình có sẵn.
Các working SDKCONFIG gốc phải tồn tại để giữ IMU/wiring/calibration settings.

```bash
cd ~/Projects/graduation-thesis-wheelchair
python3 - <<'PY'
from pathlib import Path
root=Path.cwd()
bridge=root/'firmware/esp32_bridge'
ap=dict(s.split('=',1) for s in (bridge/'build/v5_3_coexist/sdkconfig').read_text().splitlines()
        if s.startswith('CONFIG_BRIDGE_UDP_') and '=' in s)
assert ap['CONFIG_BRIDGE_UDP_SSID']!='""'
for module in ('esp32_hand','esp32_bridge'):
    app=root/'firmware'/module;dst=app/'build/v5_3_1_ap/sdkconfig'
    if dst.exists():
        print(module,'preserving existing AP profile');continue
    text=(app/'build/v5_3_coexist/sdkconfig').read_text()
    overlay=(app/'sdkconfig.v5_3_1_ap').read_text().splitlines()
    if module=='esp32_hand':
        for key in ('RF_OBSERVATION_ENABLED','HAND_MPU6050_ENABLED','HAND_GESTURE_ENABLED','HAND_GESTURE_MAPPING_VERIFIED'):
            assert f'CONFIG_{key}=y' in text,key
        overlay+=['CONFIG_HAND_AP_SSID='+ap['CONFIG_BRIDGE_UDP_SSID'],
                  'CONFIG_HAND_AP_PASSWORD='+ap['CONFIG_BRIDGE_UDP_PASSWORD'],
                  'CONFIG_RF_POLICY_PEER_MAC="38:3E:51:CB:11:DC"']
    else:
        overlay+=['CONFIG_BRIDGE_UDP_HAND_MAC="38:18:2B:2E:E9:D4"']
    keys=set()
    for line in overlay:
        if line.startswith('CONFIG_'):keys.add(line.split('=',1)[0])
        elif line.startswith('# CONFIG_') and line.endswith(' is not set'):keys.add(line[2:-11])
    lines=[s for s in text.splitlines() if s.split('=',1)[0] not in keys
           and not any(s=='# '+key+' is not set' for key in keys)]
    dst.parent.mkdir(parents=True,exist_ok=True);dst.write_text('\n'.join(lines+overlay)+'\n')
    print(module,'new ignored AP profile created')
PY
```

Credentials chỉ trong ignored build SDKCONFIG/generated header/binary. Không cat,
commit hoặc đưa vào shell history/log. Hai fragment commit không có credentials.
CONFIG_RF_POLICY_CHANNEL=7 có thể còn trong Hand copied SDKCONFIG nhưng KHÔNG được
dùng ở entry point mới; không cần thay nó theo AP. Old R3/V5.3 vẫn dùng fixed channel.

## Config Hand — terminal mới

```bash
cd ~/Projects/graduation-thesis-wheelchair
export IDF_PATH="$HOME/esp/esp-idf"
. "$IDF_PATH/export.sh"
HAND_APP="$PWD/firmware/esp32_hand"
HAND_BUILD="$HAND_APP/build/v5_3_1_ap"
idf.py -C "$HAND_APP" -B "$HAND_BUILD" \
  -DSDKCONFIG="$HAND_BUILD/sdkconfig" -DIDF_TARGET=esp32 menuconfig
```

HAND_AP_STA_OBSERVATION=y; HAND_AP_SSID/HAND_AP_PASSWORD là AP2.4GHz cùng Bridge;
RF_POLICY_PEER_MAC=38:3E:51:CB:11:DC. Giữ real IMU/gesture/mapping flags, bench OFF.
Không nhập password vào root sdkconfig tracked. Hand không cần UDP endpoint.

## Config Bridge — terminal mới

```bash
cd ~/Projects/graduation-thesis-wheelchair
export IDF_PATH="$HOME/esp/esp-idf"
. "$IDF_PATH/export.sh"
BRIDGE_APP="$PWD/firmware/esp32_bridge"
BRIDGE_BUILD="$BRIDGE_APP/build/v5_3_1_ap"
idf.py -C "$BRIDGE_APP" -B "$BRIDGE_BUILD" \
  -DSDKCONFIG="$BRIDGE_BUILD/sdkconfig" -DIDF_TARGET=esp32 menuconfig
```

BRIDGE_UDP_BRINGUP/BRIDGE_AP_STA_RECOVERY/BRIDGE_UDP_ESPNOW_RX=y;
BRIDGE_UDP_SSID/PASSWORD giống Hand; BRIDGE_UDP_HAND_MAC=38:18:2B:2E:E9:D4;
port8765; RF_POLICY/bench/observation isolation OFF. Không đổi router.

## Build cả hai — terminal mới

```bash
cd ~/Projects/graduation-thesis-wheelchair
export IDF_PATH="$HOME/esp/esp-idf"
. "$IDF_PATH/export.sh"
HAND_APP="$PWD/firmware/esp32_hand"
HAND_BUILD="$HAND_APP/build/v5_3_1_ap"
BRIDGE_APP="$PWD/firmware/esp32_bridge"
BRIDGE_BUILD="$BRIDGE_APP/build/v5_3_1_ap"
idf.py -C "$HAND_APP" -B "$HAND_BUILD" \
  -DSDKCONFIG="$HAND_BUILD/sdkconfig" -DIDF_TARGET=esp32 build
idf.py -C "$BRIDGE_APP" -B "$BRIDGE_BUILD" \
  -DSDKCONFIG="$BRIDGE_BUILD/sdkconfig" -DIDF_TARGET=esp32 build
```

## Xác định port — chỉ enumeration, chưa flash

```bash
cd ~/Projects/graduation-thesis-wheelchair
export IDF_PATH="$HOME/esp/esp-idf"
. "$IDF_PATH/export.sh"
python3 -m serial.tools.list_ports -v
python3 - <<'PY'
from pathlib import Path
for p in sorted(Path('/dev/serial/by-id').glob('*')):print(p,'->',p.resolve())
PY
```

Đối chiếu board/USB serial riêng từng chiếc, không đoán ttyUSB0. Hai STA MAC đã
được user xác nhận ở trên. Codex không mở monitor/read_mac hoặc reset board.

## Flash riêng Hand — chỉ sau explicit approval

```bash
cd ~/Projects/graduation-thesis-wheelchair
export IDF_PATH="$HOME/esp/esp-idf"
. "$IDF_PATH/export.sh"
HAND_APP="$PWD/firmware/esp32_hand"
HAND_BUILD="$HAND_APP/build/v5_3_1_ap"
HAND_PORT='/dev/serial/by-id/REPLACE_WITH_VERIFIED_HAND_PORT'
idf.py -C "$HAND_APP" -B "$HAND_BUILD" \
  -DSDKCONFIG="$HAND_BUILD/sdkconfig" -DIDF_TARGET=esp32 \
  -p "$HAND_PORT" -b 115200 flash
```

## Flash riêng Bridge — chỉ sau explicit approval

```bash
cd ~/Projects/graduation-thesis-wheelchair
export IDF_PATH="$HOME/esp/esp-idf"
. "$IDF_PATH/export.sh"
BRIDGE_APP="$PWD/firmware/esp32_bridge"
BRIDGE_BUILD="$BRIDGE_APP/build/v5_3_1_ap"
BRIDGE_PORT='/dev/serial/by-id/REPLACE_WITH_VERIFIED_BRIDGE_PORT'
idf.py -C "$BRIDGE_APP" -B "$BRIDGE_BUILD" \
  -DSDKCONFIG="$BRIDGE_BUILD/sdkconfig" -DIDF_TARGET=esp32 \
  -p "$BRIDGE_PORT" -b 115200 flash
```

Không STM32 UART/motor. Đưa Bridge lên trước Hand; khi Hand boot giữ glove ổn
định cho calibration hiện hữu, không đổi classifier. Đây là quy trình tái kiểm;
hardware PASS hiện tại có phạm vi giới hạn tại checkpoint 02/12 ở đầu tài liệu.

## Monitor Bridge — terminal mới

```bash
cd ~/Projects/graduation-thesis-wheelchair
export IDF_PATH="$HOME/esp/esp-idf"
. "$IDF_PATH/export.sh"
BRIDGE_APP="$PWD/firmware/esp32_bridge"
BRIDGE_BUILD="$BRIDGE_APP/build/v5_3_1_ap"
BRIDGE_PORT='/dev/serial/by-id/REPLACE_WITH_VERIFIED_BRIDGE_PORT'
idf.py -C "$BRIDGE_APP" -B "$BRIDGE_BUILD" \
  -DSDKCONFIG="$BRIDGE_BUILD/sdkconfig" -p "$BRIDGE_PORT" monitor --monitor-baud 115200
```

## Monitor Hand — terminal mới

```bash
cd ~/Projects/graduation-thesis-wheelchair
export IDF_PATH="$HOME/esp/esp-idf"
. "$IDF_PATH/export.sh"
HAND_APP="$PWD/firmware/esp32_hand"
HAND_BUILD="$HAND_APP/build/v5_3_1_ap"
HAND_PORT='/dev/serial/by-id/REPLACE_WITH_VERIFIED_HAND_PORT'
idf.py -C "$HAND_APP" -B "$HAND_BUILD" \
  -DSDKCONFIG="$HAND_BUILD/sdkconfig" -p "$HAND_PORT" monitor --monitor-baud 115200
```

Monitor mặc định reset lúc startup, chỉ chạy trong hardware phase được approval.
`--no-reset` có thể giữ counters/bỏ lỡ boot log, nhưng có quan sát serial chưa
giải quyết ở checkpoint trên; không coi attach này là mặc định đã xác minh.
Ctrl+] thoát.
Expected signatures, KHÔNG phải log đã đo:

```text
ap_sta: IP=... channel=4 generation=... BSSID=...
hand_ap: STA=38:18:2b:2e:e9:d4 peer=38:3e:51:cb:11:dc peer_channel=0 OBS_ONLY NO-MOTOR
hand_ap: online=1 channel=4 ... RF ready/fault=1/0 ... CONTROL=DISABLED
voice_udp: V5.3.1 AP generation recovery, AUTHORITY=INHIBITED
udp_obs: ready=1 channel=4 accepted/duplicate/stale=... available=1 ...
```

Channel có thể4/6/7/11 hoặc channel2.4GHz hợp lệ khác, không cố định4. Cả hai log
phải cùng BSSID/channel. Bridge banner V5.2 còn giữ ở inhibited entry point chung,
nhưng profile mới có thêm marker V5.3.1. ready chỉ init, accepted tăng mới là RX.
OBS_READY là quality của classifier, không phải quyền movement.

## 30-second coexistence +5UDP probes — terminal PC mới

```bash
cd ~/Projects/graduation-thesis-wheelchair
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$HOME/Projects/graduation-thesis-voice/tools/voice"
BRIDGE_IP=192.168.1.192 # thay bằng current IP trong Bridge log nếu DHCP đổi
sleep 10
for trial in 1 2 3 4 5; do
  python3 -B tests/voice_udp/probe.py --host "$BRIDGE_IP" --port 8765 --inhibited-test || break
  sleep 1
done
sleep 15
```

Capture cả hai serial logs xuyên suốt >=30s. PASS: Hand online/ready1/fault0;
Bridge accepted/seq tiếp tục tăng, fresh availability;5probes PASS; no spontaneous
reboot; RF malformed/duplicate/stale/reorder/bad metadata không tăng trong normal
window; UDP bad/send_errors không tăng; UART_FORWARD0 xuyên suốt. Nếu chỉ có
5probe và không reset: delta rx/reply40/40, reject25 là EXPECTED inhibition.
OPEN ACK/NOT_AUTHORIZED/INHIBITED; START/KEEP REJECT/REJECTED/INHIBITED;
CLOSE ACK/CLOSED/OK; STOP ACK/STOPPED/LOCAL_ONLY. Không execution/STM32 stop ACK.
Counter socket restarts không phải board reset count; giữ boot log để bắt reboot.

## Loss/recovery và hotspot — hardware phase riêng

- Với phone hotspot2.4GHz do user kiểm soát, tắt hotspot vài giây rồi bật lại;
  không cần router admin. Hoặc thực hiện Wi-Fi loss có kiểm soát trong setup test.
- Hand offline/ready0, không TX mới; Bridge mất IP thì UDP listener đóng/session
  invalidate và RF available0. Nếu chỉ Hand mất link, Bridge available hết hạn
  sau300ms logic, quan sát log1Hz không phải đo deadline chính xác.
- Reconnect: generation tăng, cả hai đọc channel/BSSID mới; không rebuild chỉ vì
  channel. Chỉ observation fresh tăng seq/accepted, không cached packet/authority.
  Dùng IP DHCP mới để chạy lại5probes với cùng block trên.
- FAIL nếu fault/reboot bất ngờ, accepted đứng, channel/BSSID lệch hoặc UDP status
  không inhibited. RF callback timeout/ownership fault vẫn HOLD qua reconnect;
  lưu logs, restart Hand có kiểm soát, không clear fault/force retry để có PASS.
- Thử phone hotspot ở chế độ2.4GHz/WPA2-compatible, PC và hai ESP cùng hotspot.
  Thay SSID/password của CẢ HAI bằng menuconfig blocks trên, build/flash lại;
  thay credentials cần build, thay channel của cùng network thì không. Hotspot
  5GHz-only, client isolation, WPA3-only hoặc nhiều AP cùng SSID có thể không phù
  hợp; kiểm BSSID/channel và khả năng PC reach Bridge. Không hứa mọi phone hỗ trợ.

## Rollback — user-operated sau approval, terminal mới

```bash
cd ~/Projects/graduation-thesis-wheelchair
export IDF_PATH="$HOME/esp/esp-idf"
. "$IDF_PATH/export.sh"
HAND_APP="$PWD/firmware/esp32_hand"
BRIDGE_APP="$PWD/firmware/esp32_bridge"
HAND_PORT='/dev/serial/by-id/REPLACE_WITH_VERIFIED_HAND_PORT'
BRIDGE_PORT='/dev/serial/by-id/REPLACE_WITH_VERIFIED_BRIDGE_PORT'
HAND_OLD="$HAND_APP/build/v5_3_coexist"
BRIDGE_OLD="$BRIDGE_APP/build/v5_3_coexist"
idf.py -C "$HAND_APP" -B "$HAND_OLD" -DSDKCONFIG="$HAND_OLD/sdkconfig" -p "$HAND_PORT" -b 115200 flash
idf.py -C "$BRIDGE_APP" -B "$BRIDGE_OLD" -DSDKCONFIG="$BRIDGE_OLD/sdkconfig" -p "$BRIDGE_PORT" -b 115200 flash
```

V5.3 rollback trở lại Hand fixed7; nếu AP hiện4 thì RF mismatch là expected,
UDP vẫn hoạt động. Để R3 standalone dùng HAND_OLD build/d4_2a_r3 và BRIDGE_OLD
build/d4_2a_r3_isolation (cả6, UART OFF, không UDP), với cùng lệnh/biến được định
nghĩa lại trong terminal mới. V5.2 Bridge rollback dùng build/v5_2_udp, không flag
BRIDGE_AP_STA_RECOVERY. Không sửa router, git reset/merge hoặc flash STM32.

## Software verification và giới hạn

Kết quả đã chạy từ actual repository, tất cả exit0:

| Verification | Kết quả |
|---|---|
| Hand AP/ownership trên4/6/7/11 | 28scenarios normal +28 ASan/UBSan/LSan PASS |
| Bridge STA động/observer trên4/6/7/11 | 213checks mỗi channel/run, normal +sanitizers PASS |
| Legacy Bridge STA mock6/7 | 163checks mỗi channel/run PASS |
| UDP codec C | 5575checks normal +sanitizers PASS |
| Python codec/CLI/probe ↔ C UDP loopback | 11/11 PASS |
| 12regression suites normal +ASan/UBSan | Tất cả PASS |
| Hand V5.3.1 /Bridge V5.3.1 | BUILD PASS, app0xc1820 /0xbd6d0 |
| Hand R3 /V5.3 copies | BUILD PASS, app0xbc2f0 /0xbc2f0 |
| Bridge V5.2 /V5.3 copies | BUILD PASS, app0xbd210 /0xbd230 |
| Bridge R3 production /isolation copies | BUILD PASS, app0xba5c0 /0xb3420 |
| ELF checks8images | PASS: new-profile isolation, old entry points retained |
| Original SDKCONFIG hashes /Voice Git | Unchanged /clean at16db48a |
| diff whitespace /terminal syntax | PASS |
| V5.3.1 hardware tại checkpoint software 01/12 | Khi đó chưa flash; trạng thái hiện tại xem checkpoint hardware 02/12 ở đầu tài liệu |

Regression builds dùng bản sao SDKCONFIG dưới build/v5_3_1_regression_* để giữ
nguyên working config và image cũ. Cả hai cấu hình mới có cùng AP credentials,
nhưng giá trị không được print/commit. Checkpoint chứa source/tests/docs, không
SDKCONFIG credential-bearing, logs hoặc binaries.

Hand tests: invalid credentials/MAC, strict STA peer channel0, no send offline,
control-packet rejection, stable buffer copy, terminal callback lúc offline,
reconnect/channel change không replay, LostIP, duplicate/wrong callback/overflow,
send error, timeout+late callback giữ HOLD và clock wrap. Bridge tests có rapid
same-channel reconnect giữa hai poll, queued-old observation bị invalidate.
12regression suites: bridge_isolation, protocol, hand, bridge, espnow,
observation_rf, gesture, mpu6050, control, demo_runtime, rx_commit, grant_link.
SDK BT Kconfig visible-if warning cũ vẫn còn; không nâng cấp SDK/dependency.

Installed ESP-IDF5.4.1 esp_now.h định nghĩa peer.channel0 dùng current STA/AP
channel. Host mocks kiểm đúng0 và callback/peer behavior ở4/6/7/11; đây chưa phải
bằng chứng on-air. Basic RF coexistence đã được user xác nhận ở checkpoint trên;
AP switching, phone hotspot và ổn định dài hạn vẫn chưa hardware-verified.

Logs ngoài Git: /tmp/v5_3_1_hand_host.log, /tmp/v5_3_1_bridge_host.log,
/tmp/v5_3_1_regression/*.log, /tmp/v5_3_1_*_build.log. Host commands dưới đây chỉ
SDK mocks/loopback, không phần cứng và không sửa Voice worktree:

```bash
cd ~/Projects/graduation-thesis-wheelchair
export IDF_PATH="$HOME/esp/esp-idf"
export VOICE_ROOT="$HOME/Projects/graduation-thesis-voice"
make -C tests/ap_coexist test sanitize
make -C tests/voice_udp test sanitize
```

Không có raw V5.3.1 hardware capture được cung cấp trong repo cho checkpoint này;
bằng chứng user-confirmed được ghi ở đầu tài liệu. Codex không flash/monitor/real
UDP. Chưa chứng minh worst-case RF timing, motor/control hoặc physical safety.
