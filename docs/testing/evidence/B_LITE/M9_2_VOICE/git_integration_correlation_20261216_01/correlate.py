"""Continuation of review.py, run in its verified context. File-only analysis."""
from statistics import median
from datetime import datetime
from pcap_records import read_pcap
s=[r['snapshot'] for r in rows]
es=[json.loads(x) for x in (P/'pc/turns/events.jsonl').read_text().splitlines()]
meta,ps=read_pcap(P/'network/traffic.pcap')
assert ps==[json.loads(x) for x in (P/'packet_records.jsonl').read_text().splitlines()]
assert sha(P/'network/traffic.pcap')=='a796d8c5bae014df5135449cc3a9a7267bce34fc5d3e712a2d3a28a5b89bbbda'
assert meta['packet_count']==195 and meta['pending_bytes']==0
ends=[e for e in es if e['event']=='TRANSPORT_END']
confirmed=[e for e in es if e['event']=='CONFIRM_RESULT']
pending=[e for e in es if e['event']=='PENDING_CONFIRMATION']
terminals=[e for e in es if e['event']=='TERMINAL']
assert len(confirmed)==len(pending)==len(terminals)==2
assert [e['command']['intent'] for e in pending]==['TURN_LEFT','TURN_RIGHT']
starts=[t for e in ends for t in e['request_trace'] if t['type']=='START']
assert len(starts)==2 and all(t['authority']=='ACCEPTED' for t in starts)
assert len([p for p in ps if p['json'].get('type')=='START'])==2
def stats(v):return dict(count=len(v),minimum=min(v),median=median(v),maximum=max(v))
def gaps(v,scale=1):return stats([(b-a)/scale for a,b in zip(v,v[1:])])
turns=[]
for index,(name,gen,intent,command,start,stop,report,targets,proof,enc) in enumerate([
 ('Left',2,3,3,4484167,4486097,4486110,[30000,-30000],4486012,[-952,-1064]),
 ('Right',3,45,4,4539912,4541833,4541867,[-30000,30000],4541766,[970,1058])]):
 active=[x for x in s if x['command'] and x['generation']==gen]
 assert len(active)==7
 assert all(x['command']==command and x['intent']==intent and x['authorized']==x['drive_permit']==x['stby']==1 and x['pi_enabled_mask']==3 and [x['target_right_millirpm'],x['target_left_millirpm']]==targets for x in active)
 post=[x for x in s if x['generation']==gen and x['stop_ms']==stop]
 assert all(x['output_inhibited']==1 and not any(x[k] for k in ['command','authorized','intent','drive_permit','stby','ccr1','ccr2','pi_enabled_mask','target_right_millirpm','target_left_millirpm']) for x in post)
 settled=[x for x in post if x['motion_state']==0 and x['stationary_ms']>=200]
 before=s[s.index(active[0])-1];after=settled[0]
 signed=lambda x,b:(x+2**(b-1))%2**b-2**(b-1)
 assert [signed(after['raw_a']-before['raw_a'],32),signed(after['raw_b']-before['raw_b'],16)]==enc
 response=terminals[index]['response'];assert response['authority']=='COMPLETED' and response['reason']=='TURN_COMPLETED' and response['report']==report and response['state']=='IDLE' and response['active']==0 and not response['token']
 packets=[p for p in ps if p['json']['session']==response['session']]
 keep=[p for p in packets if p['json'].get('type')=='KEEP']
 feedback=[p for p in packets if p['json'].get('authority') in ('ACCEPTED','CONTINUING','COMPLETED')]
 continuing=[p for p in packets if p['json'].get('authority')=='CONTINUING']
 advancing=[];last=None
 for p in feedback:
  if p['json']['report']!=last:advancing.append(p);last=p['json']['report']
 tr=next(e['request_trace'] for e in ends if any(t['type']=='START' and t['central_beacon_ms']==starts[index]['central_beacon_ms'] for t in e['request_trace']))
 ds=[r['diagnostics'] for r in rows if r['snapshot']['generation']==gen and r['snapshot']['stop_ms']==stop]
 assert any(d['comm_at']==proof+160 and d['comm_cause']==1 for d in ds)
 turns.append(dict(name=name,generation=gen,intent=intent,command=command,targets_millirpm=targets,start_ms=start,stop_ms=stop,duration_ms=stop-start,terminal=terminals[index],START=starts[index],ARM=next(t for t in tr if t['type']=='ARM'),active_samples=len(active),PWM_ranges={k:[min(x[k] for x in active),max(x[k] for x in active)] for k in ('ccr1','ccr2')},encoder_raw_delta=enc,encoder_normalized_delta=[-enc[0],enc[1]],last_saved_proof=proof,post_completion_proof_expiry=proof+160,stop_before_expiry_ms=proof+160-stop,COMP_before_expiry_ms=proof+160-report,off_samples=len(post),off_first_tick=post[0]['tick'],settled_samples=len(settled),settled_first_tick=settled[0]['tick'],last_off_tick=post[-1]['tick'],settled_span_ms=settled[-1]['tick']-settled[0]['tick'],KEEP_count=len(keep),KEEP_cadence_ms=gaps([p['timestamp_ns'] for p in keep],1e6),CONTINUING_count=len(continuing),central_CONT_report_cadence_ms=gaps([p['json']['report'] for p in continuing]),host_feedback_gaps_ms=gaps([p['timestamp_ns'] for p in feedback],1e6),host_advancing_feedback_gaps_ms=gaps([p['timestamp_ns'] for p in advancing],1e6),PC_trace_first_reply_rtt_ms=stats([t['rtt_ms'] for t in tr if t.get('rtt_ms') is not None]),rejections=[p['json'] for p in packets if p['json'].get('authority')=='REJECTED']))
