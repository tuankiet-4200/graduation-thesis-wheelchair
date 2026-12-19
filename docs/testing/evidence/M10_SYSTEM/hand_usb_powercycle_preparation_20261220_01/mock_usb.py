"""USB lifecycle and exact assembled launcher mocks; no real hardware calls."""
from pathlib import Path
import importlib.util,contextlib,io,tempfile,shutil,json
R=Path.cwd();P=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_usb_powercycle_20261220_01';sp=importlib.util.spec_from_file_location('usb_cycle_observer',P/'observe.py');x=importlib.util.module_from_spec(sp);sp.loader.exec_module(x);checks=[]
class HW:
 def __init__(self,case='normal'):self.t=0.;self.case=case;self.preflights=[]
 def now(self):return self.t
 def sleep(self,n):self.t+=n
 def node(self,role):
  if role=='bridge':return None if self.case=='wrong_bridge_unplug' and self.t>=2 else {'Bridge':'UNCHANGED'}
  if self.case=='unplug_timeout':return {'Hand':'OLD'}
  on=3 if self.case=='early_replug' else 1000 if self.case=='replug_timeout' else 8
  return {'Hand':'OLD'} if self.t<1 else None if self.t<on else {'Hand':'NEW'}
 def preflight(self,role):self.preflights.append(role);return {'resolved':'/FAKE_NEW_HAND' if role=='hand' and self.t>=8 else '/FAKE_OLD_HAND' if role=='hand' else '/FAKE_'+role}
 def hand_access_ready(self):return self.t<1 or self.t>=8.5
for case in ['normal','early_replug','wrong_bridge_unplug','unplug_timeout','replug_timeout']:
 with tempfile.TemporaryDirectory() as td,contextlib.redirect_stdout(io.StringIO()):
  hw=HW(case);p=Path(td)
  try:v=x.cycle(p,hw,hw.node('bridge'))
  except x.o.CampaignAbort:
   assert case!='normal';assert not hw.preflights;checks.append(dict(case=case,PASS=True,stopped_before_serial_open=True))
  else:
   assert case=='normal' and v['off_observed_s']>=5 and v['new_device']['resolved']=='/FAKE_NEW_HAND';checks.append(dict(case=case,PASS=True,off_s=v['off_observed_s'],tty_renumber_allowed=True))
# Actual main function with simulated USB timing, IO reader and unchanged receiver contract.
with tempfile.TemporaryDirectory() as td,contextlib.redirect_stdout(io.StringIO()):
 p=Path(td);(p/'capture/boot').mkdir(parents=True);shutil.copyfile(P/'preparation.json',p/'preparation.json');hw=HW();reads=[];opened=[];b=x.o.load(x.debug.base.ids.MANIFEST)['boards']['stm32']
 class IO:
  def snapshot_reader(self,session,segment):
   def read():
    reads.append(hw.t);s={n:0 for _,n in b['snapshot']['fields']};d={n:0 for _,n in b['hand_diagnostics']['fields']};s.update(version=b['snapshot']['version'],profile=2,initialized=1,output_inhibited=1,tick=1000000+int(hw.t*1000),ack=len(reads),session_lo=1);d.update(version=b['hand_diagnostics']['version'],tick=s['tick'],ack=s['ack'],selected=1,accepted_live=int(len(reads)==2),released=1,flags=1,packet_session_lo=1,accepted_rx_at=s['tick']-10,accepted_beacon=s['tick']-20)
    x.o.append(p/'runtime_ram.jsonl',dict(values={'last_packet_bridge':12345}));return dict(snapshot=s,diagnostics=d)
   return read
 def receive(p,port):
  assert hw.t>=8 and port=='/FAKE_NEW_HAND';opened.append(port);hw.sleep(10)
  return dict(seconds=10,rows=[dict(cal=1,state='NEUTRAL',reason='OK',need_neutral=0)],imu=[dict(elapsed_s=t,esp_log_ms=int(t*1000),sample_count=int(t*50)) for t in [8,8.5,9,9.5]])
 assert x.main(p,hw=hw,io=IO(),receiver=receive)==0;v=x.o.load(p/'result.json');assert v['functional_observation']=='CALIBRATION_AND_RELEASED_HAND_PROOF_OBSERVED' and len(reads)==2 and opened==['/FAKE_NEW_HAND'] and v['central']['no_new_START'] and v['Bridge_epoch_unchanged']
 try:x.main(p,hw=hw,io=IO(),receiver=receive)
 except x.o.CampaignAbort:pass
 else:raise AssertionError('Repeated USB cycle permitted')
 assert opened==['/FAKE_NEW_HAND'];checks.append(dict(case='exact_assembled_launcher',PASS=True,no_extra_serial_open=True,repeated_execution_blocked=True))
 # Console absence must not hide accepted fresh VALID proof; mark inference explicitly.
 rows=x.o.rows(p/'capture/boot/snapshots.jsonl');ram=x.o.rows(p/'runtime_ram.jsonl');power=v['powercycle']
 f=x.summary({'actual_exit':0},rows,None,power,ram);assert f['functional_observation'].startswith('FRESH_RELEASED_HAND_PROOF_OBSERVED') and f['calibration_evidence']=='IMPLIED_BY_CURRENT_VALID_HAND_PROOF'
 bad=[ram[0],{'values':{'last_packet_bridge':987}}];f=x.summary({'actual_exit':0},rows,None,power,bad);assert f['functional_observation'].startswith('RECOVERY_NOT_YET_CONFIRMED')
 checks.append(dict(case='proof_inference_explicit_and_Bridge_restart_not_accepted',PASS=True))
report=dict(scope='OFFLINE fake USB/serial/SWD only',checks=checks,actual_device_access=False,firmware_build=False,reset_commands=0)
(R/'docs/testing/evidence/M10_SYSTEM/hand_usb_powercycle_preparation_20261220_01/mock.json').write_text(json.dumps(report,indent=2)+'\n');print('7 focused lifecycle/launcher checks PASS; no actual USB/SWD/serial actions')
