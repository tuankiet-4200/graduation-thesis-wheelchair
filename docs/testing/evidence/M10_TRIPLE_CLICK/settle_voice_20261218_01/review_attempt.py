"""Offline raw reconstruction; original deployment/trial files are immutable."""
from pathlib import Path
import sys,re,datetime,json
R=Path(__file__).resolve().parents[5];sys.path.insert(0,str(R/'tools'))
import m10_rf5_operator as o
from b2_hardware import decode
E=Path(__file__).parent;ROOT=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_timing_20261218_01';P=ROOT/'triple';inv=o.load(E/'original_inventory.json')
assert set(inv)=={str(f.relative_to(R)) for f in ROOT.rglob('*') if f.is_file()}
for n,v in inv.items():assert (R/n).stat().st_size==v['bytes'] and o.sha(R/n)==v['sha256']
for folder in [ROOT/'deploy',P]:
 pin=o.load(folder/'pins.json')
 for n,h in pin['files'].items():
  old=E/'before'/n;file=old if old.exists() and o.sha(old)==h else R/n;assert o.sha(file)==h,n
 for n,h in pin['scripts'].items():assert o.sha(folder/n)==h
 for n,h in pin.get('installed_tools',{}).items():assert o.sha(n)==h
result=o.load(ROOT/'deploy/hand/result.json');assert result['status']=='HAND_FLASH_FULL_IDENTITY_PASS' and result['MAC']=='38:18:2b:2e:e9:d4' and result['application_reset_completed']
assert o.load(ROOT/'deploy/hand/worker_exit.json')['actual_exit']==0
manifest=o.load(R/'docs/testing/evidence/M10_TRIPLE_CLICK/hand_build_20261218_01/deployment_manifest.json')
for image in manifest['images']:
 f=Path(result['readbacks'][image['offset']]['path']);assert f.stat().st_size==image['bytes'] and o.sha(f)==image['sha256'] and f.read_bytes()==(R/image['path']).read_bytes()
rs=o.rows(P/'capture/idle/snapshots.jsonl');cli=o.rows(P/'capture/idle/cli.jsonl');pin=o.load(P/'pins.json');s=pin['snapshot'];d=pin['diagnostics'];assert len(cli)==3*len(rs)+1
for i,c in enumerate(cli):assert c['exit']==0 and o.sha(P/f'capture/idle/cli_{i:05}.txt')==c['sha256']
for i,r in enumerate(rs):
 words=decode((P/f'capture/idle/cli_{3*i+2:05}.txt').read_text(),s['addresses']['g_b2_snapshot'],s['words']);snap={n:v if k=='uint32_t' or v<0x80000000 else v-0x100000000 for (k,n),v in zip(s['fields'],words)}
 words=decode((P/f'capture/idle/cli_{3*i+3:05}.txt').read_text(),d['address'],d['words']);diag=dict(zip([n for _,n in d['fields']],words));assert snap==r['snapshot'] and diag==r['diagnostics'] and snap['ack']==diag['ack']
for n,h in o.load(P/'capture/idle/ending.json')['files'].items():assert o.sha(P/'capture/idle'/n)==h
for role in ('hand','bridge'):
 raw=b''.join(bytes.fromhex(r['hex']) for r in o.rows(P/'console/rx.jsonl') if r['role']==role);assert raw==(P/f'console/{role}.bin').read_bytes()
