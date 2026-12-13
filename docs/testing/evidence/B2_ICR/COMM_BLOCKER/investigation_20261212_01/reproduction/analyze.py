"""Read operator files only; no board access or target commands."""
from pathlib import Path
import hashlib,json,re,collections
R=Path(__file__).resolve().parents[7]; O=Path(__file__).resolve().parent.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
S=R/'docs/testing/evidence/B2_ICR/MOTION_FAULT/software_20261212_01/final_manifest.json'
software=json.loads(S.read_text()); profile=software['profiles']['vmoff'];layout=profile['snapshot']
image=next(x for x in profile['artifacts'] if x['path'].endswith('.bin'))
assert sha(R/image['path'])==image['sha256']
for name,digest in software['source_after'].items():
 if name.startswith(('firmware/','tests/','tools/')):assert sha(R/name)==digest,(name,'differs from corrected source')
folders={
'recovery':'remaining_vmoff_recovery/capture_lr9inu15',
'a1_interrupted':'remaining_vmoff_a1_backward/capture_b_s0oyle',
'idle_source':'remaining_vmoff_source_recovery/capture_vc869v2z',
'backward':'remaining_vmoff_a1_recovery_backward/capture_h81iq0t4',
'left':'remaining_vmoff_a2_left/capture_6uw35a_t',
'right_interrupted':'remaining_vmoff_a3_right/capture_4e93ozxh'}
all_rows={};summary={};logs=files=0;first_ref=None
for key,folder in folders.items():
 d=R/'docs/testing/evidence/B2_ICR/hardware'/folder;m=json.loads((d/'manifest.json').read_text())
 assert m['started_manifest_sha256']==sha(S) and m['firmware_identity']['sha256']==image['sha256']
 assert sha(d/'stm32_readback.bin')==image['sha256']
 for name,v in m['files'].items():
  assert sha(d/name)==v['sha256'] and (d/name).stat().st_size==v['bytes'];files+=1
 request=None;decoded=[];raw_refs=[]
 for c in m['commands']:
  a=c['argv'];p=d/c['log'];assert sha(p)==c['sha256'] and c['exit_code']==0;logs+=1
  assert not any(x in a for x in ['-d','-rst','-halt','-run'])
  if '-w32' in a:
   i=a.index('-w32');assert int(a[i+1],16)==layout['addresses']['g_b2_snapshot_request'];request=int(a[i+2],16)
  if '-r32' in a and int(a[a.index('-r32')+1],16)==layout['addresses']['g_b2_snapshot']:
   assert int(a[a.index('-r32')+2])==312;words=[]
   for line in re.sub(r'\x1b\[[0-9;]*[A-Za-z]','',p.read_text()).splitlines():
    mt=re.match(r'0x([\da-fA-F]+)\s*:\s*((?:[\da-fA-F]{8}\s*)+)$',line.strip())
    if mt:
     assert int(mt[1],16)==layout['addresses']['g_b2_snapshot']+4*len(words)
     words.extend(int(x,16) for x in mt[2].split())
   assert len(words)==78
   s={n:(v if t=='uint32_t' or v<0x80000000 else v-0x100000000) for (t,n),v in zip(layout['fields'],words)}
   assert s['ack']==request;decoded.append(s);raw_refs.append(c['log'])
 rows=[json.loads(x) for x in (d/'snapshots.jsonl').read_text().splitlines()]
 assert decoded==[x['snapshot'] for x in rows] and len(rows)==m['samples']
 a=[x['snapshot'] for x in rows];all_rows[key]=a
 for s in a:
  assert s['version']==0xB2000002 and s['profile']==1 and s['initialized']==s['output_inhibited']==1
  assert s['stby']==s['ccr1']==s['ccr2']==0
  f={k:v for k,v in s.items() if k.startswith('first_')}
  if first_ref is None:first_ref=f
  assert f==first_ref
  if s['icr_fault']:assert not any(s[k] for k in ['authorized','drive_permit','pi_enabled_mask','duty_right','duty_left','electrical_a','electrical_b'])
 assert all(b['tick']>a0['tick'] for a0,b in zip(a,a[1:]))
 transitions=[]
 keys=['icr_fault','recoveries','session_lo','session_hi','starts','parse_errors','icr_stops']
 for i,s in enumerate(a):
  if i==0 or any(s[k]!=a[i-1][k] for k in keys):
   transitions.append({'index':i,'raw_log':raw_refs[i],'host_utc':rows[i]['host_utc'],'snapshot':s,'previous':a[i-1] if i else None})
 running=[s for s in a if s['drive_permit']]
 summary[key]={'path':folder,'status':m['status'],'samples':len(a),'manifest_sha256':sha(d/'manifest.json'),
 'delta':{k:a[-1][k]-a[0][k] for k in ['tick','rx_bytes','sequence','uart_errors','parse_errors','overflows','recoveries','starts','generation','icr_stops']},
 'first':a[0],'last':a[-1],'transitions':transitions,'running':running,'raw_snapshot_logs':raw_refs}
