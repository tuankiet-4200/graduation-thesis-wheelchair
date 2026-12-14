# M9.2 Voice UDPv2 — operator deployment và một phiên retest

**Đã thực hiện14/12: không chạy lại các lệnh dưới đây.** Bridge full readback và
source-loss gate đã scoped PASS; powered có hai bánh quay nhưng Monitor startup
fault440ms, chưa FORWARD18/STOP PASS. Xem
[fault review và proposal](B_LITE_M9_2_VOICE_SESSION_HARDWARE_REVIEW.md).
Giữ runbook làm provenance; chờ phê duyệt correction trước thay đổi/reset/flash/
trial mới. Header “chưa có kết quả” dưới đây là trạng thái tại lúc phát runbook.

**14/12/2026: operator đã duyệt triển khai/thử phần cứng thủ công. Chưa có kết quả
flash hoặc hardware PASS cho candidate này.** Codex không truy cập thiết bị.
Đọc/lưu toàn bộ file này trong IDE trước khi rời home Wi-Fi. Các block chạy riêng,
đúng thứ tự; không dán tất cả thành một script tự động.

Chỉ cập nhật **Bridge**. Giữ STM32 powered profile2 và Hand hiện có, không
rebuild/reflash hai board đó, không reset/K0/retry/tune motor. Một ca source-loss
VM ngắt vật lý cho contract mới, sau đó tối đa một FORWARD powered có điều kiện;
không lặp batch VM-OFF cũ. Motor A startup/MOTOR-STARTUP-01 vẫn OPEN.

| Bước | Wi-Fi laptop | Motor VM | Terminal/capture bắt buộc |
|---|---|---|---|
| 1. Flash Bridge | Home | Ngắt vật lý | B dùng lệnh flash; console serial cũ đóng; A chưa chạy |
| 2. Chuẩn bị | Home | Ngắt vật lý | B console mở/VOICE ACK; C setup; mở A cuối cùng |
| 3. Source-loss | wheelchair-b-lite | Ngắt vật lý | A capture đang chạy, B giữ mở, C chạy loss |
| 4. Idle + một pulse | wheelchair-b-lite | Chỉ bật sau gate đạt | Cùng A/B; C forward18, tay sẵn cutoff |
| 5. Kết thúc | wheelchair-b-lite, rồi Home | Cắt/ngắt vật lý | Thu safe tail A trước khi đóng A/B; giữ mọi evidence |

## 1. Home Wi-Fi, VM ngắt vật lý: Bridge-only MAC/flash/full readback

Giữ nguồn USB/logic STM32 và Hand, Hand nhả/Neutral, K0 nhả; motor VM ngắt vật lý.
Đóng console/debug đang chiếm Bridge USB; A chưa chạy. Fixture chắc chắn, không tải,
hai bánh treo/không chạm đất, dây/tay/quần áo ngoài vùng quay. Giữ cấu hình nguồn,
fuse, cutoff độc lập và STBY pull-down đã được operator chấp nhận; không thay dây/
nguồn/tụ trong phiên. Extra470uF đã tháo và bleeder VM-GND10kohm theo record hiện
có; không nhầm với STBY-GND pull-down. Bất kỳ điều kiện vật lý/cutoff không còn
đúng: không tiến sang powered. Các giới hạn bảo vệ nguồn đã ghi vẫn chưa được
chứng nhận lại.

**Terminal B, chỉ chạy block này khi console cũ đã đóng:**

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_policy_retest.py --flash-bridge-only \
  --manifest docs/testing/evidence/B_LITE/M9_2_VOICE/voice_session_20261214_01/final_manifest.json \
  --bridge-port /dev/serial/by-path/pci-0000:00:14.0-usb-0:2:1.0-port0 \
  --esp-baud 38400 --esp-timeout 300 --esp-read-chunk 32768 \
  --session docs/testing/evidence/B_LITE/hardware/m9_2_voice/deploy_voice_session_bridge
