"""File-backed device IO ONLY for explicitly mock-only deployment sessions."""
from pathlib import Path
import json,os
from m10_rf5_deploy import R,MAC,PORT,SN,inputs,append,UTC
class Port:
 def __init__(self,hw):self.hw=hw
 def close(self):self.hw.note('port_close')
class Device:
 def __init__(self,hw,role):self.hw=hw;self.role=role;self._port=Port(hw);self.flash={};self.WRITE_FLASH_ATTEMPTS=1
 def read_mac(self):
  self.hw.note('read_mac');mac='00:00:00:00:00:01' if self.hw.case=='wrong_mac' else MAC[self.role];return bytes.fromhex(mac.replace(':',''))
 def run_stub(self):self.hw.note('RAM_stub');return self
 def flash_set_parameters(self,size):assert size==2*1024*1024;self.hw.note('flash_parameters',size=size)
 def read_flash(self,address,length):
  self.hw.note('read_flash',address=address,length=length)
  for start,data in self.flash.items():
   if start<=address and address+length<=start+len(data):
    part=data[address-start:address-start+length]
    if self.hw.case=='short_read':return part[:-1]
    if self.hw.case=='corrupt_read':return bytes([part[0]^1])+part[1:]
    return part
  raise AssertionError('Read outside written regions')
 def hard_reset(self):self.hw.note('final_app_reset')
class Hardware:
 def __init__(self,p):self.p=Path(p);self.case=os.environ.get('RF5_DEPLOY_MOCK_CASE','normal');self.stm_image=None
 def note(self,op,**kw):append(self.p/f'mock_{os.getpid()}.jsonl',dict(op=op,utc=UTC(),**kw))
 def preflight(self,role):
  self.note('USB_preflight',role=role)
  if self.case in ('missing_usb','busy_usb'):raise RuntimeError(self.case)
  return dict(expected_by_path=PORT.get(role),resolved='/dev/MOCK_ONLY',STLink_SN=SN if role=='stm32' else None,fuser_exit=1)
 def connect(self,role):self.note('ROM_connect_once',role=role);return Device(self,role)
 def flash(self,device,images):
  self.note('write_flash_once',images=[{'offset':v['offset'],'path':v['path']} for v in images]);assert device.WRITE_FLASH_ATTEMPTS==1
  if self.case=='write_failure':raise RuntimeError('MOCK partial/unknown write failure')
  device.flash={int(v['offset'],16):(R/v['path']).read_bytes() for v in images}
 def cli(self,args,out,index,timeout):
  self.note('CubeProgrammer',args=list(map(str,args)),timeout=timeout)
  serial='WRONG' if self.case=='wrong_stlink' else SN;chip='0x414' if self.case=='wrong_chip' else '0x413'
  text=f'MOCK ONLY, no hardware\nST-LINK SN : {serial}\nDevice ID : {chip}\nNVM size : 512 KBytes\n'
  if '-r32' in args:text+='0x1FFF7A10 : 11223344 55667788 99001122\n'
  elif '-d' in args:
   assert args[0]=='-d' and args[-3:]==['0x08000000','-v','-rst'];self.stm_image=Path(args[1]).read_bytes();text+='File download complete\nDownload verified successfully\nMCU Reset\n'
  else:
   assert args[:2]==['-u','0x08000000'];assert len(self.stm_image)==int(args[2]);data=self.stm_image
   if self.case=='stm_readback_mismatch':data=data[:-1]
   Path(args[3]).write_bytes(data);text+='Data read successfully\n'
  (out/f'cli_{index:02}.txt').write_text(text);append(out/'commands.jsonl',dict(args=list(map(str,args)),actual_exit=0,MOCK_ONLY=True));return text
