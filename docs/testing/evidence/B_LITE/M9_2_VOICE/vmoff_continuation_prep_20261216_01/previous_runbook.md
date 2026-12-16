# Voice PC checkpoint → RF4 VM-OFF —16 December2026

Prepared commands for manual operator execution/review. Codex has not run hardware.
**VM physically disconnected throughout.** No powered operation in this procedure.
Home Wi-Fi provides Codex; wheelchair-b-lite provides UDP only/no Internet. Save
this entire runbook locally before switching. No build/flash/reset/redundant readback.

Use PC tag `demo-voice-pc-offline-v1`; current RF4 final manifest
`docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01/final_manifest.json`
SHA2566316f535774e1f1ecbc0b3f8bf7bb224aed077706714f4eba744867434254025.
Hand772608/Bridge811344/STM Option C38092, prior full identity PASS reused, including
saved complete readback hashes checked offline. Operator must confirm firmware has
not changed since that verification. This is reused evidence, not a new live image
identity claim. Unexpected schema/profile/reset/fault: stop, no K0/reset/retry.
HAND released/Neutral, secured raised wheels/no rider, independent cutoff reachable.

Own Voice gates remain: actual mode ACK, current safe/settled output-off telemetry,
ARM/START central AUTHORIZED/ACCEPTED, freshness/deadlines/heartbeat/STOP. No HAND
zero-soft or READY requirement; do not relabel failed HAND baseline/rehearsals.
UART120/160/200, Motor Monitor440ms,20% PWM, Voice4s remain active even with VM OFF.

## 1. C — Home Wi-Fi / VM OFF: prepare once

