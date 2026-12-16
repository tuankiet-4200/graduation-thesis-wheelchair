**16December PC development CLOSED:** actual microphone alias validation passed;
App exit2 was operator Ctrl+C, no spontaneous worker failure. Current local
checkpoint demo-voice-pc-offline-v1 and recoverable dependency/evidence archive
preserve the frozen PC implementation. [PC closure](B_LITE_VOICE_PC_OFFLINE_CLOSEOUT.md),
[current RF4 VM-OFF A/B/C procedure](B_LITE_VOICE_CHECKPOINT_VM_OFF_RUNBOOK.md).
This supersedes old PC hashes, extra offline recognition campaigns and historical
firmware/readback instructions below. Reuse current RF4 identity; no new
build/flash/reset/readback. Powered/physical acceptance remains separately gated.

**15December PC runtime update supersedes interactive microphone commands below.**
Next step is [Home Wi-Fi offline MockSink microphone validation](B_LITE_VOICE_MIC_RUNTIME_RUNBOOK.md):
new `--event-log NEW_FILE`, clean `--console human`, no tee/stdin interference.
Retained raw attempts remain unchanged. This historical hardware session/source
receipt predates the PC fix; do not reuse its evidence directory, old PC hashes or
interactive tee alias for another visit. No new hardware session is authorized by
this update; prepare current-source compatibility after offline mic review.
RF4 firmware and all safety/authority gates remain unchanged.

# VOICE RF4 — staged operator integration,15/12/2026

**Prepared for review; hardware NOT EXECUTED by Codex.** VM stays physically OFF.
First visit is VM-OFF only; powered operation needs separate approval after review.
HAND workstream is closed: operator-observed physical function, incomplete
instrumented motor acceptance, limited communication reliability. No HAND retest,
zero-incident prerequisite, wrapper development, firmware edit/build/flash/reset/K0.

Use ONLY `docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01/final_manifest.json`
SHA256 `6316f535774e1f1ecbc0b3f8bf7bb224aed077706714f4eba744867434254025`.
Hand772608/f5dfbd47…, Bridge811344/d17b2971…, STM Option C38092/1bfef681… retained.
The manifest powered profile matches actual38092 firmware even while VM is OFF.
Do not select a historical image or vmoff firmware profile to match the switch.

English only: FORWARD/BACKWARD, TURN_LEFT/RIGHT90, STOP. Keep whisper.cpp1.8.2,
tiny.en, confirmation10s, actual central ACCEPTED, KEEP50ms/source-age300ms,
ARM500ms, existing clock model, UART120/160/200, Monitor440ms, Voice4s/PWM20%.
Spoken STOP has priority after recognition, no confirmation; acoustic recognition
is not instantaneous. `/stop`, Ctrl+C and physical VM cutoff remain available.

## Network and terminal plan

Save/read every block before leaving **Home Wi-Fi**. Terminal C uses **Bash**;
enter `bash` first if its current shell is zsh, and keep that terminal for all C blocks.
Secure fixture, raised wheels, no rider, cutoff reachable; keep USB logic powered.
Hand stays released/Neutral throughout VOICE. Close old serial/debug/capture
clients; no board reset. C preparation first, B mode ACK, then A capture.

One SoftAP visit groups UDP connectivity, actual microphone recognition/cancel,
idle spoken STOP and one short VM-OFF confirmed command/STOP. Return Home once
for offline review. Powered approval then requires a second visit because this
laptop has one Wi-Fi interface and SoftAP provides no Internet. No extra reset.

## 1. Terminal C — Home Wi-Fi, VM OFF: offline preflight and logs

This command does not open UDP/microphone. Network inspection is operator-only.
If powersave is not2, stop; operator may set the existing profile once with
`nmcli connection modify id wheelchair-b-lite 802-11-wireless.powersave 2` before
this preflight. No downloads or rebuilding dependencies.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B - <<'PY'
from pathlib import Path
import datetime,hashlib,json,os,shutil,subprocess
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
M=Path('docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01/final_manifest.json')
assert sha(M)=='6316f535774e1f1ecbc0b3f8bf7bb224aed077706714f4eba744867434254025'
m=json.loads(M.read_text())
for rec in [m['profiles']['powered'],*m['esp_builds'].values()]:
    for a in rec['artifacts']:assert sha(Path(a['path']))==a['sha256'],a['path']
