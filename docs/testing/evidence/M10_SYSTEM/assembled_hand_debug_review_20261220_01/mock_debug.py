"""Exact retained-corruption and partial-line replay; fake serial only."""
from pathlib import Path
import importlib.util,contextlib,copy,io,json,tempfile
from unittest.mock import patch
R=Path.cwd();p=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/assembled_hand_debug_20261220_01';sp=importlib.util.spec_from_file_location('ordinary_debug',p/'debug.py');x=importlib.util.module_from_spec(sp);sp.loader.exec_module(x)
retained=(R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/assembled_hand_input_20261220_01/hand.bin').read_bytes();checks=[]
for case in ['partial_then_readable','retained16442_then_readable','sustained_nontext']:
 with tempfile.TemporaryDirectory() as td:
  out=Path(td);clock=[0.];count=[0];closed=[];opens=[];settings=[]
  def opened(port,flags):assert flags&x.os.O_ACCMODE==x.os.O_RDONLY;opens.append(port);return 99
  def select(*_):clock[0]+=.2;return ([99],[],[])
  def raw(*_):
   count[0]+=1;n=int(clock[0]*1000)
   if case=='sustained_nontext':return retained[:1024]
   if case=='retained16442_then_readable' and count[0]<=5:return retained[(count[0]-1)*4096:count[0]*4096]
   if case=='partial_then_readable' and count[0]==1:return b'partial startup suffix'
   return (f'I ({n}) gesture: CONTROL_INPUT pitch_rel=0.0 roll_rel=0.0 state=NEUTRAL reason=OK cal=1 need_neutral=0 map=VERIFIED btn[ok/raw/db/why/q/intent/age]=1/1/1/5/1/0/1\nI ({n}) mpu6050: addr=0x68 ax=0.0g ay=0.0g az=-1.0g gx=0.0dps gy=0.0dps gz=0.0dps samples={n//20}\n').encode()
  with patch.object(x.time,'monotonic',side_effect=lambda:clock[0]),patch.object(x.os,'open',side_effect=opened),patch.object(x.os,'read',side_effect=raw),patch.object(x.os,'close',side_effect=closed.append),patch.object(x.select,'select',side_effect=select),patch.object(x.fcntl,'flock'),patch.object(x.fcntl,'ioctl') as ioctl,patch.object(x.h,'modem_state',return_value=6),patch.object(x.termios,'tcgetattr',side_effect=lambda *_:copy.deepcopy(settings[-1]) if settings else [0,0,0,0,0,0,[0]*32]),patch.object(x.termios,'tcsetattr',side_effect=lambda fd,when,a:settings.append(copy.deepcopy(a))),contextlib.redirect_stdout(io.StringIO()):v=x.receive(out,'/FAKE_HAND')
  assert opens==['/FAKE_HAND'] and closed==[99] and 10<=v['seconds']<10.21 and v['raw_discarded_bytes']==0
  recorded=b''.join(bytes.fromhex(r['hex']) for r in x.o.rows(out/'rx.jsonl'));assert recorded==(out/'hand.bin').read_bytes()
  assert all(c.args[1]==x.termios.TIOCEXCL for c in ioctl.call_args_list)
  if case!='sustained_nontext':assert len(v['rows'])>20 and x.base.assess(v).startswith('HAND_RELEASED_NEUTRAL_QUALIFIED')
  else:assert not v['rows'] and v['parser_trimmed_bytes']>0 and sum(b['nontext'] for t,b in v['per_second'].items() if int(t)>=2)>0
  if case=='retained16442_then_readable':assert recorded.startswith(retained) and v['parser_trimmed_bytes']>0
  checks.append(dict(case=case,PASS=True,raw_bytes=len(recorded),parser_trimmed_bytes=v['parser_trimmed_bytes'],elapsed_s=v['seconds']))
# Exercise additional RAM reader/unaligned fields with no live SWD.
import b2_hardware as hw
layout=x.o.load(x.LAYOUT);data=bytearray(layout['read_bytes']);expected={'runtime_tick':2000,'status_at':1990,'tx_busy':1,'uart_state':33,'uart_tx_remaining':49,'uart_tx_size':49,'last_packet_type':1,'last_packet_source':2}
for n,v in expected.items():f=layout['fields'][n];start=f['address']-layout['read_address'];data[start:start+f['bytes']]=v.to_bytes(f['bytes'],'little')
values=[int.from_bytes(data[i:i+4],'little') for i in range(0,len(data),4)];text='\n'.join('0x%08X : '%(layout['read_address']+i*4)+' '.join('%08X'%v for v in values[i:i+4]) for i in range(0,len(values),4));calls=[]
def run(argv,**_):assert argv[-3:]==['-r32',hex(layout['read_address']),str(layout['read_bytes'])] and 'mode=HOTPLUG' in argv;calls.append(argv);return type('R',(),dict(returncode=0,stdout=text.encode()))()
with tempfile.TemporaryDirectory() as td,patch.object(x.o.IO,'snapshot_reader',return_value=lambda:{'MOCK_ONLY':True}),patch.object(hw,'programmer_cli',return_value=Path('/FAKE/CLI')),patch.object(x.subprocess,'run',side_effect=run):
 out=Path(td);read=x.RuntimeIO().snapshot_reader(type('S',(),dict(p=out))(),'boot');assert read()=={'MOCK_ONLY':True};got=x.o.rows(out/'runtime_ram.jsonl')[0]['values'];assert all(got[n]==v for n,v in expected.items())
checks.append(dict(case='RAM_decoder_exact_ELF_offsets',PASS=True,SWD_calls_fake=len(calls),target_RAM_only=True))
report=dict(scope='OFFLINE ONLY; no real serial/SWD/device calls',checks=checks,firmware_changed=False,build=False)
(R/'docs/testing/evidence/M10_SYSTEM/assembled_hand_debug_review_20261220_01/mock.json').write_text(json.dumps(report,indent=2)+'\n');print('4 focused checks PASS: partial, retained burst, sustained nontext, RAM decoder; actual IO=0')
