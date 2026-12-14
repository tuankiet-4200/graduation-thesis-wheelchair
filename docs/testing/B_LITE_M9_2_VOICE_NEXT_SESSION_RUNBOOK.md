# M9.2 — phiên kế tiếp, chuẩn bị đầy đủ trước khi đổi Wi-Fi

**14December:** correction mới đã host-tested/Bridge-built, chưa flashed. Dùng
[runbook KEEP mới](B_LITE_M9_2_VOICE_KEEP_RETEST_RUNBOOK.md) sau quyền triển khai/
hardware riêng. Chỉ reuse block **console B** dưới đây; không dùng wrapper PC
synchronous cũ, không chạy lại VM-OFF batch hay flash STM32/Hand.

**Latest13December — không chạy retry/flash/pulse cũ dưới đây.** Power save off
đã thử; trial mới expiry203ms. ACK blocking PC đã chứng minh, nhưng Bridge hiện tại
không cho nhiều pending KEEP/token cũ; chưa có correction được duyệt/implemented.
[Review và proposal tối thiểu](B_LITE_M9_2_VOICE_KEEP_CONTRACT_REVIEW.md),
[một retest sau software validation/quyền triển khai riêng](B_LITE_M9_2_VOICE_KEEP_RETEST_RUNBOOK.md).
Giữ phần dưới làm lịch sử/lệnh capture tham khảo, VM-OFF đã PASS không lặp lại.

