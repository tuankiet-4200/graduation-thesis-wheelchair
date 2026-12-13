"""Offline verification only; no target or serial APIs."""
from pathlib import Path
import hashlib,json,struct,sys
R=Path(__file__).resolve().parents[6];O=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'tools'));import b2_hardware as hw
sha=hw.sha
M=R/'docs/testing/evidence/B2_ICR/ORE_RECOVERY/software_20261212_01/final_manifest.json';v=json.loads(M.read_text());mh=sha(M)
assert mh=='2106cc3e3d56ff3820992c45a54ac6d3597babcf080a4daf8226ef49ecb147dd'
for rec in [*v['profiles'].values(),*v['esp_builds'].values()]:
 for a in rec['artifacts']:
  p=R/a['path'];assert p.stat().st_size==a['bytes'] and sha(p)==a['sha256'],p
image=next(a for a in v['profiles']['vmoff']['artifacts'] if a['path'].endswith('.bin'))
root=R/'docs/testing/evidence/B2_ICR/hardware/ore_recovery_retest';flash=root/'flash_w756d00z';capture=root/'baseline_6hfxf5yl/capture__fafodz6'
counts={}
for path in [flash,capture]:
 m=json.loads((path/'manifest.json').read_text());assert m['started_manifest_sha256']==mh
 assert m['firmware_identity']=={k:image[k] for k in ['bytes','sha256']}
 for name,a in m['files'].items():
  p=path/name;assert p.stat().st_size==a['bytes'] and sha(p)==a['sha256'],p
 for cmd in m['commands']:assert cmd['exit_code']==0 and sha(path/cmd['log'])==cmd['sha256']
 assert (path/'stm32_readback.bin').read_bytes()==(R/image['path']).read_bytes()
 counts[path.name]=len(m['commands'])
assert json.loads((flash/'manifest.json').read_text())['status']=='FLASH/VERIFY/READBACK PASS'
outer=capture.parent;om=json.loads((outer/'operator_manifest.json').read_text());assert om['manifest_sha256']==mh
for name,a in om['files'].items():
 p=outer/name;assert p.stat().st_size==a['bytes'] and sha(p)==a['sha256'],p
rows=[json.loads(x) for x in (capture/'snapshots.jsonl').read_text().splitlines()]
layout=v['profiles']['vmoff']['snapshot'];addr=layout['addresses']['g_b2_snapshot'];raw=[]
for c in json.loads((capture/'manifest.json').read_text())['commands']:
 if '-r32' in c['argv'] and int(c['argv'][-2],16)==addr:
  words=hw.decode((capture/c['log']).read_text(),addr,88)
  raw.append({n:struct.unpack('<i' if t=='int32_t' else '<I',struct.pack('<I',w))[0] for (t,n),w in zip(layout['fields'],words)})
assert raw==[e['snapshot'] for e in rows] and len(raw)==209
a,z=raw[0],raw[-1];delta={k:z[k]-a[k] for k in ['tick','uart_errors','rx_bytes','sequence','recoveries','starts','generation','parse_errors','overflows','comm_soft','comm_resyncs','comm_hard']}
assert delta['tick']==24933 and all(x==0 for k,x in delta.items() if k!='tick')
constant={k:a[k] for k in a if all(s[k]==a[k] for s in raw)}
assert constant['uart_errors']==1 and constant['rx_bytes']==49 and constant['icr_fault']==2 and constant['recoveries']==0
for s in raw:
 assert hw.safe_snapshot(s,'vmoff',0xB2000003) is None
 assert s['feedback_valid']==1 and not any(s[k] for k in ['authorized','drive_permit','starts','pi_enabled_mask','duty_right','duty_left','stby','ccr1','ccr2','first_valid'])
events=json.loads((capture/'operator_events.json').read_text());assert len(events)==1 and events[0]['cue']=='recovery'
prior=R/'docs/testing/evidence/B2_ICR/hardware/comm_policy_retest/baseline_rv8u7sy2/capture_63reiqv6/snapshots.jsonl'
old=[json.loads(x)['snapshot'] for x in prior.read_text().splitlines()];oldrate=(old[-1]['uart_errors']-old[0]['uart_errors'])*1000/(old[-1]['tick']-old[0]['tick'])
out={'status':'OFFLINE VERIFICATION PASS','manifest_sha256':mh,'firmware_identity':{k:image[k] for k in ['bytes','sha256']},'commands_verified':counts,'snapshots_verified_against_raw':len(raw),'delta':delta,'constant':constant,'uart_callback_rate_per_s':0.0,'previous_callback_rate_per_s':oldrate,'K0':'One recovery cue in logs; one physical press confirmed by operator, no recovery counter change','verdict':'Limited observed hardware PASS: callback storm absent throughout this one 24.933s window. UART RX/READY recovery FAIL/BLOCKED. No new USART/NVIC/RX-state observations in baseline.','hardware_access_by_Codex':False}
(O/'verification.json').write_text(json.dumps(out,indent=2)+'\n');print('PASS: 209 raw snapshots,422 commands/hashes, both corrected readbacks; 24.933s UART delta0/RX delta0/READY absent; safe outputs throughout')
