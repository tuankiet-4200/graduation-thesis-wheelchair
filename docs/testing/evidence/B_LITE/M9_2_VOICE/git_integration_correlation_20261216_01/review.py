"""Offline correlation only. Exclusive derived outputs, original campaign untouched."""
from pathlib import Path
import hashlib,json,sys,subprocess
R=Path(__file__).resolve().parents[6];P=R/'docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_feedback_once_20261216_01';O=Path(__file__).resolve().parent
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
sys.path.insert(0,str(R/'tools'));import b2_hardware as hw
c=json.loads((P/'compatibility.json').read_text());m=json.loads((P/'capture/manifest.json').read_text());inventory=json.loads((P/'offline_inventory.json').read_text())
for n,v in inventory['files'].items():assert sha(P/n)==v['sha256'] and (P/n).stat().st_size==v['bytes'],n
for n,v in m['files'].items():assert sha(P/'capture'/n)==v['sha256'],n
for n,h in c['PC_source_hashes'].items():assert sha(Path(n))==h,n
for n,h in json.loads((P/'session_file_hashes.json').read_text()).items():assert sha(P/n)==h,n
for v in [*c['artifacts'].values(),*c['reused_deployment_identity'].values()]:assert sha(R/v['path'])==v['sha256']
assert subprocess.check_output(['git','-C',c['PC_production_root'],'rev-parse','HEAD'],text=True).strip()==c['PC_checkpoint_commit']
assert not subprocess.check_output(['git','-C',c['PC_production_root'],'status','--porcelain'],text=True).strip()
rows=list(map(json.loads,(P/'capture/snapshots.jsonl').read_text().splitlines()));raw={88:[],45:[]}
for a in m['commands']:
 assert a['exit_code']==0 and sha(P/'capture'/a['log'])==a['sha256'];argv=a['argv'];assert 'mode=HOTPLUG' in argv
 if '-r32' in argv:
  address=int(argv[-2],16);count=int(argv[-1])//4;words=hw.decode((P/'capture'/a['log']).read_text(),address,count)
  if count in raw:raw[count].append(words)
 else:assert '-w32' in argv and int(argv[-2],16)==c['schema_snapshot']['addresses']['g_b2_snapshot_request']
assert len(rows)==len(raw[88])==len(raw[45])==519
sys.path.insert(0,str(P));from session_support import check_sample
for r,s,d in zip(rows,raw[88],raw[45]):
 decoded={n:v if k=='uint32_t' or v<0x80000000 else v-2**32 for (k,n),v in zip(c['schema_snapshot']['fields'],s)}
 assert decoded==r['snapshot'] and dict(zip((n for _,n in c['schema_diagnostics']['fields']),d))==r['diagnostics']
 assert r['snapshot']['command'] in (0,3,4)
 assert r['snapshot']['ack']==r['diagnostics']['ack'] and r['snapshot']['tick']==r['diagnostics']['tick'];check_sample(r,r['snapshot']['command'])
exec(compile((O/'correlate.py').read_text(),str(O/'correlate.py'),'exec'))
