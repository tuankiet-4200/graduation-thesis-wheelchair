"""Offline correlation only. Exclusive derived outputs, original campaign untouched."""
from pathlib import Path
import hashlib,json,sys,subprocess
R=Path(__file__).resolve().parents[6];P=R/'docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_remaining_directions_v3_20261216_01';O=Path(__file__).resolve().parent
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
sys.path.insert(0,str(R/'tools'));import b2_hardware as hw
c=json.loads((P/'compatibility.json').read_text());m=json.loads((P/'capture/manifest.json').read_text());inventory=json.loads((P/'offline_inventory.json').read_text())
for n,v in inventory['files'].items():assert sha(P/n)==v['sha256'] and (P/n).stat().st_size==v['bytes'],n
for n,v in m['files'].items():assert sha(P/'capture'/n)==v['sha256'],n
for n,h in c['PC_source_hashes'].items():assert sha(Path(n))==h,n
for n,h in json.loads((P/'session_file_hashes.json').read_text()).items():assert sha(P/n)==h,n
for v in [*c['artifacts'].values(),*c['reused_deployment_identity'].values()]:assert sha(R/v['path'])==v['sha256']
assert subprocess.check_output(['git','-C',c['PC_production_root'],'rev-parse','HEAD'],text=True).strip()==c['PC_checkpoint_commit']
assert not subprocess.check_output(['git','-C',c['PC_production_root'],'status','--porcelain'],text=True).strip()
rows=list(map(json.loads,(P/'capture/snapshots.jsonl').read_text().splitlines()));raw={88:[],45:[]}
for a in m['commands']:
 assert a['exit_code']==0 and sha(P/'capture'/a['log'])==a['sha256'];argv=a['argv'];assert 'mode=HOTPLUG' in argv
 if '-r32' in argv:
  address=int(argv[-2],16);count=int(argv[-1])//4;words=hw.decode((P/'capture'/a['log']).read_text(),address,count)
  if count in raw:raw[count].append(words)
 else:assert '-w32' in argv and int(argv[-2],16)==c['schema_snapshot']['addresses']['g_b2_snapshot_request']
assert len(rows)==len(raw[88])==len(raw[45])==301
sys.path.insert(0,str(P));from session_support import check_sample
for r,s,d in zip(rows,raw[88],raw[45]):
 decoded={n:v if k=='uint32_t' or v<0x80000000 else v-2**32 for (k,n),v in zip(c['schema_snapshot']['fields'],s)}
 assert decoded==r['snapshot'] and dict(zip((n for _,n in c['schema_diagnostics']['fields']),d))==r['diagnostics']
 assert r['snapshot']['ack']==r['diagnostics']['ack'] and r['snapshot']['tick']==r['diagnostics']['tick'];check_sample(r,2)