Use Bash. Close old console/debug/client sessions, keep boards logically powered.
Do not start any mic/UDP app yet. This block only verifies files/dependency identities,
records the Home network and creates a NEW session; it does not contact boards.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B - <<'PY'
from pathlib import Path
import datetime,hashlib,json,os,shutil,subprocess
R=Path.cwd();V=Path('/home/kietnt/Projects/graduation-thesis-voice')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
ref=R/'docs/testing/evidence/B_LITE/M9_2_VOICE/pc_offline_checkpoint_20261216_01/compatibility.json'
r=json.loads(ref.read_text())
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=V,text=True).strip()==r['PC_checkpoint_commit']
assert subprocess.check_output(['git','rev-parse','demo-voice-pc-offline-v1^{}'],cwd=V,text=True).strip()==r['PC_checkpoint_commit']
for f,h in r['PC_source_hashes'].items():assert sha(Path(f))==h,'PC source changed: '+f
M=R/'docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01/final_manifest.json'
assert sha(M)==r['manifest_sha256']
for a in r['artifacts'].values():assert (R/a['path']).stat().st_size==a['bytes'] and sha(R/a['path'])==a['sha256']
for proof in r['reused_deployment_identity'].values():assert sha(R/proof['path'])==proof['sha256']
w=Path('/home/kietnt/Projects/voice-whisper-deps/whisper.cpp')
assert sha(w/'build/bin/whisper-cli')==r['whisper']['binary_sha256']
assert sha(w/'models/ggml-tiny.en.bin')=='921e4cf8686fdd993dcd081a5da5b6c365bfde1162e72b08d75ac75289920b1f'
for x in ('arecord','nmcli','iw'):assert shutil.which(x),x
env={**os.environ,'LC_ALL':'C'}
def cmd(a):return subprocess.check_output(a,text=True,env=env).strip()
rows=[x.split(':') for x in cmd(['nmcli','-t','-f','DEVICE,TYPE,STATE','device','status']).splitlines()]
devs=[x[0] for x in rows if len(x)==3 and x[1:]==['wifi','connected']];assert len(devs)==1
dev=devs[0];home=cmd(['nmcli','--escape','no','-g','GENERAL.CONNECTION','device','show',dev])
assert home and home not in ('--','wheelchair-b-lite'),'Start on Home Wi-Fi'
assert cmd(['nmcli','-g','802-11-wireless.powersave','connection','show','id','wheelchair-b-lite']).startswith('2'),'Existing AP profile must retain powersave off'
print('VM physically disconnected; Hand released/Neutral; same RF4 firmware/no new programming. Enter PREPARED:',flush=True)
with open('/dev/tty') as tty:assert tty.readline().strip()=='PREPARED'
p=R/'docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_checkpoint_vmoff_20261216_01'
p.mkdir(parents=True,exist_ok=False);(p/'pc').mkdir()
(p/'compatibility.json').write_bytes(ref.read_bytes())
(p/'setup.json').write_text(json.dumps({'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'VM':'PHYSICALLY DISCONNECTED','firmware_unchanged_operator_attested':True,'wifi_device':dev,'home_connection':home,'PC_commit':r['PC_checkpoint_commit'],'manifest_sha256':sha(M),'identity_scope':'Reuse prior complete verified deployment; no new live readback'},indent=2)+'\n')
print('PREPARED. Stay Home; start B then A.')
PY
```

## 2. B — Home Wi-Fi / VM OFF: one actual VOICE mode ACK, stay open

Existing serial setup/newline prelude,5s readiness delay, one command. No trace ARM.
Do not touch DTR/RTS/reset buttons. Accepted MODE_RESULT must be outcome10/selected4/
state0. Failure/panic => stop and preserve, no retry. Keep B open through AP visit.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u - <<'PY'
from pathlib import Path
import datetime,json,os,re,sys,tempfile,time
import serial
sys.path.insert(0,'tools')
from bridge_first_incident import StartupMonitor
p=Path('docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_checkpoint_vmoff_20261216_01')
assert (p/'setup.json').is_file() and not (p/'mode_results.jsonl').exists()
fd,name=tempfile.mkstemp(prefix='console_',suffix='.log',dir=p);os.close(fd)
s=serial.Serial(port=None,baudrate=115200,timeout=0,exclusive=True)
s.dtr=False;s.rts=False;s.port='/dev/serial/by-path/pci-0000:00:14.0-usb-0:2:1.0-port0'
monitor=StartupMonitor();sent=None;ack=False;tail=''
try:
    s.open();opened=time.monotonic()
    with open(name,'ab') as log:
        print('VM OFF. Wait5s; one mode voice; keep B open. Log:',name,flush=True)
        while True:
            data=s.read(4096);now=time.monotonic()
            if data:
                log.write(data);log.flush();print(data.decode(errors='replace'),end='',flush=True)
                monitor.feed(data);tail=(tail+data.decode(errors='replace'))[-8192:]
            if sent is None and now-opened>=5:
                tail='';wire=b'\nmode voice\n';sent=now;n=s.write(wire);s.flush()
                log.write((datetime.datetime.now(datetime.timezone.utc).isoformat()+f' LOCAL_TX bytes={n} hex={wire.hex()}\n').encode());log.flush()
                assert n==len(wire),'Partial TX'
            if sent is not None and not ack:
                clean=re.sub(r'\x1b\[[0-9;]*[A-Za-z]','',tail)
                match=re.search(r'MODE_RESULT request=(\d+) outcome=(\d+) selected=(\d+) state=(\d+) session=([0-9a-fA-F]{16})(?![0-9a-fA-F])',clean)
                if match:
                    q,o,m,state=map(int,match.groups()[:4]);rec={'request':q,'outcome':o,'selected':m,'state':state,'session':match[5],'host_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
                    with (p/'mode_results.jsonl').open('x') as f:f.write(json.dumps(rec)+'\n')
                    assert (o,m,state)==(10,4,0),'VOICE refused'
                    ack=True;print('\nACTUAL VOICE ACK PASS. Keep B open.',flush=True)
                elif now-sent>5:raise RuntimeError('No VOICE ACK within5s; no retry')
            time.sleep(.02)
except KeyboardInterrupt:pass
except BaseException as exc:
    (p/'console_error.json').write_text(json.dumps({'error':str(exc)})+'\n');raise
finally:
    s.close();(p/'console_ended.json').write_text(json.dumps({'host_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'ACK':ack})+'\n')
PY
```

## 3. A — Home Wi-Fi / VM OFF: existing snapshot schema, no new readback

Minimal operator snapshot-only loop reuses `b2_hardware` decoder/invariants and
request/ACK infrastructure. HOTPLUG; writes only snapshot request RAM. Prior saved
identity is explicitly reused; no flash upload/reset/halt/firmware write. It also
saves the existing45-word companion for selected mode/proof/STOP attribution.
Capture budget300s, CLI5s; automatic failure/end removes no physical power.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B -u - <<'PY'
from pathlib import Path
import datetime,hashlib,json,subprocess,sys,time
sys.path.insert(0,'tools')
import b2_hardware as hw
R=Path.cwd();p=R/'docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_checkpoint_vmoff_20261216_01'
r=json.loads((p/'compatibility.json').read_text());assert (p/'mode_results.jsonl').is_file()
out=p/'capture';out.mkdir(exist_ok=False)
layout=r['schema_snapshot'];diag=r['schema_diagnostics'];addr=layout['addresses']
cli=hw.programmer_cli();events=[];samples=[];status='IN PROGRESS';started=time.monotonic()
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
        assert not (p/'console_error.json').exists() and not (p/'console_ended.json').exists(),'Console failed/closed'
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
        assert not hw.safe_snapshot(s,'powered',layout['version']),'Output invariant'
        assert not (s['faults'] or s['icr_fault'] or s['first_valid']),'Fault; preserve FIRST_FAULT; no clear/reset'
        assert d['selected']==4,'Not VOICE'
        print({k:s[k] for k in ('tick','starts','authorized','command','motion_state','output_inhibited','icr_fault')},flush=True)
        time.sleep(.20)
    assert samples,'No telemetry';status='CAPTURE COMPLETE; offline command/STOP review required'
except BaseException as exc:status='FAIL/INTERRUPTED: '+str(exc);raise
finally:
    files={f.name:{'bytes':f.stat().st_size,'sha256':hw.sha(f)} for f in out.iterdir() if f.is_file()}
    (out/'manifest.json').write_text(json.dumps({'status':status,'samples':len(samples),'commands':events,'files':files,'identity_scope':'Prior deployment identity reused; no new live readback','identity_references':r['reused_deployment_identity'],'firmware_manifest_sha256':r['manifest_sha256'],'PC_commit':r['PC_checkpoint_commit'],'VM':'PHYSICALLY DISCONNECTED','capture_kind':'snapshot-only/no reset; writes only diagnostic request RAM'},indent=2)+'\n')
    print('Evidence:',out,status,flush=True)
PY
```

Require live samples selected4, version0xB2000003/profile2, no faults. Profile2 is
retained powered firmware with motor VM physically absent, not a VM-OFF image.

## 4. C — switch once to wheelchair-b-lite / VM OFF

Keep A/B running. Same Bash C terminal, this command pins the current PC source
again and defines log paths. It sends exactly one restrictive connectivity STOP.

```bash
cd /home/kietnt/Projects/graduation-thesis-voice
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools/voice
source tools/voice/demo.env
VOICE_VM_SESSION=/home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_checkpoint_vmoff_20261216_01
VOICE_HOME=$(python3 -B -c 'import json,sys;print(json.load(open(sys.argv[1]))["home_connection"])' "$VOICE_VM_SESSION/setup.json")
VOICE_WIFI_IF=$(python3 -B -c 'import json,sys;print(json.load(open(sys.argv[1]))["wifi_device"])' "$VOICE_VM_SESSION/setup.json")
(
  set -e
  nmcli --wait 20 connection up id wheelchair-b-lite
  test "$(nmcli --escape no -g GENERAL.CONNECTION device show "$VOICE_WIFI_IF")" = wheelchair-b-lite
  test "$(LC_ALL=C iw dev "$VOICE_WIFI_IF" get power_save)" = 'Power save: off'
  VOICE_STOP_LOG=$(mktemp "$VOICE_VM_SESSION/pc/udp_stop_XXXXXX.log")
  set -o pipefail
  set +e
  python3 -B -u -m voice_control --text Stop --udp 192.168.4.1:8765 --device-profile B_LITE_DEVICE --udp-timeout .15 2>&1 | tee "$VOICE_STOP_LOG"
  VOICE_CODES=("${PIPESTATUS[@]}")
  printf 'App=%s tee=%s\n' "${VOICE_CODES[0]}" "${VOICE_CODES[1]}" > "$VOICE_STOP_LOG.exit"
  test "${VOICE_CODES[0]}" -eq 0 && test "${VOICE_CODES[1]}" -eq 0
)
```

Require actual central STOPPED, modeVOICE/stateIDLE/active0/empty token/exit0.
Do not continue on timeout/refusal/wrong mode/FAULT. No automatic retry.

## 5. C — AP / VM OFF: short persistent mic linkage, no movement confirm

This device app is distinct from offline MockSink. No tee; --event-log is exclusive.
One Forward→PENDING→`/cancel`, then say Stop while idle and `/quit`. Do not type
`/confirm` in this persistent VM-OFF step. Require central STOP confirmed (not LOCAL).
A/B must still be running; known recognition aliases need no repeated11-phrase test.

```bash
VOICE_MIC_DIR=$(mktemp -d "$VOICE_VM_SESSION/pc/mic_idle_XXXXXX")
python3 -B -u -m voice_control --interactive-mic --console human \
  --event-log "$VOICE_MIC_DIR/events.jsonl" --udp 192.168.4.1:8765 --device-profile B_LITE_DEVICE --udp-timeout .15 \
  --whisper-cli "$VOICE_WHISPER_CLI" --model "$VOICE_MODEL" --threads 2 --device default \
  --asr-timeout 2 --vad-rms .008 --vad-endpoint .20 --clip-cap 2
VOICE_MIC_RC=$?
printf '%s\n' "$VOICE_MIC_RC" > "$VOICE_MIC_DIR/app_exit.txt"
```

Use `/quit` for normal exit0. Ctrl+C ends safely but preserves exit2/operator reason;
any BLOCKED/uncertain/fatal failure ends this visit, not /resume/retry to force PASS.

## 6. C — AP / VM OFF: one fresh safe gate, then spoken Forward with timer STOP

Inspection grants no authority; actual ARM/START still revalidate. No new whole-
HAND zero-incident condition. This gate requires current inhibited/settled5s and
no new hard/UART/parser/overflow/START/generation within that window. Idle retirement
soft counters are preserved for review, not hidden or forced to zero.

```bash
python3 -B - "$VOICE_VM_SESSION" <<'PY'
from pathlib import Path
import datetime,json,sys
p=Path(sys.argv[1]);assert not (p/'console_error.json').exists() and not (p/'console_ended.json').exists()
a=json.loads((p/'mode_results.jsonl').read_text());assert (a['outcome'],a['selected'],a['state'])==(10,4,0)
c=p/'capture';assert not (c/'manifest.json').exists(),'Capture ended; no confirmation'
rows=[json.loads(l) for l in (c/'snapshots.jsonl').read_text().splitlines()];last=rows[-1];s=last['snapshot']
age=(datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(last['host_utc'])).total_seconds();assert 0<=age<=1,'Telemetry stale'
window=[r for r in rows if ((s['tick']-r['snapshot']['tick'])&0xffffffff)<=6000]
assert len(window)>2 and ((s['tick']-window[0]['snapshot']['tick'])&0xffffffff)>=5000,'Need live5s'
for r in window:
    x=r['snapshot'];assert x['version']==0xB2000003 and x['profile']==2 and x['initialized']==1 and r['diagnostics']['selected']==4
    assert x['icr_state'] in (0,1) and x['feedback_valid']==1 and x['output_inhibited']==1 and x['stationary_ms']>=200
    assert not any(x[k] for k in ('authorized','intent','command','drive_permit','stby','ccr1','ccr2','pi_enabled_mask','faults','icr_fault','first_valid'))
for k in ('starts','icr_starts','generation','uart_errors','parse_errors','overflows','comm_hard'):assert len({r['snapshot'][k] for r in window})==1,k
assert all(0<((b['snapshot']['tick']-a['snapshot']['tick'])&0xffffffff)<=1000 for a,b in zip(window,window[1:])), 'Telemetry gap'
print('Fresh inhibited/settled5s PASS at tick',s['tick'],'VM stays OFF. One fresh explicit confirmation only.')
PY
```

Then same C, one existing push-to-talk CLI (no new helper). Enter starts recording,
say Forward, Enter finishes. Review transcript/intent, manually type the exact
`/confirm ID` within10s. No automatic confirmation/replay. Wrong transcript or
failed capture/gate: cancel and end, do not retry.

```bash
VOICE_PULSE_LOG=$(mktemp "$VOICE_VM_SESSION/pc/vmoff_forward_stop_XXXXXX.log")
(
  set -o pipefail
  set +e
  python3 -B -u -m voice_control --mic --vmoff-check stop \
    --udp 192.168.4.1:8765 --device-profile B_LITE_DEVICE --udp-timeout .15 \
    --whisper-cli "$VOICE_WHISPER_CLI" --model "$VOICE_MODEL" --threads 2 --device default \
    2>&1 | tee "$VOICE_PULSE_LOG"
  VOICE_PULSE_CODES=("${PIPESTATUS[@]}")
  printf 'App=%s tee=%s\n' "${VOICE_PULSE_CODES[0]}" "${VOICE_PULSE_CODES[1]}" > "$VOICE_PULSE_LOG.exit"
  test "${VOICE_PULSE_CODES[0]}" -eq 0 && test "${VOICE_PULSE_CODES[1]}" -eq 0
)
```

Require actual central ACCEPTED, then STOPPED/IDLE/active0/empty token. The timer
sends priority STOP200ms after START send; this is not a promised transport/physical
STOP deadline. Do not wait for spoken STOP after START with VM absent: Monitor440ms
still expects feedback and can correctly fault. Loss/delay/START ACK latency may
still trip it: preserve FIRST_FAULT and terminate, never clear/bypass. STBY/PWM
may enable logically with VM absent; this is not motor movement acceptance.
Persistent ACTIVE spoken STOP remains a separately approved powered scope.

## 7. A/B/C — keep VM OFF, end and return Home once

After pulse result retain a few output-off/settled samples (about5s), Ctrl+C A
then B if still running. Preserve original interruption and report intentional
capture/console closure; no relabeling raw statuses. Ensure PC clients ended before
network change; do not switch with active authority.

```bash
nmcli --wait 20 connection up id "$VOICE_HOME"
printf 'Preserve evidence: %s\n' "$VOICE_VM_SESSION"
```

Offline review: hash every saved CLI/log/snapshot against capture manifest; decode
88+45 raw words/ACKs; correlate actual mode/PC session/central request. Require one
new START only, correct FORWARD targets, stored start_ms/stop_ms, no unintended
restart/hard/Monitor fault and safe settled ending. Compare STOP with last genuine
proof+160ms/RX200ms and comm counters to distinguish active STOP from expiry; ACK
alone is insufficient.4s/powered motion/acoustic STOP/other direction physical
acceptance is not inferred. Capture sampling may miss200ms active state; state
counters/timestamps/ACKs and saved proof must agree or acceptance stays incomplete.
No full-capture zero-soft assertion: known idle mode/STOP/CLOSE retirements are
recorded and reviewed. Any active incident terminates; no automatic re-arm.

Send the complete new session directory plus operator notes (VM absent, no new
programming, exact physical procedure, intentional Ctrl+C/capture closure). Close
only evidenced Voice mode/connectivity/mic/confirmation/logical VM-OFF START/STOP
scopes. Powered testing needs separate approval after offline review. No additional
baseline, Hand retest, firmware readback/build/reset or recognition optimization.
