#!/usr/bin/env python3
"""Offline saved-evidence verification only. Never opens a serial/SWD device."""
from pathlib import Path
import collections,json,sys
R=Path(__file__).resolve().parents[6];sys.path.insert(0,str(R/'tools'))
import b2_policy_retest as p
import capture_b_lite_hand as hand
OUT=Path(__file__).resolve().parent
ROOT=R/'docs/testing/evidence/B_LITE/hardware/comm_recovery_retest/final_hand_mount_v2_revalidation'
M=R/'docs/testing/evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json'

def read(path):return json.loads(path.read_text())
def inventory(directory,name,hash_key):
 rec=read(directory/name);assert rec[hash_key]==p.hw.sha(M)
 for key,proof in rec['files'].items():
  f=directory/key;assert f.stat().st_size==proof['bytes'] and p.hw.sha(f)==proof['sha256'],str(f)
 return rec

def main():
 v=p.load(M);layout=v['profiles']['vmoff']['snapshot'];report={'mode':'OFFLINE ONLY','manifest_sha256':p.hw.sha(M)}
 directory=ROOT/'readback_hand_z7oe4e6e';inventory(directory,'operator_manifest.json','manifest_sha256')
 rb=read(directory/'result.json');assert rb['status']=='HAND MAC/FLASH/FULL READBACK PASS' and rb['live_hand_mac_verified'] and not rb['write_performed'] and not rb['erase_performed']
 for offset,rec in rb['full_readbacks'].items():
  f=directory/rec['file'];assert p.hw.sha(f)==rec['sha256'] and f.stat().st_size==rec['bytes']
  assert any(x['sha256']==rec['sha256'] and x['bytes']==rec['bytes'] for x in v['esp_builds']['hand']['artifacts'])
 write=rb['write_evidence'];original=Path(write['directory']);commands=read(original/'hand_flash.json')
 assert p.hw.sha(original/'result.json')==write['result_sha256'] and p.hw.sha(original/'hand_flash.json')==write['hand_flash_sha256']
 command=commands[write['write_record_index']];assert command['exit_code']==0 and 'write_flash' in command['argv']
 assert p.hw.sha(original/command['log'])==write['write_log_sha256'] and write['mac']==p.MACS['hand']
 report['Hand_identity']={'write':'PASS (preserved original successful write)','readback':'FULL READBACK SHA256 PASS','artifacts':rb['full_readbacks'],'original_write':write}
 report['console']={}
 for name in ['hand_console_20261212_194909_jqu3lkxc','hand_console_20261212_194937_q7lhc761']:
  d=ROOT/name;inventory(d,'manifest.json','candidate_manifest_sha256');s=read(d/'summary.json');raw=(d/'raw.bin').read_bytes()
  chunks=[json.loads(line) for line in (d/'received.jsonl').read_text().splitlines()]
  assert b''.join(bytes.fromhex(row['bytes_hex']) for row in chunks)==raw
  parsed=[row for line in raw.decode(errors='replace').split('\n')[:-1] if (row:=hand.parse(line))]
  assert len(parsed)==len(s['rows'])
  for a,b in zip(parsed,s['rows']):assert all(b[k]==value for k,value in a.items())
  assert all(row['state']=='NEUTRAL' and row['cal']==1 and row['need_neutral']==0 and row['mapping']=='VERIFIED' for row in parsed)
  assert any(row['raw']==0 and row['db']==2 and row['intent'] and row['why_name']=='WAIT_DIRECTION' for row in parsed)
  assert parsed[-1]['raw']==parsed[-1]['db']==parsed[-1]['q']==1 and not parsed[-1]['intent']
  report['console'][name]={'rows':len(parsed),'counts':s['observations'],'verdict':'Neutral/button PASS' if '194937' in name else 'Neutral observed; button procedure PARTIAL (operator missed cue); second capture supplies acceptance'}
 report['captures']={};combined={case:[] for case in p.DIRECTIONS}
 for name,cap in [('hand-functional_nye110w2','capture_s1o3xlxz'),('hand-functional_f2y8dsse','capture_i9j1it2m'),('hand-functional_smnvxzgx','capture_8qmudtzt')]:
  outer=ROOT/name;inventory(outer,'operator_manifest.json','manifest_sha256');d=outer/cap
  manifest=inventory(d,'manifest.json','started_manifest_sha256')
  image=next(x for x in v['profiles']['vmoff']['artifacts'] if x['path'].endswith('.bin'))
  assert p.hw.sha(d/'stm32_readback.bin')==image['sha256'] and (d/'stm32_readback.bin').stat().st_size==image['bytes']
  rows=[json.loads(line) for line in (d/'snapshots.jsonl').read_text().splitlines()];dumps=[]
  for command in manifest['commands']:
   assert p.hw.sha(d/command['log'])==command['sha256']
   argv=command['argv']
   assert '-rst' not in argv and '-d' not in argv and 'mode=HOTPLUG' in argv
   if '-r32' in argv and int(argv[argv.index('-r32')+1],16)==layout['addresses']['g_b2_snapshot'] and command['exit_code']==0:
    values=p.hw.decode((d/command['log']).read_text(),layout['addresses']['g_b2_snapshot'],layout['words'])
    dumps.append({field:(value if kind=='uint32_t' or value<0x80000000 else value-0x100000000) for (kind,field),value in zip(layout['fields'],values)})
  # CLI may contain unused handshake retries or the final interrupted read.
  i=0
  for event in rows:
   while i<len(dumps) and dumps[i]!=event['snapshot']:i+=1
   assert i<len(dumps),'Snapshot differs from saved raw dump';i+=1
   assert p.hw.safe_snapshot(event['snapshot'],'vmoff',layout['version']) is None
  events=read(d/'operator_events.json');proofs={};first=rows[0]['snapshot'];last=rows[-1]['snapshot']
  for case,(cmd,right,left,label) in p.DIRECTIONS.items():
   qualified=[]
   for index,event in enumerate(rows):
    s=event['snapshot']
    if not p.mapping_sample(s,case):continue
    press=[e for e in events if e['cue'].startswith('press_') and e['host_utc']<event['host_utc']]
    assert press;before=press[-1]['snapshot']
    directions=[e for e in events if e['cue']=='direction_'+str(cmd-1) and press[-1]['host_utc']<=e['host_utc']<=event['host_utc']]
    assert directions;intent=directions[-1]['snapshot']
    assert not before['intent'] and not before['authorized'] and before['icr_state']==1
    assert intent['intent'] and intent['icr_state']==1 and not intent['authorized'] and p.progressed(intent,before)
    assert s['intent']==intent['intent'] and p.session(s)==p.session(intent) and p.progressed(s,intent)
    assert s['starts']==before['starts']+1 and s['generation']==before['generation']+1 and s['request']==before['request']+1
    qualified.append({'index':index,'host_utc':event['host_utc'],'tick':s['tick'],'start_ms':s['start_ms'],'starts':s['starts'],'generation':s['generation'],'request':s['request'],'sequence':s['sequence'],'intent':s['intent'],'session_hi':s['session_hi'],'session_lo':s['session_lo'],'command':s['command'],'motion_state':s['motion_state'],'right_millirpm':right,'left_millirpm':left})
   proofs[case]={'verdict':'Logical mapping Hardware PASS' if qualified else 'NOT EXERCISED: no coherent new START/targets proof','qualified_snapshots':qualified}
   if qualified:combined[case].append({'capture':str(d.relative_to(R)),'count':len(qualified),'first':qualified[0]})
  right_press=[e for e in events if e['cue']=='press_3']
  report['captures'][name]={'samples':len(rows),'tick_first':first['tick'],'tick_last':last['tick'],'delta':{k:last[k]-first[k] for k in ['rx_bytes','uart_errors','parse_errors','overflows','starts','generation','comm_soft','comm_resyncs','comm_hard']},'mapping':proofs,'capture_status':manifest['status'],'assessment_error':read(outer/'assessment.json')['error'],'right_press_tick':right_press[0]['snapshot']['tick'] if right_press else None,'final_safe_inhibited':p.inhibited(last),'first_record_immutable':all({k:value for k,value in row['snapshot'].items() if k.startswith('first_')}=={k:value for k,value in first.items() if k.startswith('first_')} for row in rows) if first['first_valid'] else 'First record established within capture'}
 report['combined']={case:{'verdict':'Logical direction mapping Hardware PASS' if proof else 'NOT EXERCISED / blocked before START','evidence':proof} for case,proof in combined.items()}
 report['remaining_directions']=[case for case,proof in combined.items() if not proof]
 assert report['remaining_directions']==['right']
 report['limitations']=['Interrupted overall capture is not full functional acceptance. Independent coherent atomic mapping evidence is retained.','VM-OFF logical targets only; no physical motor direction or independent STOP/fault/reset acceptance.','Existing 440ms zero-feedback startup protection may preempt STOP; it is unchanged.','No inference of RF root cause from comm_soft; RIGHT press lost intent after soft incident, not a proven mapping failure.']
 (OUT/'saved_evidence_verification.json').write_text(json.dumps(report,indent=2)+'\n')
 print('PASS offline inventories/raw re-decode/readbacks/qualification/outputs; FORWARD/BACKWARD/LEFT PASS; RIGHT only missing.')
if __name__=='__main__':main()
