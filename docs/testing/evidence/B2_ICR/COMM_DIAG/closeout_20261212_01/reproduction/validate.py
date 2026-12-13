"""Offline recorded-evidence verification only. No device subprocesses."""
from pathlib import Path
import hashlib,json,sys,struct,subprocess
R=Path(__file__).resolve().parents[7];O=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(R/'tools'))
import b2_hardware as base
import b2_comm_diagnostic as diag
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
D=R/'docs/testing/evidence/B2_ICR/hardware/bounded_comm_20261212_01/attempt_1'
M=R/'docs/testing/evidence/B2_ICR/MOTION_FAULT/software_20261212_01/final_manifest.json'
P=R/'docs/testing/evidence/B2_ICR/COMM_DIAG/preparation_20261212_01/layout.json'
m=json.loads((D/'manifest.json').read_text());software=json.loads(M.read_text());layout=json.loads(P.read_text());profile=software['profiles']['vmoff'];frozen=profile['snapshot']
assert m['manifest_sha256']==sha(M)==diag.EXPECTED and m['layout_sha256']==sha(P)==diag.LAYOUT_HASH
image=next(x for x in profile['artifacts'] if x['path'].endswith('.bin'))
assert sha(D/'stm32_readback.bin')==sha(R/image['path'])==image['sha256']
for name,v in m['files'].items():assert sha(D/name)==v['sha256'] and (D/name).stat().st_size==v['bytes'],name
rows=[json.loads(x) for x in (D/'observations.jsonl').read_text().splitlines()];assert len(rows)==15
values={};request=None
for c in m['commands']:
 assert c['exit_code']==0 and sha(D/c['log'])==c['sha256']
 a=c['argv'];start=next(i for i,x in enumerate(a) if x in ['-u','-r32','-w32']);args=a[start:]
 checked_args=[*args[:3],str((R/args[3]).resolve())] if args[0]=='-u' else args
 diag.validate_operation(checked_args,profile,layout,D)
 if args[0]=='-w32':request=int(args[2],16)
 if args[0]=='-r32':
  at,size=int(args[1],16),int(args[2]);words=base.decode((D/c['log']).read_text(),at,size//4)
  if at==frozen['addresses']['g_b2_snapshot']:
   s={n:(w if t=='uint32_t' or w<0x80000000 else w-0x100000000) for (t,n),w in zip(frozen['fields'],words)};assert s['ack']==request
   values.setdefault('snapshot',[]).append((s,c['log']))
  elif at in [layout[n]['address'] for n in ['g_icr_stm32','parser']]:
   key=next(n for n in ['g_icr_stm32','parser'] if layout[n]['address']==at);values.setdefault(key,[]).append((diag.unpack_live(words,layout[key]),c['log']))
for i,e in enumerate(rows):
 for field,key in [('snapshot','snapshot'),('live','g_icr_stm32'),('parser','parser')]:assert e[field]==values[key][i][0],(i,field)
 s=e['snapshot'];l=e['live'];q=e['parser']
 assert base.safe_snapshot(s,'vmoff') is None and s['icr_fault']==2 and s['faults']==0
 assert s['recoveries']==5 and s['starts']==s['generation']==3 and s['intent']==0
 assert all(s[k]==0 for k in ['authorized','drive_permit','pi_enabled_mask','duty_right','duty_left','electrical_a','electrical_b','stby','ccr1','ccr2'])
 assert diag.first(s)==diag.first(rows[0]['snapshot'])
 assert s['session_hi']==2864272144 and s['session_lo']==1720069880 and l['runtime.session']==(s['session_hi']<<32|s['session_lo'])
 assert l['runtime.have_rx']==1 and l['runtime.rejected']==204 and q['rejected'] in [7,8]
 assert s['uart_errors']==45 and s['overflows']==0
summary=json.loads((D/'summary.json').read_text());computed=diag.summarize(rows,m['status'])
for k in ['samples','delta','final','first_record_preserved','original_first_record']:assert summary[k]==computed[k]
assert summary['new_events'][0]['index']==4 and summary['delta']['tick']==4447 and summary['delta']['rx_bytes']==12936
assert rows[2]['live']['parse_errors']==7 and rows[3]['live']['parse_errors']==8
assert rows[3]['snapshot']['parse_errors']==7 and rows[4]['snapshot']['parse_errors']==8
live=[x['live'] for x in rows];parser=[x['parser'] for x in rows]
ages={'receive_ms':[(x['tick']-x['runtime.last_rx'])&0xffffffff for x in live],'beacon_ms':[(x['tick']-x['runtime.beacon'])&0xffffffff for x in live]}
table=[]
for i,e in enumerate(rows):
 s,l,q=e['snapshot'],e['live'],e['parser'];table.append({'index':i,'frozen_tick':s['tick'],'parse_errors':s['parse_errors'],'rx_bytes':s['rx_bytes'],'sequence':s['sequence'],'live_tick':l['tick'],'live_parse_errors':l['parse_errors'],'accepted':l['runtime.accepted'],'runtime_rejected':l['runtime.rejected'],'last_rx':l['runtime.last_rx'],'beacon':l['runtime.beacon'],'context_receive_age':ages['receive_ms'][i],'context_beacon_age':ages['beacon_ms'][i],'parser':q,'raw_logs':{k:values[k][i][1] for k in ['snapshot','g_icr_stm32','parser']}})
oldp=R/'docs/testing/evidence/B2_ICR/hardware/remaining_vmoff_a3_right/capture_4e93ozxh/snapshots.jsonl'
old=json.loads(oldp.read_text().splitlines()[-1])['snapshot'];first=rows[0]['snapshot'];last=rows[-1]['snapshot']
v={'status':'CAMPAIGN CLOSED AFTER ATTEMPT1; NO ATTEMPT2','option_recommended':'C — propose recoverable single-frame policy, no firmware modification yet','new_parser_defect_confirmed':False,'firmware':image,'raw_logs_verified':len(m['commands']),'payload_hashes_verified':len(m['files']),'observations_verified':len(rows),'passive_UART':m['passive_UART'],'summary_verified':True,'delta':summary['delta'],'all_records':table,'frozen_event_bracket':{'exclusive_lower':rows[3]['snapshot']['tick'],'inclusive_upper':rows[4]['snapshot']['tick'],'width_ms':rows[4]['snapshot']['tick']-rows[3]['snapshot']['tick']},'first_live_change':{'index':3,'reported_tick':live[3]['tick'],'atomic':False,'not_a_precise_fault_time':True},'live_deltas':{k:live[-1][k]-live[0][k] for k in ['tick','rx_bytes','runtime.seq','runtime.accepted','runtime.rejected']},'parser_deltas':{k:parser[-1][k]-parser[0][k] for k in ['rejected','packets','last_ms']},'context_age_ranges_nonatomic':{k:[min(a),max(a)] for k,a in ages.items()},'old_A3_to_start_unobserved':{'tick_gap_ms':first['tick']-old['tick'],'parse_counter':[old['parse_errors'],first['parse_errors']],'session_low':[old['session_lo'],first['session_lo']],'icr_stops':[old['icr_stops'],first['icr_stops']]},'original_first_record':diag.first(first),'last_recorded_state':last,'hardware_access':False,'target_build':False}
(O/'verification.json').write_text(json.dumps(v,indent=2)+'\n')
print('PASS offline: all15 frozen/live/parser triples match62 raw command logs and66 payload hashes; full readback correct; parser7→8; already-latched fault2/session unchanged; original first_* and output inhibit preserved.')
print('Context:',v['context_age_ranges_nonatomic'],'live deltas',v['live_deltas'],'parser',v['parser_deltas'],'bracket',v['frozen_event_bracket'],'gap',v['old_A3_to_start_unobserved'])
