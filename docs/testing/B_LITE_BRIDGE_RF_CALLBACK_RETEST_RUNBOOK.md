# HAND — Bridge RF callback recovery: operator runbook

Candidate mới **chưa flash/hardware-verified**. Hiện chỉ software/tests/build đã được
phê duyệt; các lệnh phần cứng dưới đây dành cho operator **sau phê duyệt deployment riêng**.
Không chạy lại first-incident trace, không `trace arm`, không cold-boot/reset campaign.
Giữ STM32 Option C38092/Hand771360; không flash chúng. Voice giữ nguyên và còn deferred.
Tất cả terminal dùng **Home Wi-Fi**, không cần chuyển wheelchair-b-lite.

## 1. Terminal C — Bridge-only deployment; VM ngắt vật lý

Hand nhả dead-man, giữ yên Neutral. Ngắt VM vật lý; USB logic giữ nguồn.
Đóng các console/capture cũ. Một deployment theo helper có sẵn; lỗi thì dừng/lưu
folder, không tự retry, không xóa failure. Không reset STM32 hoặc Hand.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_policy_retest.py --flash-bridge-only \
  --manifest docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/rf_callback_recovery_20261215_01/final_manifest.json \
  --bridge-port /dev/serial/by-path/pci-0000:00:14.0-usb-0:2:1.0-port0 \
  --esp-baud 38400 --esp-timeout 300 --esp-read-chunk 32768 \
  --session docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/rf_callback_recovery_20261215_01/deploy_bridge
```

Bắt buộc MAC **38:3e:51:cb:11:dc**, FLASH/VERIFY/FULL READBACK PASS,
đủ bootloader/partition/application đúng manifest. App **808832 bytes**, SHA256
`9c2a728344be0b3dd7246548fdec6b24af3685f447f6130573dd67379f3f33df`.
Không dùng size để phân biệt với candidate cũ.
Sau deployment giữ VM ngắt; không thêm reset/cold boot. Chỉ mở B khi helper đóng cổng.

## 2. Terminal B — console; VM vẫn ngắt, Home Wi-Fi

Đây là cùng console nonblocking; thêm newline prelude đồng bộ line và log full
TX byte count. Không automatic retry, không coi LOCAL TX là central ACK. Prelude
chỉ kết thúc dòng dở; không sửa protocol hoặc thay thế source/stationary gates.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B -u -c '
from pathlib import Path
import datetime, select, serial, sys, tempfile, time, os
root=Path("docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/rf_callback_recovery_20261215_01/console")
root.mkdir(parents=True,exist_ok=True)
fd,name=tempfile.mkstemp(prefix="console_",suffix=".log",dir=root);os.close(fd)
s=serial.Serial(port=None,baudrate=115200,timeout=0)
s.dtr=False;s.rts=False;s.port="/dev/serial/by-path/pci-0000:00:14.0-usb-0:2:1.0-port0"
s.open();ready=time.monotonic()+5;local_id=0
print("Evidence:",name,"; wait5s AND Bridge readiness, then mode hand ONCE")
try:
    with open(name,"ab") as f:
        while True:
            data=s.read(4096)
            if data:f.write(data);f.flush();print(data.decode(errors="replace"),end="",flush=True)
            if select.select([sys.stdin],[],[],.03)[0]:
                line=sys.stdin.readline()
                if not line:break
                line=line.strip()
                if time.monotonic()<ready:print("WAIT5s; not sent");continue
                if line not in ("mode hand","mode off"):print("Use exact mode hand/off");continue
                local_id+=1;wire=("\n"+line+"\n").encode()
                n=s.write(wire);s.flush()
                record=(datetime.datetime.now(datetime.timezone.utc).isoformat()+" LOCAL_TX id="+str(local_id)+" bytes="+str(n)+" hex="+wire.hex()+" command="+line+"\n")
                f.write(record.encode());f.flush();print(record,end="",flush=True)
                if n!=len(wire):raise RuntimeError("Partial serial TX; keep VM OFF, preserve log")
                print("Require actual MODE_RESULT; LOCAL id is not central request ID. No automatic retry.")
except KeyboardInterrupt:pass
finally:s.close();print("Evidence:",name)
'
```

