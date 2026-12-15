# HAND V2 responsiveness — operator offline

**Chờ phê duyệt deployment riêng trước khi chạy.** Chỉ operator thao tác hardware.
Candidate mới chưa hardware PASS. Giữ Bridge; không rollback, build hoặc tune.
Toàn bộ quy trình ở **Home Wi-Fi**; không cần nối `wheelchair-b-lite`, không chạy
Voice/UDP/microphone. Mở runbook trong IDE. Không có nhịp thao tác dưới1s bắt buộc.

## 1. Terminal C — deploy Hand + STM32; VM ngắt vật lý

Bánh treo, bench không tải/cố định, cutoff/fuse/nguồn/wiring đã dùng được giữ nguyên.
Đóng capture/debug và serial cũ. Hand nhả nút, đúng mounting, giữ yên Neutral.
USB logic còn nguồn. **VM phải ngắt vật lý suốt cả2 lệnh**; không vận hành mixed pair.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_policy_retest.py --flash-hand-only \
  --manifest docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/responsiveness_20261214_01/final_manifest.json \
  --esp-baud 38400 --esp-timeout 300 --esp-read-chunk 32768 \
  --session docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/responsiveness/deploy_hand
```

Đợi đúng MAC `38:18:2b:2e:e9:d4`, `HAND MAC/FLASH/FULL READBACK PASS` toàn3 vùng.
App771360 bytes, SHA `f1e94cb976588b08188a392d691f50120a624ac1af8d70a4261da920e383b838`.
Sau PASS mới chạy:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_hardware.py --flash --phase powered \
  --manifest docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/responsiveness_20261214_01/final_manifest.json \
  --stlink 37FF71064E57343643E71443 \
  --session docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/responsiveness/deploy_stm32
```

Đợi `FLASH/VERIFY/READBACK PASS`,37524 bytes, SHA
`9d837730976eb2b1811d55a09e2c9363eae595326f5f3d84b520af6f4d4434d5`.
Sai hash/MAC/transport: giữ VM ngắt, giữ log, dừng; không retry/reset-loop.
Các lệnh deployment có reset board đích. Không flash/reset Bridge bằng lệnh.

## 2. Cold boot / readiness — VM ngắt; Home Wi-Fi

Sau pair PASS: operator tắt nguồn logic cả3 board, xác nhận hết nguồn thực (USB có
thể còn cấp ngược), rồi cấp lại. Hand đeo đúng/giữ Neutral/nút nhả từ trước boot;
calibration cần tư thế yên. Đây là cold boot chủ động, không reset thử vận may.

**Terminal B** mở console và giữ mở xuyên suốt session:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B -u -c '
from pathlib import Path
import datetime, select, serial, sys, tempfile, time, os
root=Path("docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/responsiveness/console")
root.mkdir(parents=True,exist_ok=True)
fd,name=tempfile.mkstemp(prefix="console_",suffix=".log",dir=root);os.close(fd)
s=serial.Serial(port=None,baudrate=115200,timeout=0)
s.dtr=False;s.rts=False;s.port="/dev/serial/by-path/pci-0000:00:14.0-usb-0:2:1.0-port0"
s.open();ready=time.monotonic()+5;announced=False
print("Log:",name,"; wait5s AND Bridge readiness before mode hand")
try:
    with open(name,"ab") as f:
        while True:
            data=s.read(4096)
            if data:f.write(data);f.flush();print(data.decode(errors="replace"),end="",flush=True)
            if not announced and time.monotonic()>=ready:
                announced=True;print("\nLOCAL ready; type mode hand; require CENTRAL MODE_RESULT")
            if select.select([sys.stdin],[],[],.03)[0]:
                line=sys.stdin.readline()
                if not line:break
                line=line.strip()
                if time.monotonic()<ready:print("WAIT5s; not sent");continue
                if line not in ("mode hand","mode off"):print("Use mode hand/off");continue
                f.write((datetime.datetime.now(datetime.timezone.utc).isoformat()+" "+line+"\n").encode());f.flush()
                s.write((line+"\n").encode());s.flush()