```

Helper kiểm tra manifest/hash/retained peers cục bộ, xác minh **MAC trước ghi**,
flash bootloader/partition/app của Bridge rồi đọc lại toàn bộ từng image (ghép
chunk và so SHA256). Không flash/đọc/reset STM32 hoặc Hand trong bước này.

- MAC bắt buộc: **38:3e:51:cb:11:dc**.
- App bắt buộc: **806384 bytes**, SHA256
  `c8ba16ba2745a44c7de726d1eb5151787fd882c229d00c41712599c8447872ba`.
- Terminal: `bridge flash/MAC/full readbacks PASS`; `result.json` trong thư mục
  `flash_bridge_*` mới phải là `BRIDGE MAC/FLASH/FULL READBACK PASS` và chỉ completed
  board `bridge`. Ghi lại đường dẫn Evidence. Thư mục mới được tạo riêng mỗi lần;
  không sửa các lần trước. FAIL/mismatch/timeout: VM vẫn ngắt, giữ raw và dừng,
  không tự retry/USB reset hay chạy tiếp.

## 2. Vẫn Home Wi-Fi, VM ngắt: chuẩn bị B, C, rồi A

**Terminal B — sau flash PASS, mở console một lần, giữ mở tới cuối:**

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B -u -c '
from pathlib import Path
import datetime, select, serial, sys, tempfile, time, os
root=Path("docs/testing/evidence/B_LITE/hardware/m9_2_voice/console")
root.mkdir(parents=True,exist_ok=True)
fd,name=tempfile.mkstemp(prefix="voice_session_",suffix=".log",dir=root);os.close(fd)
s=serial.Serial(port=None,baudrate=115200,timeout=0)
s.dtr=False;s.rts=False;s.port="/dev/serial/by-path/pci-0000:00:14.0-usb-0:2:1.0-port0"
s.open();ready=time.monotonic()+5;announced=False
print("Console log:",name,"; wait5s AND actual Bridge readiness before mode voice.")
try:
    with open(name,"ab") as f:
        while True:
            data=s.read(4096)
            if data:f.write(data);f.flush();print(data.decode(errors="replace"),end="",flush=True)
            if not announced and time.monotonic()>=ready:
                announced=True;print("\nLOCAL 5s elapsed; require actual readiness, then type: mode voice")
            if select.select([sys.stdin],[],[],.03)[0]:
                line=sys.stdin.readline()
                if not line:break
                line=line.strip()
                if time.monotonic()<ready:print("WAIT5s; command NOT sent");continue
                if line!="mode voice":print("Use exactly: mode voice");continue
                f.write((datetime.datetime.now(datetime.timezone.utc).isoformat()+" "+line+"\n").encode());f.flush()
                s.write((line+"\n").encode());s.flush()
                print("LOCAL sent; require central MODE_RESULT")
except KeyboardInterrupt:pass
finally:s.close();print("Console closed; evidence:",name)
'
```

Chờ **ít nhất5s sau open VÀ normal Bridge readiness**, rồi gõ tại B:

```text
mode voice
```

Bắt buộc nhận central `MODE_RESULT ... outcome=10 selected=4 state=0`.
`LOCAL sent` không phải ACK. Không gửi mode sớm, không đóng/mở lại B giữa các ca.
Boot fragment trùng/cắt nếu có: giữ nguyên log, không tự kết luận nhiều reset.
Không thấy readiness/ACK hoặc có fault: giữ VM ngắt, dừng.

**Terminal C — setup trên Home, chưa gửi UDP:**

```bash
cd /home/kietnt/Projects/graduation-thesis-voice
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH=tools/voice
export M92_LOG_ROOT=/home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/B_LITE/hardware/m9_2_voice/pc
mkdir -p "$M92_LOG_ROOT"
python3 -B -c 'import voice_control.device_session as d; print("PC UDPv2 production:", d.__file__)'
voice_session_case() (
  set -o pipefail
  local m92_case="$1" m92_log m92_rc
  case "$m92_case" in
    loss) set -- --vmoff-check loss ;;
    forward18) set -- --pulse-keeps 18 ;;
    *) printf "%s\n" "Chỉ dùng: voice_session_case loss | voice_session_case forward18"; return 2 ;;
  esac
  m92_log="$(mktemp "$M92_LOG_ROOT/voice_session_${m92_case}_$(TZ=Asia/Bangkok date +%Y%m%d_%H%M%S)_XXXXXX.log")" || return
  printf "PC log: %s\n" "$m92_log"
  printf "UTC=%s case=%s\n" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$m92_case" | tee "$m92_log"
  if python3 -B -u -m voice_control --text forward --udp 192.168.4.1:8765 \
    --device-profile B_LITE_DEVICE --udp-timeout .15 "$@" 2>&1 | tee -a "$m92_log"; then
    m92_rc=0
  else
    m92_rc=$?
  fi
  printf "CLI/pipeline exit=%s; inspect actual central result, not exit alone.\n" "$m92_rc" | tee -a "$m92_log"
  return "$m92_rc"
)
```

