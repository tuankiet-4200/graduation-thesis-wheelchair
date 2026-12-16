"""Read-only reconstruction of retained Voice feedback-silence incident."""
from pathlib import Path
import hashlib,json,statistics,sys,subprocess
R=Path(__file__).resolve().parents[6];P=R/'docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_persistent_v3_20261216_01';O=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
sys.path.insert(0,str(R/'tools'));import b2_hardware as hw
c=json.loads((P/'compatibility.json').read_text());m=json.loads((P/'capture/manifest.json').read_text());inv=json.loads((P/'offline_inventory.json').read_text())
for n,v in inv['files'].items():assert sha(P/n)==v['sha256'] and (P/n).stat().st_size==v['bytes'],n
for n,v in m['files'].items():assert sha(P/'capture'/n)==v['sha256'],n
for n,h in c['PC_source_hashes'].items():assert sha(Path(n))==h,n
for n,h in json.loads((P/'session_file_hashes.json').read_text()).items():assert sha(P/n)==h,n
for v in [*c['artifacts'].values(),*c['reused_deployment_identity'].values()]:assert sha(R/v['path'])==v['sha256']
V=Path(c['PC_production_root']);assert subprocess.check_output(['git','-C',str(V),'rev-parse','HEAD'],text=True).strip()==c['PC_checkpoint_commit'];assert not subprocess.check_output(['git','-C',str(V),'status','--porcelain'],text=True).strip()
rows=list(map(json.loads,(P/'capture/snapshots.jsonl').read_text().splitlines()));raw={88:[],45:[]}
for cmd in m['commands']:
 assert cmd['exit_code']==0 and sha(P/'capture'/cmd['log'])==cmd['sha256'];a=cmd['argv'];assert 'mode=HOTPLUG' in a
 if '-r32' in a:
  address=int(a[-2],16);count=int(a[-1])//4;words=hw.decode((P/'capture'/cmd['log']).read_text(),address,count)
  if count in raw:raw[count].append(words)
 else:assert '-w32' in a and int(a[-2],16)==c['schema_snapshot']['addresses']['g_b2_snapshot_request']
assert len(rows)==len(raw[88])==len(raw[45])==336
sys.path.insert(0,str(P));from session_support import check_sample
for r,sw,dw in zip(rows,raw[88],raw[45]):
 s={n:v if k=='uint32_t' or v<2**31 else v-2**32 for (k,n),v in zip(c['schema_snapshot']['fields'],sw)};d=dict(zip((n for _,n in c['schema_diagnostics']['fields']),dw))
 assert r['snapshot']==s and r['diagnostics']==d and s['ack']==d['ack'] and s['tick']==d['tick'];check_sample(r,3)
es=list(map(json.loads,(P/'pc/turns/events.jsonl').read_text().splitlines()));ends=[e for e in es if e['event']=='TRANSPORT_END'];unc=next(e for e in es if e['event']=='UNCERTAIN');tr=ends[0]['request_trace'];start=next(t for t in tr if t['type']=='START');keeps=[t for t in tr if t['type']=='KEEP'];cleanup=ends[1]['request_trace'][0]
ss=[r['snapshot'] for r in rows];s=ss[-1];d=rows[-1]['diagnostics'];active=[x for x in ss if x['command']]
assert len(active)==1 and s['start_ms']==218505 and s['generation']==1 and s['command']==3 and s['motion_state']==4
assert (s['target_right_millirpm'],s['target_left_millirpm'],s['stby'],s['pi_enabled_mask'],s['ccr1'],s['ccr2'])==(30000,-30000,1,3,131,78)
assert all(x['starts']==0 for x in ss[:-1]) and s['starts']==s['icr_starts']==1
assert not (P/'pc/right').exists() and not any(e['event']=='TERMINAL' for e in es)
keys=('starts','icr_starts','icr_stops','comm_soft','comm_resyncs','comm_hard','uart_errors','parse_errors','overflows');delta={k:s[k]-ss[0][k] for k in keys};assert delta==inv['deltas']
last=ends[0]['last_response'];assert (last['authority'],last['request'],last['report'],last['elapsed'])==('CONTINUING',2,218512,31)
assert all(t['receive_monotonic_s'] is None for t in keeps)
comparison=[]
for name,kind in [('powered_spoken_stop_v3_20261216_01','forward'),('powered_remaining_directions_v3_20261216_01','backward'),(P.name,'turns')]:
 p=P.parent/name;ev=list(map(json.loads,(p/'pc'/kind/'events.jsonl').read_text().splitlines()));trace=next(e['request_trace'] for e in ev if e['event']=='TRANSPORT_END');kt=[t for t in trace if t['type']=='KEEP'];rt=[t['rtt_ms'] for t in kt if t.get('rtt_ms') is not None]
 idle=json.loads(next(l for l in (p/'pc/udp_stop/console.log').read_text().splitlines() if l.startswith('{')))['request_trace'][0]
 comparison.append({'session':name,'idle_STOP_RTT_ms':idle['rtt_ms'],'START_RTT_ms':next(t['rtt_ms'] for t in trace if t['type']=='START'),'KEEP_sent':len(kt),'KEEP_first_trace_responses':len(rt),'KEEP_first_response_RTT_min_median_max_ms':[min(rt),statistics.median(rt),max(rt)] if rt else None,'scope':'First response traced per request only, not a complete feedback arrival/gap log'})
