"""Read-only raw/source correlation; no device imports with side effects or IO calls."""
from pathlib import Path
import hashlib,json,sys,subprocess
R=Path(__file__).resolve().parents[6]
sys.path.insert(0,str(R/'tools'))
import b2_hardware as hw
P=R/'docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_spoken_stop_v3_20261216_01'
O=Path(__file__).resolve().parent
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
inv=json.loads((P/'offline_inventory.json').read_text());c=json.loads((P/'compatibility.json').read_text());m=json.loads((P/'capture/manifest.json').read_text())
for n,h in inv['files'].items():
 f=P/n;assert sha(f)==h['sha256'] and f.stat().st_size==h['bytes'],n
for n,h in m['files'].items():
 f=P/'capture'/n;assert sha(f)==h['sha256'] and f.stat().st_size==h['bytes'],n
for n,h in c['PC_source_hashes'].items():assert sha(Path(n))==h,n
for x in [*c['artifacts'].values(),*c['reused_deployment_identity'].values()]:assert sha(R/x['path'])==x['sha256'],x['path']
assert sha(R/'docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01/final_manifest.json')==c['manifest_sha256']
for n,h in json.loads((P/'session_file_hashes.json').read_text()).items():assert sha(P/n)==h,n
assert subprocess.check_output(['git','-C',c['PC_production_root'],'rev-parse','HEAD'],text=True).strip()==c['PC_checkpoint_commit']
assert not subprocess.check_output(['git','-C',c['PC_production_root'],'status','--porcelain'],text=True).strip()
rows=[json.loads(l) for l in (P/'capture/snapshots.jsonl').read_text().splitlines()];raw_s=[];raw_d=[]
for cmd in m['commands']:
 assert cmd['exit_code']==0 and sha(P/'capture'/cmd['log'])==cmd['sha256']
 a=cmd['argv'];assert 'mode=HOTPLUG' in a
 if '-r32' in a:
  address=int(a[-2],16);count=int(a[-1])//4
  values=hw.decode((P/'capture'/cmd['log']).read_text(),address,count)
  if count==88:raw_s.append(values)
  if count==45:raw_d.append(values)
 else:assert a[-3]=='-w32' and int(a[-2],16)==c['schema_snapshot']['addresses']['g_b2_snapshot_request']
assert len(rows)==len(raw_s)==len(raw_d)==969
for r,sv,dv in zip(rows,raw_s,raw_d):
 s={name:v if kind=='uint32_t' or v<0x80000000 else v-0x100000000 for (kind,name),v in zip(c['schema_snapshot']['fields'],sv)}
 d=dict(zip((name for _,name in c['schema_diagnostics']['fields']),dv))
 assert r['snapshot']==s and r['diagnostics']==d and s['ack']==d['ack'] and s['tick']==d['tick']
sys.path.insert(0,str(P));from session_support import check_sample
for r in rows:check_sample(r,True)
s=[r['snapshot'] for r in rows];events=[json.loads(l) for l in (P/'pc/forward/events.jsonl').read_text().splitlines()]
trans=[e for e in events if e['event']=='TRANSPORT_END'];active=trans[0];tr=active['request_trace'];start=[t for t in tr if t['type']=='START'];assert len(start)==1
assert len([e for e in events if e['event']=='CONFIRM_RESULT'])==1
assert len([e for e in events if e['event']=='PENDING_CONFIRMATION'])==1
assert not any(e['event']=='TERMINAL' for e in events)
assert start[0]['authority']=='ACCEPTED';motion=[x for x in s if x['command']];assert len(motion)==8
assert all(x['command']==1 and x['generation']==5 and x['authorized']==1 and x['drive_permit']==1 and x['stby']==1 and x['pi_enabled_mask']==3 and x['target_right_millirpm']==x['target_left_millirpm']==30000 for x in motion)
post=[x for x in s if x['stop_ms']==11327697];assert all(x['output_inhibited']==1 and all(x[k]==0 for k in ('command','authorized','intent','drive_permit','stby','ccr1','ccr2','pi_enabled_mask','target_right_millirpm','target_left_millirpm')) for x in post)
settled=[x for x in post if x['stationary_ms']>=200 and x['motion_state']==0];assert settled
speech=next(e for e in events if e['event']=='TRANSCRIPT' and e['text']=='Stop.');stop=tr[-1];assert stop['type']=='STOP' and stop['authority']=='STOPPED'
assert speech['audio_started_monotonic_s']>start[0]['receive_monotonic_s'] and speech['audio_metadata']['asr_completed']<=stop['send_monotonic_s']
assert trans[1]['request_trace'][0]['send_monotonic_s']>stop['receive_monotonic_s']+14
keys=('starts','icr_starts','icr_stops','comm_soft','comm_resyncs','comm_hard','uart_errors','parse_errors','overflows')
deltas={k:(s[-1][k]-s[0][k])&0xffffffff for k in keys}
assert deltas==inv['deltas']
changes=[]
for i in range(1,len(rows)):
 delta={k:s[i][k]-s[i-1][k] for k in keys if s[i][k]!=s[i-1][k]}
 if delta:changes.append({'index':i,'tick':s[i]['tick'],'deltas':delta,'diagnostics':rows[i]['diagnostics']})
