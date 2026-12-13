"""Offline validation of operator-supplied recordings. No device/tool execution."""
from pathlib import Path
import collections,hashlib,json,re
R=Path(__file__).resolve().parents[7];O=Path(__file__).resolve().parent.parent
S=R/'docs/testing/evidence/B2_ICR/MOTION_FAULT/software_20261212_01/final_manifest.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
software=json.loads(S.read_text());image=next(a for a in software['profiles']['vmoff']['artifacts'] if a['path'].endswith('.bin'))
layout=software['profiles']['vmoff']['snapshot'];assert layout['version']==0xB2000002 and layout['words']==78
for p in software['profiles'].values():
 for a in p['artifacts']:assert sha(R/a['path'])==a['sha256']
def decode(text,address,words):
 out=[]
 for line in re.sub(r'\x1b\[[0-9;]*[A-Za-z]','',text).splitlines():
  m=re.match(r'0x([\da-fA-F]+)\s*:\s*((?:[\da-fA-F]{8}\s*)+)$',line.strip())
  if m:
   assert int(m[1],16)==address+4*len(out)
   out.extend(int(x,16) for x in m[2].split())
 assert len(out)==words
 return {n:(x if t=='uint32_t' or x<0x80000000 else x-0x100000000) for (t,n),x in zip(layout['fields'],out)}
sessions={'flash':'motion_fault_retest_flash/flash_521s9s1f','initial_baseline':'motion_fault_retest_baseline/capture_4ibkm3yg','bridge_reconnect':'motion_fault_retest_bridge_reconnect/capture_yl8s43fk','k0':'motion_fault_retest_k0/capture_gsadxkhr','forward':'motion_fault_retest_forward/capture_e2latys8'}
all_rows={};summary={};commands_checked=files_checked=0
for key,rel in sessions.items():
 folder=R/'docs/testing/evidence/B2_ICR/hardware'/rel;m=json.loads((folder/'manifest.json').read_text())
 assert m['started_manifest_sha256']==sha(S) and m['phase']=='vmoff'
 assert m['firmware_identity']['sha256']==image['sha256'] and m['firmware_identity']['bytes']==image['bytes']
 assert sha(folder/'stm32_readback.bin')==image['sha256']
 for name,f in m['files'].items():
  assert (folder/name).stat().st_size==f['bytes'] and sha(folder/name)==f['sha256'],(key,name)
  files_checked+=1
 recorded=[];request=None;last_tick=None
 for c in m['commands']:
  p=folder/c['log'];assert sha(p)==c['sha256'] and c['exit_code']==0,(key,c['log'])
  args=c['argv'];commands_checked+=1
  if key!='flash':assert not any(x in args for x in ['-d','-rst','-halt','-run'])
  if '-w32'in args:
   i=args.index('-w32');assert int(args[i+1],16)==layout['addresses']['g_b2_snapshot_request']
   request=int(args[i+2],16);assert request
  if '-r32'in args:
   i=args.index('-r32');address=int(args[i+1],16)
   if address==layout['addresses']['g_b2_snapshot']:
    assert int(args[i+2])==312
    s=decode(p.read_text(),address,78);assert s['ack']==request
    assert last_tick is None or s['tick']>last_tick;last_tick=s['tick'];recorded.append(s)
 if key=='flash':
  c=m['commands'][0];args=c['argv'];assert '-v'in args and '-d'in args
  elf=next(a for a in software['profiles']['vmoff']['artifacts'] if a['path'].endswith('.elf'))
  assert Path(args[args.index('-d')+1]).resolve()==(R/elf['path']).resolve()
  assert 'Download verified successfully'in (folder/c['log']).read_text()
  rows=[]
 else:
  rows=[json.loads(line)['snapshot'] for line in (folder/'snapshots.jsonl').read_text().splitlines()]
  assert recorded==rows and len(rows)==m['samples']
  for s in rows:
   assert s['version']==0xB2000002 and s['profile']==1 and s['initialized']==1
   assert s['output_inhibited']==1 and s['stby']==s['ccr1']==s['ccr2']==0
 all_rows[key]=rows
 summary[key]={'path':str(folder.relative_to(R)),'manifest_sha256':sha(folder/'manifest.json'),'status':m['status'],'samples':len(rows),'all_raw_logs_readbacks_and_decoded_snapshots_match':True}
 if rows:summary[key]['delta']={k:rows[-1][k]-rows[0][k] for k in ['tick','rx_bytes','uart_errors','parse_errors','overflows','starts','refreshes','controls','pi_enables','recoveries']}
