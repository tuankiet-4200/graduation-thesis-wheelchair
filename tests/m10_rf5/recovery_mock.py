"""Pinned fake for recovery scripts. Bridge object has NO write/erase/upload API."""
from pathlib import Path
import importlib.util,json,os
from m10_rf5_deploy import R,MAC,PORT,SN,inputs,append,UTC
class Device:
 def __init__(self,hw):self.hw=hw;self._port=self
 def close(self):self.hw.note('port_close')
 def read_mac(self):self.hw.note('read_mac');return bytes.fromhex(('00:00:00:00:00:01' if self.hw.case=='wrong_mac' else MAC['bridge']).replace(':',''))
 def read_flash(self,address,length):
  self.hw.note('read_flash',address=address,length=length);assert 0<length<=1024
  image=next(v for v in inputs()['images']['bridge'] if int(v['offset'],16)<=address and address+length<=int(v['offset'],16)+v['bytes'])
  offset=address-int(image['offset'],16);data=(R/image['path']).read_bytes()[offset:offset+length]
  if self.hw.case=='short_read':return data[:-1]
  if self.hw.case=='transfer_error':raise RuntimeError('MOCK SLIP stream stopped, no usable bytes')
  if self.hw.case=='wrong_bytes':return bytes([data[0]^1])+data[1:]
  return data
 def hard_reset(self):self.hw.note('application_reset')
class Hardware:
 def __init__(self,p):self.p=Path(p);self.case=os.environ.get('RF5_RECOVERY_MOCK_CASE','normal')
 def note(self,op,**kw):append(self.p/f'mock_{os.getpid()}.jsonl',dict(op=op,utc=UTC(),**kw))
 def preflight(self,role):
  self.note('USB_preflight',role=role)
  if self.case in ('missing_usb','busy_usb'):raise RuntimeError(self.case)
  return dict(expected_by_path=PORT.get(role),resolved='/dev/MOCK_ONLY',fuser_exit=1)
 def connect(self):
  self.note('existing_stub_connect',baud=38400,reset=False,attempts=1)
  if self.case=='no_stub':raise RuntimeError('Existing RAM stub unavailable; no fallback')
  return Device(self),dict(baudrate=38400,bytesize=8,parity='N',stopbits=1,timeout_s=3,flow_control='none',reset=False,stub_upload=False)
 def cli(self,args,out,index,timeout):
  self.note('CubeProgrammer',args=list(map(str,args)))
  text=f'MOCK ONLY\nST-LINK SN : {SN}\nDevice ID : 0x413\nNVM size : 512 KBytes\n'
  if '-r32' in args:text+='0x1FFF7A10 : 11223344 55667788 99001122\n'
  elif '-d' in args:
   assert str(args[1])==str(R/inputs()['images']['stm32'][0]['path']);assert args[-3:]==['0x08000000','-v','-rst'];text+='File download complete\nDownload verified successfully\nMCU Reset\n'
  else:
   assert args[:2]==['-u','0x08000000'];Path(args[3]).write_bytes((R/inputs()['images']['stm32'][0]['path']).read_bytes());text+='Data read successfully\n'
  (out/f'cli_{index:02}.txt').write_text(text);append(out/'commands.jsonl',dict(actual_exit=0,MOCK_ONLY=True,args=list(map(str,args))));return text
