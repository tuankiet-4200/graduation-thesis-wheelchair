Đã chuẩn bị offline; chưa chạy phần cứng. Chỉ vận hành sau khi người vận hành duyệt
đúng phạm vi một phiên VM-OFF. Giữ VM ngắt vật lý suốt phiên.

Mở ba terminal **Bash**. Khi còn ở Wi-Fi nhà, lưu toàn bộ tài liệu này và chuẩn bị
đủ A/B/C; chạy **C0 → B → A → C1 → C2 → C3 → C4 → review offline**. Chỉ một lượt
sang SoftAP rồi về nhà. Giữ yên lặng đến READY; âm lượng mic giữ27% như checkpoint.
Không sửa VAD/firmware/deadline hay dùng lại phiên ABORT. Mỗi block lỗi thì dừng.
STOP UDP mới ở C1 chỉ kiểm kết nối của phiên mới; scope STOP idle cũ đã được ghi nhận.
Sau START dùng timer STOP có sẵn200ms, không đợi nhận dạng giọng nói vượt Monitor440ms.
Lệnh và tiêu chí chi tiết nằm dưới; không có lệnh nào đã được Codex thực thi.

# Voice PC V2 → RF4 VM-OFF integration —16 December2026

Prepared ONE manual session; execution requires operator approval; **not executed by Codex**. VM must remain
**physically disconnected throughout**, Hand released/Neutral, no rider. Save this
entire local file before leaving Home Wi-Fi. `wheelchair-b-lite` has no Internet.
Read all sections first. Open three Bash terminals A/B/C. Run **C0 → B → A → C1–C4**.
No build, flash, intentional reset, readback, HAND baseline, mock retest or powered test.

Retain Hand772608/f5dfbd47…, Bridge811344/d17b2971…, STM Option C38092/1bfef681…;
manifest SHA2566316f535774e1f1ecbc0b3f8bf7bb224aed077706714f4eba744867434254025.
PC3cf6a8de/tag `demo-voice-pc-offline-v2`; HAND83314ff9/tag
`demo-hand-rf4-observed-v2`. Completed checkpoint preflight and deployment identity
are reused, not presented as a new live flash identity check.

Prior aborted sessions remain unchanged. New session uses
`voice_pc_v2_vmoff_20261216_01`; `parent_preservation.json` inventories every
file of the previous aborted continuation. Its ACK cannot authorize this session.

Pre-ACK corrupted/truncated ROM data is retained separately in
`startup_through_ack.bin`/`startup_pre_ack_summary.json`, including the ACK boundary;
raw `console.log` plus UTC/byte-offset `console_rx.jsonl` retain the whole session.
Fragment counts do not establish physical reset counts or a firmware cause. A panic
or complete SW reset loop before ACK still fails. **Any boot/reset/panic after the
fresh actual ACK aborts**, as do mode loss, fault, invalid output or stale telemetry.
No retry/re-arm. First cause remains latched in `ABORT.json`.

The per-session operator launcher only supervises the existing unchanged CLI,
inherits terminal input and interrupts it on failed live gates. It never grants
motion authority, changes network protocol or extends a device deadline. Keyboard
`/stop`, Ctrl+C and central fail-closed timeouts remain required; host sampling and
SIGINT are not hard real-time STOP guarantees. If abort occurs, VM stays disconnected,
end PC/A/B, return Home and preserve all evidence. Do not clear faults or reset.

## C0 — Home Wi-Fi, VM disconnected: reuse preflight and prepare once

Close old console/debug/PC client processes without resetting boards. Do not open
serial or microphone yet. This block verifies the checkpoint is still unchanged,
checks the saved Home/AP profile, and records one operator attestation. Powersave
accepts `disable`, `disabled`, `2` and `2 (disable)`; default/enable fail.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B - <<'PY0'
from pathlib import Path
import hashlib,json,os,subprocess,sys
p=Path('docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01');sys.path.insert(0,str(p))
from session_support import powersave_disabled,utc
r=json.loads((p/'compatibility.json').read_text());old=json.loads((p/'setup.json').read_text())
V=Path(r['PC_production_root']);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=V,text=True).strip()==r['PC_checkpoint_commit']
assert subprocess.check_output(['git','rev-parse','demo-voice-pc-offline-v2^{}'],cwd=V,text=True).strip()==r['PC_checkpoint_commit']
for f,h in r['PC_source_hashes'].items():assert sha(Path(f))==h,'PC changed: '+f

