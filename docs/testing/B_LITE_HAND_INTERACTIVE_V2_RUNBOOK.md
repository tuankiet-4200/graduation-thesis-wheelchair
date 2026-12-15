# HAND Interactive V2 — offline deployment/rehearsal

**Candidate chưa flash/chưa hardware-validated. Chỉ operator chạy sau phê duyệt
triển khai riêng.** Mở file này và runbook demo V1 trong IDE trước rời Home Wi-Fi.
Không build, flash-all, tune motor hoặc reset giữa các hướng. HAND ưu tiên.

## Home Wi-Fi, VM ngắt vật lý — triển khai hai image

Hai bánh treo, bench không tải/cố định, giữ cutoff/fuse/nguồn/wiring đã accepted.
USB logic giữ nguồn. Hand đúng mounting, nút nhả/Neutral, giữ yên để boot/calibrate.
Đóng capture/debug/serial Hand cũ và console Bridge cũ trước deployment.
**Không bật VM giữa hai bước nạp. Bridge giữ nguyên.**

Terminal C (deployment), mỗi lệnh chờ PASS rồi mới làm bước tiếp:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_policy_retest.py --flash-hand-only  \
  --manifest docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/software_20261214_01/final_manifest.json  \
  --esp-baud 57600 --esp-timeout 300 --esp-read-chunk 32768  \
  --session docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/deploy_hand
```

Bắt buộc đúng MAC **38:18:2b:2e:e9:d4**, `HAND MAC/FLASH/FULL READBACK PASS`;
Hand BIN **771232 bytes**, SHA `83bc0586e6bab4e8704c50142abbe3184322c05b9b551c5d9d111d0c4bfe1425`.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_hardware.py --flash --phase powered  \
  --manifest docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/software_20261214_01/final_manifest.json  \
  --stlink 37FF71064E57343643E71443  \
  --session docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/deploy_stm32
```

Bắt buộc `FLASH/VERIFY/READBACK PASS`, STM32 **36588 bytes**,
SHA `858589ebef985d290510c9c7be19abeb829fe9381bac1c466689f1bde7ffdb0d`. Bước này reset STM32 theo deployment;
không reset/flash Bridge. Fail/MAC/hash sai: VM giữ ngắt, lưu evidence và dừng.
Không vận hành mixed V1/V2 như cấu hình đã accepted. Không retry/reset loop.

## B và A — Home Wi-Fi, VM vẫn ngắt

B mở console một lần, giữ suốt rehearsal:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B -u -c '
from pathlib import Path
import datetime, select, serial, sys, tempfile, time, os
root=Path("docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/console")
root.mkdir(parents=True,exist_ok=True)
fd,name=tempfile.mkstemp(prefix="hand_v2_",suffix=".log",dir=root);os.close(fd)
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


Chờ≥5s sau open **và Bridge readiness** rồi B gõ `mode hand`.
Phải nhận actual `MODE_RESULT ... outcome=10 selected=1 state=0`.
Console open/sent không phải ACK. C hiện không cần chạy script/mic/UDP.

A mở capture chẩn đoán thụ động, VM vẫn ngắt, Hand nhả/Neutral:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_hardware.py --capture --phase powered --startup-vm-off-confirmed  \
  --manifest docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/software_20261214_01/final_manifest.json  \
  --stlink 37FF71064E57343643E71443 --seconds 180 --interval 0.10  \
  --session docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/interactive_once