records=o.rows(P/'console/hand_mode.jsonl');modes=o.rows(P/'console/modes.jsonl');assert len(modes)==2 and modes[0]['selected']==4 and modes[1]['selected']==1 and modes[1]['outcome']==10 and modes[1]['state']==0
ack=modes[1];bound=modes[0]['monotonic_s']+.01;shell=o.Session.__new__(o.Session);shell.p=P;o.hand_ack(shell,1,bound)
press=[r for r in records if r['role']=='hand' and 'CLICK PRESS' in r['line']];release=[r for r in records if r['role']=='hand' and 'CLICK RELEASE' in r['line']];assert len(press)==len(release)==3
press_ms=[int(re.search(r'\bp=(\d+)',r['line'])[1]) for r in release];gaps=[int(re.search(r'\bg=(\d+)',r['line'])[1]) for r in press[1:]];total=int(re.search(r'\btotal=(\d+)',release[-1]['line'])[1]);assert press_ms==[192,187,167] and gaps==[148,229] and total==943 and 'n=3 why=COMPLETE' in release[-1]['line']
post=[r for r in rs if r['requested_monotonic_s']>=ack['monotonic_s']];abort=o.load(P/'ABORT.json');host_delta=(datetime.datetime.fromisoformat(abort['utc'])-datetime.datetime.fromisoformat(ack['utc'])).total_seconds()
assert all(not any(r['snapshot'][k] for k in ('starts','icr_starts','generation','authorized','drive_permit','stby','ccr1','ccr2','pi_enabled_mask','icr_fault','faults','first_valid')) and r['snapshot']['output_inhibited'] for r in rs)
assert all(r['diagnostics']['selected']==1 for r in post)
changes=[];keys=('icr_stops','comm_resyncs','comm_soft');before={k:rs[0]['snapshot'][k] for k in keys}
for r in rs[1:]:
 current={k:r['snapshot'][k] for k in keys}
 if current!=before:changes.append(dict(utc=r['utc'],tick=r['snapshot']['tick'],selected=r['diagnostics']['selected'],before=before,after=current));before=current
report=dict(scope='OFFLINE correlation; campaign ABORT preserved, independent mode-switch functional verdict',preserved_files=len(inv),snapshots=len(rs),CLI_receipts=len(cli),all_source_raw_hashes_decode_and_companion_ACKs_PASS=True,Hand_deployment_status=result['status'],Hand_app_SHA256=result['readbacks']['0x10000']['sha256'],press_ms=press_ms,gaps_ms=gaps,total_ms=total,edge_records=records,central_ACK=ack,initial_ACK=modes[0],post_ACK_samples=len(post),post_ACK_central_span_ms=post[-1]['snapshot']['tick']-post[0]['snapshot']['tick'],first_post_ACK_request_offset_s=post[0]['requested_monotonic_s']-ack['monotonic_s'],last_post_ACK_request_offset_s=post[-1]['requested_monotonic_s']-ack['monotonic_s'],last_post_ACK_receipt_offset_s=post[-1]['monotonic_s']-ack['monotonic_s'],host_ACK_to_ABORT_s=host_delta,last_sample_receipt_to_ABORT_approx_s=host_delta-(post[-1]['monotonic_s']-ack['monotonic_s']),maximum_post_ACK_central_gap_ms=max(b['snapshot']['tick']-a['snapshot']['tick'] for a,b in zip(post,post[1:])),all_samples_zero_START_output_off=True,deltas={k:rs[-1]['snapshot'][k]-rs[0]['snapshot'][k] for k in ('starts','icr_starts','generation','icr_stops','comm_soft','comm_resyncs','comm_hard','uart_errors','parse_errors','overflows')},counter_changes=changes,ABORT=abort,raw_capture_ending=o.load(P/'capture/idle/ending.json')['status'],launcher_exit=o.load(P/'launcher_exit.json'),root_cause='Host ACK age>=7s triggered a one-shot assertion although sampled post-ACK central span was only6788ms. Proof was accumulating with fresh telemetry, not a firmware or ACK fault. No complete7s tail can be claimed from this aborted capture.',clock_note='Host monotonic request/receipt and ACK times compare on PC only; central tick differences compare on STM32 only. No clocks assumed synchronized.')
o.save(E/'actual_review.json',report)
o.save(E/'voice_to_hand_acceptance.json',dict(classification='SCOPED HARDWARE FUNCTIONAL PASS: natural VOICE-to-HAND mode switch only',campaign_status='ABORT retained;7s settled proof incomplete',session=str(P),review_sha256=o.sha(E/'actual_review.json'),press_ms=press_ms,gaps_ms=gaps,total_ms=total,actual_central_HAND_ACK=True,matching_Hand_Bridge_confirmation=True,zero_START=True,remaining='HAND-to-VOICE Triple, independent settled output-off closure; held-source/F-01 separate',physical_motion_claimed=False))
print(json.dumps({k:report[k] for k in ('snapshots','CLI_receipts','total_ms','post_ACK_samples','post_ACK_central_span_ms','host_ACK_to_ABORT_s','last_sample_receipt_to_ABORT_approx_s','deltas')},indent=2))
