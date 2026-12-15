# HAND RF4 two-stage — manual operator runbook

**15December: baseline120s COMPLETE nhưng original zero-incident gate FAIL.**
335 pairs: soft+1/resync+2/stops+2, hai Bridge STOP/retirements; source nguyên nhân
chưa xác định. Không chạy lại deployment/reset/baseline. Operator đã duyệt riêng
một limited powered functional rehearsal với admission10s live và abort nghiêm:
[dùng runbook A/B/C riêng này](B_LITE_HAND_RF4_LIMITED_REHEARSAL_RUNBOOK.md).
Mục3 và tiêu chí baseline dưới đây giữ nguyên FAIL; approval mới không đổi gate
cũ hoặc mở quyền powered ngoài đúng phiên chức năng được giới hạn.

**RF4 deployment CLOSED — Hand MAC/flash/full readback và Bridge prior-write/MAC/full identity PASS.**
Bridge recovery `readback_bridge_pl2mf0zk`: boot25984/partition3072/app811344 đúng
bytes/SHA,10 verified cached chunks +128 missing live reads519504bytes; không phải
all-live reread hoặc communication acceptance. Hand772608/f5dfbd47… và Bridge
811344/d17b2971… đã identity PASS; STM Option C38092 giữ nguyên. Mọi FAIL gốc giữ nguyên.
[Offline closeout](evidence/B_LITE/HAND_INTERACTIVE_V2/rf4_deployment_closeout_20261215_01/verification.json).

**Operator đã duyệt đúng một Bridge application reset/startup và mục2–3.**
Không chạy lại mục1/deployment, không Hand/STM reset, trace ARM, first-incident,
cold-boot hoặc retry campaign. Home Wi-Fi, VM ngắt vật lý, Hand nhả/Neutral.
Powered vẫn BLOCKED đến khi baseline PASS được review và có approval riêng.

Không chạy hardware commands trong Codex. Giữ STM32 Option C38092, Hand V2
classifier/calibration/gesture rules, Voice và mọi artifact/evidence/V1 rollback.
Đây là một cặp Hand+Bridge RF4; không dùng mixed RF3/RF4 để kiểm motion.
Không reset/cold-boot campaign, không trace ARM/first-incident capture hoặc retry.

Tất cả bước dùng **Home Wi-Fi**. Không cần kết nối wheelchair-b-lite cho HAND.
VM phải **ngắt vật lý** suốt deployment và readiness. Hand nhả dead-man, giữ
Neutral; USB logic còn nguồn. Đóng console/capture/debug trước khi deployment.

## 0. Terminal C — một Bridge-only application reset, startup8s

Bridge dự kiến còn trong RAM stub. Đóng B/các serial users; A chưa chạy. Giữ nguyên
USB port đã verified, thả BOOT; không nhấn EN/BOOT thêm. Block chỉ RTS/EN pulse
chuẩn của esptool4.13.0, không ROM connect/upload/flash. Startup detector được import
đơn thuần; không chạy first-incident workflow. ELF prefix được đối chiếu đúng
candidate RF4, app-ready và MAC/peer bắt buộc. Directory guard chặn reset lần2.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B - <<'PY'
from pathlib import Path
import datetime,hashlib,json,re,sys,time
import esptool,serial
from esptool.reset import HardReset
sys.path.insert(0,'tools')
from bridge_first_incident import StartupMonitor  # Startup detector only; no arm/session.
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert esptool.__version__=='4.13.0'
root=Path('docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/two_stage_20261215_01')
manifest=Path('docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01/final_manifest.json')
recovery=root/'readback_rf4_rom_once_20261215_01/readback_bridge_pl2mf0zk/result.json'
hand_result=root/'deploy_hand/flash_hand_en_2bxux/result.json'
assert sha(manifest)=='6316f535774e1f1ecbc0b3f8bf7bb224aed077706714f4eba744867434254025'
r=json.loads(recovery.read_text());h=json.loads(hand_result.read_text())
assert r['status'].startswith('FULL IDENTITY PASS') and r['error'] is None and r['live_mac_verified']
assert r['manifest_sha256']==sha(manifest)
assert h['status']=='HAND MAC/FLASH/FULL READBACK PASS'
assert h['manifest_sha256']=='2b1f9711efcfcb9ec908a308b61c6fdb4d9ded70447dce9e470089a534302df3'
hand_app=hand_result.parent/'hand_0x10000_readback.bin'
assert hand_app.stat().st_size==772608 and sha(hand_app)=='f5dfbd47b07f862af4a60e8a2fb478f66fa37883b1618f5fa4b05d79bd468550'
expected={
 '0x1000':(25984,'ac6262693c0dbdc8c9bfe7667b0f7ebd210d3ed001ab55906f74ba6a55ec2879'),
 '0x8000':(3072,'7f00b6c042a89b15b0cac534f82ed988caf29278ff5700b0c511eb1b5bb7c820'),
 '0x10000':(811344,'d17b297147e03b3f443e7e9ecb009b12225634109a205a5d295e113c61f4e1a3')}
