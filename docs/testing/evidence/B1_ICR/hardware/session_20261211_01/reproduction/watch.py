from pathlib import Path
import json,subprocess,sys,time,datetime
R=Path(__file__).resolve().parents[7];E=Path(__file__).resolve().parent.parent
name=sys.argv[1];duration=float(sys.argv[2]);stop_after_recovery='--recovery' in sys.argv[3:];baseline=json.loads((E/'stable_baseline.json').read_text())['final'];start=time.monotonic();labels=[];stable=0;reason='duration_elapsed'
for i in range(1000):
 if time.monotonic()-start>=duration or (E/(name+'.stop')).exists():break
 label=f'{name}_{i:03d}';p=subprocess.run([sys.executable,str(E/'reproduction/snapshot.py'),label],cwd=R,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);(E/'logs'/(label+'.console.txt')).write_text(p.stdout);labels.append(label)
 if p.returncode:reason='snapshot_or_output_invariant_failure';break
 v=json.loads((E/'raw'/(label+'.json')).read_text());s=v['second'];r=s['runtime']
 if i%15==0:print(name,'sample',i,'tick',s['tick'],'state/fault/cmd/auth',r['state'],r['fault'],r['command'],r['authorized'],'recovery',s['recoveries'],flush=True)
 if any(s[k]>baseline[k] for k in ('uart_errors','parse_errors','overflows')):reason='new_transport_error';break
 if s['recoveries']>baseline['recoveries']:
  if r['fault']:reason='fault_after_recovery';break
  if r['state'] in (0,1) and not r['authorized'] and not r['command']:stable+=1
  if stop_after_recovery and stable>=5:reason='recovery_observed_safe_off';break
 time.sleep(.2)
summary={'name':name,'started_host_monotonic_s':start,'ended_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'elapsed_s':time.monotonic()-start,'labels':labels,'reason':reason};(E/(name+'_summary.json')).write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary),flush=True)
if reason not in ('duration_elapsed','recovery_observed_safe_off'):sys.exit(3)
