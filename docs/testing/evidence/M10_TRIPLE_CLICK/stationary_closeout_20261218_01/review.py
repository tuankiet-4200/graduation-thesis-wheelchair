"""Offline-only rehash/decode/correlation; never writes original campaign files."""
from pathlib import Path
import sys, re, json, datetime
R=Path(__file__).resolve().parents[5]; sys.path.insert(0,str(R/'tools'))
import m10_rf5_operator as o
import m10_hand_timing_operator as h
from b2_hardware import decode
E=Path(__file__).parent
ROOT=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_eligibility_diag_20261218_01'; P=ROOT/'triple'
invfile=E/'original_inventory.json'
if not invfile.exists():
 o.save(invfile,{str(f.relative_to(R)):dict(bytes=f.stat().st_size,sha256=o.sha(f)) for f in sorted(ROOT.rglob('*')) if f.is_file()})
inv=o.load(invfile)
assert set(inv)=={str(f.relative_to(R)) for f in ROOT.rglob('*') if f.is_file()}
for n,v in inv.items(): assert (R/n).stat().st_size==v['bytes'] and o.sha(R/n)==v['sha256'],n
for folder in (ROOT/'deploy',P):
 pin=o.load(folder/'pins.json')
 for n,sha in pin['files'].items(): assert o.sha(R/n)==sha,n
 for n,sha in pin['scripts'].items(): assert o.sha(folder/n)==sha,n
 for n,sha in pin.get('installed_tools',{}).items(): assert o.sha(n)==sha,n
# This validates retained deployed Bridge/STM32 receipts and all 3 new Hand reads;
# it only reads existing files, never enumerates USB or contacts a board.
refs=h.references(ROOT); assert len(refs)==7
for ref in refs: assert o.sha(ref['path'])==ref['sha256']
result=o.load(ROOT/'deploy/hand/result.json')
assert result['readbacks']['0x10000']['sha256']=='f463b1d8c84b375e578729571a6225a25d3fa5d60c28329279b68e413475ee56'
pin=o.load(P/'pins.json'); s=pin['snapshot']; d=pin['diagnostics']
rs=o.rows(P/'capture/idle/snapshots.jsonl'); cli=o.rows(P/'capture/idle/cli.jsonl'); assert len(cli)==3*len(rs)+1
for i,c in enumerate(cli): assert c['exit']==0 and o.sha(P/f'capture/idle/cli_{i:05}.txt')==c['sha256']
for i,r in enumerate(rs):
 words=decode((P/f'capture/idle/cli_{3*i+2:05}.txt').read_text(),s['addresses']['g_b2_snapshot'],s['words'])
 snap={n:v if k=='uint32_t' or v<0x80000000 else v-0x100000000 for (k,n),v in zip(s['fields'],words)}
 words=decode((P/f'capture/idle/cli_{3*i+3:05}.txt').read_text(),d['address'],d['words'])
 diag=dict(zip([n for _,n in d['fields']],words)); assert snap==r['snapshot'] and diag==r['diagnostics'] and snap['ack']==diag['ack']
ending=o.load(P/'capture/idle/ending.json')
for n,sha in ending['files'].items(): assert o.sha(P/'capture/idle'/n)==sha
rawlines=[]
for role in ('hand','bridge'):
 chunks=[r for r in o.rows(P/'console/rx.jsonl') if r['role']==role]
 raw=b''.join(bytes.fromhex(r['hex']) for r in chunks); assert raw==(P/f'console/{role}.bin').read_bytes()
 rawlines.extend(re.sub(r'\x1b\[[0-9;]*[A-Za-z]','',raw.decode(errors='replace')).splitlines())