except KeyboardInterrupt:pass
finally:s.close();print("Evidence:",name)
'
```

Đợi≥5s **và Bridge ready**, gõ `mode hand`; bắt buộc actual
`MODE_RESULT ... outcome=10 selected=1 state=0`. Không coi local sent là ACK.
Không cần tắt console hoặc reset khi đã ACK.

**Terminal A** mở capture mới; Hand vẫn nhả/Neutral, VM vẫn ngắt:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/hand_v2_capture.py --capture --phase powered --startup-vm-off-confirmed \
  --manifest docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/responsiveness_20261214_01/final_manifest.json \
  --stlink 37FF71064E57343643E71443 --seconds 90 --interval 0.20 --quiet \
  --session docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/responsiveness/readiness
```

A lưu raw88-word snapshots và companion29-word cùng ACK, in cue khi đổi trạng
thái. Không inject motion; chỉ ghi snapshot request. Capture/SWD là sampled và có
thể ảnh hưởng timing; không dùng nó để chứng nhận physical STOP latency.

**Terminal C** thu Hand serial20s để tương quan calibration/nút/RF với A; nhận
được garbled vẫn lưu nguyên, không đổi baud/reset. Chỉ chạy sau serial flash đã đóng:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B -u - <<'PY'
from pathlib import Path
import datetime, hashlib, json, os, select, tempfile, termios, time
root=Path('docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/responsiveness/hand_console')
root.mkdir(parents=True,exist_ok=True);out=Path(tempfile.mkdtemp(prefix='hand_',dir=root))
fd=os.open('/dev/serial/by-path/pci-0000:00:14.0-usb-0:4:1.0-port0',os.O_RDONLY|os.O_NOCTTY|os.O_NONBLOCK)
a=termios.tcgetattr(fd);a[0]=a[1]=a[3]=0
a[2]&=~(termios.PARENB|termios.CSTOPB|termios.CSIZE|termios.CRTSCTS|termios.HUPCL)
a[2]|=termios.CS8|termios.CREAD|termios.CLOCAL;a[4]=a[5]=termios.B115200
a[6][termios.VMIN]=0;a[6][termios.VTIME]=0;termios.tcsetattr(fd,termios.TCSANOW,a)
started=datetime.datetime.now(datetime.timezone.utc).isoformat();begin=time.monotonic()
try:
    with (out/'raw.bin').open('xb') as raw,(out/'received.jsonl').open('x') as events:
        while time.monotonic()-begin<20:
            if not select.select([fd],[],[],.05)[0]:continue
            data=os.read(fd,4096)
            if not data:raise RuntimeError('Serial EOF; preserve evidence, no reconnect')
            raw.write(data);raw.flush()
            events.write(json.dumps(dict(host_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),bytes_hex=data.hex()))+'\n');events.flush()
finally:
    os.close(fd)
    (out/'receipt.json').write_text(json.dumps(dict(started_utc=started,elapsed_s=time.monotonic()-begin,serial_bytes_written=0,reset_requested=False,raw_sha256=hashlib.sha256((out/'raw.bin').read_bytes()).hexdigest()),indent=2)+'\n')
    print('Evidence:',out)
