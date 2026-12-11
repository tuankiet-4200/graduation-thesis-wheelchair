"""Offline analysis of frozen hardware evidence. No board/serial/debug access."""
from pathlib import Path
import collections,datetime,hashlib,json,re
R=Path(__file__).resolve().parents[7];E=Path(__file__).resolve().parent.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
prep=json.loads((E/'preparation.json').read_text());all_snaps=[]
for p in sorted((E/'raw').glob('*.json')):
 v=json.loads(p.read_text())
 if 'output_invariant_observed' in v:all_snaps.append((p,v))
assert len(all_snaps)==5158 and all(v['output_invariant_observed'] for _,v in all_snaps)
final=json.loads((E/'raw/final_released_neutral.json').read_text())['second']
assert final['runtime']['state']==1 and not final['runtime']['authorized'] and final['runtime']['starts']==9
phases={};running=collections.defaultdict(list)
for p in sorted(E.glob('*_summary.json')):
 v=json.loads(p.read_text());phases[p.stem.replace('_summary','')]={k:v[k] for k in ('mode','reason','elapsed_s','delta') if k in v}
for p,v in all_snaps:
 s=v['second'];r=s['runtime']
 if r['authorized']:running[r['command']].append({'label':p.stem,'tick':s['tick'],'host_utc':v['host_utc'],'session':r['session'],'intent':r['intent'],'starts':r['starts'],'stops':r['stops']})
assert set(running)=={1,2,3,4}
for observations in running.values():
 observations.sort(key=lambda observation: observation['tick'])
for stem in ('hand','bridge','hand_reconnect','hand_restored'):
 m=json.loads((E/'raw'/(stem+'_console.meta.json')).read_text());assert m.get('ended_utc') and sha(E/'raw'/(stem+'_console.raw'))==m['sha256']
assert 'FIRST_FAULT' not in (E/'raw/bridge_console.txt').read_text()
initial=(E/'raw/hand_console.txt').read_text(errors='replace');restored=(E/'raw/hand_restored_console.txt').read_text(errors='replace')
assert '3904812a4' in initial and '3904812a4' in restored
for label in ('hand','bridge'):
 assert (E/'logs'/('flash_'+label+'.txt')).read_text().count('Hash of data verified.')==3
assert sha(E/'raw/stm32_new_readback.bin')=='3350b11a94ee4c5fc87459e479d9f26ce9c00822013ac7bd141ca0120494bf0f'
# Primary blocker: exact adjacent target snapshots and owner->logger observations.
a=json.loads((E/'raw/armed_for_resets_206.json').read_text());b=json.loads((E/'raw/armed_for_resets_207.json').read_text())
assert a['second']['runtime']['intent']==1 and b['second']['runtime']['intent']==0
assert a['second']['runtime']['stops']+1==b['second']['runtime']['stops'] and a['second']['runtime']['starts']==b['second']['runtime']['starts']==9
blocker_lines=[l for l in restored.splitlines() if any('I ('+str(t)+')' in l for t in (131991,132499,134229,134729,134929))]
assert len(blocker_lines)==5
rf_holds=[]
for l in initial.splitlines():
 m=re.search(r'btn\[.*?\]=(\d+)/(\d+)/(\d+)/(\d+)/(\d+)/(\d+)/(\d+)',l)
 if m and int(m[4])==8:rf_holds.append(l)
