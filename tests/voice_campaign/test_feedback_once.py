"""Exact assembled launcher with fake network/capture/microphone. Zero real IO."""
from pathlib import Path
import importlib.util,ipaddress,json,os,shutil,struct,subprocess,sys,tempfile,unittest
from types import SimpleNamespace
from unittest.mock import patch
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import run_voice_feedback_once as x
PREP=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_feedback_once_20261220_03'
def packet(value,reverse=False):
 payload=json.dumps(value).encode();src,dst=('192.168.4.1','192.168.4.2') if reverse else ('192.168.4.2','192.168.4.1');sp,dp=(8765,50000) if reverse else (50000,8765)
 udp=struct.pack('!HHHH',sp,dp,8+len(payload),0)+payload
 ip=struct.pack('!BBHHHBBH',0x45,0,20+len(udp),0,0,64,17,0)+ipaddress.IPv4Address(src).packed+ipaddress.IPv4Address(dst).packed
 data=bytes(12)+b'\x08\x00'+ip+udp
 return struct.pack('<IIII',1766210000,25000 if reverse else 0,len(data),len(data))+data
class Proc:
 def __init__(self,hw,kind):self.hw=hw;self.kind=kind;self.pid=11001 if kind=='capture' else 13001;self.returncode=None;self.began=hw.t;self.i=0
 def poll(self):
  if self.kind=='voice' and self.returncode is None:
   for when,event in self.hw.events[self.i:]:
    if self.hw.t-self.began<when:break
    with (self.hw.p/'pc/voice_events.jsonl').open('a') as f:f.write('{\n' if self.hw.case=='cleanup_kill' and self.i==1 else json.dumps(dict(at_monotonic_s=self.hw.t,**event))+'\n')
    self.i+=1
   if self.hw.t-self.began>=.4:self.returncode=0
  if self.kind=='capture' and self.hw.case=='recorder_timeout' and self.hw.t>=121:self.returncode=124
  return self.returncode
 def wait(self,timeout=None):
  if self.kind=='voice' and self.returncode is None and self.hw.case=='cleanup_kill':raise subprocess.TimeoutExpired('fake-owned-voice',timeout)
  if self.kind=='voice' and self.returncode is None:self.returncode=2
  return self.returncode
 def send_signal(self,s):self.returncode=2
 def kill(self):self.returncode=-9
 def terminate(self):self.returncode=-15
