# RF4 — thu evidence chức năng bằng capture thụ động

**HAND workstream CLOSED by operator decision15December.** This session executed:
capture_q6y6f0tb289 pairs, no new START; admission FAIL, no instrumented motion.
Do not repeat this procedure. Retain RF4 and all failures/operator observations;
use [HAND closeout](B_LITE_HAND_RF4_WORKSTREAM_CLOSEOUT.md) and proceed to
[independent Voice integration](B_LITE_VOICE_PHYSICAL_INTEGRATION_RUNBOOK.md).
Earlier proposed procedure below is historical.

**Thủ tục đề xuất, chờ operator duyệt trước VM ON.** Giữ VM ngắt vật lý khi đọc
và chuẩn bị. Retain RF4 Hand772608/Bridge811344/STM32 Option C38092; V1 rollback
và redeployment bị hủy. Không sửa/chạy lại rehearsal wrapper, không build/flash/
reset/K0, source-loss test hoặc tuning. Không thực thi hardware commands trong Codex.

Operator đã quan sát đủ4 hướng/hai bánh đúng chiều, Neutral STOP và chọn4 hướng
cùng một hold, release STOP; đôi lúc STOP bất ngờ khi vẫn nghiêng/giữ nút.
[Record riêng](evidence/B_LITE/HAND_INTERACTIVE_V2/rf4_operator_observations_20261215_01.json).
Ước lượng85–90% là cảm nhận không thống kê, không phải measured acceptance rate.
Baseline zero-incident120s **FAIL** và cả hai rehearsal **FAIL/INTERRUPTED** giữ nguyên.

Scope mới: ghi được những chức năng thực sự xảy ra, độc lập với communication
reliability. Không yêu cầu zero incidents suốt capture hoặc hoàn tất một chuỗi
F/B/L/R/F. Idle incidents vẫn lưu nguyên; chỉ được bắt đầu motion từ fresh READY,
released/Neutral, source/session hợp lệ, output off/fault0. Bất thường trong motion
→ release, cắt VM, kết thúc phiên; không re-arm/retry để bù case thiếu.

**Home Wi-Fi suốt phiên.** Chassis cố định, hai bánh treo, không rider; cutoff
VM trong tầm tay. Giữ USB logic, wiring/protection đã chấp nhận; không tự reset.
Một mình operator nhìn bánh/cutoff khi gesture, không cần nhìn terminal liên tục.
Chuẩn bị đủ3 terminal thật; C trước, B rồi A. Đóng các serial/debug/capture cũ.