assert set(r['full_readbacks'])==set(expected)
for address,(size,digest) in expected.items():
    a=r['full_readbacks'][address];f=recovery.parent/a['file']
    assert a['bytes']==size and a['sha256']==digest and f.stat().st_size==size and sha(f)==digest
m=json.loads(manifest.read_text())
elf=next(a for a in m['esp_builds']['bridge']['artifacts'] if a['path'].endswith('.elf'))
expected_elf=elf['sha256']
assert expected_elf=='1becc5d0163447f526b5f36bd41b5a0db62ce95861bd9b879d5f3e4cd33ed348'
plan=json.loads((recovery.parent/'plan.json').read_text())
port='/dev/serial/by-path/pci-0000:00:14.0-usb-0:2:1.0-port0'
assert plan['port']==port and plan['MAC']=='38:3e:51:cb:11:dc'

# One-attempt guard; preflight above is file-only.
out=root/'startup_after_identity_once'
out.mkdir(parents=True,exist_ok=False)
s=serial.Serial(port=None,baudrate=115200,timeout=0,exclusive=True)
s.dtr=False;s.rts=False;s.port=port
monitor=StartupMonitor();requested=False;error=None;observed_elf=None
checks={'app_ready':False,'Bridge_MAC_peer':False,'ELF_identity':False}
print('VM physically OFF. One Bridge application reset; startup8s. Evidence:',out,flush=True)
try:
    s.open()
    s.reset_input_buffer()  # Flush only old USB RX bytes; not a device reset.
    with (out/'boot.log').open('wb') as log:
        requested=True
        HardReset(s).reset()  # Exactly one Bridge EN pulse; no retry wrapper.
        end=time.monotonic()+8
        while time.monotonic()<end:
            data=s.read(4096)
            if data:
                log.write(data);log.flush();monitor.feed(data)
                clean=re.sub(r'\x1b\[[0-9;]*[A-Za-z]','',monitor.tail)
                if 'BT_READY export=0' in clean:raise RuntimeError('Application startup exporter init failed')
                checks['app_ready']=checks['app_ready'] or ('B_LITE_BRIDGE wire3 boot=' in clean and 'BT_READY export=1 ' in clean)
                checks['Bridge_MAC_peer']=checks['Bridge_MAC_peer'] or 'ready local=38:3e:51:cb:11:dc peer=38:18:2b:2e:e9:d4 channel=6' in clean
                found=re.search(r'ELF file SHA256:\s*([0-9a-fA-F]+)',clean)
                if found and len(found[1])>=8:
                    observed_elf=found[1].lower()
                    assert expected_elf.startswith(observed_elf),'Wrong application ELF identity'
                    checks['ELF_identity']=True
            time.sleep(.02)
        assert all(checks.values()),'Startup checks incomplete within8s: '+str(checks)
except BaseException as exc:
    error=f'{type(exc).__name__}: {exc}'
