"""Fake STM32-only transport. No ESP connection/read/write methods."""
from pathlib import Path
import os
from m10_rf5_deploy import R,SN,inputs,append,UTC
class Hardware:
 def __init__(self,p):self.p=Path(p);self.case=os.getenv('RF5_STM32_MOCK_CASE','normal')
 def preflight(self,role):
  assert role=='stm32';append(self.p/'mock_trace.jsonl',dict(op='USB_preflight',role=role))
  if self.case=='missing_usb':raise RuntimeError('Expected ST-Link SN not uniquely present')
  return dict(STLink_SN=SN,VID='0483',PID='3748',resolved='/dev/MOCK_STLINK_ONLY',fuser_exit=1)
 def cli(self,args,out,index,timeout):
  append(self.p/'mock_trace.jsonl',dict(op='STM32_CLI',args=list(map(str,args)),timeout=timeout))
  text=f'MOCK ONLY\nST-LINK SN : {SN}\nDevice ID : '+('0x414' if self.case=='wrong_chip' else '0x413')+'\nNVM size : 512 KBytes\n'
  if '-r32' in args:text+='0x1FFF7A10 : 11223344 55667788 99001122\n'
  elif '-d' in args:
   assert str(args[1])==str(R/inputs()['images']['stm32'][0]['path']) and args[-3:]==['0x08000000','-v','-rst']
   text+='File download complete\nDownload verified successfully\nMCU Reset\n'
  else:
   assert args[:2]==['-u','0x08000000'];raw=(R/inputs()['images']['stm32'][0]['path']).read_bytes()
   if self.case=='bad_readback':raw=bytes([raw[0]^1])+raw[1:]
   Path(args[3]).write_bytes(raw);text+='Data read successfully\n'
  (out/f'cli_{index:02}.txt').write_text(text);append(out/'commands.jsonl',dict(utc=UTC(),actual_exit=0,MOCK_ONLY=True,args=list(map(str,args))));return text
