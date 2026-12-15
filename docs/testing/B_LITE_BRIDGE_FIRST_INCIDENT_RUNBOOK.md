# Bridge Stackfix — startup và first incident sau FULL IDENTITY PASS

**Deployment đã CLOSED: prior write + MAC + full artifact identity PASS.**
[Offline verification](evidence/B_LITE/HAND_INTERACTIVE_V2/bridge_readback_closeout_20261215_01/verification.json)
đối chiếu recovery `readback_bridge__7r1rql3`: bootloader25984,partition3072,
app808832/SHA `ce99b123914aad4f6b8e1d2db81851a69dfd384523ad4add61c40f01fc69dce2`.
Đây là identity gồm verified cached chunks + missing live reads, không phải một
full all-live reread hoặc runtime/communication acceptance. Các FAIL cũ giữ nguyên.

**Operator đã được duyệt một Bridge-only application reset và một phiên VM-OFF
startup/first-incident. Codex không chạy hardware.** Bridge dự kiến còn trong RAM
stub; không flash/readback lại hoặc build. Không reset Hand/STM32, không Voice,
cold-boot/retry campaign. Giữ Hand771360 và STM32 Option C38092.

Toàn bộ ở **Home Wi-Fi**, không wheelchair-b-lite. Mở runbook/A/B/C trước khi
thao tác. Bench không tải/bánh treo/cố định; Hand nhả nút/giữ yên Neutral.
**VM phải ngắt vật lý từ đầu đến cuối; powered HAND vẫn BLOCKED.**

## 1. Terminal C — một reset chỉ Bridge, lưu startup8s

Đóng mọi console/serial Bridge trước lệnh này; A chưa chạy. Không nhấn BOOT/EN
thêm. Dùng pulse RTS chuẩn của esptool4.13.0 với GPIO0 không bị giữ thấp, không
kết nối ROM/upload/ghi flash. Gọi `.reset()` trực tiếp, không wrapper retry.
Chỉ đúng Bridge USB by-path bên dưới; không đụng peer ports.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B - <<'PY'
from pathlib import Path
import datetime,hashlib,json,sys,time
import esptool,serial
from esptool.reset import HardReset
sys.path.insert(0,'tools')
from bridge_first_incident import StartupMonitor
assert esptool.__version__=='4.13.0'
manifest=Path('docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/bridge_trace_stackfix_20261215_01/final_manifest.json')
recovery=Path('docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/bridge_trace_stackfix_20261215_01/readback_final_rom_20261215_01/readback_bridge__7r1rql3/result.json')
r=json.loads(recovery.read_text())
assert r['status'].startswith('FULL IDENTITY PASS') and r['live_mac_verified']
assert r['manifest_sha256']==hashlib.sha256(manifest.read_bytes()).hexdigest()
assert r['full_readbacks']['0x10000']['sha256']=='ce99b123914aad4f6b8e1d2db81851a69dfd384523ad4add61c40f01fc69dce2'
out=Path('docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/bridge_trace_stackfix_20261215_01/diagnostic_after_identity_once/startup')
out.mkdir(parents=True,exist_ok=False)  # Refuse a second reset attempt.
s=serial.Serial(port=None,baudrate=115200,timeout=0,exclusive=True)
s.dtr=False;s.rts=False
s.port='/dev/serial/by-path/pci-0000:00:14.0-usb-0:2:1.0-port0'
monitor=StartupMonitor();requested=False;ready=False;error=None
try:
    s.open()
    with (out/'boot.log').open('wb') as log:
        requested=True
        HardReset(s).reset()  # One Bridge EN pulse; no retry/bootloader connection.
        end=time.monotonic()+8
        while time.monotonic()<end:
            data=s.read(4096)
            if data:
                log.write(data);log.flush();monitor.feed(data)
                if 'BT_READY export=0' in monitor.tail:raise RuntimeError('Trace exporter unavailable')
                ready=ready or 'BT_READY export=1 ' in monitor.tail
            time.sleep(.02)
        assert ready,'No BT_READY export=1 within8s; stop, no repeat reset'
except BaseException as exc:
    error=f'{type(exc).__name__}: {exc}'
finally:
    s.close()
    status='BOOT READY; HAND/STM/ARM gates still required' if ready and error is None else 'STOP: startup incomplete/failed; no retry'
    record={'status':status,'error':error,'bridge_reset_requested':requested,
            'VM':'OFF','manifest_sha256':hashlib.sha256(manifest.read_bytes()).hexdigest(),
            'recovery_result_sha256':hashlib.sha256(recovery.read_bytes()).hexdigest(),
            'host_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'files':{p.name:{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
                     for p in out.iterdir() if p.is_file()}}
    (out/'result.json').write_text(json.dumps(record,indent=2)+'\n')
    print(status,'Evidence:',out)
    if error:print(error)
raise SystemExit(0 if error is None else 1)
PY
```

Nếu panic/reset-loop/export0 hoặc thiếu READY: giữ VM ngắt, lưu boot log và dừng;
không chạy B/A, không reset lại. Startup8s không phải communication PASS.
Nếu thành công, tiếp tục B rồi A; vẫn Hand nhả/Neutral và VM ngắt vật lý.

## 2. Terminal B — persistent console và tự giữ incident

Chỉ sau Terminal C báo `BOOT READY; HAND/STM/ARM gates still required`. VM vẫn
ngắt vật lý, Home Wi-Fi. Chạy trước Terminal A; không reset lại:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B -u tools/bridge_first_incident.py \
  --manifest docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/bridge_trace_stackfix_20261215_01/final_manifest.json \
  --port /dev/serial/by-path/pci-0000:00:14.0-usb-0:2:1.0-port0 \
  --vm-off-confirmed \
  --session docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/bridge_trace_stackfix_20261215_01/diagnostic_after_identity_once/console
```

