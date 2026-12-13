#!/usr/bin/env python3
"""Offline verification/replay of the saved failed powered-profile VM-OFF gate."""
from pathlib import Path
import contextlib,io,json,sys
R=Path(__file__).resolve().parents[5];sys.path.insert(0,str(R/'tools'))
import b_lite_powered_bench as bench
import b2_policy_retest as policy
OUT=Path(__file__).resolve().parent
M=R/'docs/testing/evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json'
ROOT=R/'docs/testing/evidence/B_LITE/hardware/powered_bench'
def read(f):return json.loads(f.read_text())
def inventory(d,name,key):
 rec=read(d/name);assert rec[key]==bench.hw.sha(M)
 for f,proof in rec['files'].items():assert (d/f).stat().st_size==proof['bytes'] and bench.hw.sha(d/f)==proof['sha256'],str(d/f)
 return rec
def main():
 v=policy.load(M);profile=v['profiles']['powered'];image=next(x for x in profile['artifacts'] if x['path'].endswith('.bin'))
 flash=ROOT/'deployment/flash_zjlx6x42';f=inventory(flash,'manifest.json','started_manifest_sha256')
 assert f['status']=='FLASH/VERIFY/READBACK PASS' and f['phase']=='powered'
 assert bench.hw.sha(flash/'stm32_readback.bin')==image['sha256'] and (flash/'stm32_readback.bin').stat().st_size==image['bytes']
 for c in f['commands']:assert c['exit_code']==0 and bench.hw.sha(flash/c['log'])==c['sha256']
 outer=ROOT/'baseline-vm-off_jp_te2pq';inventory(outer,'operator_manifest.json','manifest_sha256')
 d=outer/'capture_nsk4j3ou';m=inventory(d,'manifest.json','started_manifest_sha256')
 assert bench.hw.sha(d/'stm32_readback.bin')==image['sha256'] and (d/'stm32_readback.bin').stat().st_size==image['bytes']
 layout=profile['snapshot'];dumps=[]
 for c in m['commands']:
  assert c['exit_code']==0 and bench.hw.sha(d/c['log'])==c['sha256']
  argv=c['argv'];assert 'mode=HOTPLUG' in argv and '-rst' not in argv and '-d' not in argv
  if '-r32' in argv and int(argv[argv.index('-r32')+1],16)==layout['addresses']['g_b2_snapshot']:
   words=bench.hw.decode((d/c['log']).read_text(),layout['addresses']['g_b2_snapshot'],layout['words'])
   dumps.append({field:(word if kind=='uint32_t' or word<0x80000000 else word-0x100000000) for (kind,field),word in zip(layout['fields'],words)})
 rows=[json.loads(line) for line in (d/'snapshots.jsonl').read_text().splitlines()];i=0
 for row in rows:
  s=row['snapshot']
  while i<len(dumps) and dumps[i]!=s:i+=1
  assert i<len(dumps);i+=1
  assert bench.hw.safe_snapshot(s,'powered',layout['version']) is None and policy.inhibited(s) and not s['intent'] and not s['command']
  assert s['initialized']==s['feedback_valid']==s['output_inhibited']==1 and s['icr_state']==3 and s['icr_fault']==2
  assert s['sequence']==0 and s['comm_resyncs']==0 and s['comm_hard']==1
 first=rows[0]['snapshot'];last=rows[-1]['snapshot']
 assert all(policy.session(row['snapshot'])==policy.session(first) and not policy.progressed(row['snapshot'],first) for row in rows)
 delta={k:last[k]-first[k] for k in ['tick','rx_bytes','uart_errors','parse_errors','overflows','starts','generation','recoveries','comm_soft','comm_hard','comm_resyncs']}
 assert delta['tick']==30399 and delta['rx_bytes']==22099 and all(delta[k]==0 for k in delta if k not in ['tick','rx_bytes'])
 saved=read(outer/'operator_result.json');assert not saved['baseline_gate_pass'] and 'WAIT_READY' in saved['error'] and not any(e['cue']=='k0' for e in saved['events'])
 # Replay ONLY saved snapshots. No hardware callback can be invoked.
 replay=OUT/'host_replay';replay.mkdir(exist_ok=True);observer=bench.Capture('baseline-vm-off',image);error=None
 def no_device(args):raise AssertionError('Offline replay must never access a device')
 with contextlib.redirect_stdout(io.StringIO()):
  try:
   for row in rows:observer(row,replay,no_device)
  except RuntimeError as ex:error=str(ex)
 assert error and 'WAIT_READY' in error and not observer.k0_cued and not observer.baseline_pass()
 report={'mode':'OFFLINE saved-evidence verification; replay is HOST ONLY, not a new hardware capture','candidate_manifest_sha256':bench.hw.sha(M),'powered_identity':{k:image[k] for k in ['bytes','sha256']},'deployment':'FLASH/VERIFY/FULL READBACK PASS','baseline_samples':len(rows),'delta':delta,'RX_bytes_per_second':delta['rx_bytes']*1000/delta['tick'],
  'exact_enums':{'ICR_FAULT':3,'ICR_TRANSPORT':2,'ICR_LINK_FAULT_packet_type':5,'comm_hard':'counter of newly latched TRANSPORT from any caller; not a reason enum'},
  'source_progress_eligible_samples':0,'current_helper_replay':{'error':error,'K0_cues':0,'baseline_pass':False},
  'confirmed':['Profile2 exact34156-byte identity matches deployment and capture.','RX byte service progresses; no new UART/parser/overflow errors in the capture.','No accepted Hand sequence progress or communication resync; fresh-source prerequisites are not evidenced.','No START/recovery/authority/output; existing hard latch retained.','Session stays fixed: the separately reproduced initial-session tooling anchor defect did not cause this episode.'],
  'ranked_explanation':'Retained Bridge hard flag is a strong source-supported hypothesis: hard flag suppresses commands, emits LINK_FAULT every200ms and HELLO every100ms;49-byte frames predict735B/s versus observed726.96B/s. Actual packet types/Bridge FIRST_FAULT were not captured, so original trigger and unique root cause remain unproven.',
  'minimal_operator_action':'VM physically OFF, Hand/K0 released at verified Neutral; ONE EN/RESET on Bridge UART-to-STM32 board only, then ONE existing powered-profile VM-OFF baseline. K0 once only if fresh-source cue appears; no reflash/reset loop or motion.',
  'powered_motion':'BLOCKED until baseline + physical preflight pass'}
 (OUT/'saved_evidence_verification.json').write_text(json.dumps(report,indent=2)+'\n')
 print('PASS offline identities/inventories/234 raw snapshots; no K0 eligibility. Updated-helper replay correctly remains blocked on frozen source sequence.')
if __name__=='__main__':main()
