from pathlib import Path
import json,hashlib,datetime,subprocess,shutil,csv
from collections import Counter
r=Path.cwd();e=r/'docs/testing/evidence/M9_V5_FUNCTIONAL/session_20261211_01'
def dump(n,v):(e/n).write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n')
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
a=json.loads((e/'preparation_state.json').read_text());b=json.loads((e/'preparation_followup.json').read_text());v=json.loads((r/'docs/testing/evidence/M9_TIMEBASE/software_20261210_01/verification.json').read_text());p=json.loads((r/'docs/testing/evidence/M9_TIMEBASE/software_20261210_01/protected_artifacts.json').read_text())
for n,x in v['source_sha256'].items():assert h(r/n)==x,n
for n,x in p.items():assert h(r/n)==x,n
for x in v['build']['artifacts']:assert h(r/x['path'])==x['sha256']
expected='c0a9654444fa925e8bdf9f8fb8fc7efae7d72bbaddd727ccacb36fdfe89be6ea';assert h(e/'current_readback.bin')==expected
rows=[]
for label,d in [('preparation_state',a),('preparation_followup',b)]:
 s=d['runtime']['service'];u=d['uart'];g=d['grant'];ap=d['app'];assert ap['inhibited']==1 and all(ap[k]==0 for k in ['armed','motor_enabled','permit','left','right']);assert d['ack']['presses']==d['ack']['delivered']==0
 rows.append({'sample':label,'host_utc':d['host_utc'],'tick_ms':ap['tick_ms'],'state':ap['state'],'reason':ap['reason'],'app_active_faults':ap['faults'],'epoch':ap['epoch'],'HELLO':g['rx_hello'],'REPORT_staged':g['reports_staged'],'GRANT_completed':g['completions'],'HAL_error_notifications':u['hal_errors'],'last_hal_error':u['last_hal_error'],'recoveries':u['recoveries'],'recovery_failures':u['recovery_failures'],'RX_HW_recovery_causes':d['slice']['recovery_causes'][0],'RX_overflow':u['rx_overflow'],'RX_BACKLOG':g['backlog_events'],'RX_high_water':u['rx_high_water'],'max_safety_ms':d['runtime']['max_safety_ms'],'max_service_cycles':s['max_interval_cycles'],'DWT_over_max':s['over_max_cycles'],'TIMEBASE_bits':d['runtime']['time_faults'],'missed_deadlines':d['runtime']['missed_deadlines'],'inhibited':ap['inhibited'],'armed':ap['armed'],'enabled':ap['motor_enabled'],'left':ap['left'],'right':ap['right']})