for key,cmd,state,targets in [('backward',2,3,(-30000,-30000)),('left',3,4,(30000,-30000))]:
 a=all_rows[key];runs=summary[key]['running'];assert len(runs)==2
 assert all(s['command']==cmd and s['motion_state']==state and s['authorized']==1 and s['pi_enabled_mask']==3 and (s['target_right_millirpm'],s['target_left_millirpm'])==targets for s in runs)
 assert a[-1]['monitor_reason']==1 and a[-1]['faults']==8 and a[-1]['icr_fault']==4
 summary[key]['monitor_elapsed_ms']=a[-1]['monitor_trip_ms']-a[-1]['monitor_start_ms']
 assert summary[key]['monitor_elapsed_ms']==(440 if key=='backward' else 441)
a=all_rows['right_interrupted'];assert len(a)==204
assert a[-2]['tick']==2554147 and a[-1]['tick']==2554346
assert a[-2]['icr_fault']==a[-2]['parse_errors']==0 and a[-1]['icr_fault']==2 and a[-1]['parse_errors']==1
assert a[-1]['starts']==a[0]['starts']==3 and a[-1]['generation']==a[0]['generation']==3
assert a[-1]['uart_errors']==a[0]['uart_errors']==45 and a[-1]['overflows']==0
assert a[-1]['recoveries']==5 and a[-1]['faults']==0
v={'offline_only':True,'firmware':image,'software_manifest_sha256':sha(S),'raw_logs_verified':logs,'payload_files_verified':files,'snapshots_verified':sum(len(x) for x in all_rows.values()),'original_first_record_unchanged':first_ref,'sessions':summary,
 'A3_trigger_interval_ms':{'exclusive_lower':a[-2]['tick'],'inclusive_upper':a[-1]['tick'],'width':199,'RX_delta':a[-1]['rx_bytes']-a[-2]['rx_bytes'],'last_clean_raw_log':summary['right_interrupted']['raw_snapshot_logs'][-2],'first_fault_raw_log':summary['right_interrupted']['transitions'][-1]['raw_log']},
 'limitations':['No UART wire-byte/timestamp trace in CLI files: they contain SWD frozen memory dumps only.','No pre-timeout snapshot or first communication-fault timestamps; source-expiry leg cannot be identified.','Snapshot schema2 omits accepted/rejected counts,last_rx,echoed beacon,parser error subtype and Bridge/RF diagnostics.','Old first_* is downstream Motion record, not a new communication cause.','Source Timeout capture already latched; subsequent traffic cannot date or disprove prior silence.'],
 'verdicts':{'Motion_fault_recovery':'PASS','BACKWARD_mapping':'PASS logical','LEFT_mapping':'PASS logical','RIGHT_mapping':'BLOCKED/no new START','deadman_STOP':'PARTIAL/monitor preempted','Neutral_STOP':'PARTIAL/monitor preempted','communication_loss_reset_safety':'NOT VERIFIED by these captures','B2_full':'OPEN / communication availability blocker'},'new_firmware_defect_confirmed':False}
(O/'verification.json').write_text(json.dumps(v,indent=2)+'\n')
print(f'PASS evidence integrity: {logs} command logs / {files} payload hashes, {v["snapshots_verified"]} raw snapshots, six corrected readbacks. BACKWARD/LEFT mapping PASS; Monitor440/441ms; A3 parser/transport transition bracket199ms; source cause unresolved.')