result=dict(scope='Secured unloaded raised-wheel functional Forward and ACTIVE spoken STOP supported; original session ABORT/FAIL unchanged',
 verified_original_files=len(inv['files']),capture_files_verified=len(m['files']),CLI_exit0=len(m['commands']),raw_pairs_verified=len(rows),PC_files_verified=len(c['PC_source_hashes']),PC_commit=c['PC_checkpoint_commit'],RF4_artifacts_and_receipts='unchanged hashes PASS; retained deployment identity, no new live readback',
 raw_capture_status=m['status'],ABORT=json.loads((P/'ABORT.json').read_text()),
 motion=dict(command='Forward',generation=5,intent=3,targets_millirpm=[30000,30000],start_ms=11325026,stop_ms=11327697,duration_ms=2671,START_ACCEPTED_report=start[0]['central_beacon_ms'],STOPPED_report=stop['central_beacon_ms'],START_RTT_ms=start[0]['rtt_ms'],STOP_RTT_ms=stop['rtt_ms'],active_samples=len(motion),ccr1_range=[min(x['ccr1'] for x in motion),max(x['ccr1'] for x in motion)],ccr2_range=[min(x['ccr2'] for x in motion),max(x['ccr2'] for x in motion)],raw_encoder_start=[s[238]['raw_a'],s[238]['raw_b']],raw_encoder_settled=[settled[0]['raw_a'],settled[0]['raw_b']],encoder_modular_delta=[((settled[0]['raw_a']-s[238]['raw_a']+2**31)%2**32)-2**31,((settled[0]['raw_b']-s[238]['raw_b']+2**31)%2**32)-2**31]),
 spoken_origin=dict(transcript=speech,STOP_request=stop,ASR_completed_to_STOP_send_ms=(stop['send_monotonic_s']-speech['audio_metadata']['asr_completed'])*1000,attribution='ASR worker publishes STOP mailbox before transcript queue. Owner consumes priority STOP, then logs transcript with pre-boundary discard; not a rejected spoken STOP. No earlier LIMIT, worker exception or timeout; later quit cleanup is separate ~14.87s later. Shared mailbox has no input-origin enum/keystroke audit: speech attribution supported by ASR timing, pinned code and operator explicit account; cannot prove absence of an unlogged simultaneous key solely from event enum.'),
 limits=dict(last_accepted_beacon_ms=11327638,last_accepted_rx_ms=11327674,proof_expiry_ms=11327798,STOP_before_proof_expiry_ms=101,STOPPED_report_before_expiry_ms=95,central_4s_deadline_ms=11329026,STOP_before_RUN_LIMIT_ms=1329,proof_expiry_cause='diagnostic comm_at11327798/beacon_age160/rx_age124 occurs after STOP, not initiating stop'),
 tail=dict(off_samples=len(post),first_off_tick=post[0]['tick'],last_tick=post[-1]['tick'],off_span_ms=post[-1]['tick']-post[0]['tick'],settled_samples=len(settled),first_settled_tick=settled[0]['tick'],settled_span_ms=settled[-1]['tick']-settled[0]['tick'],last_stationary_ms=s[-1]['stationary_ms']),
 counter_deltas=deltas,counter_changes=changes,
 attribution={'icr_stops+4':'C1 idle UDP STOP +1; active Voice V_STOP close +1 plus accompanying Bridge ICR_STOP +1 in row247; later /quit idle cleanup V_STOP +1 in row295. No counter increment for already-retired proof expiry. V_STOP/ICR_STOP handler paths checked in pinned icr_lite.c.', 'comm_soft+1':'Post-STOP saved beacon11327638+160=11327798, diagnosed cause1. Does not cause movement termination.', 'comm_resyncs+1':'One fresh ARM authorizes single session; same row as single generation/START increment.'},
 C4='Incomplete. Operator reports physical VM disconnection before C4; no vm_disconnected/operator_finished artifact. Physical cutoff timestamp not recorded; neither later observation time nor manifest generic VM string establishes it. Capture budget expiry at09:25:10.642362Z latched original ABORT; last sample09:25:10.441944Z. No forced Forward repeat justified by this procedural defect.',
 remaining_limits=['No statistical recognition/STOP latency guarantee','No loaded/ground/physical turn-angle/full safety acceptance','Backward/Left/Right powered Voice still pending separate approval','No exact physical motor-stop or VM-disconnect timestamp'],blocking_defect='No demonstrated runtime/firmware/VAD blocking defect. Capture/recording logistics must be corrected in next separate preparation; no safety timeout change needed.')
with (O/'verification.json').open('x') as f:json.dump(result,f,indent=2);f.write('\n')
with (O/'original_artifact_hashes.json').open('x') as f:json.dump({str(x.relative_to(P)):{'bytes':x.stat().st_size,'sha256':sha(x)} for x in sorted(P.rglob('*')) if x.is_file()},f,indent=2);f.write('\n')
print(json.dumps({k:v for k,v in result.items() if k not in ('counter_changes','spoken_origin')},indent=2))