assert not subprocess.check_output(['git','status','--porcelain'],cwd=V,text=True).strip(),'Voice worktree changed'
prep=json.loads((p/'preparation.json').read_text())
for name,h in prep['reused_helpers'].items():assert sha(p/name)==h,'Helper changed: '+name
assert sha(Path('docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01/final_manifest.json'))==r['manifest_sha256']
for entry in [*r['artifacts'].values(),*r['reused_deployment_identity'].values()]:assert sha(Path(entry['path']))==entry['sha256']
w=Path(r['whisper']['root'])
assert sha(w/'build/bin/whisper-cli')==r['whisper']['binary_sha256']
assert sha(w/'models/ggml-tiny.en.bin')==r['whisper']['model_sha256']
proof=json.loads((p/'parent_preservation.json').read_text())
for name,item in proof['files'].items():
    f=Path(proof['parent'])/name
    assert f.stat().st_size==item['bytes'] and sha(f)==item['sha256'],'Old evidence changed: '+name

# Reuse completed preflight/identity. No new board connection or flash readback.
env={**os.environ,'LC_ALL':'C'}
def cmd(a):return subprocess.check_output(a,text=True,env=env).strip()
dev=old['wifi_device'];home=cmd(['nmcli','--escape','no','-g','GENERAL.CONNECTION','device','show',dev])
assert home==old['home_connection'] and home!='wheelchair-b-lite','Start on saved Home Wi-Fi'
power=cmd(['nmcli','-g','802-11-wireless.powersave','connection','show','id','wheelchair-b-lite'])
assert powersave_disabled(power),'AP profile powersave must be disable or2: '+power
assert not (p/'ABORT.json').exists() and not (p/'console_once.json').exists(),'One continuation only'
print('Approve ONE manual Voice VM-OFF session; VM physically disconnected; Hand released/Neutral; NO reprogramming since verified RF4 identity. Enter PREPARED:',flush=True)
with open('/dev/tty') as tty:assert tty.readline().strip()=='PREPARED'
with (p/'home_ready.json').open('x') as f:json.dump({'host_utc':utc(),'home_connection':home,'wifi_device':dev,'profile_powersave':power,'VM':'PHYSICALLY DISCONNECTED','firmware_unchanged_operator_attested':True},f);f.write('\n')
print('PREPARED. Stay Home: open B, wait fresh actual ACK, then start A.')
PY0
```

## B — Home Wi-Fi, VM disconnected: open console once and keep open

One newline-prelude mode request after the existing5s readiness delay; actual ACK
must be outcome10/selected4/state0 within5s. Do not touch DTR/RTS or reset controls.
Wait for `FRESH ACTUAL VOICE ACK PASS` before opening A. No trace ARM.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u - <<'PYB'
from pathlib import Path
import json,os,sys,time
import serial
p=Path('docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01');sys.path.insert(0,str(p))
from session_support import ConsoleGuard,StopSession,latch,preack_summary,save,utc
assert (p/'home_ready.json').is_file(),'Run C0 on Home first'
with (p/'console_once.json').open('x') as f:json.dump({'host_utc':utc()},f)
s=serial.Serial(port=None,baudrate=115200,timeout=0,exclusive=True)
s.dtr=False;s.rts=False;s.port='/dev/serial/by-path/pci-0000:00:14.0-usb-0:2:1.0-port0'
g=ConsoleGuard();sent=None;heartbeat=0
try:
    s.open();opened=time.monotonic()
    with (p/'console.log').open('xb') as raw, (p/'console_rx.jsonl').open('x') as times:
        print('VM OFF. One console open; readiness5s; one VOICE request. Keep B open.',flush=True)
        while True:
            if (p/'ABORT.json').exists():raise StopSession('Another terminal latched ABORT')
            data=s.read(4096);now=time.monotonic()
            if data:
                offset=raw.tell();raw.write(data);raw.flush()
                times.write(json.dumps({'host_utc':utc(),'offset':offset,'bytes':len(data),'after_ACK':g.ack is not None})+'\n');times.flush()
                print(data.decode(errors='replace'),end='',flush=True)
                ack=g.feed(data)
                if ack:
                    with (p/'mode_results.jsonl').open('x') as f:f.write(json.dumps(ack)+'\n')
                    before=(p/'console.log').read_bytes()[:g.ack_end]
                    (p/'startup_through_ack.bin').write_bytes(before)
                    save(p/'startup_pre_ack_summary.json',preack_summary(before))
                    save(p/'ack_boundary.json',{'raw_byte_offset_after_ACK':g.ack_end,'host_utc':utc()})
                    print('\nFRESH ACTUAL VOICE ACK PASS. Startup anomalies saved separately. Keep B open.',flush=True)
            if sent is None and now-opened>=5:
                g.command_sent();wire=b'\nmode voice\n';sent=now;n=s.write(wire);s.flush()
                save(p/'local_tx.json',{'host_utc':utc(),'bytes':n,'hex':wire.hex(),'command':'mode voice'})
                if n!=len(wire):raise StopSession('Partial mode command; no retry')
            if sent is not None and g.ack is None and now-sent>5:raise StopSession('No actual VOICE ACK within5s; no retry')
            if now-heartbeat>=.25:
                save(p/'console_live.json',{'host_utc':utc(),'ACK':g.ack is not None});heartbeat=now
            time.sleep(.02)
except KeyboardInterrupt:
    if not (p/'operator_finished.json').exists():latch(p,'B','Console interrupted before completed procedure')
except BaseException as exc:
    latch(p,'B',str(exc));save(p/'console_error.json',{'host_utc':utc(),'error':str(exc)});raise
finally:
    s.close()
    if not (p/'startup_through_ack.bin').exists() and (p/'console.log').exists():
        before=(p/'console.log').read_bytes()[:g.ack_end];(p/'startup_through_ack.bin').write_bytes(before)
        save(p/'startup_pre_ack_summary.json',preack_summary(before))
    save(p/'console_ended.json',{'host_utc':utc(),'ACK':g.ack is not None})
PYB
```

