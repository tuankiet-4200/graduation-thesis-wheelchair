"""Fake device surface contains no Bridge flash-write/erase primitive."""
from pathlib import Path
import os
from m10_rf5_deploy import R,MAC,SN,inputs,append,UTC
class Device:
 IS_STUB=False
 def __init__(self,hw):self.hw=hw;self._port=self
 def close(self):self.hw.note('port_close')
 def read_mac(self):self.hw.note('ROM_MAC');return bytes.fromhex(('00:00:00:00:00:01' if self.hw.case=='wrong_mac' else MAC['bridge']).replace(':',''))
 def run_stub(self):self.hw.note('STANDARD_RAM_STUB');self.IS_STUB=True;return self
 def flash_set_parameters(self,n):assert n==2*1024*1024;self.hw.note('RAM_geometry',bytes=n)
 def hard_reset(self):
  self.hw.note('FINAL_APP_RESET')
  if self.hw.case=='reset_failed':raise RuntimeError('MOCK reset command failed')
class Hardware:
 def __init__(self,p):self.p=Path(p);self.case=os.getenv('RF5_FRESH_MOCK_CASE','normal')
 def note(self,op,**kw):append(self.p/f'mock_{os.getpid()}.jsonl',dict(utc=UTC(),op=op,**kw))
 def preflight(self,role):
  self.note('USB_preflight',role=role)
  if self.case in ('missing_usb','busy_usb'):raise RuntimeError(self.case)
  return dict(resolved='/dev/MOCK_ONLY',fuser_exit=1)
 def connect_rom(self):
  self.note('FRESH_ROM_CONNECT',baud=115200,reset=True,attempts=1)
  if self.case=='connect_failed':raise RuntimeError('MOCK fresh ROM connection failed')
  return Device(self)
 def settings(self,d):return dict(baudrate=115200,bytesize=8,parity='N',stopbits=1,flow='none')
 def read_image(self,device,image,dest):
  assert device.IS_STUB;self.note('READ_FLASH_WHOLE_IMAGE',offset=image['offset'],bytes=image['bytes'])
  if self.case=='transfer_error':raise RuntimeError('MOCK SLIP transfer failure; no complete output')
  raw=(R/image['path']).read_bytes()
  if self.case=='short_read':raw=raw[:-1]
  if self.case=='byte_mismatch':raw=bytes([raw[0]^1])+raw[1:]
  Path(dest).write_bytes(raw)
 def cli(self,args,out,index,timeout):
  self.note('STM32_CLI',args=list(map(str,args)))
  text=f'MOCK ONLY\nST-LINK SN : {SN}\nDevice ID : 0x413\nNVM size : 512 KBytes\n'
  if '-r32' in args:text+='0x1FFF7A10 : 11223344 55667788 99001122\n'
  elif '-d' in args:
   assert str(args[1])==str(R/inputs()['images']['stm32'][0]['path']);assert args[-3:]==['0x08000000','-v','-rst'];text+='File download complete\nDownload verified successfully\nMCU Reset\n'
  else:
   assert args[:2]==['-u','0x08000000'];Path(args[3]).write_bytes((R/inputs()['images']['stm32'][0]['path']).read_bytes());text+='Data read successfully\n'
  (out/f'cli_{index:02}.txt').write_text(text);append(out/'commands.jsonl',dict(actual_exit=0,MOCK_ONLY=True,args=list(map(str,args))));return text
