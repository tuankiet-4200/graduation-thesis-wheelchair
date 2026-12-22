"""Focused regression for actual session07 and independent phase prerequisites."""
from pathlib import Path
import ast,json,sys,tempfile,unittest
from unittest.mock import patch
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import m10_rf5_console_init as c
import m10_rf5_operator as o
HAND='I (100) gesture: CONTROL_INPUT state=NEUTRAL reason=OK cal=1 need_neutral=0'
E=R/'docs/testing/evidence/M10_RF5/simple_console_20261218'
class Tests(unittest.TestCase):
 def policy(self):
  p=c.ConsoleInitialization(0)
  for t in (4,4.5,5):p.line('hand',HAND,t)
  self.assertTrue(p.ready_to_request(5));return p
 def test_session07_raw_replay_preserves_initial_corruption_and_waits(self):
  root=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261218_07'
  rs=o.rows(root/'console/rx.jsonl');start=rs[0]['monotonic_s'];p=c.ConsoleInitialization(0);buf={'hand':'','bridge':''};bad={'hand':0,'bridge':0}
  for r in rs:
   role=r['role'];t=r['monotonic_s']-start;data=bytes.fromhex(r['hex']);bad[role]+=c.bad_bytes(data);p.raw(role,data,t);buf[role]+=data.decode(errors='replace')
   while '\n' in buf[role]:
    line,buf[role]=buf[role].split('\n',1);p.line(role,line,t)
  self.assertEqual(bad,dict(hand=26,bridge=0));self.assertFalse(p.ready_to_request(t))
  # Synthetic extension is labelled: actual capture ended before five clean seconds.
  for t in (5,5.5,6):p.line('hand',HAND,t)
  self.assertTrue(p.ready_to_request(6));p.actual_ack(6.1);self.assertTrue(p.acknowledged)
  self.assertEqual((root/'console/hand.bin').read_bytes(),b''.join(bytes.fromhex(r['hex']) for r in rs if r['role']=='hand'))
 def test_persistent_or_late_corruption_and_reboots_fail(self):
  for role in ('hand','bridge'):
   p=c.ConsoleInitialization(0)
   with self.assertRaisesRegex(RuntimeError,'after initial5s'):p.raw(role,b'\xff',5.1)
   p=self.policy()
   for line in ['rst:0x1 (POWERON_RESET)','ESP-ROM:esp32','I (10) main_task: Calling app_main()']:
    with self.assertRaisesRegex(RuntimeError,'after initial5s'):p.line(role,line,6)
   with self.assertRaises(RuntimeError):p.raw(role,b'\x00',6)
 def test_no_neutral_stale_neutral_and_hard_deadline(self):
  p=c.ConsoleInitialization(0)
  for t in (1,1.5,2):p.line('hand',HAND,t)
  self.assertFalse(p.ready_to_request(6))
  with self.assertRaisesRegex(RuntimeError,'Bounded30s'):p.ready_to_request(30.01)
  p=self.policy()
  with self.assertRaisesRegex(RuntimeError,'stale'):p.health(7.01)
 def test_fault_reset_and_calibration_cannot_be_admitted(self):
  for line in ['rst:0x8 (TG1WDT_SYS_RESET)','Brownout detector','Guru Meditation','Rebooting']:
   with self.assertRaises(RuntimeError):c.ConsoleInitialization(0).line('hand',line,1)
  p=c.ConsoleInitialization(0)
  for t in (4,4.5,5):p.line('hand',HAND,t)
  p.line('hand',HAND.replace('cal=1','cal=0'),5.1);self.assertFalse(p.ready_to_request(5.2))
  with self.assertRaisesRegex(RuntimeError,'before clean'):p.actual_ack(5.3)
  p=self.policy()
  with self.assertRaisesRegex(RuntimeError,'calibration lost'):p.line('hand',HAND.replace('cal=1','cal=0'),6)
 def test_open_requests_lines_before_open_preserves_input_and_disables_hangup(self):
  # No physical serial FD: constructor, termios and framing probe all mocked.
  import serial,termios,m10_rf5_serial_rx as rx
  events=[]
  class Fake:
   def __init__(self,**kw):self.dtr=True;self.rts=True;self.kw=kw
   def open(self):events.append(('open',self.dtr,self.rts,self.port));self._reset_input_buffer()
   def _reset_input_buffer(self):raise AssertionError('must not flush pending startup bytes')
   def fileno(self):return -1
   def close(self):events.append(('close',))
  flags=[0,0,termios.HUPCL,0,termios.B115200,termios.B115200,[]]
  with patch.object(serial,'Serial',Fake),patch.object(termios,'tcgetattr',return_value=flags),patch.object(termios,'tcsetattr') as set_flags,patch.object(rx,'serial_settings'):
   port=c.open_console('hand');self.assertEqual(events[0],('open',False,False,o.PORTS['hand']));self.assertFalse(set_flags.call_args.args[2][2]&termios.HUPCL);self.assertEqual(port.kw['baudrate'],115200);self.assertTrue(port.kw['exclusive']);self.assertFalse(port.kw['rtscts']);port.close()
 def test_triple_closure_needs_no_fault_marker_and_fault_cannot_fake_triple(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);(p/'pins.json').write_text(json.dumps(dict(standalone_phase='triple')));o.save(p/'preflight.json',{});s=o.Session(p,o.IO())
   with self.assertRaises(o.PrerequisiteNotReady):o.require_order(s,'finish')
   o.save(p/'phase_idle_complete.json',{});o.require_order(s,'finish');self.assertFalse((p/'phase_fault_complete.json').exists())
   s.pins['standalone_phase']='fault'
   with self.assertRaises(o.PrerequisiteNotReady):o.require_order(s,'finish')
   with self.assertRaisesRegex(o.PrerequisiteNotReady,'Connectivity STOP'):o.require_order(s,'fault')
 def test_motion_safety_runtime_and_F01_body_unchanged(self):
  before=ast.parse((E/'before/tools/m10_rf5_operator.py').read_text());after=ast.parse((R/'tools/m10_rf5_operator.py').read_text())
  functions=lambda tree:{n.name:n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
  a,b=functions(before),functions(after)
  for name in ('Session','udp_stop','hand_ack','triple_gate_ready'):self.assertEqual(ast.dump(a[name]),ast.dump(b[name]),name)
  # Only standalone prerequisite changed above the existing wait_admit statement.
  old=a['fault'].body;new=b['fault'].body
  boundary=lambda nodes:next(i for i,n in enumerate(nodes) if 'ONE MONITOR START' in ast.unparse(n))
  self.assertEqual([ast.dump(n) for n in old[boundary(old):]],[ast.dump(n) for n in new[boundary(new):]])
 def test_independent_review_marks_other_phase_not_planned(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);o.save(p/'pins.json',dict(standalone_phase='triple'))
   from contextlib import redirect_stdout
   import io
   with redirect_stdout(io.StringIO()):o.review(o.Session(p,o.IO()))
   result=o.load(p/'offline_review.json');self.assertEqual(result['declared_phase'],'triple');self.assertEqual(result['capture']['fault'],'NOT PLANNED IN TRIPLE PHASE');self.assertIsNone(result['ABORT'])
 def test_console_requires_actual_idle_VOICE_ack_no_cached_readiness(self):
  from contextlib import redirect_stdout
  import io
  for reply,reason in [('', 'No initial actual VOICE ACK'),('outcome=11 selected=4 state=0','Actual requested MODE refused'),('outcome=10 selected=4 state=2','not IDLE')]:
   with self.subTest(reply=reply),tempfile.TemporaryDirectory() as td:
    p=Path(td);(p/'console/requests').mkdir(parents=True);o.save(p/'preflight.json',{});o.save(p/'pins.json',dict(single_console=True))
    class FakeIO:
     now=0
     def usb(self):return {}
     def serial_settings(self,port):return {'MOCK_ONLY':True}
     def sleep(self,n):self.now+=.2
     def serial(self,role):
      owner=self
      class Port:
       pending=b''
       def read(self,n):
        if role=='hand':return (HAND+'\n').encode()
        data=self.pending;self.pending=b'';return data
       def write(self,data):
        if reply:self.pending=('I voice: MODE_RESULT request=1 '+reply+' session=0000000000000010\n').encode()
        return len(data)
       def close(self):pass
      return Port()
    fake=FakeIO();s=o.Session(p,fake)
    with patch.object(o,'verify_local'),patch.object(o.time,'monotonic',side_effect=lambda:fake.now),redirect_stdout(io.StringIO()):
     with self.assertRaisesRegex(o.CampaignAbort,reason):o.console(s)
    self.assertTrue((p/'ABORT.json').exists());self.assertFalse((p/'console/initialization.json').exists());self.assertEqual(len(o.rows(p/'console/tx.jsonl')),1)
if __name__=='__main__':
 result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests));o.save(E/'focused_tests.json',dict(tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),hardware_execution=False));sys.exit(not result.wasSuccessful())
