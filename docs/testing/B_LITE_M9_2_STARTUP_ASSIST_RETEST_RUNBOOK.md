# M9.2 Motor A assist — một powered retest sau deployment approval

**Candidate NOT FLASHED. Approval hiện tại chỉ software/tests/build.** Các lệnh
phần cứng dưới đây chỉ dành cho operator sau phê duyệt triển khai/thử riêng;
Codex không chạy. Lưu file trong IDE trước khi rời Home Wi-Fi. Không tự chạy liên
mạch các block. Không flash Bridge/Hand hoặc sửa PC Voice, không reset thủ công/
K0/retry ngoài lần nạp STM32 được duyệt riêng.

## Home Wi-Fi, VM ngắt vật lý: STM32 powered-only deployment

Đóng A/debug cũ; Hand nhả/Neutral, giữ USB/logic các board. Giữ fixture không tải,
bánh treo, cutoff độc lập sẵn tay, cấu hình nguồn/fuse/STBY pull-down đã chấp nhận.
Không đổi nguồn/dây/tụ. Nếu điều kiện vật lý không còn đúng: không powered.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_hardware.py --flash --phase powered \
  --manifest docs/testing/evidence/B_LITE/M9_2_VOICE/startup_assist_20261214_01/final_manifest.json \
  --stlink 37FF71064E57343643E71443 \
  --session docs/testing/evidence/B_LITE/hardware/m9_2_voice/deploy_startup_assist_stm32
```

Bắt buộc FLASH/VERIFY/READBACK PASS, **35820 bytes**, SHA256
`c5613f369e35fb80fd481a7de689a11c4172be856605dc480f9a5e384ddf2cca`.
Lệnh này reset STM32 khi nạp image mới, không truy cập/reset/flash Bridge hoặc
Hand. Evidence lỗi cũ/FIRST_FAULT được giữ; không dùng recovery để sửa log gốc.
FAIL/mismatch/timeout: VM vẫn ngắt, dừng, không tự retry.

## Vẫn Home, VM ngắt: B/C chuẩn bị, A mở cuối

**B — console USB, mở một lần và giữ mở tới cuối:**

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

Chờ≥5s sau mở serial và Bridge sẵn sàng; gõ `mode voice`. Central ACK bắt buộc:
`MODE_RESULT ... outcome=10 selected=4 state=0`. Không coi LOCAL sent là ACK.
Không reset Bridge để ép boot log; leading fragment nếu có giữ nguyên.

**C — PC production UDPv2, block này chưa gửi UDP:**

```bash
cd /home/kietnt/Projects/graduation-thesis-voice
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH=tools/voice
export M92_LOG_ROOT=/home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/B_LITE/hardware/m9_2_voice/pc
mkdir -p "$M92_LOG_ROOT"
python3 -B -c 'import voice_control.device_session as d; print(d.__file__)'
voice_assist_forward18() (
  set -o pipefail
  local m92_log m92_rc
  m92_log="$(mktemp "$M92_LOG_ROOT/startup_assist_forward18_$(TZ=Asia/Bangkok date +%Y%m%d_%H%M%S)_XXXXXX.log")" || return
  printf "PC log: %s\n" "$m92_log"
  printf "UTC=%s startup-assist candidate FORWARD18\n" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" | tee "$m92_log"
  if python3 -B -u -m voice_control --text forward --udp 192.168.4.1:8765 \
    --device-profile B_LITE_DEVICE --udp-timeout .15 --pulse-keeps 18 2>&1 | tee -a "$m92_log"; then
    m92_rc=0
  else
    m92_rc=$?
  fi
  printf "CLI/pipeline exit=%s; require actual central terminal.\n" "$m92_rc" | tee -a "$m92_log"
  return "$m92_rc"
)
```

Import phải từ `/home/kietnt/Projects/graduation-thesis-voice/tools/voice/voice_control/`,
không phải /tmp. Không dùng pulse wrapper cũ hay VM-OFF batch.

**A — capture mới, Home Wi-Fi, motor VM vẫn ngắt vật lý:**

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_hardware.py --capture --phase powered --startup-vm-off-confirmed \
  --manifest docs/testing/evidence/B_LITE/M9_2_VOICE/startup_assist_20261214_01/final_manifest.json \
  --stlink 37FF71064E57343643E71443 --seconds 180 --interval 0.05 \
  --session docs/testing/evidence/B_LITE/hardware/m9_2_voice/startup_assist_once
```

Đây là identity/readback + snapshot HOTPLUG, không reset/flash; profile2 không có
nghĩa VM đang bật. Chờ≥5s sample mới, IDLE/command0/authorized0/inhibited1,
first_valid0/icr_fault0, không Monitor fault; helper kiểm profile/output gates.
B đã accepted VOICE. Nếu A/baseline lỗi hoặc hết capture: dừng, VM ngắt.

