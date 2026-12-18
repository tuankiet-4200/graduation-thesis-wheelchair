"""Offline-only closeout of immutable operator Held-source04 evidence."""
from pathlib import Path
import sys,json,datetime
R=Path(__file__).resolve().parents[5];sys.path.insert(0,str(R/'tools'))
import m10_rf5_operator as o
from b2_hardware import decode
E=Path(__file__).parent;P=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/held_source_vmoff_20261218_04'
index=E/'held04_inventory.json'
if not index.exists():o.save(index,{str(f.relative_to(R)):dict(bytes=f.stat().st_size,sha256=o.sha(f)) for f in sorted(P.rglob('*')) if f.is_file()})
inv=o.load(index)
assert set(inv)=={str(f.relative_to(R)) for f in P.rglob('*') if f.is_file()}
for n,v in inv.items():assert (R/n).stat().st_size==v['bytes'] and o.sha(R/n)==v['sha256'],n
pin=o.load(P/'pins.json');rs=o.rows(P/'capture/idle/snapshots.jsonl');cli=o.rows(P/'capture/idle/cli.jsonl');s=pin['snapshot'];d=pin['diagnostics'];assert len(cli)==3*len(rs)+1
for i,c in enumerate(cli):assert c['exit']==0 and o.sha(P/f'capture/idle/cli_{i:05}.txt')==c['sha256']
for i,r in enumerate(rs):
 words=decode((P/f'capture/idle/cli_{3*i+2:05}.txt').read_text(),s['addresses']['g_b2_snapshot'],s['words']);snap={n:v if k=='uint32_t' or v<0x80000000 else v-0x100000000 for (k,n),v in zip(s['fields'],words)}
 words=decode((P/f'capture/idle/cli_{3*i+3:05}.txt').read_text(),d['address'],d['words']);diag=dict(zip([n for _,n in d['fields']],words));assert snap==r['snapshot'] and diag==r['diagnostics'] and snap['ack']==diag['ack']
ending=o.load(P/'capture/idle/ending.json')
for n,h in ending['files'].items():assert o.sha(P/'capture/idle'/n)==h
for role in ['hand','bridge']:assert b''.join(bytes.fromhex(v['hex']) for v in o.rows(P/'console/rx.jsonl') if v['role']==role)==(P/f'console/{role}.bin').read_bytes()
assert not (P/'ABORT.json').exists() and o.load(P/'offline_review.json')['ABORT'] is None
modes=o.rows(P/'console/modes.jsonl');assert [(x['selected'],x['outcome'],x['state']) for x in modes]==[(4,10,0),(1,10,0)] and modes[0]['epoch']!=modes[1]['epoch']
inputs=o.rows(P/'operator_inputs.jsonl');assert len(inputs)==2 and inputs[0]['actual']=='' and 'AUTHORIZE MODE HAND' in inputs[0]['prompt'] and inputs[1]['actual']=='VM OFF'
assert inputs[0]['utc']<modes[1]['utc']
held=o.load(P/'held_before.json');assert held['button'][0:2]==[1,0] and held['cal']==1 and held['state']=='FORWARD' and held['reason']=='OK' and held['need_neutral']==0
assert held['utc']<inputs[0]['utc'];heldproof=o.load(P/'held_settled.json');release=o.load(P/'released_hand.json');assert release['button'][1:3]==[1,1] and release['state']=='NEUTRAL'
windows={}
for n,mode in [('initial_admission',4),('held_settled',1),('released_settled',1)]:
 proof=o.load(P/(n+'.json'));selected=[r for r in rs if proof['first_tick']<=r['snapshot']['tick']<=proof['last_tick']]
 assert len(selected)==proof['samples'] and proof['last_tick']-proof['first_tick']>=7000 and all(r['diagnostics']['selected']==mode for r in selected)
 assert all(0<b['snapshot']['tick']-a['snapshot']['tick']<=1000 for a,b in zip(selected,selected[1:]))
 windows[n]=dict(samples=len(selected),central_span_ms=proof['last_tick']-proof['first_tick'],first_tick=proof['first_tick'],last_tick=proof['last_tick'])