usb=json.loads((E/'hand_disconnect_reconnect_events.json').read_text());t0=datetime.datetime.fromisoformat(usb[1]['host_utc']);t1=datetime.datetime.fromisoformat(usb[2]['host_utc'])
loss_before=json.loads((E/'raw/hand_loss_held_boot_379.json').read_text());loss_after=json.loads((E/'raw/hand_loss_held_boot_380.json').read_text())
v={'status':'B1 HARDWARE FAIL / BLOCKED; partial functional PASS','hardware_only':True,'firmware':json.loads((E/'firmware_verification.json').read_text()),'bridge_initial_readback':json.loads((E/'bridge_retention_check.json').read_text()),'snapshot_count':len(all_snaps),'output_inhibit_observed_all':True,'runtime_two_reads_equal_count':sum(v['runtime_two_reads_equal'] for _,v in all_snaps),'publication_same_even_count':sum(v['publication_same_even'] for _,v in all_snaps),'coherence_limitation':'Live non-atomic HOTPLUG reads; no halt/reset/write for observation, no equal-even publication pair. Logs500ms/transition cadence; sub-sample causes can be missed.','phase_results':phases,'running_commands':{str(k):{'count':len(rs),'first':rs[0],'last':rs[-1]} for k,rs in sorted(running.items())},'blocker':{'description':'Pending qualified Neutral intent1 is revoked by STOP/session transition before first direction/START while adjacent logger observations still raw LOW and NEUTRAL','Hand_log_lines':blocker_lines,'Hand_observation_interval_ms':508,'before_snapshot':'raw/armed_for_resets_206.json','after_snapshot':'raw/armed_for_resets_207.json','target_before':a['second'],'target_after':b['second'],'confirmed':'Raw0/debounced2/why6/intent1 -> raw0/debounced0/why3/intent0; target STOP122->123, session changes, START remains9.','unconfirmed':'Exact raw edge/bounce, acquisition freshness, RX/TX callback interruption, STOP sender, or disqualification between samples. No root cause selected.'},'RF':{'Bridge_FIRST_FAULT':False,'Bridge_FIRST_TIMEOUT':False,'Hand_RF_HOLD_lines':rf_holds,'permanent_TX_lock_established':False,'traffic_recovered_after_disconnects':True,'missing_data':'No running ESP MAC/callback/ticket FIFO counters or precise completion timestamps; RF_HOLD reason alone does not identify a ticket/cause.'},'source_loss':{'USB_absence_seconds':(t1-t0).total_seconds(),'events':usb,'before':loss_before['second'],'after':loss_after['second'],'last_admitted_beacon':loss_after['second']['runtime']['beacon'],'beacon_deadline_ms':loss_after['second']['runtime']['beacon']+160,'receive_deadline_ms':loss_after['second']['runtime']['last_rx']+200,'scope':'Host USB event times are not physical power-cut timestamps; do not subtract ESP/host/STM clocks as motor stopping latency.'},'acceptance':{'raw_debounced_qualification_intent':'PASS observed on initial and restored consoles','four_direction_mapping':'PASS command1/2/3/4 RUNNING directly observed across independent press cycles; early failed attempts preserved','ambiguity_before_first_direction':'PASS observed raw held/why6/intent1 through normal ambiguity then START; later unexplained revocation is availability blocker','physical_release_STOP':'PASS observed in independent direction cycles','return_Neutral_STOP':'PASS safe-off on return while held; classifier ambiguity/dwell may trigger before final Neutral','INVALID_RUNNING_STOP_no_auto_resume':'PASS observed in stop_invalid group','genuine_source_loss':'PASS logical safe-off/LINK_TIMEOUT during actual Hand USB absence, output inhibited','reconnect_held_boot':'Logical no-auto-resume and recovery/fresh-action PASS; post-reconnect raw diagnostic stream unreadable for a segment','Hand_reset':'Safe-off/no auto-start observed; moving EN reset led persistent VALID0 and required one Neutral boot for eligibility recovery','Bridge_reset':'Boot-ID change and safe-off observed, but valid RUNNING precondition not achieved in confirmed target attempts; PARTIAL/NOT ACCEPTED as active-reset case','STM32_reset_from_RUNNING':'NOT RUN after blocker','controlled_RF_recovery':'Recoverable RF hold/STOP/session behavior observed, detailed native callback ownership/timing not directly verified','overall':'FAIL/BLOCKED before full reset-safety acceptance; no B2'},'final':final,'no_source_change_rebuild_candidate':True,'operator_final_state':'Hand released / Neutral; captures closed; no further action','next_single_step':'Review this hardware closeout and the qualified-intent revocation trace; no software correction or further hardware action now.'}
v['acceptance']['INVALID_RUNNING_STOP_no_auto_resume']='PASS logical revocation observed in hand_loss_held_boot_225->226 and Hand916284 INVALID/DWELL while raw0; planned stop_invalid RIGHT cycle instead reached Neutral, so that cycle alone does not prove INVALID.'
v['acceptance']['controlled_RF_recovery']='PARTIAL: one RF_HOLD observation followed by resumed traffic; no permanent lock established. Native callback/ticket recovery timing not directly verified.'
v['RF']['observation_scope']='RF_HOLD and later traffic do not prove a specific callback timeout/recovery event or associate it with the final STOP.'
(E/'verification.json').write_text(json.dumps(v,indent=2)+'\n')
(E/'blocker_extract.json').write_text(json.dumps(v['blocker'],indent=2)+'\n')
support={}
for name,lo,hi in [('initial_ambiguity','2026-12-11T12:36:32','2026-12-11T12:36:36'),('INVALID_while_RUNNING','2026-12-11T12:41:09','2026-12-11T12:41:13')]:
 support[name]=[x for line in (E/'raw/hand_console.lines.jsonl').read_text().splitlines() if (x:=json.loads(line))['host_utc']>lo and x['host_utc']<hi and 'gesture:' in x['text']]
support['INVALID_target_snapshots']={name:json.loads((E/'raw'/f'{name}.json').read_text()) for name in ['hand_loss_held_boot_225','hand_loss_held_boot_226','hand_loss_held_boot_229']}
assert 'state=INVALID' in str(support['INVALID_while_RUNNING'])
assert support['INVALID_target_snapshots']['hand_loss_held_boot_225']['second']['runtime']['authorized']==1
assert support['INVALID_target_snapshots']['hand_loss_held_boot_226']['second']['runtime']['authorized']==0
(E/'functional_extract.json').write_text(json.dumps(support,indent=2)+'\n')
print('OFFLINE PASS integrity:5158 snapshots, all output inhibit; direct RUNNING commands1/2/3/4; primary blocker extracted; B1 overall FAIL/BLOCKED')