## 1. Terminal C — tạo folder riêng; VM ngắt, nhả nút/Neutral

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B - <<'PY'
from pathlib import Path
import datetime,hashlib,json
M=Path('docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01/final_manifest.json')
assert hashlib.sha256(M.read_bytes()).hexdigest()=='6316f535774e1f1ecbc0b3f8bf7bb224aed077706714f4eba744867434254025'
assert input('Home Wi-Fi, fixture/wheels raised/no rider/cutoff ready, VM PHYSICALLY OFF, Hand released/Neutral. Nhập PREPARED: ').strip()=='PREPARED'
p=Path('docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/two_stage_20261215_01/functional_passive_once_20261215_01')
p.mkdir(parents=True,exist_ok=False)
(p/'setup.json').write_text(json.dumps({'host_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'VM_initial':'PHYSICALLY DISCONNECTED','physical_preflight_operator_confirmed':True,'purpose':'PASSIVE FUNCTIONAL EVIDENCE; not zero-incident reliability acceptance','informal_observations_record':'docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/rf4_operator_observations_20261215_01.json'},indent=2)+'\n')
print('Evidence:',p,'; mở B rồi A. Không chạy wrapper cũ.')
PY
```

Folder đã tồn tại: dừng, không xóa/đổi tên để retry. Đây là một phiên collection.

## 2. Terminal B — console HAND ACK; Home Wi-Fi, VM vẫn ngắt

Mở port với DTR/RTS inactive, không yêu cầu reset. Newline prelude và readiness
delay5s như console đã dùng; gửi đúng một `mode hand`, bắt buộc actual ACK.
Giữ B mở đến sau cutoff và đóng A; không gửi mode khác lúc đang gesture.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u - <<'PY'
from pathlib import Path
import datetime,json,re,sys,time
import serial
sys.path.insert(0,'tools')
from bridge_first_incident import StartupMonitor  # Existing panic detector only; no trace arm/export.
p=Path('docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/two_stage_20261215_01/functional_passive_once_20261215_01')
assert (p/'setup.json').is_file()
log=(p/'console.log').open('xb')
s=serial.Serial(port=None,baudrate=115200,timeout=0,exclusive=True)
s.dtr=False;s.rts=False;s.port='/dev/serial/by-path/pci-0000:00:14.0-usb-0:2:1.0-port0'
monitor=StartupMonitor();sent=None;ack=False;tail=''
try:
    s.open();opened=time.monotonic()
    print('VM OFF / Hand released-Neutral. Wait5s, one mode hand; KEEP B OPEN.',flush=True)
    while True:
        data=s.read(4096);now=time.monotonic()
        if data:
            log.write(data);log.flush();print(data.decode(errors='replace'),end='',flush=True)
            monitor.feed(data);tail=(tail+data.decode(errors='replace'))[-8192:]
        if sent is None and now-opened>=5:
            tail='';wire=b'\nmode hand\n';sent=time.monotonic()
            n=s.write(wire);s.flush()
            log.write(f'\nLOCAL_TX bytes={n} hex={wire.hex()} mono={sent}\n'.encode());log.flush()
            assert n==len(wire),'Partial TX; stop, no retry'
        if sent is not None and not ack:
            clean=re.sub(r'\x1b\[[0-9;]*[A-Za-z]','',tail)
            found=re.search(r'MODE_RESULT request=(\d+) outcome=(\d+) selected=(\d+) state=(\d+) session=([0-9a-fA-F]{16})(?![0-9a-fA-F])',clean)
            if found:
                request,outcome,selected,state=map(int,found.groups()[:4])
                assert (outcome,selected,state)==(10,1,0),'Actual HAND ACK refused'
                (p/'hand_ack.json').write_text(json.dumps({'request':request,'outcome':outcome,'selected':selected,'state':state,'session':found[5],'host_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()},indent=2)+'\n')
                ack=True;print('\nACTUAL HAND ACK PASS; mở A, VM vẫn OFF.',flush=True)
            elif now-sent>5:raise RuntimeError('No actual HAND ACK within5s; no retry')
        time.sleep(.02)
except KeyboardInterrupt:pass
except BaseException as exc:
    (p/'console_error.txt').write_text(str(exc)+'\n')
    print('\a RELEASE / CUT VM; preserve evidence, no retry.',flush=True);raise
finally:s.close();log.close()
PY
```

Không ACK/panic/serial error: VM OFF, dừng; không reset hoặc gửi lại mode command.

## 3. Terminal A — existing passive capture; Home Wi-Fi, VM ngắt khi khởi động

B đã ACK và còn mở. Đeo Hand, nhả nút/Neutral; không tilt motion khi VM OFF.
Lệnh giữ nguyên tool; không callback mới, không motion injection. Capture thực
hiện HOTPLUG full STM32 identity readback38092 và ghi snapshot88 + companion45.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
(
  set -e
  mkdir docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/two_stage_20261215_01/functional_passive_once_20261215_01/capture_once
  python3 -B -u tools/hand_v2_capture.py --capture --phase powered --startup-vm-off-confirmed \
    --manifest docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01/final_manifest.json \
    --stlink 37FF71064E57343643E71443 --seconds 90 --interval .20 --quiet \
    --session docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/two_stage_20261215_01/functional_passive_once_20261215_01/capture_once
)
```

Không dùng `--allow-fault`. Wrong identity/fault/capture failure: release/cut VM,
dừng. Dòng COMM đầu tiên có thể là lịch sử trước capture; dùng counters/timestamps
raw để phân loại, không gọi mọi dòng COMM là incident mới.

## 4. Terminal C — đọc READY hiện tại trước motion; không phải rehearsal wrapper

Đề xuất qualification chức năng ngắn: **3 cặp mới nhất cùng session/boot IDs,
fresh released source, outputs0/fault0 và progressing reports/proof**. Khoảng3
pair là xấp xỉ0.6–1s, không phải chứng nhận reliability10s/120s. Đây là thay đổi
thủ tục functional collection để operator duyệt; không sửa deadline firmware.

Block dưới chỉ đọc file, không điều khiển capture, không lưu grant/epoch, không
timed state machine hoặc audio/auto-renewal. Chạy một lần khi VM OFF. Nếu OK mới
bật VM bằng tay, giữ released/Neutral, quan sát bánh đứng yên và **chạy lại block
này khi VM ON trước press**. Không press chỉ dựa vào READY cũ hoặc thời gian đã qua.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B - <<'PY'
from pathlib import Path
import datetime,json,time
root=Path('docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/two_stage_20261215_01/functional_passive_once_20261215_01')
assert (root/'hand_ack.json').is_file() and not (root/'console_error.txt').exists()
caps=list((root/'capture_once').glob('capture_*'));assert len(caps)==1
p=caps[0]
# Briefly await an in-progress companion write; never skip a failed complete pair.
for attempt in range(10):
    rows=[json.loads(x) for x in (p/'snapshots.jsonl').read_text().splitlines()]
    ds={x['snapshot_ack']:x['diagnostics'] for x in map(json.loads,(p/'hand_diagnostics.jsonl').read_text().splitlines())}
    if len(rows)>=3 and all(x['snapshot']['ack'] in ds for x in rows[-3:]):break
    time.sleep(.05)
else:raise SystemExit('CURRENT PAIRS UNAVAILABLE: no motion; keep/cut VM OFF.')
now=datetime.datetime.now(datetime.timezone.utc)
assert 0<=(now-datetime.datetime.fromisoformat(rows[-1]['host_utc'])).total_seconds()<=1,'Capture stale: release/cut VM'
tail=rows[-3:];ss=[x['snapshot'] for x in tail];dd=[ds[s['ack']] for s in ss]
for s,d in zip(ss,dd):
    assert s['tick']==d['tick'] and s['ack']==d['ack'] and s['version']==0xB2000003 and s['profile']==2 and s['initialized']==1
    assert s['icr_state']==1 and s['feedback_valid']==1 and s['output_inhibited']==1 and s['stationary_ms']>=200
    assert not any(s[k] for k in ('authorized','intent','drive_permit','stby','ccr1','ccr2','pi_enabled_mask','faults','icr_fault','first_valid','comm_hold'))
    assert d['selected']==1 and d['released']==1 and d['flags']==1 and d['command']==d['control']==d['intent']==0 and d['accepted_live']==1
    assert (s['session_hi'],s['session_lo'])==(d['packet_session_hi'],d['packet_session_lo'])
    assert (s['session_hi']|s['session_lo']) and (d['packet_bridge_hi']|d['packet_bridge_lo']) and (d['packet_hand_hi']|d['packet_hand_lo'])
    assert ((s['tick']-d['accepted_beacon'])&0xffffffff)<160 and ((s['tick']-d['accepted_rx_at'])&0xffffffff)<200 and d['source_age']<=40
assert len({(s['session_hi'],s['session_lo'],s['starts'],s['generation']) for s in ss})==1
assert len({tuple(d[k] for k in ('packet_bridge_hi','packet_bridge_lo','packet_hand_hi','packet_hand_lo')) for d in dd})==1
assert all(b['accepted']>a['accepted'] and 0<((b['accepted_beacon']-a['accepted_beacon'])&0xffffffff)<0x80000000 for a,b in zip(dd,dd[1:]))
assert all(b['rx_bytes']>a['rx_bytes'] and 0<((b['tick']-a['tick'])&0xffffffff)<1000 for a,b in zip(ss,ss[1:]))
print('CURRENT 3 PAIRS READY/released/off/fresh ONLY; state can change after this read.')
print('ticks',[s['tick'] for s in ss],'accepted',[d['accepted'] for d in dd])
print('capture',p,'comm_soft',rows[0]['snapshot']['comm_soft'],'->',ss[-1]['comm_soft'])
print('Confirm actual Neutral/stationary wheels/cutoff before any physical action; STM32 remains motion authority.')
PY
```

Không xác nhận được fresh READY hoặc bánh đứng yên: VM OFF, dừng phiên; không thử
arm để tìm xem có chạy hay không. Nếu đang VM ON thì release/cut VM. Không có
automatic requalification hoặc retry loop. Pair đọc được không phải permission
lease; physical switch và communication không atomic, không dùng output cũ để
bypass authorization. Mọi incident của toàn capture vẫn nằm trong raw evidence.

## 5. Gesture tự nhiên — nhìn bánh/cutoff, không gõ khi motion

Sau current READY + bánh đứng yên, giữ Neutral rồi **press mới và giữ dead-man**.
Chọn hướng tự nhiên, giữ khoảng1–2s, về Neutral và đợi bánh dừng/stationary trước
hướng tiếp theo. Không chuyển thẳng direction khi chưa qua Neutral. Nếu thuận
tiện ghi đủ F/B/L/R trong cùng hold; không bắt buộc thứ tự, không bắt buộc đủ4
trong một capture và không lặp để bù coverage. Cuối một movement ngắn, **nhả nút
để kiểm release STOP**, rồi Neutral. Không cần thêm press/lệnh mới để hoàn tất
một script. Turn90/cap30s/20% PWM và toàn bộ Monitor/freshness giữ nguyên.

**STOP bất ngờ lúc đang tilt+hold, sai hướng, không STOP, fault, output bất thường
hoặc mất capture/nguồn thông tin:** nhả dead-man, **cắt VM**, kết thúc phiên.
Không nhấn lại sau incident, không chạy lại case. Nếu nhận ra retirement giữa
hai hướng khi còn giữ nút, cũng kết thúc; không thử re-arm để hoàn tất4 hướng.
Các chức năng đã ghi được trước incident vẫn được review riêng; incident không
bị xóa hoặc biến thành operator STOP.

Kết thúc bình thường cũng **release → physical VM cutoff trước đóng A/B**.
Nếu không có bất thường và cutoff đã chắc chắn, để A ghi thêm vài mẫu off/settled
(khoảng2s), rồi Ctrl+C A; sau đó Ctrl+C B. Giữ original FAIL/INTERRUPTED do Ctrl+C
và ghi nguyên nhân operator riêng. Có thể để A kết thúc90s tự nhiên nếu muốn;
capture completion không tự STOP/cắt nguồn. Nếu đang abort thì cắt VM ngay,
không chờ tail2s. Không suy ra measured STOP latency từ SWD polling.

Existing tool chỉ capture/hiển thị; **không có alarm toàn diện hoặc auto-abort**
cho mọi Bridge STOP. Operator nhìn chuyển động để abort; safety runtime/Monitor/
dead-man/cutoff vẫn hoạt động. Các incident ngắn chưa thấy sẽ được offline review,
không tự gọi thành communication PASS.

## 6. Terminal C — operator report sau cutoff và đóng capture/console

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B - <<'PY'
from pathlib import Path
import datetime,json
p=Path('docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/two_stage_20261215_01/functional_passive_once_20261215_01')
assert input('VM đã CẮT VẬT LÝ, A/B đã đóng? Nhập CUT_AND_CLOSED: ').strip()=='CUT_AND_CLOSED'
r={'host_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'VM_cut_before_closing_capture_operator_reported':True,
   'directions_observed':input('Hướng thực sự đã thấy và chiều hai bánh; mục không rõ ghi UNVERIFIED: '),
   'neutral_same_hold':input('Neutral STOP và các hướng cùng hold đã thấy? '),
   'release_stop':input('Nhả nút lúc còn motion có dừng? Hay turn đã completed trước đó? '),
   'unexpected_events':input('STOP bất ngờ/incident/sai hướng/fault; đang tilt/held hay Neutral? Ghi NONE nếu không thấy: '),
   'capture_termination':input('A tự COMPLETE / operator Ctrl+C sau cutoff / abort do bất thường: '),
   'classification':'OPERATOR REPORT ONLY; must correlate with raw capture, no measured success rate'}
with (p/'operator_report.json').open('x') as f:json.dump(r,f,ensure_ascii=False,indent=2);f.write('\n')
print('Saved',p/'operator_report.json','; preserve all raw status/files.')
PY
```

## 7. Terminal C — offline integrity/summary; không phải acceptance gate toàn phiên

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B - <<'PY'
from pathlib import Path
import hashlib,json
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
root=Path('docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/two_stage_20261215_01/functional_passive_once_20261215_01')
caps=list((root/'capture_once').glob('capture_*'));assert len(caps)==1
p=caps[0];m=json.loads((p/'manifest.json').read_text())
assert m['started_manifest_sha256']=='6316f535774e1f1ecbc0b3f8bf7bb224aed077706714f4eba744867434254025'
assert m['firmware_identity']=={'bytes':38092,'sha256':'1bfef6812cfd4ce18af778609ea82a28e7548d3b69043e16b54783f220e5e647'}
assert sha(p/'stm32_readback.bin')==m['firmware_identity']['sha256']
for name,a in m['files'].items():
    f=p/name;assert f.stat().st_size==a['bytes'] and sha(f)==a['sha256'],name
for c in m['commands']:assert sha(p/c['log'])==c['sha256'],c['log']
ss=[json.loads(x)['snapshot'] for x in (p/'snapshots.jsonl').read_text().splitlines()]
dp=p/'hand_diagnostics.jsonl'
dd={x['snapshot_ack']:x['diagnostics'] for x in map(json.loads,dp.read_text().splitlines())} if dp.exists() else {}
assert ss,'No usable snapshots; preserve failure'
def off(s):return s['output_inhibited']==1 and not any(s[k] for k in ('authorized','drive_permit','stby','ccr1','ccr2','pi_enabled_mask'))
def context(s):
    d=dd.get(s['ack']);return {k:d[k] for k in ('control','neutral','released','flags','intent','seq','accepted_live','stop_source','stop_at','comm_cause','comm_at')} if d else {'unpaired_terminal_or_missing_companion':True}
starts=[];events=[]
for a,b in zip(ss,ss[1:]):
    if b['starts']>a['starts']:starts.append(b)
    changed=[k for k in ('icr_stops','comm_soft','comm_resyncs','comm_hard','session_hi','session_lo','uart_errors','parse_errors','overflows','faults','icr_fault') if b[k]!=a[k]]
    if changed:events.append({'ack':b['ack'],'tick':b['tick'],'changes':{k:[a[k],b[k]] for k in changed},'context':context(b)})
motion=[]
for begin in starts:
    group=[s for s in ss if s['generation']==begin['generation']]
    active=[s for s in group if s['drive_permit']]
    stop=next((s for s in group if off(s) and 0<((s['stop_ms']-begin['start_ms'])&0xffffffff)<=30000),None)
    motion.append({'generation':begin['generation'],'command':begin['command'],'start_ms':begin['start_ms'],
       'start_session':[begin['session_hi'],begin['session_lo']],'stop_ms':stop['stop_ms'] if stop else None,
       'duration_ms':((stop['stop_ms']-begin['start_ms'])&0xffffffff) if stop else None,
       'active_samples':len(active),'stop_context':context(stop) if stop else None,
       'ranges':{k:[min(s[k] for s in active),max(s[k] for s in active)] for k in ('target_right_millirpm','target_left_millirpm','speed_right_millirpm','speed_left_millirpm','duty_right','duty_left','ccr1','ccr2','pi_enabled_mask')} if active else {},
       'encoder_first_last':[[active[0]['raw_a'],active[0]['raw_b']],[active[-1]['raw_a'],active[-1]['raw_b']]] if active else None})
neutral=[{'ack':s['ack'],'tick':s['tick'],'generation':s['generation'],'session':[s['session_hi'],s['session_lo']],'intent':dd[s['ack']]['intent'],'stationary_ms':s['stationary_ms']} for s in ss if s['ack'] in dd and off(s) and dd[s['ack']]['control']==dd[s['ack']]['neutral']==1]
r={'classification':'INTEGRITY + SUMMARY ONLY; scoped functions require raw-word correlation and operator report',
   'original_capture_status':m['status'],'pairs':len(dd),'snapshots':len(ss),'unpaired_ACKs':[s['ack'] for s in ss if s['ack'] not in dd],
   'nonzero_CLI_exits':[c for c in m['commands'] if c['exit_code']!=0],
   'counter_deltas':{k:ss[-1][k]-ss[0][k] for k in ('starts','icr_starts','icr_stops','comm_soft','comm_resyncs','comm_hard','uart_errors','parse_errors','overflows')},
   'motion':motion,'neutral_control_samples':neutral,'events':events,
   'fault_samples':[{'ack':s['ack'],'tick':s['tick'],'first_tick':s['first_tick'],'first_origin':s['first_origin'],'first_stage':s['first_stage'],'first_monitor_reason':s['first_monitor_reason']} for s in ss if s['faults'] or s['icr_fault'] or s['first_valid']],
   'previous_zero_incident_baseline':'FAIL unchanged','previous_rehearsals':'both FAIL/INTERRUPTED unchanged','full_safety_acceptance':'UNVERIFIED'}
with (root/'offline_summary.json').open('x') as f:json.dump(r,f,indent=2);f.write('\n')
print(json.dumps(r,indent=2));print('Send full evidence folder:',root)
PY
```

Gửi toàn folder, không chỉ console/summary. Review tiếp theo đối chiếu raw88/45
với JSON, actual START/STOP và targets F(+,+), B(−,−), L(+,−), R(−,+); sampled
RPM/encoder/PWM/PI/Monitor/output gates. Cặp Neutral/control1 + generation tiếp
theo cùng session, intent mới và operator-confirmed giữ nút mới hỗ trợ same-hold
transition; cùng session đơn độc không chứng minh giữ nút. Hand STOP source1
đơn độc cũng không chứng minh physical release; cần operator report/timing.

Mỗi chức năng được ghi **SUPPORTED / INCOMPLETE / UNVERIFIED** riêng. Summary
không tự xác nhận physical direction/STOP, không đo coast/STOP latency, không
convert raw INTERRUPTED thành PASS. Nếu có unexpected STOP, giữ các successful
segments trước đó làm evidence riêng và phân loại incident/gap, không xóa chúng
hoặc gọi toàn phiên reliability PASS. Một mẫu fault cuối có thể không có companion;
giữ mẫu đó và FIRST_FAULT, không bỏ để làm đẹp pair count.

Sau đủ scoped HAND evidence + offline review, ưu tiên ngay existing
[VOICE physical integration](B_LITE_VOICE_PHYSICAL_INTEGRATION_RUNBOOK.md), chọn
đúng manifest RF4 đã deployed và giữ admission/confirmation/STOP riêng của Voice.
Runbook Voice cũ có paths37524/36588 lịch sử: không flash theo path cũ hoặc dùng
sai identity; chuẩn bị exact current-artifact commands trước đổi sang wheelchair-b-lite.
Không thực hiện Voice tự động hoặc gộp microphone/physical STOP acceptance vào
phiên HAND này. V1 artifacts vẫn lưu làm lịch sử, không rollback/redeploy.