assert heldproof['utc']<release['utc']
# Reconstruct latest Hand records during the held gate; receipt age remains fresh.
buf='';hand=[]
for r in o.rows(P/'console/rx.jsonl'):
 if r['role']!='hand':continue
 buf+=bytes.fromhex(r['hex']).decode(errors='replace')
 while '\n' in buf:
  line,buf=buf.split('\n',1)
  if 'CONTROL_INPUT' in line:hand.append(dict(monotonic_s=r['monotonic_s'],line=line))
post=[r for r in rs if modes[1]['monotonic_s']<=r['requested_monotonic_s'] and r['snapshot']['tick']<=heldproof['last_tick']]
for r in post:
 prior=[x for x in hand if x['monotonic_s']<=r['monotonic_s']];assert prior
 x=prior[-1];assert r['monotonic_s']-x['monotonic_s']<1 and 'state=FORWARD reason=OK cal=1 need_neutral=0' in x['line'] and ']=1/0/' in x['line']
assert all(not any(r['snapshot'][k] for k in o.OFF) and r['snapshot']['output_inhibited'] and r['snapshot']['stationary_ms']>=200 and not r['snapshot']['faults'] and not r['snapshot']['icr_fault'] for r in rs)
deltas={k:rs[-1]['snapshot'][k]-rs[0]['snapshot'][k] for k in ['starts','icr_starts','generation','icr_stops','comm_soft','comm_resyncs','comm_hard','uart_errors','parse_errors','overflows']}
assert all(deltas[k]==0 for k in ['starts','icr_starts','generation',*o.HARD])
assert not any('REQUEST gesture=' in x['line'] for x in o.rows(P/'console/hand_mode.jsonl'))
assert ending['status']=='INTENTIONAL_OPERATOR_CLOSURE' and o.load(P/'console/ending.json')['planned'] and all(x['actual_exit']==0 for x in o.load(P/'launcher_exit.json')['processes'])
assert o.load(P/'operator_finished.json')['VM']=='NEVER CONNECTED'
comm_changes=[];previous=rs[0]['snapshot']
for row in rs[1:]:
 current=row['snapshot']
 if any(current[k]!=previous[k] for k in ('comm_soft','comm_resyncs','comm_hold')):
  comm_changes.append(dict(tick=current['tick'],utc=row['utc'],selected=row['diagnostics']['selected'],before={k:previous[k] for k in ('comm_soft','comm_resyncs','comm_hold')},after={k:current[k] for k in ('comm_soft','comm_resyncs','comm_hold')},accepted_live=row['diagnostics']['accepted_live']))
 previous=current
r=dict(classification='SCOPED HARDWARE PASS: idle VOICE-to-HAND held-source restriction, release/Neutral and no automatic restart; zeroSTART',snapshots=len(rs),CLI_receipts=len(cli),preserved_files=len(inv),raw_hashes_decode_companion_ACKs_PASS=True,actual_ACKs=modes,explicit_operator_mode_authorization=inputs[0],windows=windows,held_before=held,released_hand=release,fresh_released_proof=o.load(P/'fresh_released_proof.json'),counter_deltas=deltas,communication_changes=comm_changes,all_sampled_output_off=True,raw_capture_status=ending['status'],ABORT=None,operator_final_VM_attestation=inputs[1],limits=['VM physically disconnected; no powered motor acceptance.','No active-source transition, successful fresh movement authorization, delayed-packet injection or F-01 recovery claimed.','Physical VM condition is operator-attested, not independently timestamped; clocks compare only within their domains.'])
o.save(E/'held_closeout.json',r);print(json.dumps({k:r[k] for k in ['classification','snapshots','CLI_receipts','windows','counter_deltas']},indent=2))
