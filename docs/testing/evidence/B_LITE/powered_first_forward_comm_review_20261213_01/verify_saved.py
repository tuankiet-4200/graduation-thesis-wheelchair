#!/usr/bin/env python3
"""Offline verification only; no serial/SWD/VM access."""
from pathlib import Path
import datetime,json,sys
R=Path(__file__).resolve().parents[5];sys.path.insert(0,str(R/'tools'))
import b_lite_powered_bench as bench
import b2_policy_retest as policy
OUT=Path(__file__).resolve().parent
M=R/'docs/testing/evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json'
ROOT=R/'docs/testing/evidence/B_LITE/hardware/powered_bench'
def read(f):return json.loads(f.read_text())
def inventory(d,name,key):
 v=read(d/name);assert v[key]==bench.hw.sha(M)
 for f,h in v['files'].items():assert (d/f).stat().st_size==h['bytes'] and bench.hw.sha(d/f)==h['sha256'],str(d/f)
 return v
def main():
 v=policy.load(M);profile=v['profiles']['powered'];layout=profile['snapshot'];image=next(x for x in profile['artifacts'] if x['path'].endswith('.bin'));records={}
 for name in ['baseline-vm-off_00kttptk','first-forward_8hgo9yhp','first-forward_j0rwn_5l']:
  outer=ROOT/name;inventory(outer,'operator_manifest.json','manifest_sha256');d=next(outer.glob('capture_*'))
  manifest=inventory(d,'manifest.json','started_manifest_sha256');assert manifest['firmware_identity']=={k:image[k] for k in ['bytes','sha256']}
  assert bench.hw.sha(d/'stm32_readback.bin')==image['sha256'] and (d/'stm32_readback.bin').stat().st_size==image['bytes']
  dumps=[];request_before=None
  for c in manifest['commands']:
   argv=c['argv'];assert c['exit_code']==0 and bench.hw.sha(d/c['log'])==c['sha256']
   assert 'mode=HOTPLUG' in argv and not any(x in argv for x in ['-rst','-d','-halt'])
   if '-w32' in argv:assert int(argv[argv.index('-w32')+1],16)==layout['addresses']['g_b2_snapshot_request']
   if '-r32' in argv:
    address=int(argv[argv.index('-r32')+1],16)
    if address==layout['addresses']['g_b2_snapshot_request']:
     request_before=bench.hw.decode((d/c['log']).read_text(),address,1)[0]
    elif address==layout['addresses']['g_b2_snapshot']:
     words=bench.hw.decode((d/c['log']).read_text(),address,layout['words'])
     dumps.append({field:(x if kind=='uint32_t' or x<0x80000000 else x-0x100000000) for (kind,field),x in zip(layout['fields'],words)})
  rows=[json.loads(line) for line in (d/'snapshots.jsonl').read_text().splitlines()];i=0
  for e in rows:
   s=e['snapshot']
   while i<len(dumps) and dumps[i]!=s:i+=1
   assert i<len(dumps);i+=1
   assert bench.hw.safe_snapshot(s,'powered',layout['version']) is None and policy.inhibited(s) and not s['intent'] and not s['command'] and s['starts']==s['generation']==0
  result=read(outer/'operator_result.json');first=rows[0];last=rows[-1]
  if name.startswith('first-forward'):
   s=first['snapshot'];assert len(rows)==1 and s['icr_fault']==2 and s['icr_state']==3 and not s['comm_hold'] and s['comm_hard']==1
   assert s['comm_soft']==s['comm_resyncs']==s['sequence']==s['recoveries']==s['uart_errors']==s['parse_errors']==s['overflows']==s['faults']==0
   assert result['error'].startswith("RuntimeError('Fault/communication hold") and not result['trial_sequence_complete'] and [x['cue'] for x in result['events']]==['wait']
  else:assert result['baseline_gate_pass'] and result['error'] is None and last['snapshot']['icr_state']==1 and not last['snapshot']['icr_fault']
  records[name]={'capture':str(d.relative_to(R)),'samples':len(rows),'request_before_capture':request_before,'status':manifest['status'],'result_error':result['error'],'first':first,'last':last}
 b=records['baseline-vm-off_00kttptk']['last'];a=records['first-forward_8hgo9yhp']['first'];z=records['first-forward_j0rwn_5l']['first']
 assert policy.session(b['snapshot'])!=policy.session(a['snapshot'])==policy.session(z['snapshot'])
 assert b['snapshot']['uart_errors']==46 and a['snapshot']['uart_errors']==0 and b['snapshot']['recoveries']==1 and a['snapshot']['recoveries']==0
 assert records['first-forward_8hgo9yhp']['request_before_capture']==0 and records['first-forward_j0rwn_5l']['request_before_capture']==1
 gap=(datetime.datetime.fromisoformat(a['host_utc'])-datetime.datetime.fromisoformat(b['host_utc'])).total_seconds()
 tick_delta=z['snapshot']['tick']-a['snapshot']['tick'];rx_delta=z['snapshot']['rx_bytes']-a['snapshot']['rx_bytes']
 report={'mode':'OFFLINE saved evidence; no new hardware test','manifest_sha256':bench.hw.sha(M),'records':records,
  'baseline_to_attempt1_host_gap_s':gap,'between_attempts':{'target_ms':tick_delta,'rx_bytes':rx_delta,'RX_Bps':rx_delta*1000/tick_delta,'same_session':True},
  'confirmed':['Previous successful baseline belongs to a different initialized STM32 runtime.','New session high word, recoveries/UART counters zeroed and diagnostic request reset show reinitialization/restart after baseline, not ordinary session+1 renewal.','Both failed powered attempts see the same already-latched TRANSPORT2; comm_hold0, backend faults0, no START or PRESS.','RX still serviced; no local UART/parser/overflow errors in the observed new runtime.','All commands in these captures use HOTPLUG, identity upload and diagnostic request only; no reset/flash/halt command.','Live first-forward gate correctly rejected the fault; old baseline PASS is historical, not proof of current READY.'],
  'operator_report':'No intentional STM32 reset or logic power removal after baseline; only VM ON, exact timestamp unknown. Earlier Hand USB unplug preceded Bridge/baseline recovery.',
  'unproven':['Whether the unintended restart was caused by VM power-on/brownout/another supply event; physical switch timestamp/reset flags absent.','Exact origin of TRANSPORT: repeated Bridge LINK_FAULT is source-supported by ~718B/s, but Bridge FIRST_FAULT/actual frame types/local TX-init error reason absent.','No firmware defect uniquely confirmed; no speculative firmware correction/build justified.'],
  'first_powered_START':'NOT EXERCISED; attempts failed before PRESS/FORWARD; safe output inhibit preserved'}
 (OUT/'saved_evidence_verification.json').write_text(json.dumps(report,indent=2)+'\n')
 print(f'PASS offline63+1+1 raw snapshots/current identities. New runtime since baseline; repeated hard TRANSPORT2, not comm_hold. RX between attempts+{rx_delta}/{tick_delta}ms.')
if __name__=='__main__':main()