Dòng import phải nằm dưới
`/home/kietnt/Projects/graduation-thesis-voice/tools/voice/voice_control/`, không
phải `/tmp`. Đây là production UDPv2 đã cài; không dùng old pulse_stop wrapper.
Giữ C interactive để nhập confirmation, không pipe input/EOF vào CLI.

**Terminal A — mở cuối, vẫn Home và VM ngắt vật lý:**

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_hardware.py --capture --phase powered --startup-vm-off-confirmed \
  --manifest docs/testing/evidence/B_LITE/M9_2_VOICE/voice_session_20261214_01/final_manifest.json \
  --stlink 37FF71064E57343643E71443 --seconds 180 --interval 0.10 \
  --session docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_session_once
```

A HOTPLUG/readback xác minh đúng STM32 powered hiện có, chỉ ghi snapshot-request
RAM, không flash/reset/authorize motion. **`--phase powered` là profile firmware,
không có nghĩa bật VM.** Giữ VM ngắt tới hết source-loss gate.

Chờ A có ít nhất5s snapshot mới, `command=0`, `authorized=0`,
`output_inhibited=1`, `motion_state=0` (IDLE), `icr_fault=0`, `first_valid=0`,
không Monitor trip. Helper kiểm profile2 và invariant STBY/CCR/PI; raw đầy đủ nằm
trong `snapshots.jsonl`. Ghi starts/generation ban đầu. Không đòi READY/comm_hold0
khi Voice idle: ARM mới tạo readiness. Nếu readback/capture/baseline lỗi, hoặc A
đã kết thúc: VM ngắt, dừng; không mở capture/retry mới để chạy pulse.

## 3. Đổi Wi-Fi đúng một lần: source-loss gate, VM vẫn ngắt

**A và B giữ mở, A còn đang in sample mới. Terminal C:**

```bash
nmcli connection up id wheelchair-b-lite
M92_WIFI_IF="$(nmcli -g GENERAL.DEVICES connection show wheelchair-b-lite)"
iw dev "$M92_WIFI_IF" get power_save
```

Wi-Fi phải là **wheelchair-b-lite**, UDP **192.168.4.1:8765**; effective power save
phải `off` như cấu hình đã sửa. Không có Internet ở mạng này là dự kiến. Nếu không
kết nối được/power save không off: không START, giữ VM ngắt và kết thúc phiên.
Không chèn ping/campaign mạng, không chuyển qua lại Home giữa hai ca.

**VM ngắt vật lý. C chạy đúng một lần:**

```bash
voice_session_case loss
```

Nhập đúng `/confirm <id>` hiển thị trong10s; không tự động xác nhận. ARM không
motion; actual STM32 **ACCEPTED/ACTIVE** bắt buộc. CLI sau đó **không phát heartbeat**,
chỉ nhận observation/terminal để kiểm source expiry của contract mới.

Gate chỉ đạt nếu:

- PC có actual **REVOKED / AUTHORITY_REVOKED / IDLE**, `active=0`, token rỗng;
  final `transport_state=REVOKED`. **Exit2 là expected cho REVOKED**, không tự suy
  PASS từ exit2 vì reject/uncertain cũng có thể exit2.
- A thêm đúng một START, rồi `command=0`, `authorized=0`, `output_inhibited=1`,
  IDLE, không hard/Monitor/FIRST_FAULT mới và không restart. Chờ ít nhất1s và
  ít nhất hai sample mới liên tiếp ở ending safe. Giữ B mở ở VOICE.
- Profile2 có thể bật STBY/PWM trong phần ACTIVE của gate dù **VM vẫn ngắt vật
  lý**; bắt buộc ending trở lại STBY/CCR/PI0. Không nhầm với VM-OFF profile1.

Không có ACCEPTED/REVOKED đúng context, UNKNOWN/UNCERTAIN/STALE_SESSION, fault,
ending không inhibit hoặc A dừng: **không bật VM**, kết thúc và giữ evidence.
Không lặp lại loss, không chạy OFF/HAND/BACKWARD/old acceptance batch.

## 4. Chỉ nếu gate đạt: một powered FORWARD, cùng Wi-Fi/A/B/C

**Mạng wheelchair-b-lite, A capture sống, B giữ mở/VOICE, C chưa phát lệnh mới.**
Hand luôn nhả/Neutral; fixture không tải/bánh treo, một tay sẵn cutoff độc lập,
không cần đưa tay gần bánh để xem motor. Giữ USB/logic các board; không reset.

Sau safe ending ở trên, bật motor VM qua cutoff hiện có. Chờ **ít nhất3s và hai
sample A mới** vẫn IDLE/unauthorized/inhibited/fault0, không twitch/START. Bất kỳ
chuyển động ngoài ý muốn/fault/mất capture: cắt VM ngay, không chạy FORWARD.

**C, chỉ một lần, VM ON:**

```bash
voice_session_case forward18
```

Nhập confirmation mới đúng nội dung trong10s. Actual STM32 **ACCEPTED** bắt buộc;
18 PC heartbeat50ms (~0.9s) rồi explicit priority STOP tự động, không chờ từng ACK.
`CONTINUING/CENTRAL_STATUS` là observation, không kỳ vọng18 ACK riêng. Trace timing
được giữ RAM và in `request_trace` JSON sau ca, không thêm per-KEEP synchronous wait.

Expected: actual **STOPPED / IDLE / active0 / token rỗng** ở output cuối,
`transport_state=STOPPED`, A thêm đúng một START so với ending loss, rồi inhibited/
IDLE/no restart/no hard/Monitor fault. CLI không nhất thiết in riêng từng ACK:
đọc `outputs`/`request_trace` trong JSON cuối. Ghi motor **A RIGHT** và **B LEFT**
có quay nhìn thấy riêng; encoder/PWM không thay thế quan sát vật lý.

Nếu bất thường/reject/revoke/uncertainty/mất mạng/capture hoặc pulse không dừng:
**cắt VM ngay**. `/stop` ở C là yêu cầu software STOP ưu tiên; không thay cutoff.
Không đợi cap4s để xử lý bất thường. Không tự START lại, tune A, K0/reset/reflash
hay chạy pulse chẩn đoán thứ hai. Cap4s và mọi UART120/160/200/Monitor/output gate
vẫn giữ nguyên.

## 5. Kết thúc, giữ evidence, rồi về Home

Vẫn wheelchair-b-lite, A/B mở. Sau terminal ending, chờ ít nhất2s safe tail/no
restart trong A, rồi **cắt/ngắt VM vật lý**; nếu ending bất thường thì cắt ngay,
không chờ tail. Giữ USB/logic và A/B để lưu tail VM ngắt. Không gửi movement mới.

Để A kết thúc budget180s nếu thuận tiện; nếu Ctrl+C sau hoàn thành ca, giữ nguyên
`FAIL/INTERRUPTED` gốc và ghi riêng “operator Ctrl+C after completed cases”, không
đổi thành firmware failure hoặc sửa status thành PASS. A dừng capture không tự
cắt nguồn motor. Đóng B bằng Ctrl+C sau cùng; raw console được flush/giữ nguyên.
Lúc này mới đổi về Home Wi-Fi qua giao diện mạng để gửi kết quả/review offline.

Gửi các đường dẫn Evidence flash `flash_bridge_*`, capture `capture_*`, console
`voice_session_*.log`, hai PC `voice_session_loss_*`/`voice_session_forward18_*`
(nếu powered bị chặn thì không có log thứ hai), cùng xác nhận VM đã ngắt, gate
kết quả gì, A/B có quay nhìn thấy không, cutoff/Ctrl+C/bất thường nếu có. Giữ tất
cả raw/readbacks/status cũ và mới, không sửa/xóa/move/ghi đè.

Bounds460/conditional610ms là mô hình logic có giả định clocks/service;
482/632 Bridge-ms gồm service20ms/relative clock1%. Không coi đó là physical STOP/
coast latency đo được từ SWD. Phiên này chưa tự đóng acceptance microphone,
active cross-source STOP, ground/full B2 hoặc Motor A startup.
