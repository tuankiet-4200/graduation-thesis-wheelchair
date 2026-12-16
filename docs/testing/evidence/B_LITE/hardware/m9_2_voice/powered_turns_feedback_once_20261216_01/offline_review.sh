#!/usr/bin/env bash
set -e
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_feedback_once_20261216_01/pcap_review.py
python3 -B - <<'PYR'
from pathlib import Path
import hashlib,json,sys
p=Path('docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_feedback_once_20261216_01')
sys.path.insert(0,str(p));from session_support import check_sample,complete_rows,utc,COMMANDS,TARGETS
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
m=json.loads((p/'capture/manifest.json').read_text())
for name,identity in m['files'].items():
    f=p/'capture'/name
    assert f.stat().st_size==identity['bytes'] and sha(f)==identity['sha256'],'Capture changed: '+name
rows=complete_rows(p/'capture/snapshots.jsonl',limit=100000000)
assert rows,'No saved samples'
violations=[]
for i,row in enumerate(rows):
    try:check_sample(row,allow_command=row['snapshot']['command'] if row['snapshot']['command'] in COMMANDS.values() else 0)
    except Exception as exc:violations.append({'index':i,'tick':row['snapshot']['tick'],'reason':str(exc)})
keys=('starts','icr_starts','icr_stops','comm_soft','comm_resyncs','comm_hard','uart_errors','parse_errors','overflows')
summary={'host_utc':utc(),'scope':'OFFLINE EVIDENCE CHECK ONLY; no hardware verdict','capture_status':m['status'],'sample_count':len(rows),'first_tick':rows[0]['snapshot']['tick'],'last_tick':rows[-1]['snapshot']['tick'],'deltas':{k:(rows[-1]['snapshot'][k]-rows[0]['snapshot'][k])&0xffffffff for k in keys},'sample_violations':violations,'abort_latched':(p/'ABORT.json').exists(),'files':{str(f.relative_to(p)):{'bytes':f.stat().st_size,'sha256':sha(f)} for f in sorted(p.rglob('*')) if f.is_file()}}
with (p/'offline_inventory.json').open('x') as f:json.dump(summary,f,indent=2);f.write('\n')
print(json.dumps({k:v for k,v in summary.items() if k!='files'},indent=2))
PYR