**Latest powered attempt — early revocation, not powered PASS.** Profile2 was
already deployed/full-readback verified (`flash_icedn9s7`); **skip the old STM32
flash step below**. `capture_zv89xxx2` shows START764738→expiry STOP764943 (205ms),
real STBY/PWM/PI enable and encoder-count progression. The upstream delay is not
localized by original logs. Do not repeat VM-OFF or change motor/safety parameters.
Use the [short PC-only correction/retry continuation](B_LITE_M9_2_POWERED_VOICE_EARLY_REVOKE_REVIEW.md#shortest-next-step-pc-only-no-firmware-change)
before invoking another powered pulse. One documented candidate cause is laptop
Wi-Fi power saving (profile default/global enable), not a proven firmware defect.
The existing Terminal C function below now records per-RPC send/receive times in
memory and prints them after the case; protocol and transmission cadence unchanged.
This is prepared terminal text only, not a firmware/helper-source modification.


**Cập nhật sau review batch:** cả sáu bước VM-OFF đã có scoped Hardware PASS;
STOP BACKWARD xảy ra40ms trước expiry. Không chạy lại các ca ở mục2 hoặc capture
VM-OFF ở mục1. Được chuyển sang **một trial powered Voice ở mục3**, với các gate
vật lý/nguồn/cutoff/baseline hiện có; powered chưa PASS. Xem
[closeout mới](B_LITE_M9_2_VOICE_VM_OFF_HARDWARE_CLOSEOUT.md).
Trước đổi Wi-Fi, chỉ dùng lại block console **B** và setup PC **C** ở mục1;
Terminal **A** dùng capture **powered ở mục3**. Giữ console mở suốt phiên, chờ
readiness/≥5s trước mode. Boot fragment trùng/cắt được ghi nhận, chưa kết luận reset.
Không rebuild, không flash Bridge/Hand, không mở thêm helper hay lặp regression.
Lệnh chuyển profile STM32 ở mục3 là bước cần thiết cho operator của phiên powered,
không phải thao tác được Codex thực hiện trong lượt review này.


FORWARD/2 KEEP/STOPPED ACK/kết thúc inhibit đã có scoped VM-OFF PASS; **không chạy
lại ca đó hoặc deploy lại**. STOP đầu tiên chưa tách được khỏi expiry160ms; xem
[closeout](B_LITE_M9_2_VOICE_VM_OFF_HARDWARE_CLOSEOUT.md). Firmware/Hand/helper giữ
nguyên. Các lệnh dưới đây dành cho operator, chưa được Codex chạy trên thiết bị.

Gom **một phiên wheelchair-b-lite cho cả batch VM-OFF**. Sau đó về home Wi-Fi
một lần để review raw evidence. Powered là phiên riêng sau khi batch đạt điều
kiện; không phải đổi mạng sau từng ca. Mở tài liệu này trong IDE/local preview
trước khi mất Internet; không phụ thuộc hỏi ChatGPT trong lúc test.

## 1. Chuẩn bị trên home Wi-Fi: ba terminal

VM ngắt vật lý toàn bộ batch; K0 nhả, Hand nhả ở Neutral, bánh vẫn cố định/không tải.
Không flash/reset/build, không mở lại cổng Bridge giữa các ca. Nếu lỗi USB/identity,
hard fault, Wi-Fi mất, ACK không đúng hoặc có START ngoài dự kiến: giữ VM OFF,
dừng batch, giữ log, về home Wi-Fi; không tự retry/K0/reset.

**Terminal B — console USB, mở đầu tiên và giữ mở đến hết batch.** Đóng console
cũ đang chiếm port trước khi bắt đầu. Mở serial có thể kèm boot như log trước:
chờ ít nhất5s sau open/readiness rồi gõ `mode voice`; phải thấy
`MODE_RESULT ... outcome=10 selected=4 state=0`. Dòng “sent” chỉ là local, không
phải ACK. Script chỉ relay ba lệnh mode và lưu log; không gửi reset/heartbeat/motor.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B -u -c '
from pathlib import Path
import datetime, select, serial, sys, tempfile, time, os
root=Path("docs/testing/evidence/B_LITE/hardware/m9_2_voice/console")
root.mkdir(parents=True,exist_ok=True)
fd,name=tempfile.mkstemp(prefix="batch_",suffix=".log",dir=root);os.close(fd)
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

**Terminal C — PC Voice.** Chạy block chuẩn bị sau, trước khi đổi Wi-Fi. Nó chỉ
định nghĩa hai shell function; chưa gửi UDP. `pulse_stop` gọi lại Session/UDPSink/
UDPClient hiện có, vẫn cần nhập đúng confirmation10s. Hai KEEP ở VM-OFF rồi STOP
ngay sau ACK mới nhất, tránh chờ đến deadline như ca200ms cũ. Đây là lệnh terminal
một lần, không thêm helper/firmware/API mới. Tham số18 dành riêng powered sau này.

```bash
cd /home/kietnt/Projects/graduation-thesis-voice
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH=tools/voice
export M92_LOG_ROOT=/home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/B_LITE/hardware/m9_2_voice/pc
mkdir -p "$M92_LOG_ROOT"
vcli() {
  local label="$1"; shift
  python3 -B -m voice_control "$@" --udp 192.168.4.1:8765 --device-profile B_LITE_DEVICE \
    2>&1 | tee "$M92_LOG_ROOT/${label}_$(TZ=Asia/Bangkok date +%Y%m%d_%H%M%S).log"
}
pulse_stop() {
  local phrase="$1" count="$2"
  python3 -B -u -c '
import datetime, json, sys, time
from voice_control.core import Session
from voice_control.udp_transport import UDPClient, UDPSink, next_keep_at
phrase=sys.argv[1];count=int(sys.argv[2])
assert (phrase,count) in (("backward",2),("forward",18))
c=UDPClient("192.168.4.1",8765,profile="B_LITE_DEVICE");s=Session(sink=UDPSink(c))
# Local RPC trace for the powered early-revocation review; no extra send/retry.
trace=[];exchange=c._exchange
def traced(message):
    begin=time.monotonic();utc=datetime.datetime.now(datetime.timezone.utc).isoformat();reply=None
    try:
        reply=exchange(message)
        return reply
    finally:
        end=time.monotonic();sent=c.last_send if c.last_send>=begin else None
        r=reply or c.last_response or {};token=r.get("token","")
        trace.append({"request":message["request"],"type":message["type"],"rpc_begin_utc":utc,
            "send_monotonic_s":sent,"receive_monotonic_s":end if r else None,"exchange_end_monotonic_s":end,
            "rtt_ms":(end-sent)*1000 if sent is not None else None,
            "authority":r.get("authority"),"central_beacon_ms":int(token[16:24],16) if token else None})
c._exchange=traced
rc=2
print(datetime.datetime.now(datetime.timezone.utc).isoformat(),"fresh-proof STOP",phrase,"KEEPs",count)
try:
    assert s.recognize(phrase) is not None
    expected=f"/confirm {s.pending_id}"
    line=input(f"PENDING_CONFIRMATION: type {expected} within10s; otherwise cancel: ")
    if line!=expected:s.cancel();raise RuntimeError("Cancelled; no movement confirmation")
    if not s.confirm(s.pending_id):raise RuntimeError(s.error or "Confirmation expired")
    for i in range(count):
        time.sleep(max(0,next_keep_at(c.last_send,time.monotonic(),c.keep_period)-time.monotonic()))
        reply=s.sink.heartbeat()
        if reply["authority"]!="CONTINUING":raise RuntimeError("Unexpected terminal/revocation; stop case")
    s.stop()
    if c.state!="STOPPED" or s.error:raise RuntimeError(s.error or "STOP not confirmed")
    rc=0
except (Exception,KeyboardInterrupt) as exc:
    s.fail(str(exc));c.best_effort_stop()
finally:
    print(json.dumps({"state":s.state,"error":s.error,"outputs":s.sink.events,"transport_state":c.state,"request_trace":trace}),flush=True)
    c.close()
sys.exit(rc)
' "$phrase" "$count" 2>&1 | tee "$M92_LOG_ROOT/${phrase}_fresh_stop_${count}_$(TZ=Asia/Bangkok date +%Y%m%d_%H%M%S).log"
}
```

**Terminal A — một capture SWD cho toàn bộ batch, mở sau khi B ACK VOICE.** Đọc
identity30s, snapshot calls5s như cũ; không reset. Nhận profile1/inhibit1, fault0,
STBY/CCR0. Không đòi READY/comm_hold0 ở Voice idle: OPEN mới tạo readiness; old proof
có thể hết hạn khi PC đang idle. Phải có feedback hợp lệ/stationary trước intent.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_hardware.py --capture --phase vmoff --startup-vm-off-confirmed \
  --manifest docs/testing/evidence/B_LITE/M9_2_VOICE/software_20261213_02/final_manifest.json \
  --stlink 37FF71064E57343643E71443 --seconds 240 --interval 0.10 \
  --session docs/testing/evidence/B_LITE/hardware/m9_2_voice/remaining_vmoff
```

## 2. Đổi sang wheelchair-b-lite đúng một lần; chạy tuần tự

Giữ A/B mở. Kết nối laptop với `wheelchair-b-lite`; UDP192.168.4.1:8765. Đọc hướng
dẫn từ local IDE. Tại mọi movement, nhập `/confirm 1` khi được hỏi; không pipe EOF.
Mỗi lệnh là một intent/session độc lập. Xem JSON, không dùng exit code của `tee`
để suy ra PASS. Dừng ở lỗi đầu; không chạy các hàng sau nếu chưa đúng kết quả.

| Bước | Terminal / lệnh | Kết quả bắt buộc |
|---|---|---|
|1. Freshness|C: `vcli voice_loss --text forward --vmoff-check loss`|ACCEPTED rồi im lặng250ms và REVOKED; active0/token rỗng. CLI exit2 ở REVOKED là dự kiến, không phải toàn batch FAIL. A: source revoke/inhibit trước startup440ms, không hard fault; không thêm START khi chờ≥1s|
|2. Intent mới + STOP còn proof|C: `pulse_stop backward 2`|Confirmation mới; ACCEPTED→2 CONTINUING→STOPPED. A: chỉ thêm một START/generation; ending authority/PI/duty0. Kiểm tra offline `stop_ms` **trước** saved beacon+160, với proof mới; nếu trùng expiry vẫn chưa tách nguyên nhân, không tự lặp|
|3. OFF chặn Voice|B: `mode off`, đợi outcome10/selected0/state0; C: `vcli off_reject --text forward --vmoff-check stop`|Nhập confirmation như bình thường; WRONG_MODE/OFF, không ACCEPTED/không thêm START|
|4. HAND chặn Voice|B: `mode hand`, đợi outcome10/selected1/state0; C: `vcli hand_reject --text forward --vmoff-check stop`|WRONG_MODE/HAND, không thêm START; Hand luôn nhả/Neutral, không retest gesture|
|5. STOP từ Voice khi HAND|C: `vcli hand_voice_stop --text stop`|STOPPED từ STM32, không hỏi confirmation, không thêm START|
|6. Kết thúc|B: `mode voice`, đợi outcome10/selected4/state0; quan sát A idle≥2s|Không tự replay/START sau đổi mode/reconnect; không movement mới chỉ để “thử lại”|

Tổng batch dự kiến **hai START mới** (loss FORWARD + BACKWARD intent mới); các
reject/STOP/mode còn lại không thêm START. Nếu snapshot bỏ lỡ khoảng active ngắn,
dùng counter/start_ms/stop_ms/saved proof cùng PC ACK; không bịa target/motion.
Điều này kiểm tra source exclusion của hệ thống; không chứng nhận cạnh tranh
HAND/VOICE đồng thời hoặc mode switch/reset trong lúc đang chuyển động.

Để A tự kết thúc240s nếu còn thời gian; B chỉ đóng sau các case/PC đã idle và VM
vẫn OFF. Nếu ngắt A sớm bằng Ctrl+C, ghi rõ đó là operator interruption sau các
case, giữ FAIL/INTERRUPTED gốc. **Bây giờ** về home Wi-Fi, gửi đường dẫn A, console B,
các log C và xác nhận VM ngắt vật lý. Không rebuild/flash hoặc chạy lại FORWARD cũ.

## 3. Powered Voice — phiên đầu được mở sau VM-OFF PASS

Batch VM-OFF đã được review PASS; cho phép một trial powered có điều kiện, chưa
có powered PASS. Dùng đúng fixture bánh treo,
không tải, Hand nhả/Neutral, GND/decoupling/STBY pull-down, fuse/nguồn/cutoff đã ghi
trong preflight hiện có; operator xác nhận cấu hình vẫn giữ nguyên và free hand ở
cutoff. Các giới hạn nguồn/fuse cũ vẫn tồn tại; không biến chúng thành chứng nhận
mới. Không ground/loaded test. Nếu các điều kiện này không có, dừng ở VM-OFF.

**Trước khi đổi Wi-Fi**, VM ngắt vật lý, đóng A cũ; nạp đúng **STM32 powered một
lần** vì board hiện đang chạy profile1. Đây là thay profile cần thiết, không phải
rebuild hay flash lại Bridge/Hand. Full readback phải đúng35556 bytes/SHA
`63774c7000fbd1647ccc30438ce0e9b09f74ca044db13538947bc91cf7c1cdd3`.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_hardware.py --flash --phase powered \
  --manifest docs/testing/evidence/B_LITE/M9_2_VOICE/software_20261213_02/final_manifest.json \
  --stlink 37FF71064E57343643E71443 \
  --session docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_deploy_stm32
```

B: mở lại đúng console block ở mục1 **một lần** cho phiên mới, chờ5s/readiness,
`mode voice` và central ACK. C: chạy lại block setup/function mục1 trong terminal
Voice mới. Không chạy các ca reject/loss lại. A: mở capture profile2, bắt đầu VM
vẫn ngắt; cùng capture đi qua baseline→VM ON→một intent→ending:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_hardware.py --capture --phase powered --startup-vm-off-confirmed \
  --manifest docs/testing/evidence/B_LITE/M9_2_VOICE/software_20261213_02/final_manifest.json \
  --stlink 37FF71064E57343643E71443 --seconds 180 --interval 0.10 \
  --session docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_first_voice
```

1. Chờ≥5s baseline profile2: initialized/feedback hợp lệ, fault0, authorized/command/
   intent/drive/PI/duty/STBY/CCR0. Sai gate hoặc hard fault: VM OFF, dừng, không K0.
2. Đổi laptop sang wheelchair-b-lite một lần. B giữ mở. Khi A vẫn idle, bật VM,
   chờ≥3s ổn định và xem ít nhất hai sample mới vẫn idle/output0/fault0. Twitch,
   fault/session/USB bất thường: cắt VM và dừng; không reset/retry.
3. C chạy **`pulse_stop forward 18`**, rồi nhập confirmation10s. Eighteen KEEP ACKs
   cách50ms gửi một lần cho cùng intent (~0.9s), STOP ngay sau ACK cuối. Không dùng
   `--vmoff-check` khi VM ON, không tự lặp START, không dùng terminal để giả lập
   cutoff. Quan sát hai bánh tiến, free hand ở cutoff. Bất thường/case stall: cắt
   ngay; không đợi đọc màn hình. Operator cắt sớm hơn thì ghi trial PARTIAL.
4. Sau STOPPED và bánh dừng, cắt VM. Giữ A/B mở và idle≥2s/no restart, rồi kết thúc
   capture (ưu tiên tự hết180s); về home Wi-Fi một lần để review. Không thêm hướng/
   turn/4s-limit hoặc retry trong phiên đầu này.

Powered acceptance cần raw new START/intent, +30/+30 targets, PWM có giới hạn,
encoder đúng dấu từ cả hai bánh, Monitor RUNNING nếu đủ sample, real wheel-motion
operator confirmation, STOP/inhibition đầy đủ và stationary/no replay. Không thấy
encoder/Monitor hoặc STOP bị expiry/fault preempt thì ghi đúng PARTIAL/FAIL; không
“PASS vì có quay” hoặc quy kết physical root cause. SWD polling không đo STOP latency.

Đây mới là kế hoạch một trial. Powered active-loss/cross-source active STOP/reset,
continuous>4s, active spoken STOP, turn90° vật lý, standalone/full B2/ground và
MOTOR-STARTUP-01 vẫn OPEN; active Hand-loss cũ vẫn DEFERRED, không lẫn với Voice loss.