Sau≥5s **và Bridge ready**, gõ `mode hand` đúng1 lần. Bắt buộc actual
`MODE_RESULT ... outcome=10 selected=1 state=0`. Không ACK sau5s: giữ B mở để lưu
log, VM giữ ngắt, dừng; **không nhập lần2** trong lần kiểm này. Giữ B mở suốt A.

## 3. Terminal A — một baseline120s; Home Wi-Fi, VM ngắt vật lý

B còn mở với HAND ACK đã nhận. Đợi released Neutral/READY ổn định ít nhất5s.
**Nhả nút và giữ Neutral suốt baseline; không press/tilt hướng khi VM-OFF.**
Powered profile có thể authorize motion dù VM ngắt, gây Monitor startup fault.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/hand_v2_capture.py --capture --phase powered --startup-vm-off-confirmed \
  --manifest docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/rf_callback_recovery_20261215_01/final_manifest.json \
  --stlink 37FF71064E57343643E71443 --seconds 120 --interval 0.25 --quiet \
  --session docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/rf_callback_recovery_20261215_01/readiness_once
```

Chờ A tự kết thúc; không mode command khác. A lưu snapshot88 + companion45 cùng
ACK/tick, phase/queue/proof fields. Terminal C chạy gate **offline** sau A:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B - <<'GATE'
from pathlib import Path
import hashlib,json
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
M=Path('docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/rf_callback_recovery_20261215_01/final_manifest.json')
root=Path('docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/rf_callback_recovery_20261215_01/readiness_once')
files=list(root.glob('capture_*/manifest.json'))
assert len(files)==1,'Expected ONE capture; preserve all and report exact session'
p=files[0];m=json.loads(p.read_text())
assert m['status'].startswith('CAPTURE COMPLETE'),m['status']
assert m['started_manifest_sha256']==sha(M)
for name,a in m['files'].items():
    f=p.parent/name;assert f.stat().st_size==a['bytes'] and sha(f)==a['sha256'],name
for c in m['commands']:assert c['exit_code']==0 and sha(p.parent/c['log'])==c['sha256']
rows=[json.loads(x) for x in (p.parent/'snapshots.jsonl').read_text().splitlines()]
ss=[x['snapshot'] for x in rows]
dd=[json.loads(x)['diagnostics'] for x in (p.parent/'hand_diagnostics.jsonl').read_text().splitlines()]
assert len(ss)==len(dd)>1 and rows[-1]['host_elapsed_s']>=110
assert all(d['version']==0xB2D20002 and d['ack']==s['ack'] and d['tick']==s['tick'] for s,d in zip(ss,dd))
assert all(s['version']==0xB2000003 and s['profile']==2 for s in ss)
assert all(not s[k] for s in ss for k in ('authorized','drive_permit','faults','icr_fault','first_valid','stby','ccr1','ccr2','pi_enabled_mask','comm_hold'))
assert all(s['feedback_valid']==1 and s['output_inhibited']==1 and s['icr_state']==1 for s in ss)
assert all(d['selected']==1 and d['released']==1 and d['flags']==1 and d['command']==0 and d['accepted_live']==1 for d in dd)
assert all(d['service_gap']<=20 and d['rx_slice_bytes_max']<=64 and d['rx_tail_batches']==d['rx_tail_bytes']==0 for d in dd)
assert all(((s['tick']-d['accepted_beacon'])&0xffffffff)<160 and ((s['tick']-d['accepted_rx_at'])&0xffffffff)<200 for s,d in zip(ss,dd))
keys=('starts','comm_soft','comm_resyncs','icr_stops','uart_errors','parse_errors','overflows')
for s in ss:
    for k in keys:
        assert s[k]==ss[0][k],f"New {k}: {ss[0][k]} -> {s[k]} at tick{s['tick']}; keep VM OFF"
assert all((s['session_hi'],s['session_lo'])==(ss[0]['session_hi'],ss[0]['session_lo']) for s in ss)
assert len({(d['packet_bridge_hi'],d['packet_bridge_lo'],d['packet_hand_hi'],d['packet_hand_lo']) for d in dd})==1
assert dd[-1]['accepted']>dd[0]['accepted'] and ss[-1]['rx_bytes']>ss[0]['rx_bytes']
assert all(d['accepted']>a['accepted'] for a,d in zip(dd,dd[1:])),'Source must progress between snapshots'
print('PASS scoped VM-OFF communication baseline ONLY:',p.parent)
for k in ('service_gap_max','rx_pending_max','rx_oldest_age_max','rx_slice_ms_max','rx_slice_bytes_max','rx_left_max','feedback_ms_max','publish_ms_max'):
    print(k,dd[0][k],'->',dd[-1][k])
print('No physical motion/STOP or full safety acceptance from this gate.')
GATE
```