class Fake(x.Hardware):
 def __init__(self,p,case='normal'):
  self.p=p;self.case=case;self.t=1.;self.io=[];self.asks=0;self.interrupt_after_diag=False
  ready={'event':'READY'};pending={'event':'PENDING_CONFIRMATION','command':{'intent':'FORWARD'}}
  accepted={'event':'CONFIRM_RESULT','response':{'authority':'ACCEPTED','state':'ACTIVE','mode':'VOICE'}}
  stop={'event':'STOP','confirmed':True};diag={'event':'TRANSPORT_END','feedback_clock':{'last_check_monotonic_s':1.1,'last_accepted_monotonic_s':.95,'gap_ms':150.,'last_report':123}}
  wd={'event':'WORKER_DIAGNOSTICS','diagnostics':{'first_exception':None,'unhandled_timeout':None,'asr_timeout_serial':0,'processes':[{'exitcode':0},{'exitcode':0}]}}
  self.events=[(.02,ready),(.06,pending),(.10,accepted),(.26,stop),(.28,diag),(.38,wd)]
  if case=='uncertain':self.events=[(.02,ready),(.06,pending),(.10,accepted),(.20,{'event':'UNCERTAIN','reason':'central feedback silence'}),(.22,diag)]
  if case=='idle_timeout':self.events=[(.02,ready),(.06,{'event':'ASR_TIMEOUT'}),(.10,accepted)]
  if case=='repeat_START':self.events.insert(3,(.14,accepted))
  if case=='wrong_intent':self.events[1]=(.06,{'event':'PENDING_CONFIRMATION','command':{'intent':'BACKWARD'}})
 def now(self):return self.t
 def sleep(self,t):self.t+=121 if self.case=='recorder_timeout' and hasattr(self,'voice') else t
 def ask(self,text):
  self.asks+=1
  if self.case=='EOF' and self.asks==1:raise RuntimeError('EOF is not authorization')
  if self.case=='final_EOF' and self.asks==2:raise RuntimeError('EOF is not authorization')
 def discard_input(self):self.io.append('drain')
 def command(self,a,p):
  self.io.append(a)
  if a[0]=='ip':return json.dumps([{'dev':'wlo9','prefsrc':'192.168.4.2'}])
  if 'GENERAL.CONNECTION' in a:return 'wheelchair-b-lite'
  if '802-11-wireless.ssid' in a:return 'wheelchair-b-lite'
  if '802-11-wireless.powersave' in a:return '2 (enable)' if self.case=='contradictory_power' else 'disable'
  if a[-1]=='link':return 'Connected to xx\n SSID: wheelchair-b-lite\n'
  return 'Power save: on' if self.case=='powersave_on' else 'Power save: off'
 def start_capture(self,p,interface):
  self.io.append('capture');assert interface=='wlo9';self.capture=Proc(self,'capture')
  (p/'network/traffic.pcap').write_bytes(struct.pack('<IHHIIII',0xa1b2c3d4,2,4,0,0,65535,1));(p/'network/tcpdump.stderr.log').write_text('listening on wlo9\n')
  return self.capture,11002
 def capture_ready(self,p,interface):return self.case!='not_ready'
 def udp_stop(self,p):
  assert 'capture' in self.io;self.io.append('STOP')
  reply={'status':'ACK','authority':'STOPPED','mode':'VOICE','state':'IDLE','active':0,'token':'','session':'a'*32,'request':1}
  if self.case=='wrong_mode':reply['mode']='HAND'
  with (p/'network/traffic.pcap').open('ab') as f:
   f.write(packet({'type':'STOP','session':'a'*32,'request':1}))
   if self.case!='capture_missing_reply':f.write(packet(reply,True))
  x.save(p/'network/udp_stop.json',{'reply':reply})
  return reply
 def start_voice(self,p):self.io.append('voice');self.voice=Proc(self,'voice');return self.voice
 def interrupt_voice(self,proc):
  rows=[json.loads(s) for s in (self.p/'pc/voice_events.jsonl').read_text().splitlines()]
  if self.case=='uncertain':self.interrupt_after_diag=any(e.get('event')=='TRANSPORT_END' and e.get('feedback_clock') for e in rows)
  if self.case!='cleanup_kill':proc.returncode=2
 def interrupt_capture(self,pid):
  self.io.append('capture_cleanup');self.capture.returncode=124
  with (self.p/'network/tcpdump.stderr.log').open('a') as f:f.write('2 packets captured\n0 packets dropped by kernel\n')
  return SimpleNamespace(returncode=0,stdout=b'')
 def close_handles(self):pass
 def anchor(self):return {'utc_ns':1766210000000000000+int(self.t*1e9),'monotonic_before_ns':int(self.t*1e9),'monotonic_after_ns':int(self.t*1e9)}
