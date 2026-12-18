"""Immutable session06 target failure correlation: file-only reads, no board IO."""
from pathlib import Path
from unittest.mock import patch
import datetime,json,subprocess,sys
R=Path(__file__).resolve().parents[5];E=Path(__file__).parent;P=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/f01_recovery_vmoff_20261218_06'
sys.path.insert(0,str(R/'tools'));import m10_rf5_operator as o
import m10_independent_operator as m
from b2_hardware import decode
inv=o.load(E/'session06_inventory.json');assert set(inv)=={str(f.relative_to(R)) for f in P.rglob('*') if f.is_file()}
for n,v in inv.items():assert (R/n).stat().st_size==v['bytes'] and o.sha(R/n)==v['sha256'],n
pin=o.load(P/'pins.json');allrows=[];segments={};raw_cli=0
for seg in ('idle','fault'):
 root=P/'capture'/seg;rs=o.rows(root/'snapshots.jsonl');cli=o.rows(root/'cli.jsonl');assert len(cli)==1+3*len(rs)
 schema=pin['snapshot'];diag=pin['diagnostics']
 for i,c in enumerate(cli):
  assert c['exit']==0 and o.sha(root/f'cli_{i:05}.txt')==c['sha256']
  argv=c['argv'];assert 'mode=HOTPLUG' in argv and not any(a in argv for a in ('-rst','-hardRst','-s','-w','-rdu'))
  if '-w32' in argv:assert int(argv[argv.index('-w32')+1],0)==schema['addresses']['g_b2_snapshot_request']
 for i,row in enumerate(rs):
  vs=decode((root/f'cli_{3*i+2:05}.txt').read_text(),schema['addresses']['g_b2_snapshot'],schema['words'])
  snap={n:v if k=='uint32_t' or v<0x80000000 else v-0x100000000 for (k,n),v in zip(schema['fields'],vs)}
  vs=decode((root/f'cli_{3*i+3:05}.txt').read_text(),diag['address'],diag['words']);d=dict(zip([n for _,n in diag['fields']],vs))
  assert snap==row['snapshot'] and d==row['diagnostics'] and snap['ack']==d['ack'] and snap['tick']==d['tick']
 segments[seg]=dict(samples=len(rs),CLI_receipts=len(cli),first_tick=rs[0]['snapshot']['tick'],last_tick=rs[-1]['snapshot']['tick'])
 allrows+=rs;raw_cli+=len(cli)
for role in ('hand','bridge'):
 assert b''.join(bytes.fromhex(c['hex']) for c in o.rows(P/'console/rx.jsonl') if c['role']==role)==(P/f'console/{role}.bin').read_bytes()
ab=o.load(P/'ABORT.json');assert ab['actor']=='A/fault' and ab['reason']=='CampaignAbort: Wrong Forward targets'
row=allrows[-1];a=row['snapshot'];d=row['diagnostics'];assert row==o.load(E/'offending_row.json')
assert a['start_ms']==5594907 and a['generation']==1 and a['motion_state']==2 and a['authorized']==1
assert a['target_right_millirpm']==a['target_left_millirpm']==30000
assert all(x['snapshot']['starts']==0 for x in allrows[:-1]) and a['starts']==a['icr_starts']==1
assert all(x['snapshot']['recoveries']==0 and x['snapshot']['first_valid']==0 and x['snapshot']['faults']==x['snapshot']['icr_fault']==0 for x in allrows)
raw=(P/'pc/fault/console.log').read_text();result=[json.loads(l) for l in raw.splitlines() if l.startswith('{') and '"transport_state"' in l][-1]
trace=result['request_trace'];assert sum(t['type']=='START' for t in trace)==1 and result['transport_state']=='STOPPED'
start=next(t for t in trace if t['type']=='START');stop=next(t for t in trace if t['type']=='STOP')
assert start['authority']=='ACCEPTED' and stop['authority']=='STOPPED'
assert stop['send_monotonic_s']>row['monotonic_s'] and stop['send_utc']>ab['utc']
inputs=o.rows(P/'operator_inputs.jsonl');assert len(inputs)==2 and inputs[1]['actual']=='/confirm 1'
# Verify the already reviewed STM32 source/configuration without compiling it.
build=o.load(R/'docs/testing/evidence/M10_RF5/build_20261217_02/candidate_manifest.json')['boards']['stm32']
source_checks={}
for n in ('firmware/stm32_controller/MotionControl/Src/motion_controller.c','firmware/stm32_controller/MotionControl/Src/differential_drive.c','firmware/stm32_controller/ICRMotion/Src/icr_motion.c','firmware/stm32_controller/ICRMotion/Src/icr_motion_hw.c'):
 assert o.sha(R/n)==build['source_sha256'][n]
 assert subprocess.check_output(['git','show','15e72f781694528d7d95ac03d8ff646de6bb00b1:'+n],cwd=R)==(R/n).read_bytes()
 compiled=next(c for c in build['compiled_source_identity'] if c['path']==n)
 assert compiled['sha256']==build['source_sha256'][n]
 source_checks[n]=build['source_sha256'][n]