with (e/'timeline.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
serial={}
for board in ['hand','bridge']:
 n=f'serial/{board}_01';m=json.loads((e/(n+'.meta.json')).read_text());data=(e/(n+'.raw')).read_bytes();assert m['ended_at_utc'] and not m['intentional_reset'];assert data.count(b'\n')==0 and bytes.fromhex(m['remaining_hex'])==data
 serial[board]={'bytes':len(data),'sha256':h(e/(n+'.raw')),'baud':m['baud'],'lines':m['lines'],'LF_bytes':data.count(b'\n'),'first64_hex':data[:64].hex(),'common_bytes':Counter(data).most_common(8),'started_utc':m['started_at_utc'],'ended_utc':m['ended_at_utc'],'identity':'Cannot confirm runtime MAC/digest/profile/calibration from undecodable capture; no ESP flash/reset performed; prior accepted artifacts retained.'}
dump('serial_analysis.json',serial)
delta={'firmware_interval_ms':b['app']['tick_ms']-a['app']['tick_ms'],'HAL_error_notifications':b['uart']['hal_errors']-a['uart']['hal_errors'],'recoveries':b['uart']['recoveries']-a['uart']['recoveries'],'RX_HW_recovery_causes':b['slice']['recovery_causes'][0]-a['slice']['recovery_causes'][0],'HELLO':b['grant']['rx_hello']-a['grant']['rx_hello'],'GRANT_completed':b['grant']['completions']-a['grant']['completions'],'REPORT_staged':b['grant']['reports_staged']-a['grant']['reports_staged']}
assert delta['HAL_error_notifications']==50 and delta['recoveries']==25 and delta['REPORT_staged']==0
dump('comparison.json',{'first':rows[0],'second':rows[1],'delta':delta,'HAL_decode':'last_hal_error4 = HAL_UART_ERROR_FE in installed HAL header; notification count is not a physical error event count','recovery_decode':'recovery_causes[0] counts UT_FAULT_RX_HW episodes; other8 cause counters0; no BUSY/recovery failure/TX timeout seen in snapshots','limitations':['Sparse HOTPLUG samples, live and non-atomic','No electrical measurement, baud/clock measurement, causal IRQ trace or decoded Hand/Bridge log','Do not identify FE root cause as D2, wiring, clock or RX32 without further evidence','No ACK/ARM/STOP physical attempt; stop on preparation gate']})
summary={'verdict':'FUNCTIONAL PRECONDITION FAIL / BLOCKED — ongoing UART FE notifications and RX_HW recovery; stopped before ACK/ARM','decision':'Operator recommendation A approved11/12/2026: functional VM-OFF allowed; old Test A FAIL and DWT limitation OPEN; no powered integration','firmware':{'STM32':{'bin_sha256':expected,'readback_bytes':30996,'byte_identical':(e/'current_readback.bin').read_bytes()==(r/v['build']['artifacts'][1]['path']).read_bytes(),'build_tag':b['build_tag']},'Hand_Bridge':'No flash/reset; accepted artifacts retained, live identity/calibration not verified because captures undecodable'},'flash_count':0,'reset_count':0,'new_builds':0,'firmware_source_edits':0,'V6_created':False,'observations':delta,'before':rows[0],'after':rows[1],'functional_results':dict.fromkeys(['fresh_Neutral_REPORT','local_ACK','WAIT_NEUTRAL_to_ARM_GATE','ARM_EDGE_RUN','FORWARD','BACKWARD','TURN_LEFT','TURN_RIGHT','physical_release_STOP','Neutral_to_STOP','link_loss_timeout','reconnect_no_auto_resume'],'NOT RUN / NOT ESTABLISHED — preparation recovery blocker'),'remaining_blockers':['Ongoing HAL FE/RX_HW recovery, root cause unconfirmed','No real REPORT staged or calibrated fresh Neutral confirmation','Hand/Bridge current runtime identities cannot be decoded','Functional authorization/direction/STOP/reconnect not verified','D2, MOTOR-STARTUP-01, DWT timing limitation OPEN'],'next_step':'One separate focused UART link/baud/clock/signal verification task with existing V5; no firmware modification initiated here.'}
dump('summary.json',summary)
dump('preservation.json',{'source_inputs_unchanged':len(v['source_sha256']),'protected_files_unchanged':len(p),'historical_profiles_preserved':23,'V5_artifacts_unchanged':v['build']['artifacts'],'source_sha256':v['source_sha256'],'archive_logs':[x.name for x in sorted(e.glob('preserve_*.txt'))]})
for n in ['serial','snapshot','run','closeout']:
 src=Path(f'/tmp/m9func_{n}.py');shutil.copy2(src,e/'reproduction'/src.name)
shutil.copy2('/tmp/m9functional_prepare.py',e/'reproduction/m9functional_prepare.py')
(e/'reproduction/README.md').write_text('Exact host helpers used in the authorized hardware-only session. Serial/SWD scripts access hardware; do not replay without separate operator authorization. Only ../verify.py is offline. No scripts build or flash firmware.\n')
commands=[{'source':x.name,**json.loads(x.read_text())} for x in sorted(e.glob('*.command.json'))]+[{'source':n+'.json',**{k:d[k] for k in ['command','host_utc','elapsed_s','observation']}} for n,d in [('preparation_state',a),('preparation_followup',b)]]
dump('actual_commands.json',commands)
(e/'git_status_after.txt').write_text(subprocess.check_output(['git','status','--short'],text=True));assert not subprocess.check_output(['git','diff','--cached','--name-only'],text=True)
print('Closeout',delta,'205 sources/2029 protected unchanged; serial closed; index empty')