B tự chờ5s rồi gửi đúng **một** `\nmode hand\n`. Không tự nhập mode command.
Phải actual central `MODE_RESULT ... outcome=10 selected=1 state=0`; sau ACK,
B tiếp tục đọc/lưu log và chờ operator Enter. Nếu thấy `BT_READY export=0`, lỗi
ACK hoặc log fault: dừng, VM giữ ngắt. Console mới tự nhận stack overflow/panic
hoặc reset-loop nguyên vẹn và đóng ngay, ghi rõ startup failure, không chờ chỉ
báo thiếu HAND ACK. Không retry/nhập mode lần2. Nếu banner `BT_READY` có mặt phải
`export=1`; không thấy banner do mở console muộn không tự chứng minh startup PASS.
Actual HAND ACK và A identity/READY vẫn bắt buộc trước arm.

## 3. Terminal A — một capture context, không motion

B còn mở/chờ Enter; Hand nhả nút/Neutral, VM vẫn ngắt, Home Wi-Fi:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/hand_v2_capture.py --capture --phase powered --startup-vm-off-confirmed \
  --manifest docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/bridge_trace_stackfix_20261215_01/final_manifest.json \
  --stlink 37FF71064E57343643E71443 --seconds 180 --interval 0.25 --quiet \
  --session docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/bridge_trace_stackfix_20261215_01/diagnostic_after_identity_once/context
```

`--phase powered` xác định đúng deployed STM32 image; **VM vẫn ngắt vật lý**.
A làm live full STM32 identity read và lưu88+45 words qua snapshot request;
không reset/halt/motion authorization. Không nghiêng hướng hoặc nhấn dead-man.

Khi A đã identity PASS và hiển thị **READY**, giữ tay nhả/Neutral rồi chuyển sang
B và **nhấn Enter một lần**. Không có hạn phản ứng dưới giây. B gửi newline-prelude
`trace arm` một lần; phải `BT_ARM result=1`. Arm chỉ được chấp nhận khi Bridge
quan sát HAND/READY và released-Neutral context phù hợp, không grant authority.
Arm bị từ chối: giữ evidence, dừng; không reset/rearm thử vận may.

Sau ARM, **không cần theo dõi liên tục hoặc canh thời điểm incident**:

- Bridge tự đóng băng sự kiện đầu tiên, giữ nguyên qua các sự kiện sau.
- Sau khi STOP/LINK_FAULT được nộp UART, logger xuất một record114 words qua15
  chunks, có BEGIN/END và checksum. B tự kiểm đủ dữ liệu, lưu `first_incident.json`
  và `console.log`, rồi kết thúc. `tx_ok` chỉ chứng minh driver submission.
- Nếu không có record đầy đủ trong120s sau arm, B tự kết thúc với status chưa đủ
  evidence. Không lặp diagnostic/powered trial. A180s để bao phủ setup+window;
  cứ để A tự kết thúc sau B, không cần Ctrl+C đúng lúc.

Cả khi incident xảy ra, **VM luôn ngắt**, không thử gesture để kiểm tiếp. Capture
complete/Ctrl+C không phải STOP. Nếu phải ngắt vì bất thường, giữ status raw FAIL/
INTERRUPTED và ghi operator interruption riêng, không sửa file gốc.

## 4. Terminal C — chỉ đọc evidence và kết thúc

Sau A/B kết thúc, đọc summary offline:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B - <<'PY'
from pathlib import Path
import json,hashlib
root=Path('docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/bridge_trace_stackfix_20261215_01/diagnostic_after_identity_once/console')
items=list(root.glob('incident_*/result.json'))
assert len(items)==1,'Preserve all; report exact incident folder, do not auto-select another run'
p=items[0];r=json.loads(p.read_text());print(r['status']);print('Evidence:',p.parent)
for name,a in r['files'].items():
    f=p.parent/name;assert f.stat().st_size==a['bytes'] and hashlib.sha256(f.read_bytes()).hexdigest()==a['sha256']
f=p.parent/'first_incident.json'
if f.exists():
    d=json.loads(f.read_text())
    for k in ('reason','detail','armed_at','event_at','tx_at','tx_type','tx_source','tx_ok',
              'status_session_hi','status_session_lo','status_beacon','status_state',
              'hand_session_hi','hand_session_lo','hand_beacon','hand_flags','hand_age',
              'rf_suspensions','rf_send_errors','rf_timeouts','cb_latency','rf_event_age'):
        print(k,d[k])
else:print('No complete trace. No reason attribution or powered admission.')
PY
```

Gửi folder deployment, console `incident_*`, context `capture_*`, cùng xác nhận
VM ngắt và Hand released/Neutral. Không cần thêm serial Hand/logic analyzer hoặc
cold boot. Giữ nguyên candidate và tất cả raw artifacts.

Reason1=RF suspension/send-error;2=UART byte parser;3=UART idle partial expiry;
4=RF decode;5=UART line event;6=Hand STOP;7=Voice dispatcher STOP;8=hard Bridge
fault. `detail` âm được lưu dạnguint32: ví dụ4294967293 là CRC(-3). Full field
schema và reason mapping nằm trong manifest. Bridge arrival/callback ticks và
STM32 beacon thuộc các clock khác nhau; không trừ chéo để suy network latency.

Sau một first-incident record, ưu tiên một correction có căn cứ hoặc khuyến nghị
fallback rõ ràng. Không tự bước sang powered, flash mới, tuning deadline hoặc
mở campaign diagnostic tiếp. V1 rollback vẫn chỉ là artifact, chưa được triển khai.