s=[r['snapshot'] for r in rows];es=list(map(json.loads,(P/'pc/backward/events.jsonl').read_text().splitlines()));le=list(map(json.loads,(P/'pc/left/events.jsonl').read_text().splitlines()))
end=[e for e in es if e['event']=='TRANSPORT_END'];tr=end[0]['request_trace'];start=next(t for t in tr if t['type']=='START');stop=next(t for t in tr if t['type']=='STOP');speech=next(e for e in es if e['event']=='TRANSCRIPT' and e['text']=='Stop.')
assert len([e for e in es if e['event']=='CONFIRM_RESULT'])==1 and len([t for e in end for t in e['request_trace'] if t['type']=='START'])==1
assert not any(e['event']=='TERMINAL' for e in es)
assert not any(e['event'] in ('READY','TRANSCRIPT','PENDING_CONFIRMATION','CONFIRM_RESULT','TRANSPORT_END') for e in le)
assert not (P/'pc/right').exists()
active=[x for x in s if x['command']];assert all(x['command']==2 and x['generation']==6 and x['target_right_millirpm']==x['target_left_millirpm']==-30000 and x['authorized']==x['drive_permit']==x['stby']==1 and x['pi_enabled_mask']==3 for x in active)
post=[x for x in s if x['stop_ms']==13164609];settled=[x for x in post if x['motion_state']==0 and x['stationary_ms']>=200]
assert all(x['output_inhibited']==1 and not any(x[k] for k in ('command','authorized','intent','drive_permit','stby','ccr1','ccr2','pi_enabled_mask','target_right_millirpm','target_left_millirpm')) for x in post)
ld=next(e['diagnostics'] for e in le if e['event']=='WORKER_DIAGNOSTICS');ls=ld['startup'];cal=ls['calibration'];bd=next(e['diagnostics'] for e in es if e['event']=='WORKER_DIAGNOSTICS')
assert ls['phase']=='FAILED' and ls['required_threshold']>ls['rejection_threshold'] and len(cal)==20
assert max(x['dc_pcm'] for x in cal)-min(x['dc_pcm'] for x in cal)<=ls['dc_range_limit_pcm']
assert start['receive_monotonic_s']<speech['audio_started_monotonic_s'] and speech['audio_metadata']['asr_completed']<=stop['send_monotonic_s']
keys=('starts','icr_starts','icr_stops','comm_soft','comm_resyncs','comm_hard','uart_errors','parse_errors','overflows');delta={k:s[-1][k]-s[0][k] for k in keys};assert delta==inventory['deltas']
result={'verdict':'Original campaign ABORT/FAIL unchanged. Backward and active spoken STOP independently supported on unloaded secured bench. Left/Right not executed; no repeat Backward justified.',
 'raw_pairs_verified':len(rows),'CLI_exit0':len(m['commands']),'capture_files_verified':len(m['files']),'inventoried_files_verified':len(inventory['files']),'PC_source_files_verified':len(c['PC_source_hashes']),'PC_RF4':'Unchanged pinned sources/artifacts/retained identity receipts; Voice worktree clean',
 'raw_status':m['status'],'ABORT':json.loads((P/'ABORT.json').read_text()),
 'backward':{'operator_report':'User reports successful powered Backward and motors stopped on active STOP; no separate per-wheel physical observation artifact was completed before campaign abort','pending':next(e for e in es if e['event']=='PENDING_CONFIRMATION'),'generation':6,'intent':3,'targets_millirpm':[-30000,-30000],'start_ms':13162234,'stop_ms':13164609,'duration_ms':2375,'START_request':start,'STOP_request':stop,'speech':speech,'speech_STOP_to_quit_cleanup_send_s':end[1]['request_trace'][0]['send_monotonic_s']-stop['send_monotonic_s'],'active_samples':len(active),'PWM_ranges':{k:[min(x[k] for x in active),max(x[k] for x in active)] for k in ('ccr1','ccr2')},'raw_encoder_delta_to_settled':[1288,-1367],'worker_first_exception':bd['first_exception'],'worker_unhandled_timeout':bd['unhandled_timeout'],'actual_exit':json.loads((P/'pc/backward/exit.json').read_text()),'settled_gate':json.loads((P/'pc/backward/settled.json').read_text()),'operator_PASS':json.loads((P/'pc/backward/result.json').read_text())},
 'STOP_independence':{'accepted_beacon':13164535,'accepted_rx':13164581,'proof_expiry':13164695,'STOP_before_proof_expiry_ms':86,'STOPPED_report_before_expiry_ms':79,'central_4s_limit':13166234,'STOP_before_4s_limit_ms':1625,'origin':'ASR Stop -> priority mailbox -> STOPPED, distinct later /quit. Shared speech/keyboard mailbox lacks raw keystroke audit; speech supported by ASR/source/operator correlation. complete=false/clipped_tail Stop remains valid restrictive STOP by pinned worker design; later owner pre-barrier discard prevents replay.'},
 'tail':{'off_samples':len(post),'first_off_tick':post[0]['tick'],'last_tick':post[-1]['tick'],'off_span_ms':post[-1]['tick']-post[0]['tick'],'settled_samples':len(settled),'first_settled_tick':settled[0]['tick'],'settled_span_ms':settled[-1]['tick']-settled[0]['tick']},
 'Left_failure':{'first_exception':ld['first_exception'],'startup_scalar_diagnostics':{k:v for k,v in ls.items() if not isinstance(v,(list,dict))},'calibration_frames':len(cal),'calibration_dc_range_pcm':max(x['dc_pcm'] for x in cal)-min(x['dc_pcm'] for x in cal),'calibration_max_abs_dc_pcm':max(abs(x['dc_pcm']) for x in cal),'calibration_max_rms_pcm':max(x['rms_pcm'] for x in cal),'unhandled_timeout':ld['unhandled_timeout'],'workers':ld['processes'],'actual_exit':json.loads((P/'pc/left/exit.json').read_text()),'interpretation':'Measured startup RMS estimate exceeded unchanged bounded indoor threshold cap; neither DC/saturation nor startup-budget/ASR-timeout failure. Physical/acoustic/electrical/gain cause not established by stats. Do not infer ambient noise or firmware defect; no threshold/VAD change justified by this review.'},
 'no_Left_Right_START':'Only deltaSTART1/generation6/command2 in all301 raw pairs. Left events STARTUP,FAIL_CLOSED,WORKER_DIAGNOSTICS only; no READY/pending/confirmation/ARM/START. Right directory absent. Later invocations remain blocked by original ABORT.',
 'counter_deltas':delta,'attribution':{'icr_stops+4':'C1 connectivity+1, active backward V_STOP and Bridge ICR_STOP+2 at row214, /quit idle cleanup+1 at row237; Left fail before transport adds no STOP/START.','comm_soft+1':'Post-stop saved proof13164535+160=13164695; cause1/RXage114 after STOP13164609.','comm_resyncs+1':'One fresh ARM for Backward.'},
 'final_procedure':'Capture ends on Left ABORT, not planned Ctrl+C or host budget. No completed final C4/C6 disconnection artifact. VM kept disconnected per current instruction, no invented disconnection timestamp. Home/C5-style return reported and offline inventory present.',
 'remaining_limits':['No statistical recognition/latency/load/ground acceptance','Turn Left/Right still pending','No precise physical motor stop or VM cutoff time'],
 'next':'Separate approval for fresh Left/Right-only campaign using one unchanged persistent mic lifetime with explicit /pause, independent live settled gate, manual /resume then fresh Right speech/confirmation. No automatic worker restart or runtime change.'}
with (O/'verification.json').open('x') as f:json.dump(result,f,indent=2);f.write('\n')
with (O/'original_artifact_hashes.json').open('x') as f:json.dump({str(x.relative_to(P)):{'bytes':x.stat().st_size,'sha256':sha(x)} for x in sorted(P.rglob('*')) if x.is_file()},f,indent=2);f.write('\n')
print(json.dumps({k:v for k,v in result.items() if k in ('verdict','raw_pairs_verified','CLI_exit0','capture_files_verified','inventoried_files_verified','counter_deltas','tail','no_Left_Right_START')},indent=2))
