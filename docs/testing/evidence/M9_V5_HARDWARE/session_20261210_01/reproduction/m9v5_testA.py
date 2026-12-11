from pathlib import Path
import sys,subprocess,json,time,datetime
r=Path('/home/kietnt/Projects/graduation-thesis-wheelchair');e=r/'docs/testing/evidence/M9_V5_HARDWARE/session_20261210_01'
def blocker(d):
 a=d['app'];u=d['uart'];rt=d['runtime'];g=d['grant']
 if a['inhibited']!=1 or a['motor_enabled'] or a['left'] or a['right']:return 'OUTPUT INHIBIT'
 if rt['time_faults'] or rt['missed_deadlines']:return 'TIMEBASE'
 if rt['max_safety_ms']>5 or rt['service']['over_max_cycles']:return 'SAFETY INTERVAL >5ms'
 if g['backlog_events'] or d['diag']['physical']['valid'] or d['diag']['m2']['valid']:return 'RX_BACKLOG'
 if u['recoveries'] or u['hal_errors'] or u['rx_overflow']:return 'UNEXPECTED UART RECOVERY/ERROR'
 if a['faults'] & ~32:return 'ACTIVE FAULT'
 return None
boot=json.loads((e/'boot_snapshot.json').read_text());start=time.monotonic();first=None;samples=[{'file':'boot_snapshot.json','tick_ms':boot['app']['tick_ms']}];status='INCOMPLETE';reason=blocker(boot)
if reason:status='FAIL'
else:
 for i in range(1,10):
  time.sleep(max(0,10*i-(time.monotonic()-start)))
  label=f'test_A_{i:02d}'
  with (e/(label+'.console.txt')).open('w') as f:p=subprocess.run([sys.executable,'/tmp/m9v5_snapshot.py',label],stdout=f,stderr=subprocess.STDOUT)
  assert p.returncode==0,label
  d=json.loads((e/(label+'.json')).read_text());reason=blocker(d);samples.append({'file':label+'.json','tick_ms':d['app']['tick_ms']})
  print('TEST A',i,'tick',d['app']['tick_ms'],'REPORT',d['grant']['reports_staged'],'GRANT',d['grant']['completions'],'maxSafety',d['runtime']['max_safety_ms'],'DWT_over',d['runtime']['service']['over_max_cycles'],'blocker',reason,flush=True)
  if reason:status='FAIL';break
  if first is None and d['grant']['reports_staged']>0 and d['grant']['completions']>0 and d['app']['faults']==0:first=d
  if first and d['app']['tick_ms']-first['app']['tick_ms']>=60000 and d['grant']['reports_staged']>first['grant']['reports_staged'] and d['grant']['completions']>first['grant']['completions']:
   status='PASS';break
 if status=='INCOMPLETE':status='FAIL';reason='No60s valid REPORT/GRANT window'
record={'status':status,'reason':reason,'samples':samples,'window_start':first,'latest':d if len(samples)>1 else boot,'host_elapsed_s':time.monotonic()-start,'ended_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'observation':'Sparse10s HOTPLUG samples; live/non-atomic, no halt/reset/write; no operator ACK/ARM'}
(e/'test_A_result.json').write_text(json.dumps(record,indent=2)+'\n');print('TEST A END',status,reason,flush=True)