PY
```

Không yêu cầu theo dõi liên tục. Sau C xong, nhìn A khi tay đang nghỉ Neutral:
baseline cần ít nhất5s READY/fresh RX, accepted tiến, tuple/session đúng, starts0,
authorized0, STBY/CCR/PI0, feedback_valid1, fault/FIRST_FAULT0, không incident mới.
Giữ VM ngắt: nhấn dead-man **chỉ khi còn Neutral**; cue `NEUTRAL DA NHAN` phải
xuất hiện, outputs vẫn0. Nhả nút; READY trở lại. **Không làm directional gesture
khi VM ngắt với powered image** (Monitor startup440ms vẫn hoạt động).

Nếu không READY/comm tăng/invalid/fault: không bật VM, thu xong A rồi gửi A+B+C;
không lặp reset/flash. `cause` phân biệt proof/UART/service/residence/parser, không
đủ tự kết luận nguyên nhân vật lý. Input flags1/cmd0+accepted tiến chứng minh
nguồn released valid tới central; flags0/PRESS-only hoặc tuple stale cần đối chiếu
Hand cal/reason/nút/RF, không suy ra IMU từ serial hỏng.

Nếu baseline đạt, đợi A kết thúc; nhả nút, VM ngắt, đóng B, làm **cold boot độc lập
thứ2**, lặp đúng mục2 một lần. Mỗi capture có namespace mới. Cả2 đạt mới sang powered.
Đây là kiểm tra initialization có mục tiêu; không coi2 lần là exhaustive reliability.

## 3. Một rehearsal powered — Home Wi-Fi; A+B mở, C rảnh

Sau baseline thứ2 đạt, giữ boards/console B nguyên. A cũ đã kết thúc; khởi động
A mới bằng lệnh sau **khi VM còn ngắt**, nhả nút/Neutral:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/hand_v2_capture.py --capture --phase powered --startup-vm-off-confirmed \
  --manifest docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/responsiveness_20261214_01/final_manifest.json \
  --stlink 37FF71064E57343643E71443 --seconds 180 --interval 0.20 --quiet \
  --session docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/responsiveness/powered_once
```

Sau identity/baseline READY/output0/fault0, operator bật VM; idle phải không twitch.
Cutoff luôn sẵn tay. A/B giữ mở; không cần đọc terminal trong khi đang gesture.

1. Neutral→nhấn/giữ nút→FORWARD→Neutral tự nhiên→BACKWARD→Neutral→LEFT→Neutral→RIGHT.
   Không bắt buộc chờ theo đồng hồ tại Neutral; classifier cần nhận Neutral mới,
   hướng mới phải còn được yêu cầu khi bánh đã stationary. Có thể giữ hướng mới
   trong lúc settle; không thêm fixed500ms wait.
2. Về Neutral để dừng, nhìn cue lúc nghỉ. Nếu ordinary ambiguity/direct change bị
   từ chối: giữ nút, về Neutral cho cue `NEUTRAL DA NHAN`, rồi chọn hướng mới.
   Không giật tay quá nhanh: true invalid/gyro>120°/s vẫn revoke. Không ép đảo
   chiều khi đang quay; firmware phải giữ output off trong transition.
3. Nhả dead-man lúc đang gesture: bánh phải dừng. Giữ hướng rồi nhấn lại chưa
   Neutral không được tự chạy. Muốn phiên mới: nhả→valid Neutral→nhấn mới→hướng.
   Nếu loss/mode/STOP/reset/expiry/fault: giữ nút qua Neutral không được re-arm.
4. Neutral và nhả nút, cắt VM trước khi đóng A/B. Chờ A kết thúc; không dùng Ctrl+C
   thay STOP. Capture COMPLETE không tự dừng motor. Nếu cần Ctrl+C, lưu original
   interrupted status và ghi operator interruption riêng.

Không cố chạy30s/turn-completion/loss/reset campaign trong lần rehearsal này.
HAND30s per intent, turn90°, PWM20%, startup440 và các fault bảo vệ vẫn giữ nguyên;
hardware acceptance cho các trường hợp chưa làm vẫn OPEN. Mất STOP, chuyển hướng
sai, unexpected START, fault hoặc liên lạc bất thường: nhả+cắt VM, giữ log, dừng.

Gửi đường dẫn deploy/A/B/C và ghi ngắn: số cold boot đạt, hướng thực tế, có giữ nút
liên tục không, Neutral có phải chờ lâu không, rejected transition có phục hồi
cùng hold không, Neutral/dead-man STOP, có chuyển động ngoài ý muốn không. V1 và
V2 cũ còn nguyên để rollback **khi có phê duyệt riêng**; hiện không rollback.
