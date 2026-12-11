from pathlib import Path
import json,subprocess,sys,time,datetime,re
R=Path(__file__).resolve().parents[7];E=Path(__file__).resolve().parent.parent
name=sys.argv[1];seconds=float(sys.argv[2]);mode=sys.argv[3] if len(sys.argv)>3 else 'functional'
start=time.monotonic();labels=[];reason='duration_elapsed';first=None;last=None;recoveries_start=None;safe_ready=0
for i in range(2000):
 if (E/(name+'.stop')).exists():reason='operator_group_complete';break
 if time.monotonic()-start>=seconds:break
 label=f'{name}_{i:03d}';p=subprocess.run([sys.executable,str(E/'reproduction/snapshot.py'),label],cwd=R,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);(E/'logs'/(label+'.console.txt')).write_text(p.stdout);labels.append(label)
 if p.returncode:reason='snapshot_or_output_invariant_failure';break
 v=json.loads((E/'raw'/(label+'.json')).read_text());s=v['second'];r=s['runtime'];last=s
 if first is None:first=s;recoveries_start=s['recoveries']
 txt=(E/'raw/bridge_console.txt').read_text(errors='replace') if (E/'raw/bridge_console.txt').exists() else ''
 fault_lines=[x for x in txt.splitlines() if 'FIRST_FAULT' in x]
 if fault_lines:reason='Bridge_FIRST_FAULT';break
 if mode!='baseline':
  if any(s[k]>first[k] for k in ('uart_errors','parse_errors','overflows')):reason='new_transport_error';break
  if mode=='functional' and r['fault']:reason='unexpected_runtime_fault';break
  if mode=='recovery' and s['recoveries']>recoveries_start:
   if r['fault']:reason='fault_after_recovery';break
   if r['state'] in (0,1) and not r['authorized'] and not r['command']:safe_ready+=1
   if safe_ready>=5:reason='recovery_observed_safe_off';break
 if i%20==0:print(name,'tick',s['tick'],'state/fault/cmd/auth',r['state'],r['fault'],r['command'],r['authorized'],'accepted',r['accepted'],'stops/starts',r['stops'],r['starts'],flush=True)
 time.sleep(.15)
v={'mode':mode,'labels':labels,'reason':reason,'elapsed_s':time.monotonic()-start,'ended_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'first':first,'last':last}
if first and last:
 v['delta']={n:last[n]-first[n] for n in ('tick','loops','rx_bytes','overflows','uart_errors','parse_errors','recoveries')};v['delta'].update({n:last['runtime'][n]-first['runtime'][n] for n in ('accepted','rejected','stops','starts')})
(E/(name+'_summary.json')).write_text(json.dumps(v,indent=2)+'\n');print(json.dumps({k:v[k] for k in ('reason','elapsed_s','delta') if k in v},indent=2),flush=True)
if reason not in ('duration_elapsed','recovery_observed_safe_off','operator_group_complete'):sys.exit(3)
