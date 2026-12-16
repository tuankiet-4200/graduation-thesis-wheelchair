#!/usr/bin/env bash
set -e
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
print('Approved session. Check physical readiness: VM physically disconnected; Hand released/Neutral; NO reprogramming since verified RF4 identity. Enter PREPARED:',flush=True)
with open('/dev/tty') as tty:assert tty.readline().strip()=='PREPARED'
with (p/'home_ready.json').open('x') as f:json.dump({'host_utc':utc(),'home_connection':home,'wifi_device':dev,'profile_powersave':power,'VM':'PHYSICALLY DISCONNECTED','firmware_unchanged_operator_attested':True},f);f.write('\n')
print('PREPARED. Stay Home: open B, wait fresh actual ACK, then start A.')
PY0
