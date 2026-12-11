#!/usr/bin/env python3
"""Offline evidence integrity. No subprocess, build or device access."""
from pathlib import Path
import hashlib,json
r=Path(__file__).resolve().parent
m=json.loads((r/'manifest.json').read_text())['files']
actual={str(p.relative_to(r)) for p in r.rglob('*') if p.is_file() and p.name!='manifest.json'}
assert actual==set(m)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for n,v in m.items():
 p=r/n
 assert p.stat().st_size==v['bytes'] and sha(p)==v['sha256'],n
j=json.loads((r/'verification.json').read_text())
assert j['software_only'] and not j['hardware_access']
assert j['status']=='IMPLEMENTED / HOST TESTED / BUILT'
assert all(c['exit_code']==0 for c in j['commands'])
for n,h in j['source_sha256'].items():assert sha(r/'source'/n)==h,n
for a in j['build']['artifacts']:
 p=r/'artifacts'/Path(a['path']).name
 assert p.stat().st_size==a['bytes'] and sha(p)==a['sha256']
if (r/'critical_sections').exists():
 for name,v in j['critical_object_sections_identical_D1'].items():
  a=r/'critical_sections'/(name+'.old');b=r/'critical_sections'/(name+'.new')
  assert a.read_bytes()==b.read_bytes() and sha(a)==v['sha256'],name
if (r/'analysis.json').exists():
 a=json.loads((r/'analysis.json').read_text())
 assert a['resolution'].startswith('UNRESOLVED') and not a['hardware_access']
 assert a['host']['signature']=='M2 age11/physical age3/ring1/parser27'
 assert a['assessment']['hardware_RC_reason_unknown']
print('PASS',len(m),'M2 software evidence files; diagnostic only, no hardware access')
