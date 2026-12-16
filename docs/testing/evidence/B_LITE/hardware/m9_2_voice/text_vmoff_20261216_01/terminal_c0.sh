#!/usr/bin/env bash
set -e
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B - <<'PYC0'
from pathlib import Path
import hashlib,json,subprocess
p=Path('docs/testing/evidence/B_LITE/hardware/m9_2_voice/text_vmoff_20261216_01');r=json.loads((p/'compatibility.json').read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
V=Path(r['PC_production_root'])
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=V,text=True).strip()==r['PC_checkpoint_commit']
assert subprocess.check_output(['git','status','--porcelain'],cwd=V,text=True)==r['PC_expected_worktree_status'],'Unreviewed worktree change'
for f,h in r['PC_source_hashes'].items():assert sha(Path(f))==h,'Source changed: '+f
assert sha(Path('docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01/final_manifest.json'))==r['manifest_sha256']
for x in [*r['artifacts'].values(),*r['reused_deployment_identity'].values()]:assert sha(Path(x['path']))==x['sha256']
proof=json.loads((p/'session_file_hashes.json').read_text())
for n,h in proof.items():assert sha(p/n)==h,'Prepared command changed: '+n
assert (p/'pc').is_dir() and not list((p/'pc').iterdir())
assert not any((p/n).exists() for n in ('home_ready.json','console_once.json','console_ended.json','ABORT.json','capture','operator_finished.json'))

import datetime,os
env={**os.environ,'LC_ALL':'C'}
def cmd(args):return subprocess.check_output(args,text=True,env=env).strip()
dev='wlo1';current=cmd(['nmcli','--escape','no','-g','GENERAL.CONNECTION','device','show',dev])
assert current in ('FPT Telecom','wheelchair-b-lite'),'Unexpected current Wi-Fi'
power=cmd(['nmcli','-g','802-11-wireless.powersave','connection','show','id','wheelchair-b-lite'])
import sys;sys.path.insert(0,str(p));from session_support import powersave_disabled
assert powersave_disabled(power),'Existing AP profile must have powersave disabled'
print('TEXT VM-OFF ONLY. VM physically disconnected; firmware unchanged; Hand released/Neutral. Enter PREPARED:',flush=True)
with open('/dev/tty') as tty:assert tty.readline().strip()=='PREPARED'
with (p/'home_ready.json').open('x') as f:json.dump({'host_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'home_connection':'FPT Telecom','wifi_device':dev,'current_connection':current,'profile_powersave':power,'VM':'PHYSICALLY DISCONNECTED','firmware_unchanged_operator_attested':True,'scope':'ONE text-only VM-OFF logical START/STOP; no microphone acceptance'},f);f.write('\n')

PYC0