source_files=[V/'tools/voice/voice_control/device_session.py',V/'tools/voice/voice_control/udp_transport.py',V/'tools/voice/voice_control/interactive.py',R/'firmware/esp32_bridge/main/voice_b_lite.c',R/'firmware/esp32_bridge/main/voice_udp_listener.c',R/'firmware/stm32_controller/ICR/Src/icr_stm32.c',R/'firmware/stm32_controller/ICRMotion/Src/icr_motion_hw.c',R/'firmware/common/icr/icr_lite.c']
Hlow=start['receive_monotonic_s'];Hhigh=unc['at_monotonic_s']-.148
result={'verdict':'Original ABORT/FAIL preserved. One accepted Left, no COMPLETED or operator-confirmed movement; Right untested. Forward/Backward/spoken STOP prior scoped closeouts unchanged.',
 'raw_identity':{'pairs_verified':len(rows),'CLI_exit0':len(m['commands']),'capture_files_verified':len(m['files']),'inventory_files_verified':len(inv['files']),'PC_sources_verified':len(c['PC_source_hashes']),'PC_commit':c['PC_checkpoint_commit'],'RF4':'Artifact hashes/retained deployment receipts PASS; no new live readback'},
 'raw_status':m['status'],'ABORT':json.loads((P/'ABORT.json').read_text()),'exit':json.loads((P/'pc/turns/exit.json').read_text()),
 'PC_timeline':{'ARM':tr[0],'START':start,'KEEPs':keeps,'uncertain':unc,'cleanup_STOP':cleanup,'cleanup_response':ends[1]['last_response']},
 'central_timeline':{'START_ACCEPTED_report':218501,'Motion_start':218505,'last_sample_tick':218674,'last_sample_age_from_Motion_start_ms':169,'last_sample_host_finish':rows[-1]['host_utc'],'last_accepted_beacon':218632,'last_accepted_rx':218668,'refreshes':3,'STOPPED_report':218737,'Motion_stop_ms':'NOT RETAINED; last snapshot stop_ms=0, still ACTIVE','conditional_stop_interval_ms':[218674,218737],'conditional_duration_interval_ms':[169,232],'interval_conditions':'Retained inhibit-before-RESULT implementation, no new run; millisecond tick granularity. Bounds only, never exact stop/physical duration.','earliest_saved_proof_expiry':218792,'STOPPED_before_known_proof_expiry_ms':55,'RX_timeout_if_no_later_packet':218868,'motion_4s_limit':222505,'STOPPED_before_motion_limit_ms':3768},
 'actual_active_sample':rows[-1],'encoder_interpretation':{'raw_a_width':32,'raw_b_width':16,'raw_baseline':[0,0],'raw_last':[s['raw_a'],s['raw_b']],'signed_shortest_deltas':[-1,-41],'normalized_net_deltas':[1,-41],'measured_millirpm':[0,-16714],'scope':'B supports reverse encoder rotation, expected Left B direction. A one count/speed0 insufficient for sustained A forward wheel motion. No operator-confirmed wheel movement; no physical turn acceptance. No retained central heading/progress field or COMPLETED.'},
 'last_valid_PC_feedback':last,
 'silence_guard':{'threshold_s':.148,'exact_code':'DeviceSession.pump: now-health_received >= .148 raises ProtocolError central feedback silence -> UDPClient._uncertain -> best_effort_stop','last_health_receive_time':'NOT LOGGED for this advancing START-id observation; request2 first reply timestamp remains ACCEPTED time','last_health_receive_interval_PC_monotonic_s':[Hlow,Hhigh],'deadline_interval_PC_monotonic_s':[Hlow+.148,unc['at_monotonic_s']],'trigger_gap_interval_ms':[148.,(unc['at_monotonic_s']-Hlow)*1000],'since_START_first_reply_to_UNCERTAIN_log_ms':(unc['at_monotonic_s']-Hlow)*1000,'limitations':'Conservative intervals, not exact condition time/gap. UNCERTAIN event is emitted after restrictive send attempts. No absolute PC/Bridge/STM clock synchronization assumed.','KEEP_send_spacing_ms':[(b['send_monotonic_s']-a['send_monotonic_s'])*1000 for a,b in zip(keeps,keeps[1:])],'max_possible_300ms_feedback_age_in_window_ms':(unc['at_monotonic_s']-(tr[0]['send_monotonic_s']-.002))*1000},
 'supported_localization':'Accepted beacon218632 requires newer actual central STATUS received by Bridge and republished to STM before RX218668, after last PC-admitted report218512. Whole central STATUS/Bridge UART reception cessation does not fit. Bridge publisher is autonomous from source cache; this does not prove PC KEEP3-5 delivery. Later UDP forwarding/arrival/PC-read/filter boundary not recorded, so exact underlying loss/delay location unknown.',
 'STOP_attribution':'PC feedback guard initiates fail-closed best-effort STOP, owner attempts another STOP, retire close attempts CLOSE; these bypass traced _send and exact send/ticks/delivery are unrecorded. Supervisor detects UNCERTAIN later, ABORT/SIGINT triggers fresh traced STOP/central STOPPED218737. Which restrictive packet first stopped Motion is unresolvable. Proof expiry/motion limit are later in STM clock; no evidence for spontaneous central fault or completed turn initiating stop.',
 'counter_deltas':delta,'counter_attribution':'icr_stops+1 within capture is C1 idle STOP at row51; capture stops at first ACTIVE sample before active STOP counter/tail. resync+1 fresh ARM. soft/hard/UART/parser/overflow deltas0 only in captured interval, not proof of downstream UDP reliability or post-capture counters.',
 'alternatives':{'central_production_failure':'Not complete cessation: newer218632 STATUS reached Bridge. Full outgoing STATUS cadence/feedback datagrams unlogged.','UART_delay_or_Bridge_forwarding':'Not localized; no per-packet Bridge UDP-send record. Fresh status return path proven to218632 only.','UDP_loss_latency':'Compatible; no pcap/kernel arrival proof yet. 114.73ms idle RTT alone is not Wi-Fi root cause.','PC_schedule_processing':'Compatible;53ms KEEP intervals show service near sends, not a complete scheduler/read trace.','filters':'START/last CONTINUING epoch-token accepted, no mismatch error. History has ids2-5 within8; eviction impossible here.300ms age rejection cannot occur before this trigger under legal nonnegative elapsed. Duplicate/nonadvancing report or wrong session/request remain unobserved alternatives; no raw received payload log.','turn_specific':'Feedback pump command-independent; last sample turn ACTIVE/Monitor startup/no fault. A startup/completion acceptance unavailable, not demonstrated reason for feedback silence.'},
 'comparison':comparison,
 'next_action':'No specific production defect established: no patch/timeout increase/rollback. Propose ONE fresh Left->Right campaign after separate review/approval, unchanged V3/RF4/guards and single mic/manual pause-settled-resume, adding only bounded passive host UDP pcap around both directions (tcpdump available; not executed). It fills arrival/payload boundary instead of a blind repeat/general diagnostic series. Stop on first abnormality; no F/B/STOP retest. VM disconnected pending approval; capture preparation/permission must pass before power.',
 'source_hashes':{str(f):sha(f) for f in source_files}}
with (O/'verification.json').open('x') as f:json.dump(result,f,indent=2);f.write('\n')
with (O/'original_artifact_hashes.json').open('x') as f:json.dump({str(f.relative_to(P)):{'bytes':f.stat().st_size,'sha256':sha(f)} for f in sorted(P.rglob('*')) if f.is_file()},f,indent=2);f.write('\n')
print(json.dumps({k:result[k] for k in ('verdict','raw_identity','counter_deltas','silence_guard','comparison')},indent=2))
