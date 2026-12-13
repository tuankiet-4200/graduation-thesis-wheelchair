#!/usr/bin/env python3
"""Offline VM-switch event review. Never connects to a board or executes capture."""
from pathlib import Path
import json,sys
R=Path(__file__).resolve().parents[5];sys.path.insert(0,str(R/'tools'))
import b2_policy_retest as p
OUT=Path(__file__).resolve().parent
ROOT=R/'docs/testing/evidence/B_LITE/hardware/powered_bench'
M=R/'docs/testing/evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json'
def read(f):return json.loads(f.read_text())
def inventory(d,name,key):
 v=read(d/name);assert v[key]==p.hw.sha(M)
 for f,x in v['files'].items():assert (d/f).stat().st_size==x['bytes'] and p.hw.sha(d/f)==x['sha256'],str(d/f)
 return v
def main():
 v=p.load(M);layout=v['profiles']['powered']['snapshot'];image=next(x for x in v['profiles']['powered']['artifacts'] if x['path'].endswith('.bin'))
 outer=ROOT/'first-forward_8wac09wl';d=outer/'capture_bk32g_l4';inventory(outer,'operator_manifest.json','manifest_sha256');m=inventory(d,'manifest.json','started_manifest_sha256')
 assert p.hw.sha(d/'stm32_readback.bin')==image['sha256'] and (d/'stm32_readback.bin').stat().st_size==image['bytes']
 dumps=[]
 for c in m['commands']:
  argv=c['argv'];assert c['exit_code']==0 and p.hw.sha(d/c['log'])==c['sha256'] and 'mode=HOTPLUG' in argv and not any(x in argv for x in ['-d','-rst','-halt'])
  if '-w32' in argv:assert int(argv[argv.index('-w32')+1],16)==layout['addresses']['g_b2_snapshot_request']
  if '-r32' in argv and int(argv[argv.index('-r32')+1],16)==layout['addresses']['g_b2_snapshot']:
   words=p.hw.decode((d/c['log']).read_text(),layout['addresses']['g_b2_snapshot'],layout['words'])
   dumps.append({field:(x if kind=='uint32_t' or x<0x80000000 else x-0x100000000) for (kind,field),x in zip(layout['fields'],words)})
 rows=[json.loads(line) for line in (d/'snapshots.jsonl').read_text().splitlines()];i=0
 for row in rows:
  s=row['snapshot']
  while i<len(dumps) and dumps[i]!=s:i+=1
  assert i<len(dumps);i+=1
  assert p.hw.safe_snapshot(s,'powered',layout['version']) is None and p.inhibited(s) and not s['intent'] and not s['command'] and not s['starts'] and not s['generation']
 result=read(outer/'operator_result.json');context=result['state_driven'];cue=context['power_on_cue'];before=rows[-2];after=rows[-1];a=before['snapshot'];b=after['snapshot']
 assert len(rows)==208 and context['power_on_confirmation'] is None and not context['abort_context']['counter_rollback']
 assert not any(e['cue'] in ['press','direction','VM_ON_confirmed'] for e in result['events'])
 assert a['session_hi']==b['session_hi']==2053912167 and a['session_lo']==1511111802 and b['session_lo']==a['session_lo']+1
 assert all(b[k]>a[k] for k in ['tick','sample_id','rx_bytes','sequence','ack'])
 assert all(a[k]==b[k] for k in ['initialized','recoveries','uart_errors','parse_errors','overflows','comm_hard','comm_resyncs','starts','generation'])
 assert a['initialized']==1 and a['recoveries']==1 and a['uart_errors']==47
 assert a['comm_soft']==0 and b['comm_soft']==1 and a['comm_hold']==0 and b['comm_hold']==1 and a['icr_fault']==b['icr_fault']==0
 rx_age=b['tick']-b['comm_rx_ms'];beacon_age=b['tick']-b['comm_beacon_ms'];assert rx_age==33<200 and beacon_age==132<160
 # Across this captured event, all reset-sensitive fields continue rather than
 # being restored to their boot values. No undocumented reset cause is invented.
 fields=[name for kind,name in layout['fields']];assert not any('reset' in f.lower() or 'rcc' in f.lower() for f in fields)
 stable=[e for e in rows if cue['host_utc']<=e['host_utc']<after['host_utc']]
 assert all(e['snapshot']['icr_state']==1 and e['snapshot']['icr_fault']==0 and p.session(e['snapshot'])==p.session(cue['snapshot']) for e in stable)
 previous={}
 for name in ['first-forward_8hgo9yhp','first-forward_j0rwn_5l']:
  cap=next((ROOT/name).glob('capture_*'));s=json.loads((cap/'snapshots.jsonl').read_text().splitlines()[0])['snapshot']
  previous[name]={k:s[k] for k in ['tick','session_hi','session_lo','sequence','uart_errors','recoveries','comm_soft','comm_hard','icr_fault','ack']}
 report={'mode':'OFFLINE ONLY; no board access or new switching/test','manifest_sha256':p.hw.sha(M),'samples':len(rows),'enable_VM_cue':cue,'last_READY':before,'session_renewal':after,
  'adjacent_delta':{k:b[k]-a[k] for k in ['tick','sample_id','rx_bytes','sequence','ack','session_hi','session_lo','recoveries','uart_errors','parse_errors','overflows','comm_soft','comm_hard','comm_resyncs']},
  'event_after_cue_s':after['host_elapsed_s']-cue['host_elapsed_s'],'available_reset_flags':'NONE: snapshot v3 omits RCC_CSR/reset-cause flags; no BOR/NRST cause available',
  'STM32':'No evidence of reset during this event; continuous tick/sample/ack/counters and session+1 match software revocation',
  'ESP32_Hand_Bridge':'Reset not established: boot IDs/console banners are not captured in STM32 snapshot; no board-specific reset claim justified',
  'saved_proof_age_ms':{'receive':rx_age,'beacon':beacon_age},'source_deadline_expired':False,
  'matching_paths':['icr_comm_interrupt -> revoke; soft0→1, hold0→1, session+1, stateREADY→IDLE, fault0 unchanged','STM32 adapter main-service gap or queued-byte age>20ms; uncounted rx-error path not fully excluded. Parser error/standard UART callback paths have no counter delta.'],
  'cause_limit':'Power-switch correlation from operator report; supply/ground transient versus servicing/polling disturbance not uniquely separated. DMM cannot exclude fast pulses.',
  'operator_report':'Error immediately on physical VM switch closure; no Enter, Dead-man, FORWARD, intentional reset or USB removal.',
  'operator_topology':'Switch is battery+ to LM2596 IN+; all3logic boards use separate USB cables to the laptop.',
  'next_action':'Power removed for wiring; existing switch moved to OUT+ to driver VM to isolate buck startup, retain fuse/direct common power ground/caps. DMM voltage/discharge check only, no capture/recovery/motion; proposal not executed or proven fix.',
  'previous_attempts':previous,'comparison':'Earlier pair were already in a different initialized STM32 runtime from old baseline and hard TRANSPORT2. Current event is same-runtime soft interruption, not evidence of another MCU reboot.',
  'powered_START':'NOT EXERCISED; all sampled outputs inhibited; no firmware change or recovery loop justified'}
 (OUT/'saved_evidence_verification.json').write_text(json.dumps(report,indent=2)+'\n')
 print('PASS208 raw snapshots/hashes/identity: STM32 continuous; software session+1/comm_soft1, fault0. No ESP reset proof or reset flags. Saved ages33/132ms below200/160ms.')
if __name__=='__main__':main()