## A — Home Wi-Fi, VM disconnected: existing snapshot-only capture

Reuses the existing88-word snapshot/45-word companion and output checks. HOTPLUG;
writes only the diagnostic request RAM, no halt/upload/reset/flash reads. Profile2
is the retained powered image with physical motor VM absent. Keep A/B running
through the AP visit. Capture has the existing fixed300s budget, no extension.
Complete the short steps below promptly; expiry aborts rather than silently losing
telemetry. A CLI failure is preserved, never retried as a new capture.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B -u - <<'PY'
from pathlib import Path
import datetime,hashlib,json,subprocess,sys,time
sys.path.insert(0,'tools')
import b2_hardware as hw
R=Path.cwd();p=R/'docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01'
sys.path.insert(0,str(p))
from session_support import check_console,check_sample,latch,StopSession
r=json.loads((p/'compatibility.json').read_text());check_console(p)
out=p/'capture';out.mkdir(exist_ok=False)
layout=r['schema_snapshot'];diag=r['schema_diagnostics'];addr=layout['addresses']
cli=hw.programmer_cli();events=[];samples=[];status='IN PROGRESS';started=time.monotonic();base_starts=None;last_tick=None
def run(args):
    argv=[str(cli),'-c','port=SWD','sn=37FF71064E57343643E71443','mode=HOTPLUG','freq=4000',*map(str,args)]
    at=datetime.datetime.now(datetime.timezone.utc).isoformat();begin=time.monotonic();log=out/f'cli_{len(events):04d}.txt'
    try:
        proc=subprocess.run(argv,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=5);data=proc.stdout;code=proc.returncode
    except subprocess.TimeoutExpired as exc:data=exc.output or b'';code=124
    log.write_bytes(data);events.append({'argv':argv,'at_utc':at,'elapsed_s':time.monotonic()-begin,'exit_code':code,'log':log.name,'sha256':hw.sha(log)})
    assert code==0,hw.cli_failure(data,code)
    return data.decode(errors='replace')
