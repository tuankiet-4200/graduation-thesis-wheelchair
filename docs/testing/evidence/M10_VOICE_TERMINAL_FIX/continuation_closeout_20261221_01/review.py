"""Retained evidence correlation only; no hardware, build or network access."""
from pathlib import Path
import json,statistics,sys
R=Path(__file__).resolve().parents[5];sys.path[:0]=[str(R/'tools'),str(R/'tools/voice')]
import run_voice_feedback_once as b
P=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_operational_continue_20261221_01'
O=Path(__file__).resolve().parent

def review():
 inv=json.loads((P/'inventory.json').read_text());assert all(b.sha(P/n)==h for n,h in inv.items())
 assert not (P/'ABORT.json').exists();events=[json.loads(s) for s in (P/'pc/voice_events.jsonl').read_text().splitlines()]
 assert not any(v['event'] in ('UNCERTAIN','FAIL_CLOSED','ASR_TIMEOUT') for v in events)
 t=next(v for v in events if v['event']=='TRANSPORT_END');tr=t['request_trace'];start=next(v for v in tr if v['type']=='START');stop=next(v for v in tr if v['type']=='STOP')
 assert len([v for v in tr if v['type']=='START'])==1
 speech=next(v for v in events if v['event']=='TRANSCRIPT' and v['text'].strip().lower().rstrip('.!')=='stop')
 inputs=[json.loads(s) for s in (P/'setup/manual_input.jsonl').read_text().splitlines()]
 assert [v['line'] for v in inputs]==['/confirm 1','/quit']
 assert start['send_monotonic_s']<speech['audio_started_monotonic_s']<speech['audio_ended_monotonic_s']<speech['audio_metadata']['asr_completed']<stop['send_monotonic_s']<inputs[-1]['monotonic_s']
 meta,pack=b.pcap.read_pcap(P/'network/traffic.pcap');session=t['last_response']['session']
 rows=[v for v in pack if isinstance(v['json'],dict) and v['json'].get('session')==session]
 status=[v for v in rows if v['direction']=='DEVICE_TO_PC' and v['json'].get('reason')=='CENTRAL_STATUS']
 keeps=[v for v in rows if v['direction']=='PC_TO_DEVICE' and v['json'].get('type')=='KEEP']
 def stats(rows):
  gaps=[(y['timestamp_ns']-x['timestamp_ns'])/1e6 for x,y in zip(rows,rows[1:])]
  return dict(count=len(rows),min_gap_ms=min(gaps),max_gap_ms=max(gaps),mean_gap_ms=statistics.mean(gaps))
 accepted=[v for v in rows if v['direction']=='DEVICE_TO_PC' and v['json'].get('authority')=='ACCEPTED']
 stopped=[v for v in rows if v['direction']=='DEVICE_TO_PC' and v['json'].get('authority')=='STOPPED']
 assert len(accepted)==len(stopped)==1 and stopped[0]['timestamp_ns']>status[-1]['timestamp_ns']
 a=json.loads((P/'stm/after_START_receipt/sample.json').read_text())['snapshot'];z=json.loads((P/'stm/after_run/sample.json').read_text())['snapshot'];pre=json.loads((P/'stm/powered_idle/sample.json').read_text())['snapshot']
 assert a['icr_state']==2 and a['authorized']==a['stby']==a['drive_permit']==1 and a['pi_enabled_mask']==3
 assert a['target_right_millirpm']==a['target_left_millirpm']==30000
 assert z['starts']-pre['starts']==z['icr_starts']-pre['icr_starts']==1
 assert z['output_inhibited']==1 and not any(z[n] for n in ('authorized','stby','ccr1','ccr2','pi_enabled_mask','drive_permit'))
 delta=lambda x,y:((x-y+0x80000000)&0xffffffff)-0x80000000
 out=dict(classification='SCOPED POWERED VOICE FORWARD + ACTIVE SPOKEN STOP FUNCTIONAL PASS; OPERATIONAL STABILITY OPEN',raw_files_SHA256_verified=len(inv),raw_inventory_SHA256=b.sha(P/'inventory.json'),source='independent correlation; original results unchanged',pcap=dict(meta=meta,sha256=b.sha(P/'network/traffic.pcap'),CENTRAL_STATUS=stats(status),KEEP=stats(keeps)),transport=dict(ARM_RTT_ms=tr[0]['rtt_ms'],START_RTT_ms=start['rtt_ms'],STOP_RTT_ms=stop['rtt_ms'],PC_START_to_STOP_send_ms=(stop['send_monotonic_s']-start['send_monotonic_s'])*1000,KEEP_requests=35,feedback=t['feedback_diagnostics'],scope='pcap interarrival is not exact PC owner processing gap'),central=dict(generation=a['generation'],START_tick=z['start_ms'],STOP_tick=z['stop_ms'],motion_duration_ms=(z['stop_ms']-z['start_ms'])&0xffffffff,targets_millirpm=[a['target_left_millirpm'],a['target_right_millirpm']],CCR=[a['ccr1'],a['ccr2']],encoder_delta_from_sampled_ACTIVE_to_tail=[delta(z['raw_a'],a['raw_a']),delta(z['raw_b'],a['raw_b'])],last_proof_beacon=z['comm_beacon_ms'],STOP_before_beacon160_expiry_ms=(z['comm_beacon_ms']+160-z['stop_ms'])&0xffffffff,STOP_before_RUN_LIMIT_ms=z['start_ms']+4000-z['stop_ms'],tail_tick=z['tick'],tail_after_STOP_ms=z['tick']-z['stop_ms'],output_off=True,counter_deltas={n:z[n]-pre[n] for n in ('starts','icr_starts','icr_stops','comm_soft','comm_resyncs','comm_hard','uart_errors','parse_errors','overflows')}),spoken_STOP=dict(transcript=speech['text'],audio_start=speech['audio_started_monotonic_s'],audio_end=speech['audio_ended_monotonic_s'],asr_completed=speech['audio_metadata']['asr_completed'],STOP_send=stop['send_monotonic_s'],quit=inputs[-1]['monotonic_s'],keyboard_STOP_entered=False,priority_mailbox_precedes_transcript_log=True),terminal_feedback_correction_active_retirement_branch_exercised=False,first_stop_export=False,limitations=['one successful movement does not resolve intermittent stability','no synchronized PC/STM/Bridge clocks','single ACTIVE sample and one final tail; not continuous output-off capture','no first-stop trace export','physical wheel observation not separately timestamped','old failures retained'])
 (O/'correlation.json').write_text(json.dumps(out,indent=2)+'\n');return out
if __name__=='__main__':
 v=review();print(v['classification']);print(v['pcap']['CENTRAL_STATUS'],v['central'])
