#!/usr/bin/env python3
"""Offline decode/receipt of existing captures only. Never calls a device CLI."""
from pathlib import Path
import collections, datetime, hashlib, importlib.util, json
R=Path(__file__).resolve().parents[5];O=Path(__file__).resolve().parent
BASE=R/'docs/testing/evidence/B_LITE/hardware/m9_2_voice'
F='docs/testing/evidence/B_LITE/M9_2_VOICE/interactive_demo_20261214_01/final_manifest.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def record(p):return {'path':str(p.relative_to(R)),'bytes':p.stat().st_size,'sha256':sha(p)}
def write(n,d):(O/n).write_text(json.dumps(d,indent=2)+'\n')
spec=importlib.util.spec_from_file_location('offline_decoder',R/'tools/b2_hardware.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
manifest=json.loads((R/F).read_text());layout=manifest['profiles']['powered']['snapshot'];schema=layout['fields'];address=layout['addresses']['g_b2_snapshot']
files={};captures=[];directions={1:'FORWARD',2:'BACKWARD',3:'TURN_LEFT',4:'TURN_RIGHT'}
for p in sorted((BASE/'final_interactive_once').glob('*/manifest.json')):
 d=json.loads(p.read_text());rows=[json.loads(l) for l in (p.parent/'snapshots.jsonl').read_text().splitlines()];s=[r['snapshot'] for r in rows]
 for name,r in d['files'].items():
  q=p.parent/name;assert q.stat().st_size==r['bytes'] and sha(q)==r['sha256'],q
 for c in d['commands']:assert c['exit_code']==0 and sha(p.parent/c['log'])==c['sha256']
 decoded=[]
 for c in d['commands']:
  if '-r32' not in c['argv']:continue
  a=c['argv'].index('-r32')
  if int(c['argv'][a+1],0)!=address:continue
  words=m.decode((p.parent/c['log']).read_text(),address,layout['words'])
  decoded.append({name:(v if kind=='uint32_t' or v<0x80000000 else v-0x100000000) for (kind,name),v in zip(schema,words)})
 assert decoded==s,'Saved JSONL differs from actual raw snapshot dumps'
 assert len(rows)==d['samples']
 assert all(m.safe_snapshot(x,'powered',layout['version']) is None for x in s)
 assert sha(p.parent/'stm32_readback.bin')==d['firmware_identity']['sha256']=='20640400518ec36a87b76fa3944b1218dc963358ef16aba52cee612309640607'
 for q in p.parent.iterdir():
  if q.is_file():files[str(q.relative_to(R))]=record(q)
 transitions=[];incidents=[];sessions=[]
 for i in range(1,len(s)):
  a,b=s[i-1],s[i]
  keys=('authorized','output_inhibited','icr_state','command','session_lo','session_hi','intent','generation','motion_state','drive_permit')
  if any(a[k]!=b[k] for k in keys):transitions.append({'previous_tick':a['tick'],'tick':b['tick'],'host_utc':rows[i]['host_utc'],'changes':{k:[a[k],b[k]] for k in keys if a[k]!=b[k]}})
  if b['comm_soft']!=a['comm_soft']:incidents.append({'previous_tick':a['tick'],'tick':b['tick'],'delta':b['comm_soft']-a['comm_soft'],'previous_authorized':a['authorized'],'previous_drive_permit':a['drive_permit'],**{k:b[k] for k in ('comm_hold','comm_saved_rx','comm_rx_ms','comm_beacon_ms','comm_soft','comm_resyncs','generation','start_ms','stop_ms')}})
 for g in sorted(set(x['generation'] for x in s)-{0}):
  indices=[i for i,x in enumerate(s) if x['generation']==g];active=[i for i in indices if s[i]['drive_permit']];assert active
  stops=[i for i in indices if s[i]['stop_ms']>=s[i]['start_ms'] and s[i]['stop_ms']>0];assert stops
  j=stops[0];stop=s[j];start=s[indices[0]]['start_ms'];commands=sorted(set(s[i]['command'] for i in active));assert len(commands)==1
  assert all(s[i]['authorized'] for i in active)
  assert any(s[i]['stby'] and s[i]['pi_enabled_mask']==3 and s[i]['ccr1']>0 and s[i]['ccr2']>0 for i in active)
  assert not any(stop[k] for k in ('authorized','stby','ccr1','ccr2','pi_enabled_mask','drive_permit'))
  assert any(s[i]['motion_state']==0 for i in indices[j-indices[0]:])
  sessions.append({'generation':g,'direction':directions[commands[0]],'command':commands[0],'start_ms':start,'stop_ms':stop['stop_ms'],'motion_duration_ms':stop['stop_ms']-start,'first_active_sample_host_utc':rows[active[0]]['host_utc'],'first_stop_sample_host_utc':rows[j]['host_utc'],'previous_tick':s[j-1]['tick'],'first_stop_sample_tick':stop['tick'],'reason':stop['motion_reason'],'reason_name':'STOPPED' if stop['motion_reason']==3 else 'OTHER','STOP_outputs_off':True,'later_disabled_sample':True,'stop_before_saved_beacon160_ms':stop['comm_beacon_ms']+160-stop['stop_ms'],'stop_before_saved_rx200_ms':stop['comm_rx_ms']+200-stop['stop_ms'],'saved_proof_fields_at_first_stop':{k:stop[k] for k in ('comm_hold','comm_saved_rx','comm_rx_ms','comm_beacon_ms')},'comm_soft_same_poll_delta':stop['comm_soft']-s[j-1]['comm_soft'],'target_right_left_millirpm':sorted(set((s[i]['target_right_millirpm'],s[i]['target_left_millirpm']) for i in active)),'peak_abs_right_left_millirpm':[max(abs(s[i][k]) for i in active) for k in ('speed_right_millirpm','speed_left_millirpm')],'max_abs_duty_right_left_permille':[max(abs(s[i][k]) for i in active) for k in ('duty_right','duty_left')],'permitted_but_inhibited_samples':[{'tick':s[i]['tick'],'start_ms':s[i]['start_ms'],'stby':s[i]['stby'],'output_inhibited':s[i]['output_inhibited']} for i in active if s[i]['output_inhibited']],'max_ccr1_ccr2':[max(s[i][k] for i in active) for k in ('ccr1','ccr2')],'encoder_raw_first_last_active':[[s[i]['raw_a'],s[i]['raw_b']] for i in (active[0],active[-1])],'exact_button_release_or_Neutral_cause':'Not present in STM32 snapshot; operator confirms dead-man release stops, not individually timestamped'})
 counters={k:{'first':s[0][k],'last':s[-1][k],'delta':s[-1][k]-s[0][k]} for k in ('starts','icr_starts','icr_stops','pi_enables','refreshes','changes','uart_errors','parse_errors','overflows','recoveries','comm_soft','comm_resyncs','comm_hard')}
 captures.append({'path':str(p.relative_to(R)),'original_status':d['status'],'classification':'Completed rehearsal capture' if len(rows)>100 else 'Interrupted initial idle capture; termination cause unspecified, not a firmware fault finding','rows':len(rows),'raw_CLI_commands_verified':len(d['commands']),'all_raw_snapshots_equal_JSONL':True,'all_sample_output_gates_valid':True,'host_first_last':[rows[0]['host_utc'],rows[-1]['host_utc']],'tick_first_last':[s[0]['tick'],s[-1]['tick']],'tick_strictly_monotonic':all(s[i]['tick']>s[i-1]['tick'] for i in range(1,len(s))),'generation_never_decreases':all(s[i]['generation']>=s[i-1]['generation'] for i in range(1,len(s))),'faults_unique':{k:sorted(set(x[k] for x in s)) for k in ('faults','icr_fault','first_valid','monitor_reason','monitor_trip_ms','parse_reason')},'counter_changes':counters,'motion_sessions':sessions,'directions_count':dict(collections.Counter(x['direction'] for x in sessions)),'authorization_transitions':transitions,'communication_incidents':incidents,'initial_authorization_2s_cause':'Unverified: no synchronized raw Hand button/Neutral/calibration timing in this capture','limitations':['Snapshot intervals cannot measure physical release-to-STOP latency or prove unobserved between-sample events','No session reaches4s or30s; normal cap expiry/fresh authorization after expiry remains host-tested only','19 STOPPED records do not identify individual button/Neutral/source STOP causes','Same-poll comm_soft increases are not proof that communication expiry caused preceding STOP','No real microphone or new startup-assist Voice validation in this HAND rehearsal']})
for p in sorted((BASE/'deploy_final_interactive_stm32').glob('*/manifest.json')):
 d=json.loads(p.read_text());assert d['status']=='FLASH/VERIFY/READBACK PASS';assert d['started_manifest_sha256']==sha(R/F)
 for n,r in d['files'].items():assert sha(p.parent/n)==r['sha256']
 for q in p.parent.iterdir():
  if q.is_file():files[str(q.relative_to(R))]=record(q)
 deployment={'manifest':record(p),'original_status':d['status'],'firmware_identity':d['firmware_identity'],'target_manifest':record(R/F)}
console=BASE/'console/interactive_demo_ultijg_i.log';files[str(console.relative_to(R))]=record(console)
write('raw_preservation_before.json',files)
write('operator_report.json',{'source':'Operator message 14December2026, interactive HAND rehearsal','observations':['Neutral + dead-man press then gesture initiates movement','Dead-man release stops movement','Successive motion sessions without restarting scripts or boards','Each new movement requires release and re-press in Neutral','Initial authorization appears to need about2s in Neutral; exact cause unverified'],'scope':'Secured unloaded wheels-raised bench only','approval':'Review evidence/update status/local checkpoint commit and annotated demo-hand-interactive-v1; no push, firmware changes, build, flash or new hardware tests'})
write('hardware_review.json',{'status':'SCOPED INTERACTIVE HAND REHEARSAL EVIDENCE VERIFIED OFFLINE; NOT FULL HARDWARE ACCEPTANCE','deployment':deployment,'console':{'path':str(console.relative_to(R)),'central_ack':'MODE_RESULT request=1 outcome=10 selected=1 state=0 session=12a4d7cd81cea45d','no_timestamped_physical_reset_or_button_trace':True},'captures':captures,'no_build_firmware_mutation_or_device_access':True})
main=max(captures,key=lambda x:x['rows']);print(json.dumps({'deployment':deployment['original_status'],'capture_rows':[x['rows'] for x in captures],'directions':main['directions_count'],'sessions':len(main['motion_sessions']),'durations_ms':[x['motion_duration_ms'] for x in main['motion_sessions']],'soft_delta':main['counter_changes']['comm_soft'],'same_poll_STOP_comm_increases':sum(x['comm_soft_same_poll_delta']>0 for x in main['motion_sessions']),'raw_files_preserved':len(files)},indent=2))