Gate FAIL/new NOT FRESH/incident/mode mismatch: VM giữ ngắt, gửi deployment+A+B
để offline review; không tự reset/reflash/tăng deadline hoặc thử powered. Maxima có
thể chứa startup trước baseline; giữ giá trị đầu/cuối để phân biệt, không che event.
Polling và host timing không phải measured STM32 WCET/STOP latency.

## 4. Một rehearsal HAND powered có điều kiện

Chỉ sau baseline gate PASS, operator xác nhận HAND ACK/READY/outputs0/fault0 và đủ
các gates powered bench hiện có, phê duyệt powered rehearsal riêng sau khi xem kết quả baseline. Baseline PASS không tự cấp quyền powered.
**Home Wi-Fi, B còn mở; VM vẫn ngắt khi mở A mới**:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/hand_v2_capture.py --capture --phase powered --startup-vm-off-confirmed \
  --manifest docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/rf_callback_recovery_20261215_01/final_manifest.json \
  --stlink 37FF71064E57343643E71443 --seconds 180 --interval 0.25 --quiet \
  --session docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/rf_callback_recovery_20261215_01/powered_once
```

Sau identity readback và baseline outputs0/READY, operator mới bật VM, kiểm idle
không twitch, cutoff sẵn tay. Không reset/reflash giữa các hướng.

1. Neutral + press mới để arm; giữ dead-man, F→Neutral→B→Neutral→L→Neutral→R.
   Giữ mỗi hướng ngắn, quan sát hướng thật; hướng mới vẫn chờ stationary200ms.
2. Kiểm Neutral dừng nhưng giữ qualified control. Một ordinary direct transition
   bị từ chối: quay về Neutral thật rồi hướng mới, trong cùng hold; hướng cũ không
   tự resume. Không cố kích genuine source loss/fault trong rehearsal này.
3. Nhả dead-man để STOP; giữ Neutral rồi press mới cho một lệnh tiếp theo.
   Genuine invalid/loss/STOP/reset/expiry/fault luôn cần reauthorization gốc;
   ordinary rejected transition không được đánh đồng với genuine safety revocation.
4. Kết thúc nhả nút/Neutral, **cắt VM trước khi đóng A/B**. Capture end/Ctrl+C
   không thay thế STOP. Giữ nguyên interrupted/failure status nếu phải ngắt.

Sai hướng, unexpected START, mất STOP, bất kỳ fault/communication incident: nhả
nút+cắt VM, lưu capture và dừng một lần, không campaign retry. Gửi deployment,
readiness, powered, console và quan sát vật lý hướng/Neutral/release/recovery.
Chưa tuyên bố HAND hardware PASS trước offline review. Không thêm30s expiry/loss/
reset/PI tuning/Voice test; các scope chưa thử và full B2/ground vẫn OPEN.