## Một lần chuyển sang wheelchair-b-lite; không lặp source-loss

A/B giữ mở, C chạy khi **VM vẫn ngắt**:

```bash
nmcli connection up id wheelchair-b-lite
M92_WIFI_IF="$(nmcli -g GENERAL.DEVICES connection show wheelchair-b-lite)"
iw dev "$M92_WIFI_IF" get power_save
```

Mạng **wheelchair-b-lite**, UDP192.168.4.1:8765, effective power save **off**.
Không có Internet là dự kiến. Mất kết nối/power save khác off: không START.
Gate source-loss UDPv2 đã PASS, không chạy lại. Chỉ identity/safe baseline hiện
hành cần thiết cho STM32 image mới.

Giữ A/B/C cùng phiên; Hand nhả/Neutral, tay sẵn cutoff. Bật VM qua switch hiện có,
chờ≥3s và hai sample mới vẫn IDLE/inhibited/fault0, không twitch/START. Nếu không
đạt, cắt VM và kết thúc. **Chỉ khi đạt**, C chạy một lần:

```bash
voice_assist_forward18
```

Nhập đúng `/confirm <id>` hiển thị trong10s. Actual STM32 ACCEPTED bắt buộc.
18 heartbeat50ms (~0.9s), explicit priority STOP, không cần18 ACK riêng. Expected
STOPPED/IDLE/active0/token rỗng, transport_state STOPPED; A chỉ một START mới,
ending STBY/CCR/PI/duty0/inhibited/no fault. Ghi A RIGHT/B LEFT có quay nhìn thấy,
A có tăng tốc vượt B rõ rệt không; slight mismatch chấp nhận trong protections.

Assist chỉ A VOICE FORWARD:200permille/CCR160; kết thúc khi Monitor xác nhận A
hoặc valid measured A đạt target30RPM, điều kiện nào trước. Không rearm nếu tốc độ
sau đó giảm. Không yêu cầu A nhanh hơn B và không tiếp tục boost để giữ handover
mượt. Giữ Monitor440ms, target/duty/output/freshness/4s gates như cũ.

Bất kỳ fault/reject/revoke/uncertainty/capture hoặc Wi-Fi lỗi, rung/quay bất
thường, pulse không dừng: **cắt VM ngay**; `/stop` ở C là software request, không
thay cutoff. Không đợi cap4s, không retry/tune/K0/reset. Nếu Monitor lại trip,
giữ FIRST_FAULT và dừng tại evidence đó.

Sau ending bình thường thu≥2s safe tail trong A rồi ngắt VM vật lý; bất thường
thì cắt ngay. Giữ A/B ghi tail VM ngắt, A tự kết thúc180s nếu thuận tiện, B đóng
cuối bằng Ctrl+C. Nếu A Ctrl+C sau hoàn tất: giữ status gốc/ghi operator interruption
riêng. Fault-triggered capture exit vẫn là fault, không đổi thành operator Ctrl+C.
Sau đó mới về Home để review offline.

## Home Wi-Fi, VM ngắt: lưu mismatch/overshoot từ capture đã có

C: nhập **đúng thư mục capture_* A vừa in**, không tự chọn capture cũ. Lệnh chỉ
đọc JSONL và tạo file báo cáo mới, không truy cập thiết bị:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
printf "Paste exact new capture_* directory: "
IFS= read -r M92_CAPTURE
M92_METRICS="$(mktemp docs/testing/evidence/B_LITE/hardware/m9_2_voice/pc/startup_assist_metrics_XXXXXX.json)"
python3 -B docs/testing/evidence/B_LITE/M9_2_VOICE/startup_assist_20261214_01/summarize_capture.py \
  --capture "$M92_CAPTURE" > "$M92_METRICS"
cat "$M92_METRICS"
```

Báo cáo giữ từng sample RPM/target/duty/CCR/integral của A/B, startup0..440ms và
cả pulse: max |RPM_A−RPM_B|, A lead, max positive overshoot so với target từng bánh.
**Chỉ là peak lấy mẫu của estimator**: SWD có thể bỏ lỡ overshoot/target crossing/
assist end; zero sampled overshoot không chứng minh zero overshoot vật lý. Không
thay polling interval thành kết luận latency hoặc tuning.

Gửi đường dẫn flash/readback, capture, console, PC log, metrics và nhận xét A/B,
cutoff/bất thường. Giữ mọi raw/status/readback cũ/mới. Không tuyên bố hardware fix,
PI tuning hoàn tất, physical STOP latency, microphone/cross-source STOP/full B2/
ground từ software PASS hoặc chỉ thấy bánh quay.