class LaunchTests(unittest.TestCase):
 def test_passive_budget_override_does_not_change_control_default(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp);(p/'network').mkdir();read,write=os.pipe();os.write(write,b'11002\n');os.close(write)
   proc=SimpleNamespace(pid=11001,stdout=os.fdopen(read,'rb'));h=x.Hardware();h.capture_budget_s=600
   try:
    with patch('subprocess.Popen',return_value=proc) as launch,patch('os.getuid',return_value=1000),patch('pwd.getpwuid',return_value=SimpleNamespace(pw_name='kietnt')):
     h.start_capture(p,'wlo9')
    self.assertIn('600',launch.call_args.args[0]);self.assertEqual(x.BUDGET,120)
    self.assertEqual(json.loads((p/'network/spec.json').read_text())['budget_s'],600)
   finally:h.close_handles()
  h=x.Hardware();h.capture_budget_s=601
  with self.assertRaisesRegex(RuntimeError,'budget'):h.start_capture(Path('/tmp/UNUSED'),'wlo9')
 def test_recorder_retains_authenticated_terminal_session_without_real_sudo(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp);(p/'network').mkdir();read,write=os.pipe()
   os.write(write,b'11002\n');os.close(write)
   proc=SimpleNamespace(pid=11001,stdout=os.fdopen(read,'rb'))
   h=x.Hardware()
   try:
    with patch('subprocess.Popen',return_value=proc) as launch,patch('os.getuid',return_value=1000),patch('pwd.getpwuid',return_value=SimpleNamespace(pw_name='kietnt')):
     owned,pid=h.start_capture(p,'wlo9')
    self.assertIs(owned,proc);self.assertEqual(pid,11002)
    self.assertFalse(launch.call_args.kwargs['start_new_session'])
    self.assertEqual(launch.call_args.kwargs['stdin'],subprocess.DEVNULL)
    self.assertEqual(launch.call_args.args[0][:3],['/usr/bin/sudo','-n','--'])
    self.assertIn('--immediate-mode',launch.call_args.args[0])
   finally:h.close_handles()
 def trial(self,case):
  td=tempfile.TemporaryDirectory();self.addCleanup(td.cleanup);p=Path(td.name)
  for n in ['pc','setup','network']:(p/n).mkdir()
  shutil.copyfile(PREP/'pins.json',p/'pins.json');hw=Fake(p,case)
  # Test the current host helper in a disposable mock session. Never rewrite
  # the actual retained hardware session's historical pin manifest.
  pins=json.loads((p/'pins.json').read_text())
  pins['files']={n:x.sha(R/n) for n in pins['files']};x.save(p/'pins.json',pins)
  # All external execution/socket/real process creation forbidden. sudo-v is mocked.
  with patch('run_voice_feedback_once.subprocess.run',return_value=SimpleNamespace(returncode=0)),patch('subprocess.Popen',side_effect=AssertionError('Real process forbidden')),patch('socket.socket',side_effect=AssertionError('Network forbidden')):
   result=x.run(p,hw)
  return result,p,hw
 def test_exact_normal_profile_disable_capture_before_STOP_intentional124(self):
  code,p,h=self.trial('normal');self.assertEqual(code,0);r=json.loads((p/'result.json').read_text());self.assertEqual(r['observed_START_ACKs'],1);self.assertTrue(r['final_VM_disconnected_operator_attested'])
  rec=json.loads((p/'network/recorder_end.json').read_text());self.assertEqual(rec['actual_exit'],124);self.assertEqual(rec['classification']['termination'],'INTENTIONAL_INTERRUPTION');self.assertTrue(rec['classification']['capture_ok']);self.assertLess(h.io.index('capture'),h.io.index('STOP'));self.assertLess(h.io.index('STOP'),h.io.index('voice'))
 def test_uncertain_preserves_diag_before_stop_and_never_reopens(self):
  code,p,h=self.trial('uncertain');self.assertEqual(code,2);self.assertTrue(h.interrupt_after_diag);self.assertEqual(h.io.count('voice'),1);self.assertEqual(h.io.count('STOP'),1);self.assertTrue((p/'ABORT.json').exists())
  r=json.loads((p/'result.json').read_text());self.assertEqual(r['observed_START_ACKs'],1);self.assertEqual(r['app_actual_exit'],2)
 def test_repeat_guard_blocks_before_any_new_IO(self):
  _,p,h=self.trial('normal');n=len(h.io)
  with self.assertRaisesRegex(RuntimeError,'consumed'):x.run(p,h)
  self.assertEqual(len(h.io),n)
 def test_readonly_setup_failures_do_not_consume_capture_attempt(self):
  for case in ['powersave_on','contradictory_power','EOF']:
   with self.subTest(case=case):
    code,p,h=self.trial(case);self.assertEqual(code,2);self.assertFalse((p/'run.once').exists());self.assertNotIn('capture',h.io);self.assertNotIn('STOP',h.io);self.assertNotIn('voice',h.io)
 def test_capture_or_mode_failure_never_launches_microphone(self):
  for case in ['not_ready','capture_missing_reply','wrong_mode']:
   with self.subTest(case=case):
    code,p,h=self.trial(case);self.assertEqual(code,2);self.assertNotIn('voice',h.io);self.assertTrue((p/'ABORT.json').exists());self.assertEqual(h.io.count('capture_cleanup'),1)
 def test_idle_timeout_stops_promptly_before_START(self):
  code,p,h=self.trial('idle_timeout');self.assertEqual(code,2);r=json.loads((p/'result.json').read_text());self.assertEqual(r['observed_START_ACKs'],0)
 def test_wrong_intent_and_repeated_START_abort_without_retry(self):
  for case in ['wrong_intent','repeat_START']:
   with self.subTest(case=case):
    code,p,h=self.trial(case);self.assertEqual(code,2);self.assertTrue((p/'ABORT.json').exists());self.assertEqual(h.io.count('voice'),1)
 def test_actual_recorder_timeout124_is_not_classified_as_success(self):
  code,p,h=self.trial('recorder_timeout');self.assertEqual(code,2);r=json.loads((p/'network/recorder_end.json').read_text());self.assertEqual(r['actual_exit'],124);self.assertEqual(r['classification']['termination'],'TIMEOUT');self.assertFalse(r['classification']['capture_ok'])
 def test_unexpected_reader_failure_bounds_owned_voice_cleanup(self):
  code,p,h=self.trial('cleanup_kill');self.assertEqual(code,2);self.assertEqual(h.voice.returncode,-9)
  self.assertEqual(json.loads((p/'pc/exit.json').read_text())['actual_exit'],-9)
  self.assertEqual(h.io.count('capture_cleanup'),1)
 def test_final_EOF_never_fabricates_VM_attestation(self):
  code,p,h=self.trial('final_EOF');self.assertEqual(code,2)
  self.assertFalse(json.loads((p/'result.json').read_text())['final_VM_disconnected_operator_attested'])
if __name__=='__main__':unittest.main(verbosity=2)
