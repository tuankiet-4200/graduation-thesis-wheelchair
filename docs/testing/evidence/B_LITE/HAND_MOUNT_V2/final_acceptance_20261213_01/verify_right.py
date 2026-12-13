#!/usr/bin/env python3
"""Offline Hand V2 final logical acceptance; no serial/SWD access."""
from pathlib import Path
import json,sys
R=Path(__file__).resolve().parents[6];sys.path.insert(0,str(R/'tools'))
import b2_policy_retest as p
OUT=Path(__file__).resolve().parent
M=R/'docs/testing/evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json'
ROOT=R/'docs/testing/evidence/B_LITE/hardware/comm_recovery_retest/final_hand_mount_v2_revalidation'
def read(f):return json.loads(f.read_text())
def inventory(d,name,key):
 m=read(d/name);assert m[key]==p.hw.sha(M)
 for f,x in m['files'].items():assert (d/f).stat().st_size==x['bytes'] and p.hw.sha(d/f)==x['sha256'],str(d/f)
 return m
def main():
 # Reuse the completed offline verifier without overwriting its previous report.
 prior=OUT.parent/'operator_revalidation_20261213_01'
 result=read(prior/'saved_evidence_verification.json');checkpoint=read(prior/'checkpoint.json')
 for f,h in checkpoint['evidence_files'].items():assert p.hw.sha(R/f)==h
 assert result['manifest_sha256']==p.hw.sha(M) and result['remaining_directions']==['right']
 v=p.load(M);outer=ROOT/'right_w5aht6tr';d=outer/'capture_8ek43w6a'
 inventory(outer,'operator_manifest.json','manifest_sha256');manifest=inventory(d,'manifest.json','started_manifest_sha256')
 assert manifest['status'].startswith('CAPTURE COMPLETE')
 image=next(x for x in v['profiles']['vmoff']['artifacts'] if x['path'].endswith('.bin'))
 assert p.hw.sha(d/'stm32_readback.bin')==image['sha256'] and (d/'stm32_readback.bin').stat().st_size==image['bytes']
 layout=v['profiles']['vmoff']['snapshot'];dumps=[]
 for c in manifest['commands']:
  assert p.hw.sha(d/c['log'])==c['sha256'] and c['exit_code']==0
  argv=c['argv'];assert 'mode=HOTPLUG' in argv and '-rst' not in argv and '-d' not in argv
  if '-r32' in argv and int(argv[argv.index('-r32')+1],16)==layout['addresses']['g_b2_snapshot']:
   words=p.hw.decode((d/c['log']).read_text(),layout['addresses']['g_b2_snapshot'],layout['words'])
   dumps.append({field:(x if kind=='uint32_t' or x<0x80000000 else x-0x100000000) for (kind,field),x in zip(layout['fields'],words)})
 rows=[json.loads(line) for line in (d/'snapshots.jsonl').read_text().splitlines()];i=0
 for row in rows:
  s=row['snapshot']
  while i<len(dumps) and dumps[i]!=s:i+=1
  assert i<len(dumps);i+=1
  assert p.hw.safe_snapshot(s,'vmoff',layout['version']) is None
 events=read(d/'operator_events.json');press=next(x for x in events if x['cue']=='0_press');direction=next(x for x in events if x['cue']=='0_direction')
 b=press['snapshot'];intent=direction['snapshot'];assert b['icr_state']==1 and not b['intent'] and p.inhibited(b)
 assert intent['intent'] and intent['icr_state']==1 and p.inhibited(intent) and p.progressed(intent,b)
 proofs=[]
 for i,row in enumerate(rows):
  s=row['snapshot']
  if not p.mapping_sample(s,'right'):continue
  assert p.progressed(s,intent) and s['intent']==intent['intent'] and row['host_utc']>direction['host_utc']
  assert all(s[k]==b[k]+1 for k in ['starts','generation','request'])
  proofs.append({'index':i,'snapshot':s,'host_utc':row['host_utc']})
 assert proofs
 assessment=read(outer/'assessment.json');assert assessment['error'] is None and assessment['single_direction']['phase']=='DONE' and assessment['single_direction']['retries']==0
 assert assessment['single_direction']['mapping_proof']['snapshot']==proofs[0]['snapshot']
 last=rows[-1]['snapshot'];first=rows[0]['snapshot']
 assert p.inhibited(last) and not last['intent'] and not last['command'] and last['rx_bytes']>first['rx_bytes']
 assert all(last[k]==first[k]+1 for k in ['starts','generation','request'])
 assert all({k:x for k,x in row['snapshot'].items() if k.startswith('first_')}=={k:x for k,x in first.items() if k.startswith('first_')} for row in rows)
 delta={k:last[k]-first[k] for k in ['tick','rx_bytes','uart_errors','parse_errors','overflows','starts','generation','comm_soft','comm_resyncs','comm_hard']}
 assert all(delta[k]==0 for k in ['uart_errors','parse_errors','overflows','comm_soft','comm_resyncs','comm_hard'])
 combined={k:value['verdict'] for k,value in result['combined'].items()};combined['right']='Logical direction mapping Hardware PASS'
 report={'mode':'OFFLINE ONLY','manifest_sha256':p.hw.sha(M),'RIGHT_capture':str(d.relative_to(R)),
  'previous_combined_evidence':str((prior/'saved_evidence_verification.json').relative_to(R)),
  'previous_combined_evidence_sha256':p.hw.sha(prior/'saved_evidence_verification.json'),
  'samples':len(rows),'delta':delta,'RIGHT_qualified_snapshots':proofs,'fresh_intent':direction,
  'final_snapshot':last,'first_fault_immutable':True,'operator_confirmation':'Latest user confirms RIGHT gesture, RELEASE/Neutral completed and safe ending; no retry.',
  'Hand_full_readback':'PASS (preserved prior all3 SHA256)','Neutral_button':'PASS (preserved40/40 capture)',
  'combined_logical_mapping':combined,'verdict':'Hand Mount V2 logical mapping hardware acceptance PASS4/4 under VM-OFF',
  'limitations':['Physical powered wheel direction/encoder behavior is not established.','Final startup Monitor fault remains latched; trip-start441ms in this capture, not a new exact440ms measurement.','Release completion confirmed by operator; independent active STOP cause not proved because Monitor preempted it.','Powered safety gates/full B2/MOTOR-STARTUP-01 remain OPEN; no board access/flash/reset/build.']}
 assert last['monitor_trip_ms']-last['start_ms']==441
 (OUT/'hand_hardware_acceptance.json').write_text(json.dumps(report,indent=2)+'\n')
 print(f'PASS: RIGHT {len(proofs)} coherent mapping snapshots; full Hand Mount V2 logical acceptance4/4 VM-OFF. Powered gates remain OPEN.')
if __name__=='__main__':main()
