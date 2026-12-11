"""HOTPLUG-only observer across one intentional STM32 reset; no target writes."""
from pathlib import Path
import datetime,json,subprocess,sys,time
R=Path(__file__).resolve().parents[7];E=Path(__file__).resolve().parent.parent
name=sys.argv[1];seconds=float(sys.argv[2]);start=time.monotonic();labels=[];gaps=[];first=None;last=None;previous_tick=None;new_boot=False;reason='duration_elapsed';epochs=[]
for i in range(2000):
 if (E/(name+'.stop')).exists():reason='operator_group_complete';break
 if time.monotonic()-start>=seconds:break
 label=f'{name}_{i:03d}';p=subprocess.run([sys.executable,E/'reproduction/snapshot.py',label],cwd=R,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
 (E/'logs'/(label+'.console.txt')).write_text(p.stdout);labels.append(label);file=E/'raw'/(label+'.json')
 v=json.loads(file.read_text()) if file.exists() else {}
 if p.returncode:
  hw=v.get('hardware',{})
  if hw and (hw.get('STBY_latch_high') or hw.get('STBY_input_high') or hw.get('TIM4_clock_enabled')):
   reason='physical_output_register_violation';break
  gaps.append({'label':label,'exit_code':p.returncode,'kind':'reset/read/startup gap; not counted as a valid runtime snapshot'})
  time.sleep(.15);continue
 s=v['second'];rt=s['runtime']
 if first is None:first=s;epochs.append({'first':s,'last':s})
 if previous_tick is not None and s['tick']<previous_tick:
  new_boot=True;epochs.append({'first':s,'last':s});print('NEW_STM32_BOOT',label,s['tick'],rt['session'],flush=True)
 if new_boot and rt['authorized']:
  reason='unexpected_authority_after_reset_while_operator_held';last=s;break
 epochs[-1]['last']=s;last=s;previous_tick=s['tick']
 if i%20==0:print(name,'tick',s['tick'],'state/fault/cmd/auth',rt['state'],rt['fault'],rt['command'],rt['authorized'],'starts/stops',rt['starts'],rt['stops'],flush=True)
 time.sleep(.15)
out={'labels':labels,'read_startup_gaps':gaps,'first':first,'last':last,'epochs':epochs,'new_boot_observed':new_boot,'reason':reason,'elapsed_s':time.monotonic()-start,'ended_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'read-only observer; reset is operator action; no counter delta across epochs'}
(E/(name+'_summary.json')).write_text(json.dumps(out,indent=2)+'\n');print(reason,'new_boot',new_boot,'gaps',len(gaps),flush=True)
if reason not in ('duration_elapsed','operator_group_complete'):sys.exit(3)
