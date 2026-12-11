from pathlib import Path
import json,subprocess,sys,time,datetime
r=Path('/home/kietnt/Projects/graduation-thesis-wheelchair');e=r/'docs/testing/evidence/M9_UART_DIAGNOSTIC/session_20261211_01'
assert not (e/'controlled_window.json').exists()
records=[]
for label,delay in [('controlled_window_start',0),('controlled_window_end',20)]:
 if delay:time.sleep(delay)
 with (e/(label+'.console.txt')).open('w') as f:
  p=subprocess.run([sys.executable,'/tmp/m9uart_snapshot.py',label],stdout=f,stderr=subprocess.STDOUT)
 assert p.returncode==0,label
 d=json.loads((e/(label+'.json')).read_text());records.append(d)
 print(label,'tick',d['app']['tick_ms'],'REPORT',d['grant']['reports_staged'],'HELLO',d['grant']['rx_hello'],'GRANT',d['grant']['completions'],'HAL',d['uart']['hal_errors'],'recovery',d['uart']['recoveries'],'TIMEBASE',d['runtime']['time_faults'],'inhibit',d['app']['inhibited'],flush=True)
 if d['runtime']['time_faults'] or d['grant']['backlog_events']:break
(e/'controlled_window.json').write_text(json.dumps({'records':records,'host_finished_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'UART/calibration diagnostics only; no ACK/ARM/RUN; no reset/halt/write'},indent=2)+'\n')