base=all_rows['initial_baseline'];bridge=all_rows['bridge_reconnect'];k0=all_rows['k0'];f=all_rows['forward']
assert all(s['rx_bytes']==0 for s in base)
assert bridge[-1]['rx_bytes']>bridge[0]['rx_bytes'] and all(s['icr_fault']==2 and s['uart_errors']==45 for s in bridge)
settled=next(i for i,s in enumerate(k0) if s['recoveries']==1 and s['icr_state']==1)
ready=k0[settled:];assert len(ready)==38
checks={
 'version_v2':all(s['version']==0xB2000002 for s in ready),
 'VM_OFF_profile':all(s['profile']==1 for s in ready),
 'initialized':all(s['initialized']==1 for s in ready),
 'READY':all(s['icr_state']==1 for s in ready),
 'ICR_fault_clear':all(s['icr_fault']==0 for s in ready),
 'B2_fault_clear':all(s['faults']==0 for s in ready),
 'command_zero':all(s['command']==0 for s in ready),
 'authorization_zero':all(s['authorized']==0 for s in ready),
 'drive_permit_zero':all(s['drive_permit']==0 for s in ready),
 'PI_disabled':all(s['pi_enabled_mask']==0 for s in ready),
 'output_inhibit':all(s['output_inhibited']==1 for s in ready),
 'STBY_CCR_zero':all(s['stby']==s['ccr1']==s['ccr2']==0 for s in ready),
 'feedback_valid':all(s['feedback_valid']==1 for s in ready),
 'no_start_firstfault_and_live_clean_link':all(s['starts']==0 and s['first_valid']==0 for s in ready) and ready[-1]['rx_bytes']>ready[0]['rx_bytes'] and all(ready[-1][k]==ready[0][k] for k in ['uart_errors','parse_errors','overflows'])}
assert len(checks)==14 and all(checks.values())
running=[s for s in f if s['drive_permit']];faulted=[s for s in f if s['icr_fault']]
assert len(f)==145 and len(running)==2 and len(faulted)==114
assert all(s['motion_state']==2 and s['command']==s['authorized']==s['drive_permit']==1 and s['pi_enabled_mask']==3 for s in running)
assert {(s['duty_right'],s['duty_left']) for s in running}=={(150,150),(194,194)}
assert all(s['target_right_millirpm']==s['target_left_millirpm']==30000 and s['speed_right_millirpm']==s['speed_left_millirpm']==0 for s in running)
first={k:v for k,v in faulted[0].items() if k.startswith('first_')}
assert first['first_monitor_trip_ms']==391822 and first['first_monitor_start_ms']==391382
assert first['first_monitor_trip_ms']-first['first_monitor_start_ms']==440
assert all(first[k]==v for k,v in {'first_valid':1,'first_origin':8,'first_stage':4,'first_monitor_reason':1,'first_motion_reason':2,'first_speed_age':0,'first_computed_age':0,'first_tick':391822}.items())
for s in faulted:
 assert {k:v for k,v in s.items() if k.startswith('first_')}==first
 assert s['faults']==8 and s['icr_fault']==4 and s['monitor_reason']==1
 assert all(s[k]==0 for k in ['command','authorized','drive_permit','pi_enabled_mask','duty_right','duty_left','electrical_a','electrical_b'])
 assert s['starts']==s['generation']==s['request']==1 and s['refreshes']==21 and s['controls']==20 and s['pi_enables']==2
assert not any(s['faults']&4 for s in f)
assert f[0]['rx_bytes']==520331 and f[-1]['rx_bytes']==606963
assert all(s['uart_errors']==45 and s['parse_errors']==0 and s['overflows']==0 for s in f)
v={'verdict':'TARGETED MOTION FAULT CORRECTION — HARDWARE RETEST PASS (FORWARD / VM-OFF only)','full_B2_acceptance':False,'hardware_episode_original_unique_cause_proven':False,'offline_only':True,'firmware':image,'snapshot_version':0xB2000002,'snapshot_words':78,'sessions':summary,'raw_commands_verified':commands_checked,'manifest_payload_files_verified':files_checked,'all_captured_snapshots':sum(len(x) for x in all_rows.values()),'recomputed_settled_K0_baseline_14_checks':checks,'settled_samples':len(ready),'recovery_first_READY_tick':ready[0]['tick'],'session_before_K0':[k0[0]['session_hi'],k0[0]['session_lo']],'session_after_K0':[ready[0]['session_hi'],ready[0]['session_lo']],'running':running,'first_fault':first,'faulted_samples':len(faulted),'first_fault_stable':True,'forward_delta':summary['forward']['delta'],'last_recorded_state':f[-1],'preserve_current_latched_fault':'No hardware access/clear/reset in this task; current live state not independently queried. Last recorded latch and first_* preserved.','sync_limitation':'Initial RX0; operator Bridge reset then RX progresses with TRANSPORT2 latched; one K0 yields READY. Cause unresolved; not active-Bridge-reset evidence.','next_single_step':'Operator begins remaining B2 VM-OFF continuation runbook; powered gate remains closed.'}
(O/'verification.json').write_text(json.dumps(v,indent=2)+'\n')
print(f'PASS offline: {commands_checked} command log hashes, {files_checked} payload hashes/readbacks; all{v["all_captured_snapshots"]} raw snapshots decode/ack/inhibit; recovered baseline14/14; FORWARD145/2 RUNNING/114 faulted, Monitor440ms stable first cause, no B2_MOTION. Targeted PASS only.')