pause=next(e for e in es if e['event']=='PAUSED');resume=next(e for e in es if e['event']=='LISTENING');gate=json.loads((P/'pc/turns/right_gate.json').read_text())
assert terminals[0]['at_monotonic_s']<pause['at_monotonic_s']<gate['monotonic_s']<resume['at_monotonic_s']<pending[1]['at_monotonic_s']<confirmed[1]['at_monotonic_s']
timeout=next(e for e in es if e['event']=='ASR_TIMEOUT');recovered=next(e for e in es if e['event']=='ASR_RECOVERED');wd=next(e for e in es if e['event']=='WORKER_DIAGNOSTICS')
assert timeout['at_monotonic_s']<recovered['at_monotonic_s']<pending[0]['at_monotonic_s']
d=wd['diagnostics'];assert d['first_exception'] is None and d['unhandled_timeout'] is None and d['asr_timeout_serial']==d['asr_resume_serial']==1 and all(x['exitcode']==0 and not x['alive'] for x in d['processes'])
from turn_sequence import TurnSequence
from session_support import StopSession
seq=TurnSequence();gate_applied=False;failure=None
for e in es:
 if not gate_applied and e['at_monotonic_s']>gate['monotonic_s']:seq.permit_right(gate['monotonic_s']);gate_applied=True
 try:seq.feed(e)
 except StopSession as exc:failure=dict(event=e['event'],reason=str(exc),phase=seq.phase);break
assert failure==dict(event='WORKER_DIAGNOSTICS',reason='Worker error/timeout; no recovery in this campaign',phase='COMPLETE')
seq.finish() # The two-turn sequence was complete before its final diagnostics rejection.
assert all(x['generation'] in (2,3) for x in s if x['command'])
assert not any(e['event'] in ('UNCERTAIN','FAIL_CLOSED') for e in es)
delta={k:s[-1][k]-s[0][k] for k in inventory['deltas']};assert delta==inventory['deltas']
changes=[dict(row=i,tick=x['tick'],icr_stops=x['icr_stops'],comm_soft=x['comm_soft'],comm_resyncs=x['comm_resyncs'],diagnostics=rows[i]['diagnostics']) for i,x in enumerate(s) if i and any(x[k]!=s[i-1][k] for k in ('icr_stops','comm_soft','comm_resyncs'))]
spec=json.loads((P/'network/spec.json').read_text());stop_req=json.loads((P/'network/stop_request.json').read_text());end=json.loads((P/'network/end.json').read_text());dt=lambda x:datetime.fromisoformat(x)
assert end['actual_exit']==124 and end['closed'] and end['kernel_drops']==0
missing=[n for n in ['pc/right/result.json','pc/right/settled.json','pc/turns/result.json','vm_disconnected.json'] if not (P/n).exists()]
result=dict(scope='OFFLINE ONLY. Raw campaign ABORT/FAIL retained. Both unloaded-wheel turn functional scopes supported; no ground-angle or reliability acceptance.',raw_pairs_verified=len(rows),CLI_exit0=len(m['commands']),capture_hashes_verified=len(m['files']),inventory_hashes_verified=len(inventory['files']),PC_source_hashes_verified=len(c['PC_source_hashes']),raw_capture_status=m['status'],ABORT=json.loads((P/'ABORT.json').read_text()),actual_PC_exit=json.loads((P/'pc/turns/exit.json').read_text()),turns=turns,interstage=dict(pause=pause,gate=gate,resume=resume,settled=json.loads((P/'pc/left/settled.json').read_text())),idle_timeout=timeout,idle_recovery=recovered,worker_diagnostics=wd,supervisor_replay=failure,counter_deltas=delta,counter_changes=changes,pcap=meta,recorder=end,recorder_wall_seconds_from_spec=(dt(end['host_utc'])-dt(spec['host_utc'])).total_seconds(),recorder_wall_seconds_to_stop_request=(dt(stop_req['host_utc'])-dt(spec['host_utc'])).total_seconds(),stop_request_to_end_s=(dt(end['host_utc'])-dt(stop_req['host_utc'])).total_seconds(),missing_normal_ending_artifacts=missing,previous_incident_carry_forward=dict(start_ms=s[0]['start_ms'],stop_ms=s[0]['stop_ms'],duration_ms=s[0]['stop_ms']-s[0]['start_ms'],Bridge_stop_at=rows[0]['diagnostics']['stop_at'],proof_expiry=rows[0]['diagnostics']['comm_at'],provenance='Later capture retained prior gen1 state, not retrospectively present in prior truncated raw capture; does not resolve original feedback-loss root cause.'))
for name,value in [('verification.json',result),('original_artifact_hashes.json',{str(x.relative_to(P)):dict(bytes=x.stat().st_size,sha256=sha(x)) for x in sorted(P.rglob('*')) if x.is_file()})]:
 with (O/name).open('x') as f:json.dump(value,f,indent=2);f.write('\n')
print(json.dumps({k:result[k] for k in ['raw_pairs_verified','CLI_exit0','capture_hashes_verified','inventory_hashes_verified','counter_deltas','supervisor_replay','recorder_wall_seconds_from_spec']},indent=2))