```

Chờ≥5s baseline: đúng image/profile2, starts0, command0/authorized0, STBY/CCR/PI0,
icr_fault/faults/first_valid0, fresh RX/READY theo nguồn released Neutral. Lỗi thì
giữ VM ngắt/dừng. A chỉ đọc diagnostics/ghi snapshot request, không kích motion.
Không làm VM-OFF directional batch với image powered: không có encoder khi VM
ngắt sẽ chạm Monitor startup440ms. Không flash thêm VM-OFF image hay giả feedback.

## Một rehearsal powered — Home Wi-Fi; A/B mở, C rảnh

Sau baseline/Mode ACK: bật VM, kiểm idle≥3s, không twitch/fault. Cutoff sẵn tay.
Đeo Hand; Neutral đã được classifier nhận. Nhấn/giữ dead-man khi còn Neutral,
rồi điều khiển tự nhiên:

1. FORWARD → Neutral → BACKWARD → Neutral → LEFT → Neutral → RIGHT.
   **Giữ dead-man liên tục** trong chuỗi này. Mỗi hướng mới vẫn cần gesture valid;
   Neutral và hướng có dwell recognition120ms + filter, không cần dwell500ms.
2. Có thể nghiêng sang hướng kế ngay khi Neutral đã được nhận, trong khi bánh
   còn settle. Giữ hướng mới ổn định; firmware chờ stationary200ms thực rồi mới
   chạy nếu hướng còn fresh. Không cần chờ một khoảng cố định trong Neutral.
3. Về Neutral để dừng; thử nhả dead-man khi đang gesture để dừng độc lập. Sau
   nhả: released Neutral → nhấn mới mới được chạy tiếp. Không bỏ qua reauthorization.
4. LEFT/RIGHT giữ target90deg và HAND cap30s. Giữ cùng gesture sau khi turn kết
   thúc không được tự lặp; muốn turn/move mới phải qua valid Neutral rồi hướng.
   Không cần cố chạy đủ30s để rehearsal trước demo; cap expiry physical chưa
   accepted nếu chưa có evidence. Khi thật sự hết30s, phải nhả/Neutral/nhấn mới.

Quét Neutral quá nhanh để classifier nhận được có thể thành đổi hướng trực tiếp:
firmware dừng/revoke, không bypass. Source-loss/mode/STOP/fault cũng yêu cầu nhả/
Neutral/press; giữ nút không tự phục hồi. Nếu không chạy, quay Neutral; nếu control
đã bị revoke thì nhả và nhấn mới. Không cố lắc/giữ để tự clear fault.

Ghi ngắn quan sát: hướng nào chạy, Neutral STOP, release STOP, có giữ nút liên tục
được không, có tự chạy lại/turn lặp không, độ trễ press/Neutral cảm nhận và soft
incident/fault. Không coi snapshot polling là đo độ trễ vật lý. Fault/twitch/hướng
sai: nhả + cắt VM, giữ log, dừng; không K0/reset/tune/reflash-loop giữa demo.
Capture180s COMPLETE không yêu cầu restart script/board. Nếu Ctrl+C sau khi xong,
giữ status interrupted nguyên gốc và ghi operator interruption riêng.

## VOICE tùy chọn, một lần đổi AP; không thay PC/Bridge

HAND rehearsal là ưu tiên. VOICE dùng đúng app/config ở runbook demo V1,
[Terminal C setup/microphone/fallback](B_LITE_FINAL_INTERACTIVE_DEMO_RUNBOOK.md),
đã lưu offline trước đổi mạng. Chỉ lấy phần Terminal C/microphone; không chạy
lại deployment/capture từ runbook V1. Hand release/Neutral/stopped → B `mode voice`, đợi
ACK `outcome=10 selected=4 state=0`. Chỉ C đổi **wheelchair-b-lite**, power save off;
UDP192.168.4.1:8765, assets Whisper đã local. Mic preflight VM ngắt, rồi quy trình
powered cũ nếu đạt; VOICE vẫn4s/confirmation/STOP. `/pause` STOPconfirmed trước
B `mode hand`; trở lại HAND cần release/Neutral/press. Không reset/reflash giữa modes.

## Rollback chính xác về V1 — chỉ nếu operator quyết định, VM ngắt

V1 đã có bench rehearsal: tag `demo-hand-interactive-v1` /
`31c3c96371dd50e0e099d04f2bbbbb7df6796c57`, không phải candidate35820 cũ.
Rollback dùng checkout V1 riêng để giữ nguyên working V2, copy đúng archive
local (Git clone một mình không có BIN/raw). Không rebuild; Bridge giữ nguyên:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
git worktree add --detach /tmp/demo-hand-v1-restore demo-hand-interactive-v1
mkdir -p /tmp/demo-hand-v1-restore/archives/demo_hand_interactive_20261214
cp -n archives/demo_hand_interactive_20261214/demo_hand_interactive_payload.tar.gz   /tmp/demo-hand-v1-restore/archives/demo_hand_interactive_20261214/
cd /tmp/demo-hand-v1-restore
python3 -B docs/testing/evidence/DEMO_HAND_INTERACTIVE/session_20261214_01/verify_archive.py --restore .
```

Archive SHA `f61b37b6df3821b0974a2e76b20763a0d7fbf4b216556a853fe58fde7c2effd4`;
verifier phải PASS full restore/hash, không overwrite conflict. Sau restore PASS, nạp Hand V1 trước:

```bash
cd /tmp/demo-hand-v1-restore
python3 -B tools/b2_policy_retest.py --flash-hand-only  \
  --manifest docs/testing/evidence/B_LITE/M9_2_VOICE/interactive_demo_20261214_01/final_manifest.json  \
  --esp-baud 57600 --esp-timeout 300 --esp-read-chunk 32768  \
  --session docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/rollback_v1_hand
```

Chỉ sau `HAND MAC/FLASH/FULL READBACK PASS`, tiếp tục STM32:

```bash
cd /tmp/demo-hand-v1-restore
python3 -B tools/b2_hardware.py --flash --phase powered  \
  --manifest docs/testing/evidence/B_LITE/M9_2_VOICE/interactive_demo_20261214_01/final_manifest.json  \
  --stlink 37FF71064E57343643E71443  \
  --session docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/rollback_v1_stm32
```

Dừng nếu lệnh Hand chưa PASS; chỉ chạy STM32 sau đó. Expected Hand770784 bytes/
`de743027cc15e32ae51e738a38a8ddfbed1ac6405e46f2664eb2c43f55e62761`, STM3236308 bytes/
`20640400518ec36a87b76fa3944b1218dc963358ef16aba52cee612309640607`, full readback PASS.
V1 quay về thao tác **mỗi hướng nhả/Neutral/nhấn mới**, HAND30/VOICE4 như checkpoint;
30s expiry vẫn chưa hardware-accepted. Dùng manifest V1 cho A khi đã rollback.
Không có thao tác hardware hoặc rollback nào được Codex thực hiện trong task này.
