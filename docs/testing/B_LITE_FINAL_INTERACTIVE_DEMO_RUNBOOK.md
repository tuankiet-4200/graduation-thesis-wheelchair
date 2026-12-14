# Demo tương tác16:00 ngày14/12 — offline operator runbook

**Chưa nạp/chưa hardware-validated. Chỉ chạy phần cứng sau phê duyệt triển khai
riêng.** Codex không truy cập board/microphone hoặc flash. Mở toàn bộ file này
trong IDE trước khi rời Home Wi-Fi. Chỉ STM32 thay image; Bridge/Hand giữ nguyên.
Không build/test campaign lại. Không reset/reflash giữa các hướng hoặc giữa modes.

## Chuẩn bị trên Home Wi-Fi, VM ngắt vật lý

Bench không tải, chassis cố định/hai bánh treo, tay sẵn cutoff độc lập, giữ wiring/
nguồn/fuse/STBY pull-down đã được chấp nhận. USB/logic ba board giữ cấp nguồn.
Hand thực tế được đeo đúng mounting cũ, nút nhả/Neutral; cho sensor ổn định/calibrate
lúc khởi động như trước. Các protection unknowns cũ không được chứng nhận lại.
Đóng debug/capture STM32 cũ; đóng serial Bridge cũ trước mở B.

**Sau deployment approval, nạp STM32 powered-only một lần:**

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_hardware.py --flash --phase powered \
  --manifest docs/testing/evidence/B_LITE/M9_2_VOICE/interactive_demo_20261214_01/final_manifest.json \
  --stlink 37FF71064E57343643E71443 \
  --session docs/testing/evidence/B_LITE/hardware/m9_2_voice/deploy_final_interactive_stm32
```

Phải **FLASH/VERIFY/READBACK PASS**,36308 bytes, SHA256
`20640400518ec36a87b76fa3944b1218dc963358ef16aba52cee612309640607`.
Bước nạp này reset STM32; không reset/flash Bridge/Hand. Không dùng flash-all.
Fail/mismatch/timeout: VM giữ ngắt, lưu evidence và dừng, không retry/reset loop.

**B — console mode, mở một lần và giữ mở suốt demo:**

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B -u -c '
from pathlib import Path
import datetime, select, serial, sys, tempfile, time, os
root=Path("docs/testing/evidence/B_LITE/hardware/m9_2_voice/console")
root.mkdir(parents=True,exist_ok=True)
fd,name=tempfile.mkstemp(prefix="interactive_demo_",suffix=".log",dir=root);os.close(fd)
s=serial.Serial(port=None,baudrate=115200,timeout=0)
s.dtr=False;s.rts=False;s.port="/dev/serial/by-path/pci-0000:00:14.0-usb-0:2:1.0-port0"
s.open();ready=time.monotonic()+5;announced=False
print("Console log:",name,"; wait5s before mode; keep this terminal open.")
try:
    with open(name,"ab") as f:
        while True:
            data=s.read(4096)
            if data:f.write(data);f.flush();print(data.decode(errors="replace"),end="",flush=True)
            if not announced and time.monotonic()>=ready:
                announced=True;print("\nLOCAL ready to send: mode voice | mode off | mode hand; require MODE_RESULT.")
            if select.select([sys.stdin],[],[],.03)[0]:
                line=sys.stdin.readline()
                if not line:break
                line=line.strip()
                if time.monotonic()<ready:print("WAIT5s; command NOT sent");continue
                if line not in ("mode voice","mode off","mode hand"):print("Use exact mode command");continue
                f.write((datetime.datetime.now(datetime.timezone.utc).isoformat()+" "+line+"\n").encode());f.flush()
                s.write((line+"\n").encode());s.flush()
                print("LOCAL sent; wait for central MODE_RESULT")
except KeyboardInterrupt:pass
finally:s.close();print("Console closed; evidence:",name)
'
```

Chờ≥5s sau open và Bridge ready trước gõ lệnh. Tại B:

```text
mode hand
```

Central ACK bắt buộc `MODE_RESULT ... outcome=10 selected=1 state=0`.
LOCAL sent không phải ACK. Không suy nhiều reset từ boot fragment trùng/cắt.

**C — chuẩn bị actual microphone app, chưa mở mic/chưa gửi UDP:**

```bash
cd /home/kietnt/Projects/graduation-thesis-voice
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH=tools/voice
source tools/voice/demo.env
export M92_LOG_ROOT=/home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/B_LITE/hardware/m9_2_voice/pc
mkdir -p "$M92_LOG_ROOT"
test -x "$VOICE_WHISPER_CLI" && test -f "$VOICE_MODEL"
printf '%s  %s\n' 921e4cf8686fdd993dcd081a5da5b6c365bfde1162e72b08d75ac75289920b1f "$VOICE_MODEL" | sha256sum --check
mic_demo() (
  set -o pipefail
  local m92_log m92_rc
  m92_log="$(mktemp "$M92_LOG_ROOT/interactive_mic_$(TZ=Asia/Bangkok date +%Y%m%d_%H%M%S)_XXXXXX.log")" || return
  printf "PC log: %s\n" "$m92_log"
  if python3 -B -u -m voice_control --interactive-mic \
    --udp 192.168.4.1:8765 --device-profile B_LITE_DEVICE --udp-timeout .15 \
    --whisper-cli "$VOICE_WHISPER_CLI" --model "$VOICE_MODEL" \
    --threads 2 --device default --asr-timeout 2 "$@" 2>&1 | tee "$m92_log"; then
    m92_rc=0
  else
    m92_rc=$?
  fi
  printf 'App exit=%s; actual central results determine motion acceptance.\n' "$m92_rc" | tee -a "$m92_log"
  return "$m92_rc"
)
```