try:
    current=hw.decode(run(['-r32',hex(addr['g_b2_snapshot_request']),4]),addr['g_b2_snapshot_request'],1)[0]
    while time.monotonic()-started<298 and len(samples)<1000:
        check_console(p)
        current=(current+1)&0xffffffff or 1;run(['-w32',hex(addr['g_b2_snapshot_request']),hex(current)])
        for attempt in range(4):
            values=hw.decode(run(['-r32',hex(addr['g_b2_snapshot']),layout['words']*4]),addr['g_b2_snapshot'],layout['words'])
            s={name:v if kind=='uint32_t' or v<0x80000000 else v-0x100000000 for (kind,name),v in zip(layout['fields'],values)}
            if s['ack']==current:break
            time.sleep(.02)
        assert s['ack']==current,'Snapshot handshake failed'
        values=hw.decode(run(['-r32',hex(diag['address']),diag['words']*4]),diag['address'],diag['words']);d=dict(zip((name for _,name in diag['fields']),values))
        assert d['version']==diag['version'] and d['ack']==current,'Companion/schema mismatch'
        row={'host_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'host_elapsed_s':time.monotonic()-started,'snapshot':s,'diagnostics':d};samples.append(row)
        with (out/'snapshots.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
        check_sample(row,allow_forward=(p/'pc/forward/started.json').exists())
        if base_starts is None:base_starts=s['starts']
        delta=(s['starts']-base_starts)&0xffffffff
        assert delta <= int((p/'pc/forward/started.json').exists()),'Unexpected/repeated START'
        if last_tick is not None:assert 0<((s['tick']-last_tick)&0xffffffff)<0x80000000,'Central tick reset/stall'
        last_tick=s['tick']
        print({k:s[k] for k in ('tick','starts','authorized','command','motion_state','output_inhibited','icr_fault')},flush=True)
        time.sleep(.20)
    assert samples,'No telemetry'
    raise StopSession('Fixed300s capture budget ended; no extension/retry')
except BaseException as exc:
    status='FAIL/INTERRUPTED: '+type(exc).__name__+': '+str(exc)
    if not (isinstance(exc,KeyboardInterrupt) and (p/'operator_finished.json').exists()):latch(p,'A',status)
    raise
finally:
    files={f.name:{'bytes':f.stat().st_size,'sha256':hw.sha(f)} for f in out.iterdir() if f.is_file()}
    (out/'manifest.json').write_text(json.dumps({'status':status,'samples':len(samples),'commands':events,'files':files,'identity_scope':'Prior deployment identity reused; no new live readback','identity_references':r['reused_deployment_identity'],'firmware_manifest_sha256':r['manifest_sha256'],'PC_commit':r['PC_checkpoint_commit'],'VM':'PHYSICALLY DISCONNECTED','capture_kind':'snapshot-only/no reset; writes only diagnostic request RAM'},indent=2)+'\n')
    print('Evidence:',out,status,flush=True)
PY
```

## C1 — Home → wheelchair-b-lite, VM disconnected: live gate then UDP STOP

Wait until A has at least5s current samples. The existing5s admission requires
modeVOICE/profile2, inhibited settled outputs/no authority/no fault and unchanged
START/generation/hard/UART/parser/overflow counters. It does not substitute a HAND
zero-incident gate; all soft incidents/session transitions remain in evidence.
This block switches Wi-Fi once and sends one restrictive connectivity STOP.

```bash
cd /home/kietnt/Projects/graduation-thesis-voice
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools/voice
source tools/voice/demo.env
export VOICE_VM_SESSION=/home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01
VOICE_HOME=$(python3 -B -c 'import json,sys;print(json.load(open(sys.argv[1]))["home_connection"])' "$VOICE_VM_SESSION/home_ready.json")
VOICE_WIFI_IF=$(python3 -B -c 'import json,sys;print(json.load(open(sys.argv[1]))["wifi_device"])' "$VOICE_VM_SESSION/home_ready.json")
(
  set -e
  python3 -B - "$VOICE_VM_SESSION" <<'PYA'
import sys
from pathlib import Path
sys.path.insert(0,sys.argv[1]);from session_support import admit
print('Fresh existing Voice5s output-off admission PASS at tick',admit(Path(sys.argv[1])))
PYA
  nmcli --wait 20 connection up id wheelchair-b-lite
  test "$(LC_ALL=C nmcli --escape no -g GENERAL.CONNECTION device show "$VOICE_WIFI_IF")" = wheelchair-b-lite
  python3 -B - "$VOICE_VM_SESSION" <<'PYW'
import subprocess,sys
sys.path.insert(0,sys.argv[1]);from session_support import powersave_disabled
value=subprocess.check_output(['nmcli','-g','802-11-wireless.powersave','connection','show','id','wheelchair-b-lite'],text=True)
assert powersave_disabled(value),value
PYW
  test "$(LC_ALL=C iw dev "$VOICE_WIFI_IF" get power_save)" = 'Power save: off'
  python3 -B "$VOICE_VM_SESSION/run_pc.py" udp_stop
)
```

Require actual central STOPPED, modeVOICE/stateIDLE/active0/empty token and exit0.
At the launcher review prompt type `PASS` only if that result is visible; otherwise
`FAIL` and end. This records preliminary operator review, not hardware acceptance.
Any command block failure ends the visit; do not skip to the next block.

## C2 — wheelchair-b-lite, VM disconnected: microphone pending/cancel and idle STOP

```bash
python3 -B "$VOICE_VM_SESSION/run_pc.py" mic_idle
```

Wait READY. Say **Forward** once; require PENDING with exact confirmation ID.
Type **`/cancel`**, never `/confirm` in this persistent step. Then say **Stop** while
idle; require actual device STOP confirmed (not LOCAL). Type **`/quit`** for exit0.
At the review prompt type PASS only for all these results. No repeated alias or
mock campaign, `/resume`, second attempt or movement confirmation. Full diagnostic
JSON is `pc/mic_idle/events.jsonl`; human console stays readable and stdin direct.
Fail-closed/uncertainty/nonzero exit aborts and preserves the actual reason.

## C3 — wheelchair-b-lite, VM disconnected: ONE spoken Forward + timer STOP

This command rechecks the same fresh5s safe admission before launch. Existing
push-to-talk only: Enter to record, say Forward, Enter to finish. Review transcript
and parsed FORWARD; manually type the exact `/confirm ID` within10s. A wrong result
means cancel/end, not retry. No automatic confirmation or replay.

```bash
python3 -B "$VOICE_VM_SESSION/run_pc.py" forward
```

Require actual STM32 ACCEPTED, then STOPPED/IDLE/active0/empty token and exit0.
The existing `--vmoff-check stop` sends priority STOP200ms after START send; this
is not guaranteed UDP/physical STOP latency. VM-OFF means Motor Monitor440ms may
correctly fault if STOP is delayed: preserve FIRST_FAULT and abort, no clear/bypass.
Never wait for spoken STOP during this active VM-OFF step. The retained powered
image may enable PI/STBY/PWM logically; this is not physical motion acceptance.
Heartbeat50ms, UART120/160/200ms, source freshness, explicit confirmation, PWM cap,
Monitor and Voice4s stay unchanged. At review type PASS only for the required results.

## C4 / A / B — VM disconnected: safe tail, close and return Home

```bash
python3 -B - "$VOICE_VM_SESSION" <<'PYE'
import json,sys,time
from pathlib import Path
sys.path.insert(0,sys.argv[1]);from session_support import admit,save,utc
p=Path(sys.argv[1])
assert json.loads((p/'pc/forward/result.json').read_text())['operator_review']=='PASS'
print('Keep VM physically disconnected; retain a further5s safe tail.')
time.sleep(5)
print('Fresh settled output-off tail at tick',admit(p))
save(p/'operator_finished.json',{'host_utc':utc(),'scope':'VM-OFF only; preliminary results require offline correlation'})
PYE
# Only after the success message: Ctrl+C A, then Ctrl+C B. Keep VM OFF.
# If anything aborted, also close A/B; preserve raw status/ABORT and do not retry.
nmcli --wait 20 connection up id "$VOICE_HOME"
printf 'Preserve evidence: %s\n' "$VOICE_VM_SESSION"
```

## Offline review — Home Wi-Fi, VM remains disconnected

After all three processes end, run this file-only evidence check in C. It verifies
the original files and recorded capture hashes, rechecks every saved sample and
writes a separate inventory/summary. It does not issue a hardware acceptance verdict.
Even if an assertion fails, preserve that failure and all originals.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B - <<'PYR'
from pathlib import Path
import hashlib,json,sys
p=Path('docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01')
sys.path.insert(0,str(p));from session_support import check_sample,complete_rows,utc
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
proof=json.loads((p/'parent_preservation.json').read_text())
for name,identity in proof['files'].items():
    f=Path(proof['parent'])/name
    assert f.stat().st_size==identity['bytes'] and sha(f)==identity['sha256'],'Original changed: '+name
m=json.loads((p/'capture/manifest.json').read_text())
for name,identity in m['files'].items():
    f=p/'capture'/name
    assert f.stat().st_size==identity['bytes'] and sha(f)==identity['sha256'],'Capture changed: '+name
rows=complete_rows(p/'capture/snapshots.jsonl',limit=100000000)
assert rows,'No saved samples'
violations=[]
for i,row in enumerate(rows):
    try:check_sample(row,allow_forward=True)
    except Exception as exc:violations.append({'index':i,'tick':row['snapshot']['tick'],'reason':str(exc)})
keys=('starts','icr_starts','icr_stops','comm_soft','comm_resyncs','comm_hard','uart_errors','parse_errors','overflows')
summary={'host_utc':utc(),'scope':'OFFLINE EVIDENCE CHECK ONLY; no hardware verdict','capture_status':m['status'],'sample_count':len(rows),'first_tick':rows[0]['snapshot']['tick'],'last_tick':rows[-1]['snapshot']['tick'],'deltas':{k:(rows[-1]['snapshot'][k]-rows[0]['snapshot'][k])&0xffffffff for k in keys},'sample_violations':violations,'abort_latched':(p/'ABORT.json').exists(),'files':{str(f.relative_to(p)):{'bytes':f.stat().st_size,'sha256':sha(f)} for f in sorted(p.rglob('*')) if f.is_file()}}
with (p/'offline_inventory.json').open('x') as f:json.dump(summary,f,indent=2);f.write('\n')
print(json.dumps({k:v for k,v in summary.items() if k!='files'},indent=2))
PYR
```

1. Preserve any `ABORT.json`, actual PC exit/status and capture interruption unchanged.
   Successful operator closure may leave capture FAIL/INTERRUPTED due to Ctrl+C;
   classify it separately, never rewrite the raw status. No PASS if safety gate fails.
2. Verify `parent_preservation.json` against every inventoried prior-session file. Compare reused
   compatibility/setup and exact RF4/PC identities. Hash all new files into a new
   inventory after closing A/B; never edit original artifacts or remove bad samples.
3. Correlate console UTC/ACK boundary, PC sessions/request_trace and raw88+45 CLI
   dumps/snapshot ACKs. Review pre-ACK anomalies separately; require no post-ACK
   reset/panic/mode loss, fault, telemetry gap or output-invariant violation.
4. Require UDP central STOPPED; mic pending→operator cancel without START and idle
   spoken device STOP; exactly one subsequent FORWARD START with correct targets,
   actual ACCEPTED and timer STOPPED. Report start_ms/stop_ms, duration and final
   inhibited/settled tail. Compare STOP with genuine beacon+160ms/RX200ms and
   communication counters: ACK alone does not prove active STOP rather than expiry.
5. Preserve all comm_soft/resync/STOP/session deltas without imposing or claiming a
   new zero-incident HAND acceptance. A sampled short active interval may be missed;
   counters/timestamps/PC and raw proof must agree or classification stays incomplete.

Only scoped VM-OFF Voice command/STOP integration can close here. No physical
motors, active spoken STOP, statistical recognition accuracy, acoustic STOP bound
or full safety acceptance is inferred. Powered testing needs separate approval.
