"""Focused offline reconstruction; all writes confined to this review directory."""
from pathlib import Path
import hashlib,json,sys
R=Path(__file__).resolve().parents[5];sys.path.insert(0,str(R/'tools'))
import m10_rf5_operator as o
from b2_hardware import decode
E=Path(__file__).parent;P=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_01'
def load(p):return json.loads(p.read_text())
def rows(p):return [json.loads(l) for l in p.read_text().splitlines()]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
inv=load(E/'aborted_session_inventory.json')
assert {str(f.relative_to(R)) for f in P.rglob('*') if f.is_file()}==set(inv)
for name,v in inv.items():assert (R/name).stat().st_size==v['bytes'] and sha(R/name)==v['sha256']
pins=load(P/'pins.json')
for name,h in pins['files'].items():
 file=E/'preimages'/name if name=='tools/prepare_m10_rf5_vmoff.py' else R/name
 assert sha(file)==h,name
for name,h in pins['scripts'].items():assert sha(P/name)==h
rs=rows(P/'capture/idle/snapshots.jsonl');cs=rows(P/'capture/idle/cli.jsonl')
assert len(cs)==1+3*len(rs)
for n,c in enumerate(cs):assert c['exit']==0 and sha(P/f'capture/idle/cli_{n:05}.txt')==c['sha256'] and 'mode=HOTPLUG' in c['argv']
schema=pins['snapshot'];diag=pins['diagnostics'];addr=schema['addresses']
for i,row in enumerate(rs):
 write,snap,comp=cs[1+3*i:4+3*i]
 assert write['argv'][-3:-1]==['-w32',hex(addr['g_b2_snapshot_request'])]
 vs=decode((P/f'capture/idle/cli_{2+3*i:05}.txt').read_text(),addr['g_b2_snapshot'],schema['words'])
 s={name:v if kind=='uint32_t' or v<0x80000000 else v-0x100000000 for (kind,name),v in zip(schema['fields'],vs)}
 ds=decode((P/f'capture/idle/cli_{3+3*i:05}.txt').read_text(),diag['address'],diag['words']*1)
 d=dict(zip([name for _,name in diag['fields']],ds))
 assert s==row['snapshot'] and d==row['diagnostics']
 assert s['ack']==d['ack']==int(write['argv'][-1],16)
for name,h in load(P/'capture/idle/ending.json')['files'].items():assert sha(P/'capture/idle'/name)==h,name
rx=rows(P/'console/rx.jsonl')
for role in ('hand','bridge'):assert b''.join(bytes.fromhex(r['hex']) for r in rx if r['role']==role)==(P/f'console/{role}.bin').read_bytes()
assert len(rows(P/'console/tx.jsonl'))==len(rows(P/'console/modes.jsonl'))==1
s=o.Session(P,o.IO());errors=[]
for row in rs:
 # Check recorded delivery age, then use a relative current monotonic for pure guards.
 assert row['monotonic_s']-row['requested_monotonic_s']<=1
 import time
 q=dict(row,monotonic_s=time.monotonic(),requested_monotonic_s=time.monotonic())
 try:s.guard(q,rs[0]['snapshot'],'idle')
 except Exception as exc:errors.append(str(exc))
assert not errors
names=['starts','icr_starts','generation','icr_stops','comm_soft','comm_resyncs','comm_hard','uart_errors','parse_errors','overflows','recoveries']
deltas={k:rs[-1]['snapshot'][k]-rs[0]['snapshot'][k] for k in names}
assert not any(deltas.values())
budget=load(P/'capture/idle/budget.json');elapsed=rs[-1]['monotonic_s']-budget['monotonic_s']
identities={}
for role,root in [('hand','deploy_20261217_01'),('bridge','readback_bridge_fresh_rom_20261217_01'),('stm32','stm32_serial_resume_20261217_01')]:
 path=P.parent/root/role;record=load(path/'result.json');assert load(path/'worker_exit.json')['actual_exit']==0
 for image in pins['identity_images']:
  if image['name'].startswith(role+'/'):
   ref=next(x for x in load(P/'preflight.json')['readback_references'] if x['name']==image['name']);f=Path(ref['path']);assert f.is_relative_to(path) and f.stat().st_size==image['bytes'] and sha(f)==image['sha256']
 identities[role]={'status':record['status'],'actual_exit':0,'record':str((path/'result.json').relative_to(R))}
report=dict(scope='OFFLINE ONLY, raw aborted verdict preserved',utc=o.UTC(),original_ABORT=load(P/'ABORT.json'),cause='Not uniquely attributable: explicit abort action and original C1 ERR trap both write identical operator/reason; C1 network logs/step receipts absent. No firmware defect demonstrated.',sample_count=len(rs),CLI_receipts=len(cs),CLI_hashes_exits_decode_and_companion_pairs_PASS=True,raw_console_reconstruction_PASS=True,capture_ending_hashes_PASS=True,first_sample_utc=rs[0]['utc'],last_sample_utc=rs[-1]['utc'],first_tick=rs[0]['snapshot']['tick'],last_tick=rs[-1]['snapshot']['tick'],capture_elapsed_at_last_sample_s=elapsed,capture_budget_s=300,budget_expiry=False,first_RX_utc=rx[0]['utc'],mode_ack=rows(P/'console/modes.jsonl')[0],mode_tx=rows(P/'console/tx.jsonl')[0],A_ending={k:v for k,v in load(P/'capture/idle/ending.json').items() if k!='files'},B_ending=load(P/'console/ending.json'),deltas=deltas,nonzero_initial_counters={k:rs[0]['snapshot'][k] for k in ['uart_errors','comm_soft','comm_resyncs','icr_stops']},sample_violations=errors,output_off_all_samples=all(all(not row['snapshot'][k] for k in o.OFF) and row['snapshot']['output_inhibited'] for row in rs),PC_or_UDP_started=False,missing_markers=[n for n in ['udp_stop.once','pc_idle.once','fault.once','capture_fault.once','finish.once'] if not (P/n).exists()],identities=identities,original_files=len(inv),clock_note='Host UTC/monotonic receipt ordering; central ticks compared only within telemetry. Last in-flight pair finished after ABORT; A checks ABORT on its next loop. No inferred synchronized device clocks or Wi-Fi timestamps.')
(E/'actual_review.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ['sample_count','CLI_receipts','CLI_hashes_exits_decode_and_companion_pairs_PASS','capture_elapsed_at_last_sample_s','sample_violations','deltas','PC_or_UDP_started']},indent=2))