records=o.rows(P/'console/hand_mode.jsonl'); modes=o.rows(P/'console/modes.jsonl')
for r in records: assert r['line'].rstrip('\r') in rawlines
for r in modes: assert any(f"MODE_RESULT request={r['request']} outcome={r['outcome']} selected={r['selected']} state={r['state']}" in line for line in rawlines)
assert len(modes)==2 and [(r['selected'],r['outcome'],r['state']) for r in modes]==[(1,10,0),(4,10,0)]
ack=modes[1]; shell=o.Session.__new__(o.Session); shell.p=P; o.hand_ack(shell,4,modes[0]['monotonic_s']+.01)
press=[r for r in records if r['role']=='hand' and 'CLICK PRESS' in r['line']];release=[r for r in records if r['role']=='hand' and 'CLICK RELEASE' in r['line']]
assert len(press)==len(release)==3 and not any('CLICK REJECT' in r['line'] for r in records)
press_ms=[int(re.search(r'\bp=(\d+)',r['line'])[1]) for r in release]; gaps=[int(re.search(r'\bg=(\d+)',r['line'])[1]) for r in press[1:]]; total=int(re.search(r'\btotal=(\d+)',release[-1]['line'])[1])
assert press_ms==[156,129,105] and gaps==[146,80] and total==636 and 'n=3 why=COMPLETE' in release[-1]['line']
assert all(not any(r['snapshot'][k] for k in (*o.OFF,'starts','icr_starts','generation','faults','icr_fault','first_valid')) and r['snapshot']['output_inhibited'] and r['snapshot']['stationary_ms']>=200 for r in rs)
assert all(r['snapshot']['speed_right_millirpm']==r['snapshot']['speed_left_millirpm']==0 for r in rs)
assert all(r['snapshot'][k]==rs[0]['snapshot'][k] for r in rs for k in o.HARD)
post=[r for r in rs if r['requested_monotonic_s']>=ack['monotonic_s']]
assert all(r['diagnostics']['selected']==4 for r in post)
span=post[-1]['snapshot']['tick']-post[0]['snapshot']['tick']; maxgap=max(b['snapshot']['tick']-a['snapshot']['tick'] for a,b in zip(post,post[1:])); assert span>=7000 and maxgap<=1000
assert all(b['snapshot']['tick']>a['snapshot']['tick'] for a,b in zip(rs,rs[1:]))
gate=o.rows(P/'toggle_results.jsonl'); assert len(gate)==1 and gate[0]['selected']==4 and gate[0]['tick']==rs[-1]['snapshot']['tick']
ab=o.load(P/'ABORT.json'); assert ab['reason']=='CampaignAbort: Final VM attestation missing'
assert gate[0]['utc']<o.load(P/'phase_idle_complete.json')['utc']<ending['utc']<ab['utc']
assert ending['status']=='INTENTIONAL_OPERATOR_CLOSURE' and o.load(P/'launcher_exit.json')['ABORT']
assert not (P/'finish.once').exists() and not (P/'udp_stop.once').exists() and not (P/'pc_idle.once').exists()
deltas={k:rs[-1]['snapshot'][k]-rs[0]['snapshot'][k] for k in ('starts','icr_starts','generation','icr_stops','comm_soft','comm_resyncs','comm_hard','uart_errors','parse_errors','overflows')}
changes=[]; keys=('icr_stops','comm_soft','comm_resyncs'); prev=rs[0]['snapshot']
for r in rs[1:]:
 if any(r['snapshot'][k]!=prev[k] for k in keys): changes.append(dict(utc=r['utc'],tick=r['snapshot']['tick'],selected=r['diagnostics']['selected'],delta={k:r['snapshot'][k]-prev[k] for k in keys},comm_cause=r['diagnostics']['comm_cause'],comm_at=r['diagnostics']['comm_at'],stop_source=r['diagnostics']['stop_source'],stop_at=r['diagnostics']['stop_at']))
 prev=r['snapshot']
old=R/'docs/testing/evidence/M10_TRIPLE_CLICK/settle_voice_20261218_01'; oldinv=o.load(old/'original_inventory.json')
for n,v in oldinv.items(): assert (R/n).stat().st_size==v['bytes'] and o.sha(R/n)==v['sha256']
oldaccept=o.load(old/'voice_to_hand_acceptance.json'); assert oldaccept['actual_central_HAND_ACK'] and oldaccept['matching_Hand_Bridge_confirmation'] and oldaccept['zero_START']
report=dict(classification='SCOPED FUNCTIONAL HARDWARE PASS: stationary Triple Click both directions; HAND-to-VOICE full settled gate PASS. Whole campaigns remain ABORT.',source_checkpoint='5b6f6d88536625b90e866f728d4ce334c7960685',new_preserved_files=len(inv),prior_preserved_files=len(oldinv),readback_files_verified=len(refs),readback_refs=refs,snapshots=len(rs),CLI_receipts=len(cli),hashes_raw_decode_companion_ACKs_PASS=True,Hand_app=result['readbacks']['0x10000'],press_ms=press_ms,gaps_ms=gaps,total_ms=total,edge_and_ACK_records=records,initial_central_ACK=modes[0],actual_central_VOICE_ACK=ack,settled=dict(verdict='PASS',samples=len(post),first_tick=post[0]['snapshot']['tick'],last_tick=post[-1]['snapshot']['tick'],central_span_ms=span,max_gap_ms=maxgap,host_ACK_to_gate_s=(datetime.datetime.fromisoformat(gate[0]['utc'])-datetime.datetime.fromisoformat(ack['utc'])).total_seconds(),gate=gate[0]),all_samples_zero_START_output_off_stationary=True,counter_deltas=deltas,counter_changes=changes,prior_VOICE_to_HAND=oldaccept,ABORT=ab,capture_status=ending['status'],console_ending=o.load(P/'console/ending.json'),launcher_exit=o.load(P/'launcher_exit.json'),limits=['Previous VOICE-to-HAND used timing-only app06c4e9c3; latest HAND-to-VOICE used diagnostic-only appf463b1d8. Not a new paired bidirectional trial on one image. Diagnostic changes reviewed as logging-only.','No cause established for previous intermittent ELIGIBILITY_LOST; success did not reproduce it.','HAND UDP STOP timeout M10-XSTOP-ACK-01 remains open; no UDP used in this test.','No held-source, active transition, F-01 recovery, communication reliability, physical motor or whole-system safety acceptance.','Final closing attestation failed; later user VM-OFF statement is a separate addendum, not a replacement receipt or inferred physical timestamp.'],clock_note='Host ACK/request/receipt times compare only on PC; central span on STM32; gesture duration on Hand. No clocks assumed synchronized.')
o.save(E/'actual_review.json',report)
print(json.dumps({k:report[k] for k in ['new_preserved_files','prior_preserved_files','readback_files_verified','snapshots','CLI_receipts','settled','counter_deltas']},indent=2))
