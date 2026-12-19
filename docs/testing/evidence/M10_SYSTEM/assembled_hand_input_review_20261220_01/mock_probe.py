"""Focused offline checks: source classifier, assembled probe and read-only RX."""
from pathlib import Path
import importlib.util,contextlib,copy,io,json,os,shutil,tempfile
from unittest.mock import patch
R=Path.cwd();P=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/assembled_hand_input_20261220_01';sp=importlib.util.spec_from_file_location('input_probe',P/'probe.py');x=importlib.util.module_from_spec(sp);sp.loader.exec_module(x)
b=x.o.load(x.ids.MANIFEST)['boards']['stm32'];checks=[]
def evidence(case):
 rows=[];imu=[]
 for t in [13.,13.5,14.,14.5,15.]:
  rows.append(dict(elapsed_s=t,esp_log_ms=int(1000+t*1000),state='NEUTRAL',reason='OK',cal=0 if case=='calibration' else 1,need_neutral=0,diag_ok=1,diag_age_ms=1,raw=0 if case=='button' else 1,db=2 if case=='button' else 0 if case=='RF_hold' else 1,why=8 if case=='RF_hold' else 5,q=0 if case=='RF_hold' else 1))
  imu.append(dict(elapsed_s=t,esp_log_ms=int(1000+t*1000),sample_count=int(t*50)))
 return dict(seconds=15.,bytes=100,nontext_bytes=0,boot_text=[],rows=rows,imu=imu)
for case,expected in [('healthy','HAND_RELEASED_NEUTRAL_QUALIFIED'),('RF_hold','HAND_RADIO_OR_CHALLENGE_NOT_FRESH'),('calibration','HAND_CALIBRATION_OR_INPUT_NOT_READY'),('button','DEADMAN_NOT_RELEASED')]:
 with tempfile.TemporaryDirectory() as td,contextlib.redirect_stdout(io.StringIO()):
  out=Path(td);(out/'capture/boot').mkdir(parents=True);shutil.copyfile(P/'preparation.json',out/'preparation.json');calls=[]
  class IO:
   def snapshot_reader(self,session,segment):
    def read():
     calls.append('snapshot');s={n:0 for _,n in b['snapshot']['fields']};d={n:0 for _,n in b['hand_diagnostics']['fields']};s.update(version=b['snapshot']['version'],profile=2,tick=1000+len(calls),ack=len(calls),initialized=1,output_inhibited=1);d.update(version=b['hand_diagnostics']['version'],ack=s['ack'],tick=s['tick'],selected=1,accepted_live=int(case=='healthy' and len(calls)>1));return dict(snapshot=s,diagnostics=d)
    return read
  def receive(p,port):calls.append('Hand RX');assert port=='/FAKE_HAND';return evidence(case)
  assert x.main(out,io=IO(),receiver=receive,preflight=lambda:{'hand':{'resolved':'/FAKE_HAND'},'stm32':{}})==0
  v=x.o.load(out/'result.json');assert v['first_Hand_condition'].startswith(expected);assert calls==['snapshot','Hand RX','snapshot'];assert not v['movement_requested'] and not v['Bridge_console_opened']
  try:x.main(out,io=IO(),receiver=lambda *_:(_ for _ in ()).throw(AssertionError('Repeat IO')))
  except x.o.CampaignAbort:pass
  else:raise AssertionError('Repeat allowed')
 checks.append(dict(case=case,PASS=True))
# Exercise exact15s receiver with fake FD, serial syscalls and virtual time.
with tempfile.TemporaryDirectory() as td:
 out=Path(td);clock=[0.];opens=[];closed=[];setups=[]
 def opened(port,flags):assert flags&os.O_ACCMODE==os.O_RDONLY;opens.append(port);return 99
 def select(*_):clock[0]+=.5;return ([99],[],[])
 def raw(*_):
  n=int(clock[0]*1000)
  return (f'I ({n}) gesture: CONTROL_INPUT pitch_rel=0.0 roll_rel=0.0 state=NEUTRAL reason=OK cal=1 need_neutral=0 map=VERIFIED btn[ok/raw/db/why/q/intent/age]=1/1/1/5/1/0/1\nI ({n}) mpu6050: addr=0x68 ax=0.0g ay=0.0g az=-1.0g gx=0.0dps gy=0.0dps gz=0.0dps samples={n//20}\n').encode()
 with patch.object(x.time,'monotonic',side_effect=lambda:clock[0]),patch.object(x.os,'open',side_effect=opened),patch.object(x.os,'read',side_effect=raw),patch.object(x.os,'close',side_effect=closed.append),patch.object(x.select,'select',side_effect=select),patch.object(x.fcntl,'flock'),patch.object(x.fcntl,'ioctl') as ioctl,patch.object(x.hand,'modem_state',return_value=0),patch.object(x.termios,'tcgetattr',side_effect=lambda *_:[0,0,0,0,0,0,[0]*32]),patch.object(x.termios,'tcsetattr',side_effect=lambda fd,when,a:setups.append(copy.deepcopy(a))),contextlib.redirect_stdout(io.StringIO()):v=x.receive(out,'/FAKE_HAND')
 assert opens==['/FAKE_HAND'] and closed==[99] and len(setups)==1 and setups[0][4:6]==[x.termios.B115200]*2
 assert len(v['rows'])==30 and x.assess(v).startswith('HAND_RELEASED_NEUTRAL_QUALIFIED') and v['seconds']==15
 assert all(c.args[1]==x.termios.TIOCEXCL for c in ioctl.call_args_list)
 checks.append(dict(case='exact_readonly_receiver15s',PASS=True,serial_opens=1,modem_writes=0,flushes=0))
report=dict(scope='OFFLINE fake serial/SWD only; no device access',checks=checks,firmware_changed=False,actual_hardware_run_pending=True)
(R/'docs/testing/evidence/M10_SYSTEM/assembled_hand_input_review_20261220_01/mock.json').write_text(json.dumps(report,indent=2)+'\n');print('5 focused checks PASS; actual IO=0')