review=Path('docs/testing/evidence/B_LITE/M9_2_VOICE/rf4_integration_preparation_20261215_01/verification.json')
r=json.loads(review.read_text())
for f,h in r['PC_source_hashes'].items():assert sha(Path(f))==h,'PC source changed: '+f
w=Path('/home/kietnt/Projects/voice-whisper-deps/whisper.cpp')
assert sha(w/'build/bin/whisper-cli')==r['whisper']['binary_sha256']
assert sha(w/'models/ggml-tiny.en.bin')=='921e4cf8686fdd993dcd081a5da5b6c365bfde1162e72b08d75ac75289920b1f'
h=subprocess.run([str(w/'build/bin/whisper-cli'),'--help'],capture_output=True,text=True,timeout=10)
assert h.returncode==0,'whisper-cli cannot execute offline'
for name in ('arecord','nmcli','iw'):assert shutil.which(name),name
env={**os.environ,'LC_ALL':'C'}
def cmd(a):return subprocess.check_output(a,text=True,env=env).strip()
rows=[x.split(':') for x in cmd(['nmcli','-t','-f','DEVICE,TYPE,STATE','device','status']).splitlines()]
devs=[x[0] for x in rows if len(x)==3 and x[1:]==['wifi','connected']]
assert len(devs)==1,'Expected one connected Home Wi-Fi interface'
dev=devs[0];home=cmd(['nmcli','--escape','no','-g','GENERAL.CONNECTION','device','show',dev])
assert home and home not in ('--','wheelchair-b-lite'),'Start on Home Wi-Fi'
ps=cmd(['nmcli','-g','802-11-wireless.powersave','connection','show','id','wheelchair-b-lite'])
assert ps.startswith('2'),'Existing SoftAP profile must use powersave2(disable)'
print('VM PHYSICALLY OFF, fixture/wheels raised/no rider/cutoff ready, Hand released-Neutral. Enter PREPARED:',flush=True)
with open('/dev/tty') as tty:assert tty.readline().strip()=='PREPARED'
p=Path('docs/testing/evidence/B_LITE/hardware/m9_2_voice/rf4_integration_once_20261215_01')
p.mkdir(parents=True,exist_ok=False);(p/'pc').mkdir()
(p/'offline_compatibility.json').write_bytes(review.read_bytes())
(p/'whisper_help.txt').write_text(h.stdout+h.stderr)
(p/'setup.json').write_text(json.dumps({'host_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'VM_initial':'PHYSICALLY DISCONNECTED','manifest_sha256':sha(M),'wifi_device':dev,'home_connection':home,'profile_powersave':ps,'initial_scope':'VM-OFF only; powered needs separate approval'},indent=2)+'\n')
print('PREPARED',p,'; stay Home until B ACK and A running.')
PY
```

Same Terminal C: define only an existing-CLI logging alias, no motion logic:

```bash
cd /home/kietnt/Projects/graduation-thesis-voice
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools/voice
source tools/voice/demo.env
voice_log() (
  label=$1
  shift
  log=$(mktemp /home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/B_LITE/hardware/m9_2_voice/rf4_integration_once_20261215_01/pc/"${label}_XXXXXX.log")
  printf 'PC log: %s\n' "$log"
  python3 -B -u -m voice_control --udp 192.168.4.1:8765 --device-profile B_LITE_DEVICE --udp-timeout .15 "$@" 2>&1 | tee "$log"
  codes=("${PIPESTATUS[@]}")
  rc=${codes[0]}
  if [ "${codes[1]}" -ne 0 ]; then rc=1; fi
  printf 'App exit=%s\n' "$rc" | tee -a "$log"
  return "$rc"
)
```

## 2. Terminal B — Home Wi-Fi / VM OFF: actual VOICE ACK, keep open

Existing newline-prelude console, wait5s, automatically sends mode voice ONCE.
Require `MODE_RESULT outcome=10 selected=4 state=0`; local TX is not acceptance.
No ACK/refusal/panic: VM OFF, preserve, stop without retry/reset. For the later
approved visit this same block can open a new console log; no overwrite.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u - <<'PY'
from pathlib import Path
import datetime,json,re,sys,tempfile,time,os
import serial
sys.path.insert(0,'tools')
from bridge_first_incident import StartupMonitor
p=Path('docs/testing/evidence/B_LITE/hardware/m9_2_voice/rf4_integration_once_20261215_01')
assert (p/'setup.json').is_file()
fd,name=tempfile.mkstemp(prefix='console_',suffix='.log',dir=p);os.close(fd)
s=serial.Serial(port=None,baudrate=115200,timeout=0,exclusive=True)
s.dtr=False;s.rts=False;s.port='/dev/serial/by-path/pci-0000:00:14.0-usb-0:2:1.0-port0'
monitor=StartupMonitor();sent=None;ack=False;tail=''
try:
    s.open();opened=time.monotonic()
    with open(name,'ab') as log:
        print('VM OFF; wait5s, one mode voice; KEEP B OPEN. Log:',name,flush=True)
        while True:
            data=s.read(4096);now=time.monotonic()
            if data:
                log.write(data);log.flush();print(data.decode(errors='replace'),end='',flush=True)
                monitor.feed(data);tail=(tail+data.decode(errors='replace'))[-8192:]
            if sent is None and now-opened>=5:
                tail='';wire=b'\nmode voice\n';sent=time.monotonic()
                n=s.write(wire);s.flush()
                log.write((datetime.datetime.now(datetime.timezone.utc).isoformat()+f' LOCAL_TX bytes={n} hex={wire.hex()}\n').encode());log.flush()
                assert n==len(wire),'Partial TX'
            if sent is not None and not ack:
                clean=re.sub(r'\x1b\[[0-9;]*[A-Za-z]','',tail)
                found=re.search(r'MODE_RESULT request=(\d+) outcome=(\d+) selected=(\d+) state=(\d+) session=([0-9a-fA-F]{16})(?![0-9a-fA-F])',clean)
                if found:
                    q,o,mode,state=map(int,found.groups()[:4])
                    rec={'request':q,'outcome':o,'selected':mode,'state':state,'session':found[5],'host_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'console':name}
                    with (p/'mode_results.jsonl').open('a') as f:f.write(json.dumps(rec)+'\n')
                    assert (o,mode,state)==(10,4,0),'VOICE mode refused'
                    ack=True;print('\nACTUAL VOICE ACK PASS; keep console open.',flush=True)
                elif now-sent>5:raise RuntimeError('No actual VOICE ACK within5s; no retry')
            time.sleep(.02)
except KeyboardInterrupt:pass
except BaseException as exc:
    with (p/'console_errors.jsonl').open('a') as f:f.write(json.dumps({'error':str(exc),'host_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()})+'\n')
    print('RELEASE / KEEP VM OFF; preserve evidence.',flush=True);raise
finally:s.close()
PY
```

## 3. Terminal A — Home Wi-Fi / VM OFF: passive capture, live identity

B actual ACK received. Use b2_hardware (not HAND cue/wrapper). Full live readback
38092 required. No --allow-fault. Capture only diagnostic request/readback; no
motion injection/reset. Mode change/idle STOP may leave comm_hold1 until fresh
Voice ARM; do not require HAND READY/flags as a Voice gate. ARM still must receive
actual central AUTHORIZED, START must receive ACCEPTED.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
(
  set -e
  mkdir docs/testing/evidence/B_LITE/hardware/m9_2_voice/rf4_integration_once_20261215_01/capture_vmoff
  python3 -B -u tools/b2_hardware.py --capture --phase powered --startup-vm-off-confirmed \
    --manifest docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01/final_manifest.json \
    --stlink 37FF71064E57343643E71443 --seconds 300 --interval .20 \
    --session docs/testing/evidence/B_LITE/hardware/m9_2_voice/rf4_integration_once_20261215_01/capture_vmoff
)
```

Wrong image/fault/CLI failure or expired capture budget: VM OFF, stop. No new
capture/retry to force completion; capture end does not stop motors.

## 4. Terminal C — switch to wheelchair-b-lite once; VM stays OFF

A/B already running; model/runbook/voice_log available locally. SoftAP has no
Internet. Do not reset or close USB console on network change.

```bash
VOICE_WIFI_IF=$(python3 -B -c 'import json;print(json.load(open("/home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/B_LITE/hardware/m9_2_voice/rf4_integration_once_20261215_01/setup.json"))["wifi_device"])')
(
  set -e
  nmcli --wait 20 connection up id wheelchair-b-lite
  test "$(nmcli --escape no -g GENERAL.CONNECTION device show "$VOICE_WIFI_IF")" = wheelchair-b-lite
  VOICE_PS=$(iw dev "$VOICE_WIFI_IF" get power_save)
  printf '%s\n' "$VOICE_PS"
  test "$VOICE_PS" = 'Power save: off'
  voice_log udp_stop_only --text Stop
)
```

Require power_save off and real `authority=STOPPED`, modeVOICE, stateIDLE,
active0/token empty, exit0. This is UDP/Bridge/central STOP connectivity, **not
microphone or motion evidence**. Timeout/REJECT/wrong mode/FAULT: stop, no retries.

## 5. Persistent microphone — SoftAP / VM OFF; no movement confirmation yet

```bash
voice_log mic_idle --interactive-mic --whisper-cli "$VOICE_WHISPER_CLI" --model "$VOICE_MODEL" --threads 2 --device default --asr-timeout 2
```

Wait application READY. Say Forward, Backward, Turn left, Turn right separately;
verify each correct PENDING intent, then `/cancel`. **Do not /confirm a movement
in this persistent VM-OFF step.** Each cancel must STOP-confirm and return idle.
Say Stop while idle: require `event=STOP confirmed=true`, no confirmation. Keep
`/stop` fallback. Then `/quit`, wait complete exit/log. This checks all five actual
microphone intents, not active spoken STOP. Wrong transcript: cancel, never confirm
wrong direction; failure/uncertainty ends session, no automatic worker/board restart.

## 6. Own live Voice gate, then one spoken VM-OFF Forward/timer STOP

Require last5s live no-motion/settled/fault0 output-off and stable START/UART/parser/
hard counters, actual VOICE ACK and successful UDP STOP. No zero-HAND-soft gate.
This one-shot file inspection neither controls capture nor grants authority.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B - <<'PY'
from pathlib import Path
import datetime,json
p=Path('docs/testing/evidence/B_LITE/hardware/m9_2_voice/rf4_integration_once_20261215_01')
assert not (p/'console_errors.jsonl').exists(),'Review console failure first'
a=json.loads((p/'mode_results.jsonl').read_text().splitlines()[-1]);assert (a['outcome'],a['selected'],a['state'])==(10,4,0)
caps=list((p/'capture_vmoff').glob('capture_*'));assert len(caps)==1
assert not (caps[0]/'manifest.json').exists(),'Capture already ended: no confirmation'
rows=[json.loads(x) for x in (caps[0]/'snapshots.jsonl').read_text().splitlines()]
s=rows[-1]['snapshot'];age=(datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(rows[-1]['host_utc'])).total_seconds()
assert 0<=age<=1,'Capture stale: no confirmation'
window=[x['snapshot'] for x in rows if ((s['tick']-x['snapshot']['tick'])&0xffffffff)<=6000]
assert len(window)>2 and ((s['tick']-window[0]['tick'])&0xffffffff)>=5000,'Need live5s'
for x in window:
    assert x['version']==0xB2000003 and x['profile']==2 and x['initialized']==1 and x['icr_state'] in (0,1) and x['feedback_valid']==1 and x['output_inhibited']==1 and x['stationary_ms']>=200
    assert not any(x[k] for k in ('authorized','intent','command','drive_permit','stby','ccr1','ccr2','pi_enabled_mask','faults','icr_fault','first_valid'))
for k in ('starts','icr_starts','generation','uart_errors','parse_errors','overflows','comm_hard'):assert len({x[k] for x in window})==1,k
assert all(0<((b['tick']-a['tick'])&0xffffffff)<=1000 for a,b in zip(window,window[1:])),'Telemetry gap'
print('VOICE current inhibited/settled5s checked at tick',s['tick'],'; keep VM OFF. ARM/START must revalidate fresh authority.')
PY
```

Back in C's PC repository, one **existing** mic/timer command:

```bash
cd /home/kietnt/Projects/graduation-thesis-voice
voice_log vmoff_mic_forward_stop --mic --vmoff-check stop --whisper-cli "$VOICE_WHISPER_CLI" --model "$VOICE_MODEL" --threads 2 --device default
```

Enter starts recording; say Forward; Enter finishes. Verify transcript/parsed
FORWARD, then manually enter exact `/confirm ID` shown within10s. No scripted
confirmation. Expect real ACCEPTED, KEEP50ms, scheduled priority STOP200ms from
PC START send, STOPPED/IDLE/active0/token empty. No replay. Misrecognition/cancel/
timeout: incomplete, end rather than repeat. No --text Forward for mic evidence.

**Reason for timer:** with VM absent, Monitor startup440ms still expects feedback.
Waiting for speech+ASR after START can cause a correct startup fault. Existing
--vmoff-check stop avoids that human wait in the normal transport path, not a
guaranteed STOP deadline under loss/delay. Loss can still cause Monitor fault:
preserve FIRST_FAULT and stop, never clear/bypass it. Powered firmware may enable
STBY/PWM during this logical VM-OFF command; it does not prove physical motion.
Persistent active spoken STOP remains a separately approved powered test.

After result keep VM OFF and retain several off/settled samples; stop A (Ctrl+C
allowed; retain original INTERRUPTED + operator reason), then B. No confirmation
with a dead/stale capture and no additional command trials.

## 7. Return Home / evidence closeout — VM OFF, Voice clients ended

If app remains: `/stop`, `/quit` or Ctrl+C. Uncertainty stays failure. Never switch
networks with active authority. One return to the recorded Home profile:

```bash
VOICE_HOME=$(python3 -B -c 'import json;print(json.load(open("/home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/B_LITE/hardware/m9_2_voice/rf4_integration_once_20261215_01/setup.json"))["home_connection"])')
nmcli --wait 20 connection up id "$VOICE_HOME"
```

Send the entire `rf4_integration_once_20261215_01/` plus operator notes: microphone/
noise/device; recognized/canceled intents; idle spoken STOP; confirmed Forward/
timer STOP; actual terminal error and manual Ctrl+C cause. Preserve raw PC traces,
console/mode ACK and STM CLI/snapshots/manifest. Review hashes and raw words.
No whole-capture zero-soft assertion: known idle STOP/CLOSE/proof retirement can
change counters. Require exactly one new central/backend START for the confirmed
case, stored start/stop, STOP timing before saved proof+160/RX+200, no new hard/
Monitor fault, output/PI off+settled and no automatic restart. Logical STOP ACK
alone cannot isolate STOP from earlier expiry. Missing active samples remain a
sampling limitation; saved counters/timestamps/PC central ACKs must agree.

Close independently: offline compatibility / actual mode / UDP / actual microphone
recognition / explicit confirmation / VM-OFF command+STOP. No physical motor or
active spoken STOP PASS yet. Historical source-loss evidence is retained, not
repeated or promoted to RF4 hardware acceptance. HAND failures remain unchanged.

## 8. Powered follow-up — DO NOT EXECUTE without separate approval

Only after VM-OFF raw review PASS and powered approval. Prepare Home Wi-Fi first,
Hand released/Neutral, secured raised wheels/no rider/cutoff. Reuse B if still open
with accepted VOICE; otherwise run B block above (new log), require actual ACK.
Terminal C reuses setup+voice_log definitions (rerun definitions only if needed),
model/source checks and known network profile. No preflight-folder overwrite.

Approved follow-up A, still VM OFF during startup/identity:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
(
  set -e
  mkdir docs/testing/evidence/B_LITE/hardware/m9_2_voice/rf4_integration_once_20261215_01/capture_powered
  python3 -B -u tools/b2_hardware.py --capture --phase powered --startup-vm-off-confirmed \
    --manifest docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01/final_manifest.json \
    --stlink 37FF71064E57343643E71443 --seconds 300 --interval .20 \
    --session docs/testing/evidence/B_LITE/hardware/m9_2_voice/rf4_integration_once_20261215_01/capture_powered
)
```

C switches as in section4 (SoftAP/powersave checks), verifies live no-authority/
output-off/fault0/feedback-valid/stationary5s using this exact C block, VM OFF:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B - <<'PY'
from pathlib import Path
import datetime,json
p=Path('docs/testing/evidence/B_LITE/hardware/m9_2_voice/rf4_integration_once_20261215_01')
assert not (p/'console_errors.jsonl').exists()
a=json.loads((p/'mode_results.jsonl').read_text().splitlines()[-1]);assert (a['outcome'],a['selected'],a['state'])==(10,4,0)
caps=list((p/'capture_powered').glob('capture_*'));assert len(caps)==1
assert not (caps[0]/'manifest.json').exists(),'Capture already ended: no motion'
rows=[json.loads(x) for x in (caps[0]/'snapshots.jsonl').read_text().splitlines()]
s=rows[-1]['snapshot'];age=(datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(rows[-1]['host_utc'])).total_seconds()
assert 0<=age<=1,'Capture stale: no motion'
window=[x['snapshot'] for x in rows if ((s['tick']-x['snapshot']['tick'])&0xffffffff)<=6000]
assert len(window)>2 and ((s['tick']-window[0]['tick'])&0xffffffff)>=5000,'Need live5s'
for x in window:
    assert x['version']==0xB2000003 and x['profile']==2 and x['initialized']==1 and x['icr_state'] in (0,1) and x['feedback_valid']==1 and x['output_inhibited']==1 and x['stationary_ms']>=200
    assert not any(x[k] for k in ('authorized','intent','command','drive_permit','stby','ccr1','ccr2','pi_enabled_mask','faults','icr_fault','first_valid'))
for k in ('starts','icr_starts','generation','uart_errors','parse_errors','overflows','comm_hard'):assert len({x[k] for x in window})==1,k
assert all(0<((b['tick']-a['tick'])&0xffffffff)<=1000 for a,b in zip(window,window[1:]))
print('POWERED-VISIT current safe idle5s at tick',s['tick'],'; no motion grant, actual ARM/START still required.')
PY
```

While C is still Bash and only with the separate powered approval,
operator enables VM with Hand released/Neutral; observe stationary inhibited
wheels for at least5s and run that same powered-visit inspection again. Only then launch the
persistent app below. Microphone was checked in the previous VM-OFF visit; its
new startup must still reach READY without motion. If not, cut VM and terminate.
Do not type the Python inspection into a running microphone application's stdin.

Persistent app command (after the post-power idle check):

```bash
cd /home/kietnt/Projects/graduation-thesis-voice
voice_log powered_mic_forward_stop --interactive-mic --whisper-cli "$VOICE_WHISPER_CLI" --model "$VOICE_MODEL" --threads 2 --device default --asr-timeout 2
```

No app/pending intent is active at the power transition. After mic READY, say
Forward; correct PENDING + manual /confirm ID. Observe both
wheels; say Stop while active. Do not wait for acoustic STOP on abnormal motion:
physical cutoff immediately. `/stop`/Ctrl+C fallback remains. Unexpected STOP,
FAULT, wrong direction, uncertainty or failure to stop: cut VM, end, no retry.
Physical VM OFF before closing app/A/B; return Home with section7 command.
Use no --vmoff-check/pulse timer as a substitute for spoken powered STOP. Voice4s
cap/completion is not proof of spoken STOP. Other directions only after separate
review/scope; no exhaustive campaign. Ground/full safety/loss/reset/physical90deg
remain open. No HAND zero-incident condition is reinstated.
