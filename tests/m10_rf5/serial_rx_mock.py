"""RX-only fake ports intentionally expose no write/reset/flush method."""
from pathlib import Path
import os,time
import m10_rf5_deploy as d
HAND=b'I (123) gesture: CONTROL_INPUT pitch_rel=0 roll_rel=0 state=NEUTRAL reason=OK cal=1 need_neutral=0\n'
BRIDGE=b'I (123) wifi: station: 00:11:22:33:44:55 join\n'
class Hardware:
 def __init__(self,p,case=None):self.p=Path(p);self.case=case or os.getenv('M10_RX_CASE','normal');self.base=time.monotonic()-30;self.t=0
 def note(self,op,**kw):d.append(self.p/'mock_trace.jsonl',dict(op=op,**kw))
 def now(self):return self.base+self.t
 def sleep(self,n):self.t+=1
 def preflight(self,role):self.note('preflight',role=role);return dict(resolved='/dev/MOCK_'+role,fuser_exit=1)
 def settings(self,port):return dict(MOCK_ONLY=True,baudrate=115200,bytesize=8,parity='N',stopbits=1,flow_control=False)
 def open(self,role):
  self.note('RX_OPEN',role=role);hw=self
  if role=='bridge' and self.case=='open_fail':raise RuntimeError('MOCK second port open failed')
  class Port:
   def __init__(self):self.last=-1
   def read(self,n):
    if self.last==hw.t:return b''
    self.last=hw.t
    if hw.case=='corrupt':return b'p\x8cp|\x00p\x80\x0c\xf0\xfc'*20
    if role=='hand':return HAND
    if hw.case=='silent_bridge':return b''
    if hw.case=='fault':return b'E (123) b_lite_bridge: FIRST_FAULT reason=2\n'
    return BRIDGE if hw.t in (0,15) else b''
   def close(self):hw.note('RX_CLOSE',role=role)
  return Port()
