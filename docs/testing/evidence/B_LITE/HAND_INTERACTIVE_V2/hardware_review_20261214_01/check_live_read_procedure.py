#!/usr/bin/env python3
"""SYNTHETIC HOST validation of manual all-live read adapter. NO device calls."""
from pathlib import Path
import contextlib,io,json,subprocess,sys,tempfile
from unittest.mock import patch
R=Path(__file__).resolve().parents[6];O=Path(__file__).resolve().parent;sys.path.insert(0,str(R/'tools'))
import b2_policy_retest as policy
import hand_readback_resume as reader
manifest=R/'docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/software_20261214_01/final_manifest.json';v=policy.load(manifest)
source=R/'docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/deploy_hand/flash_hand_ds3q9lvy';mac='38:18:2b:2e:e9:d4'
original=reader.inspect_source

def all_live(v,manifest,directory,mac):
 origin,cached,excluded=original(v,manifest,directory,mac)
 return origin,[],list(excluded)+[dict(c,reason='Not reused: require all present flash bytes live') for c,file in cached]
reader.inspect_source=all_live
parts,_=reader.parts(v);counts=[]
for corrupt in (False,True):
 calls=[]
 def simulated(args,**kwargs):
  assert kwargs.get('stdout')==subprocess.PIPE
  tail=args[args.index('--baud')+2:];calls.append(tail[0]);assert tail[0] in ('read_mac','read_flash')
  if tail[0]=='read_flash':
   addr=int(tail[1],0);n=int(tail[2]);part=next(p for p in parts if p['address']<=addr< p['address']+len(p['data']));b=part['data'][addr-part['address']:addr-part['address']+n]
   if corrupt:b=bytes([b[0]^1])+b[1:]
   Path(tail[3]).write_bytes(b)
  return subprocess.CompletedProcess(args,0,('MAC: '+mac+'\n').encode())
 with tempfile.TemporaryDirectory(prefix='SYNTHETIC_hand_live_read_') as tmp:
  with patch.object(reader.subprocess,'run',simulated),contextlib.redirect_stdout(io.StringIO()):
   try:out=reader.resume(v,manifest,source,Path(tmp),'/SYNTHETIC/NO_DEVICE',mac,38400,300,32768)
   except RuntimeError:
    assert corrupt and calls==['read_mac','read_flash'];counts.append({'corrupt':True,'result':'Mismatch STOP/no retry','calls':calls});continue
  assert not corrupt
  state=json.loads((out/'readback_state.json').read_text());assert len(state['chunks'])==26 and all('reused_from' not in c for c in state['chunks'])
  assert set(state['full_readbacks'])=={'0x1000','0x8000','0x10000'}
  assert sum(c['bytes'] for c in state['chunks'])==800288 and calls.count('read_flash')==26
  counts.append({'corrupt':False,'result':'All3 parts/800288 bytes forced live; no cached payload','read_mac':1,'read_flash':26})
(O/'live_read_procedure_host_test.json').write_text(json.dumps({'status':'PASS SYNTHETIC HOST ONLY; NO HARDWARE EVIDENCE','actual_hardware_access':False,'no_firmware_change':True,'cases':counts},indent=2)+'\n')
print('PASS synthetic all-live procedure: all bytes/no cache, mismatch stops; no devices')
