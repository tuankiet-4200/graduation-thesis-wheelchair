#!/usr/bin/env bash
set -e
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B - <<'PYRECOVERY'
from pathlib import Path
import hashlib,json,os,subprocess,sys
p=Path('docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/pretx_usb_recovery_01');sys.path.insert(0,str(p))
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

proof=json.loads((p/'failed_attempt_preservation.json').read_text())
for name,item in proof['files'].items():
    f=Path(proof['parent'])/name
    assert f.stat().st_size==item['bytes'] and sha(f)==item['sha256'],'Failed attempt changed: '+name
assert (p/'home_ready.json').read_bytes()==(Path(proof['parent'])/'home_ready.json').read_bytes(),'C0 changed'
serial_path=Path('/dev/serial/by-path/pci-0000:00:14.0-usb-0:2:1.0-port0')
assert serial_path.exists(),'Expected Bridge by-path missing; do not open/remap/retry'
print('C0 reused; original failure preserved; expected Bridge path present. One recovery B attempt.',flush=True)

PYRECOVERY
#!/usr/bin/env bash
set -e
cd /home/kietnt/Projects/graduation-thesis-wheelchair
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u - <<'PYB'
from pathlib import Path
import json,os,sys,time
import serial
p=Path('docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/pretx_usb_recovery_01');sys.path.insert(0,str(p))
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