for n,h in build['configuration_sha256'].items():assert o.sha(R/n)==h
commands='\n'.join(build['actual_compile_commands']);assert '-DSTM32_OBSTACLE=0' in commands and '-DSTM32_OBSTACLE=1' not in commands
assert 'c.nominal_rpm = 30.0f' in (R/'firmware/stm32_controller/MotionControl/Src/motion_controller.c').read_text()
refs=m.references();assert len(refs)==7
# Reuse a previous successful Forward raw snapshot, not another hardware test.
prev=R/'docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_spoken_stop_v3_20261216_01'
proof=o.load(prev/'offline_inventory.json')['files']['capture/snapshots.jsonl'];f=prev/'capture/snapshots.jsonl'
assert f.stat().st_size==proof['bytes'] and o.sha(f)==proof['sha256']
oldrows=o.rows(f);oldactive=[r for r in oldrows if r['snapshot']['authorized']]
assert oldactive and all(r['snapshot']['target_right_millirpm']==r['snapshot']['target_left_millirpm']==30000 for r in oldactive)
s=o.Session(P,o.IO())
with patch.object(o.time,'monotonic',return_value=row['monotonic_s']):assert s.guard(row,o.load(E/'base_snapshot.json'),'fault')==1
base=allrows[0]['snapshot'];deltas={k:(a[k]-base[k])&0xffffffff for k in ['starts','icr_starts','generation','icr_stops','comm_soft','comm_resyncs','comm_hard','uart_errors','parse_errors','overflows','recoveries']}
def received_utc(t):return (datetime.datetime.fromisoformat(t['send_utc'])+datetime.timedelta(seconds=t['receive_monotonic_s']-t['send_monotonic_s'])).isoformat()
report=dict(verdict='Original session06 ABORT retained; demonstrated host exact-target expectation/mock defect; no firmware defect supported',original_files_verified=len(inv),segments=segments,CLI_exit0_and_raw_pair_decode_PASS=raw_cli,serial_raw_reconstruction_PASS=True,ABORT=ab,
 offending=dict(row_index=51,cli_request='cli_00154.txt',cli_snapshot='cli_00155.txt',cli_companion='cli_00156.txt',host_receive_utc=row['utc'],host_request_monotonic_s=row['requested_monotonic_s'],host_receive_monotonic_s=row['monotonic_s'],central_tick=a['tick'],ack=a['ack'],companion_tick=d['tick'],companion_ack=d['ack'],left_millirpm=a['target_left_millirpm'],right_millirpm=a['target_right_millirpm'],old_host_expected_each=18000,reviewed_RF5_expected_each=30000,generation=a['generation'],command=a['command'],central_state=a['icr_state'],motion_state=a['motion_state'],motion_state_name='MOTION_FORWARD',central_state_name='ICR_ACTIVE',motion_reason=a['motion_reason'],start_ms=a['start_ms'],elapsed_since_backend_start_ms=(a['tick']-a['start_ms'])&0xffffffff,STBY=a['stby'],PI_mask=a['pi_enabled_mask'],CCR1=a['ccr1'],CCR2=a['ccr2'],speed_millirpm=[a['speed_right_millirpm'],a['speed_left_millirpm']],first_valid=a['first_valid'],faults=a['faults'],icr_fault=a['icr_fault'],service_gap_max=d['service_gap_max']),
 explicit_inputs=inputs,PC_START=start,PC_START_receive_utc_derived=received_utc(start),PC_STOP=stop,PC_STOP_receive_utc_derived=received_utc(stop),PC_final_transport_state=result['transport_state'],
 cleanup_STOP_after_snapshot_receipt_ms=(stop['send_monotonic_s']-row['monotonic_s'])*1000,
 cleanup_STOP_after_ABORT_UTC_ms=(datetime.datetime.fromisoformat(stop['send_utc'])-datetime.datetime.fromisoformat(ab['utc'])).total_seconds()*1000,
 STOP_report_minus_backend_START_ms=stop['central_beacon_ms']-a['start_ms'],STOP_timestamp_limit='5595196 is a STOPPED report tick; no post-STOP backend snapshot proves exact stop_ms. No host/STM clock synchronization assumed.',
 counter_deltas_through_last_sample=deltas,actual_exit_records=o.load(P/'launcher_exit.json'),raw_PC_exit_receipt=o.load(P/'pc/fault/exit.json'),capture_fault_ending_present=(P/'capture/fault/ending.json').exists(),
 source_commit='15e72f781694528d7d95ac03d8ff646de6bb00b1',verified_source_hashes=source_checks,compiled_configuration_obstacle=0,retained_deployment_images_PASS=7,prior_accepted_Forward=dict(path=str(f.relative_to(R)),sha256=proof['sha256'],active_samples=len(oldactive),right_left_millirpm=[30000,30000]),
 fix='Only host exact-target predicate 18000->30000 and detailed failure message; fake active targets corrected independently. Other guard AST unchanged.',
 limitations=['No Monitor fault, K0 recovery, post-STOP settled tail or complete F-01 PASS.','PC exit2 in cleanup is not classified EXPECTED_MONITOR_FAULT_STIMULUS; raw INCOMPLETE/ABORT receipt with actual_exit null remains. launcher_exit records actual PC exit2.','Missing capture/fault/ending.json is retained as missing; no synthetic ending or completion marker.','Unchanged cumulative uart_errors/comm_soft predate this attempt; no new sampled integrity fault.','No powered operation or physical rotation inferred with VM disconnected.'])
o.save(E/'review.json',report)
print(json.dumps({k:report[k] for k in ['verdict','original_files_verified','segments','CLI_exit0_and_raw_pair_decode_PASS','offending','counter_deltas_through_last_sample']},indent=2))