Whisper đã restore ở `/home/kietnt/Projects/voice-whisper-deps/whisper.cpp`,
v1.8.2/tiny.en, CPU Release. Checksum phải OK. Không tải model/build khi ở AP.
App/module phải từ repo Voice thực, không dùng script /tmp hoặc --text.

**A — capture chẩn đoán thụ động cho baseline/bring-up ban đầu, Home, VM ngắt:**

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_hardware.py --capture --phase powered --startup-vm-off-confirmed \
  --manifest docs/testing/evidence/B_LITE/M9_2_VOICE/interactive_demo_20261214_01/final_manifest.json \
  --stlink 37FF71064E57343643E71443 --seconds 180 --interval 0.10 \
  --session docs/testing/evidence/B_LITE/hardware/m9_2_voice/final_interactive_once
```

Chờ≥5s sample mới: đúng identity/profile2, command0/authorized0/inhibited1,
motion_state0, icr_fault0/first_valid0, STBY/CCR/PI off theo helper. READY core khi
Hand nhả/Neutral là hợp lệ. Fault/readback sai: VM ngắt, dừng.
A chỉ đọc diagnostics/ghi snapshot-request, **không kích hoạt motion qua SWD**.
Capture tự kết thúc180s không cấp/thu quyền động cơ; demo dùng Hand/Voice trực tiếp.
A COMPLETE bình thường không đòi khởi động lại script. A báo fault: cắt VM/lưu lỗi.

## HAND trước — có thể vẫn Home Wi-Fi; B mở, C chỉ setup

Sau baseline và Mode HAND ACK: bật VM, chờ≥3s idle/inhibited, không twitch/fault.
Dùng cutoff nếu có bất thường. Chỉ operator đeo Hand thực tế để điều khiển:

1. Nút nhả, Hand ở Neutral, bánh dừng. Nhấn/giữ dead-man khi còn Neutral, rồi
   nghiêng FORWARD/BACKWARD/LEFT/RIGHT như mapping đã accepted.
2. Trở về Neutral hoặc nhả dead-man để dừng. **Neutral sau chuyển động revoke
   intent; giữ nút xuyên Neutral không thể chạy hướng tiếp theo.**
3. Cho mỗi chuyển động mới: nhả nút + Neutral, chờ bánh dừng/ổn định (thực hành
   khoảng0.5s; runtime vẫn bắt stationary200ms), rồi nhấn mới ở Neutral và nghiêng.
   Không cần script theo hướng, K0, reset board hay đổi mode giữa bốn hướng.

HAND cap **30s cho từng authorized session/intent**, không phải toàn HAND mode.
Refresh/đổi hướng cùng intent không cộng lại30s. Hết cap phải thao tác nhả/Neutral/
nhấn mới. HAND LEFT/RIGHT giữ target90° cũ nên có thể kết thúc sớm hơn30s; cap
không có nghĩa mọi gesture chạy đủ30s. Không bypass gate đổi hướng/stationary.
Quan sát cả hai bánh; slight mismatch chấp nhận, không tune A hoặc tăng PWM.

## Chuyển sang VOICE — một lần sang wheelchair-b-lite

Nhả Hand, Neutral, chờ bánh dừng/settle. **Cắt VM cho bước kiểm microphone đầu tiên**,
giữ USB/logic, không reset. B gõ:

```text
mode voice
```

Phải ACK `outcome=10 selected=4 state=0`. Nếu không đạt: không chạy Voice.
C đổi mạng một lần, sau đó giữ mạng này cả khi quay lại HAND:

```bash
nmcli connection up id wheelchair-b-lite
M92_WIFI_IF="$(nmcli -g GENERAL.DEVICES connection show wheelchair-b-lite)"
iw dev "$M92_WIFI_IF" get power_save
mic_demo
```

SSID **wheelchair-b-lite**, power save **off**, UDP192.168.4.1:8765, không Internet
là dự kiến. Chờ JSON **READY**. Lúc này mic thật liên tục nghe, không --text.

**VM vẫn ngắt: một kiểm giọng ngắn, không movement confirmation.** Nói “Forward”;
phải thấy transcript đúng và PENDING_CONFIRMATION hướng đúng. Gõ `/cancel`, không
confirm movement trong bước này. Nói “Stop”; phải có STOP confirmed=true. Có thể
thử “Backward”/“Turn left”/“Turn right” mà không confirm để xem grammar. Không phải
lặp source-loss/VM-OFF batch. Nhận sai thì không confirm; tiny.en đã có một mẫu
Forward tổng hợp nhận thành “Far away.” và bị từ chối. Sau `/cancel`, STOP hoặc
`/resume`, chờ khoảng0.5s trước câu mới để tránh audio qua barrier cũ. Giọng/room thật chưa được
Codex kiểm, không đổi parser/model để ép PASS. Nếu không đạt, ưu tiên HAND demo.

Sau STOP confirmed/idle, modeVOICE còn ACK và Hand nhả/Neutral: bật VM, chờ≥3s
idle/không twitch/fault. Giữ B, C app cùng instance; không khởi động lại mỗi câu.

- Nói **Forward** hoặc **Backward**; đọc PENDING_CONFIRMATION đúng hướng, nhập
  chính xác `/confirm ID` trong10s. Phải có actual STM32 ACCEPTED mới là motion.
- Mic vẫn nghe khi ACTIVE. Nói **Stop** để gửi STOP ưu tiên, không confirmation;
  `/stop` bàn phím là fallback trực tiếp. Không coi spoken STOP là cutoff khẩn cấp:
  VAD/inference có độ trễ. Giữ tay sẵn cutoff; không đợi ASR nếu bất thường.
- VOICE F/B giữ cap4s. Với image demo mới, expiry hợp lệ dừng/retire bình thường,
  vẫn chờ settle. Muốn chạy tiếp phải nói câu mới + confirmation mới; không auto
  renewal. Câu movement mới nghe trong ACTIVE sẽ STOP rồi bị bỏ: nói lại khi đã
  dừng. Không giữ/queue lệnh để tự chạy tiếp.
- **Turn left / Turn right** giữ90° và bound4s; không đạt target/actual fault thì
  dừng và giữ fault, không coi LIMIT là hoàn thành90°. Một lỗi motor thực không
  được `/resume` hay Mode command xóa.
- Kết quả đúng STOPPED/COMPLETED/LIMIT phải inactive/token rỗng. REVOKED/FAULT/
  UNCERTAIN/worker failure: dừng, VM off nếu cần; không auto retry/K0/reset.

## Quay về HAND hoặc kết thúc — không flash/reset giữa modes

C gõ `/pause`, chờ **STOP confirmed=true**; Hand nhả/Neutral, bánh đã dừng. B gõ
`mode hand`, đợi `outcome=10 selected=1 state=0`. C vẫn chạy PAUSED, không route
speech cho HAND. Nhả/Neutral/nhấn mới rồi tiếp tục gestures. Muốn VOICE lại: Hand
release/idle → B `mode voice` ACK → C `/resume` → câu nói mới/confirmation mới.
Không cần đổi Wi-Fi, restart app hoặc board.

Kết thúc: nhả Hand/STOP, ngắt VM vật lý, C `/quit` hoặc Ctrl+C, B Ctrl+C. A nếu
Ctrl+C sau khi xong thì giữ original FAIL/INTERRUPTED và ghi operator interruption
riêng. Fault-triggered exit vẫn là fault. Giữ mọi evidence cũ/mới; cuối cùng mới
về Home Wi-Fi. Không tự đóng acceptance ground/standalone/full B2/microphone
safety hoặc Motor A tuning chỉ từ phần mềm PASS/quan sát bánh quay.

## Fallback đã chuẩn bị trước, không làm lại firmware giữa demo

**Concurrent speech không ổn định:** với VM off/idle, thoát C app rồi dùng
`mic_demo --keyboard-stop-only`. Vẫn mic thật nhận từng câu khi idle và confirmation;
khi ACTIVE chỉ dùng `/stop`, mic routing tạm dừng. VOICE vẫn4s. Nếu mic/ASR không
hoạt động, chạy HAND làm demo chính; không thay bằng --text để gọi là speech demo.

**Không thể validate image HAND30 trước16:00:** chọn rollback4s **trước demo**, chỉ
sau phê duyệt deployment riêng, VM ngắt. Không build image khác:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_hardware.py --flash --phase powered \
  --manifest docs/testing/evidence/B_LITE/M9_2_VOICE/startup_assist_20261214_01/final_manifest.json \
  --stlink 37FF71064E57343643E71443 \
  --session docs/testing/evidence/B_LITE/hardware/m9_2_voice/deploy_demo_rollback4s
```

Rollback phải35820 bytes/SHA
`c5613f369e35fb80fd481a7de689a11c4172be856605dc480f9a5e384ddf2cca` và full readback
PASS. Chỉ dùng manifest rollback cho A nếu chọn image đó. HAND và VOICE đều4s;
**STOP/release trước4s** vì rollback còn policy timeout-latch cũ. Mic idle/
keyboard STOP fallback vẫn dùng app persistent; không reset/reflash giữa các mode.
Rollback này cũng chưa hardware-validated, không phải bảo đảm sửa được motor.
