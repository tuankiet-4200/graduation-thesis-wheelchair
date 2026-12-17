"""Explicit fake devices for Hand-only command preparation. No physical IO."""
from pathlib import Path
import importlib.util,json,os,sys
from m10_rf5_deploy import R,MAC,PORT,load,append,UTC
from m10_rf5_operator import save
sys.path.insert(0,str(R/'tests/m10_rf5'))
from mock_io import IO as PriorIO

class Device:
 IS_STUB=True
 sync_stub_detected=False
 def __init__(self,hw):self.hw=hw;self._port=self
 def read_mac(self):
  self.hw.note('read_mac');return bytes.fromhex(('00:00:00:00:00:01' if self.hw.case=='wrong_mac' else MAC['hand']).replace(':',''))
 def run_stub(self):self.hw.note('RAM_stub');return self
 def flash_set_parameters(self,n):assert n==2*1024*1024;self.hw.note('RAM_flash_geometry')
 def hard_reset(self):self.hw.note('application_reset')
 def close(self):self.hw.note('close')

class Hardware:
 def __init__(self,p):self.p=Path(p);self.case=os.getenv('M10_HAND_MOCK_CASE','normal')
 def note(self,op,**kw):append(self.p/'mock_deploy.jsonl',dict(op=op,utc=UTC(),**kw))
 def preflight(self,role):
  assert role=='hand';self.note('preflight',role=role)
  if self.case=='busy_usb':raise RuntimeError('Busy Hand MOCK')
  return dict(expected_by_path=PORT['hand'],resolved='/dev/MOCK_HAND',fuser_exit=1)
 def connect(self,role):assert role=='hand';self.note('ROM_connect_once');return Device(self)
 def flash(self,chip,images):
  assert chip.WRITE_FLASH_ATTEMPTS==1;self.note('write_once',offsets=[x['offset'] for x in images])
  if self.case=='write_failure':raise RuntimeError('MOCK write failure')
 def read_image(self,chip,image,dest):
  self.note('whole_image_read',offset=image['offset']);data=(R/image['path']).read_bytes()
  if self.case=='short_read':data=data[:-1]
  if self.case=='corrupt_read':data=bytes([data[0]^1])+data[1:]
  dest.write_bytes(data)

class IO(PriorIO):
 def child(self,argv,env,out):
  if load(self.p/'pins.json').get('rf_only'):raise AssertionError('RF-only launcher must not create UDP/Voice/microphone client')
  return super().child(argv,env,out)
 def physical_triple(self,mode,id):
  case=os.getenv('M10_HAND_MOCK_CASE','normal')
  if case in ('eligibility_rf','eligibility_mailbox'):
   extra='e=3fb ra=120 sa=1 st=2 db=1/1/0 a=0/0 hold=0' if case=='eligibility_rf' else 'e=3f7 ra=18 sa=1 st=2 db=1/1/0 a=0/0 hold=0'
   self.send('hand','I hand_mode: CLICK PRESS t=120 p=20 g=0 total=20 n=0 why=OK\nI hand_mode: CLICK RELEASE t=306 p=186 g=0 total=206 n=1 why=OK\nI hand_mode: CLICK REJECT t=458 p=9 g=0 total=358 n=1 why=ELIGIBILITY_LOST '+extra+'\n');return
  if case=='no_request':return
  if case=='rejected':self.send('hand','I hand_mode: CLICK REJECT t=10 p=401 g=0 total=421 n=0 why=PRESS_LONG\n');return
  for count in range(1,4):
   self.send('hand',f'I hand_mode: CLICK PRESS t=10 p=20 g=200 total=20 n={count-1} why=OK\nI hand_mode: CLICK RELEASE t=100 p=250 g=0 total=1170 n={count} why={"COMPLETE" if count==3 else "OK"}\n')
  if case=='missing_ack':self.send('hand',f'I hand_mode: REQUEST gesture={id} attempt=1 query=0\n');return
  super().physical_triple(mode,id)
