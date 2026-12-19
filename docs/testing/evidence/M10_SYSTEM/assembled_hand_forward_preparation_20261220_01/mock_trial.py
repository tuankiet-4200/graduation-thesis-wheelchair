"""Only new observer transitions/guards, fake paired telemetry and stdin."""
from pathlib import Path
import importlib.util,tempfile,json,contextlib,io,copy,shutil
R=Path.cwd();P=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/assembled_hand_forward_release_20261220_01';sp=importlib.util.spec_from_file_location('hand_forward_observer',P/'observe.py');x=importlib.util.module_from_spec(sp);sp.loader.exec_module(x);m=x.o.load(x.ids.MANIFEST)['boards']['stm32']
def row(t=0,icr=0,backend=0,active=False):
 s={n:0 for _,n in m['snapshot']['fields']};d={n:0 for _,n in m['hand_diagnostics']['fields']};s.update(version=m['snapshot']['version'],profile=2,initialized=1,tick=100000+int(t*1000),ack=1,output_inhibited=int(not active),feedback_valid=1,stationary_ms=1000,comm_soft=1,uart_errors=51,parse_errors=1,starts=backend,icr_starts=icr,generation=backend)
 d.update(version=m['hand_diagnostics']['version'],ack=1,tick=s['tick'],selected=1,accepted_live=1,accepted_rx_at=s['tick']-5,accepted_beacon=s['tick']-20,released=1,flags=1,stop_at=100)
 if active:s.update(authorized=1,command=1,drive_permit=1,stby=1,ccr1=80,ccr2=80,duty_right=100,duty_left=100,pi_enabled_mask=3,motion_state=2,target_right_millirpm=30000,target_left_millirpm=30000)
 return dict(snapshot=s,diagnostics=d,monotonic_s=t,requested_monotonic_s=t-.1)
checks=[];base=row()
x.guard(base,base,0);checks.append(dict(case='historical_UART51_parser1_not_new_error',PASS=True))
pending=row(icr=1);pending['snapshot'].update(authorized=1,command=1);x.guard(pending,base,1);checks.append(dict(case='ICR_accept_before_backend_targets_no_false_abort',PASS=True))
for case in ['repeated_START','new_UART_error','wrong_active_target18']:
 v=row(icr=1,backend=1,active=True)
 if case=='repeated_START':v['snapshot']['icr_starts']=2
 if case=='new_UART_error':v['snapshot']['uart_errors']=52
 if case=='wrong_active_target18':v['snapshot']['target_right_millirpm']=18000
 try:x.guard(v,base,1)
 except x.o.CampaignAbort:pass
 else:raise AssertionError(case)
 checks.append(dict(case=case,PASS=True))
class IO:
 def __init__(self):self.t=0.;self.phase='IDLE';self.n=0;self.reads=0;self.vm=0;self.close=0;self.early=True;self.neutral=False
 def sleep(self,n):self.t+=n
 def input_line(self):
  if self.early:self.early=False;return '' # Must be discarded before cue.
  if self.phase=='VM':
   self.vm+=1
   return '/confirm 1' if self.vm==1 else '' if self.vm==2 else None
  if self.phase=='CLOSE' and not self.close:self.close=1;return ''
  return None
 def snapshot_reader(self,session,segment):
  def sample():
   self.t+=.25;self.reads+=1;v=row(self.t)
   if self.phase=='MOVE':
    self.n+=1
    if self.n==1:v['diagnostics'].update(control=1,neutral=1)
    elif self.n==2:v=row(self.t,icr=1);v['snapshot'].update(authorized=1,command=1)
    elif self.n==3:v=row(self.t,icr=1,backend=1,active=True)
    else:v=row(self.t,icr=1,backend=1);v['diagnostics'].update(stop_source=1,stop_at=101)
   elif self.phase in ('TAIL','CLOSE'):v=row(self.t,icr=1,backend=1);v['diagnostics'].update(stop_source=1,stop_at=101)
   return v
  return sample
with tempfile.TemporaryDirectory() as td:
 p=Path(td);(p/'capture/boot').mkdir(parents=True);shutil.copyfile(P/'preparation.json',p/'preparation.json');fake=IO();realprint=print
 def show(*args,**kwargs):
  text=str(args[0]) if args else ''
  if text.startswith('VERIFIED — HAND released'):fake.phase='VM'
  elif text.startswith('ACTION — Hand Neutral'):fake.phase='MOVE'
  elif text.startswith('VERIFIED — Hand STOP'):fake.phase='TAIL'
  elif text.startswith('ACTION — CAT cutoff'):fake.phase='CLOSE'
 x.print=show
 assert x.run(p,io=fake,clock=lambda:fake.t)==0;v=x.o.load(p/'result.json');assert v['deltas']['starts']==v['deltas']['icr_starts']==1 and v['operator_report']['motors_forward_and_release_stop'] and v['operator_report']['VM_physically_disconnected_attested'];assert fake.vm>=2
 before=fake.reads
 try:x.run(p,io=fake,clock=lambda:fake.t)
 except x.o.CampaignAbort:pass
 else:raise AssertionError('Repeat allowed')
 assert fake.reads==before;checks.append(dict(case='exact_assembled_sequence_early_input_typo_manual_report',PASS=True,physical_IO=False))
report=dict(scope='OFFLINE fake IO only; not hardware/electrical acceptance',checks=checks,firmware_build=False,actual_hardware_pending=True)
(R/'docs/testing/evidence/M10_SYSTEM/assembled_hand_forward_preparation_20261220_01/mock.json').write_text(json.dumps(report,indent=2)+'\n');print('6 focused checks PASS; actual IO=0; power readings still pending')