finally:
    s.close()
    ok=error is None and all(checks.values())
    status='BOOT READY; actual HAND ACK + STM32 READY + VM-OFF baseline/gate still required' if ok else 'STOP: startup incomplete/failed; no retry'
    record={'status':status,'error':error,'Bridge_reset_requested':requested,'checks':checks,
            'observed_ELF_prefix':observed_elf,'expected_ELF_sha256':expected_elf,
            'VM':'PHYSICALLY DISCONNECTED','manifest_sha256':sha(manifest),
            'recovery_result_sha256':sha(recovery),'Hand_result_sha256':sha(hand_result),
            'host_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'files':{p.name:{'bytes':p.stat().st_size,'sha256':sha(p)} for p in out.iterdir() if p.is_file()}}
    (out/'result.json').write_text(json.dumps(record,indent=2)+'\n')
    print(status,'Evidence:',out,flush=True)
    if error:print(error,flush=True)
raise SystemExit(0 if ok else 1)
PY
```

Nếu BOOT READY: bỏ qua mục1, mở Terminal B mục2; sau≥5s/readiness gửi `mode hand`
đúng1 lần. Bắt buộc actual `MODE_RESULT ... outcome=10 selected=1 state=0`, rồi giữ
B mở. Tiếp tục Terminal A baseline120s và Terminal C offline GATE ở mục3, không
thay đổi gate. Giữ released/Neutral, không press/tilt hướng. Chỉ marker startup
không chứng minh HAND/source/STM readiness hoặc communication PASS.
Nếu panic/reset-loop/wrong ELF/thiếu READY: giữ VM ngắt, lưu log và dừng; không
reset lần2 hoặc chạy B/A. Không chạy mục4 theo approval hiện tại.

## 1. Lịch sử deployment — ĐÃ HOÀN TẤT, KHÔNG CHẠY LẠI

Hai manifest stages dùng helper hiện có: stage1 chỉ Hand, giữ Bridge cũ;
stage2 chỉ Bridge, giữ Hand mới. Cả hai giữ nguyên STM32/artifacts. Stage1 chỉ
là handoff identity, **không phải runtime acceptance của mixed pair**.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_policy_retest.py --flash-hand-only \
  --manifest docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01/hand_deployment_manifest.json \
  --hand-port /dev/serial/by-path/pci-0000:00:14.0-usb-0:4:1.0-port0 \
  --esp-baud 38400 --esp-timeout 300 --esp-read-chunk 32768 \
  --session docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/two_stage_20261215_01/deploy_hand
```

Bắt buộc Hand MAC **38:18:2b:2e:e9:d4**, MAC/FLASH/FULL READBACK PASS.
Nếu lỗi, dừng/lưu evidence, giữ VM ngắt; không tự retry/reset/rollback.
**Chỉ sau Hand PASS**, cùng Terminal C:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_policy_retest.py --flash-bridge-only \
  --manifest docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01/final_manifest.json \
  --bridge-port /dev/serial/by-path/pci-0000:00:14.0-usb-0:2:1.0-port0 \
  --esp-baud 38400 --esp-timeout 300 --esp-read-chunk 32768 \
  --session docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/two_stage_20261215_01/deploy_bridge
```

Bắt buộc Bridge MAC **38:3e:51:cb:11:dc**, MAC/FLASH/FULL READBACK PASS,
đủ bootloader/partition/app theo manifest; không dùng size để phân biệt firmware.
Nếu Bridge lỗi sau Hand PASS: pair vẫn INCOMPLETE, VM giữ ngắt, không rehearsal.
Không flash/reset STM32. Sau cả hai PASS, giữ Hand yên nhả nút để calibration;
đợi ít nhất8s và readiness thực tế, không thêm cold boot. Sizes/SHA chính xác
nằm trong bảng candidate của closeout và manifest đi kèm.

Candidate identity bắt buộc:

| Board | App BIN bytes | SHA256 |
|---|---:|---|
| Hand |772608|`f5dfbd47b07f862af4a60e8a2fb478f66fa37883b1618f5fa4b05d79bd468550`|
| Bridge corrected |811344|`d17b297147e03b3f443e7e9ecb009b12225634109a205a5d295e113c61f4e1a3`|

**Không dùng Bridge811296/83b87b build đầu tiên: software-rejected vì FAULT/K0.**
STM32 phải giữ Option C38092 SHA
`1bfef6812cfd4ce18af778609ea82a28e7548d3b69043e16b54783f220e5e647`.

## 2. Terminal B — console; VM vẫn ngắt, Home Wi-Fi

Đây là cùng console nonblocking; thêm newline prelude đồng bộ line và log full
TX byte count. Không automatic retry, không coi LOCAL TX là central ACK. Prelude
chỉ kết thúc dòng dở; không sửa protocol hoặc thay thế source/stationary gates.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B -u -c '
from pathlib import Path
import datetime, select, serial, sys, tempfile, time, os
root=Path("docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/two_stage_20261215_01/console")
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
  --manifest docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01/final_manifest.json \
  --stlink 37FF71064E57343643E71443 --seconds 120 --interval 0.25 --quiet \
  --session docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/two_stage_20261215_01/readiness_once
```

Chờ A tự kết thúc; không mode command khác. A lưu snapshot88 + companion45 cùng
ACK/tick, phase/queue/proof fields. Terminal C chạy gate **offline** sau A:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B - <<'GATE'
from pathlib import Path
import hashlib,json
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
M=Path('docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01/final_manifest.json')
root=Path('docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/two_stage_20261215_01/readiness_once')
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
  --manifest docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01/final_manifest.json \
  --stlink 37FF71064E57343643E71443 --seconds 180 --interval 0.25 --quiet \
  --session docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/two_stage_20261215_01/powered_once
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
