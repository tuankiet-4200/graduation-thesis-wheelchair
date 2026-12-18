"""Shared one-open baud handoff and exact retained corrupt RX; no actual port IO."""
from pathlib import Path
from unittest.mock import patch
import json,sys,tempfile,unittest
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import m10_rf5_console_init as c
import m10_rf5_operator as o
P=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/held_source_vmoff_20261218_01'
class Tests(unittest.TestCase):
 def open_fake(self,wrong_initial=False,wrong_final=False):
  import serial,termios
  events=[];holder=[]
  class Port:
   def __init__(self,**kw):self._baudrate=kw['baudrate'];self.dtr=True;self.rts=True;self.is_open=False;holder.append(self);events.append(('construct',kw))
   @property
   def baudrate(self):return self._baudrate
   @baudrate.setter
   def baudrate(self,n):events.append(('baud',n));self._baudrate=n
   def open(self):events.append(('open',self.dtr,self.rts,self.baudrate));self.is_open=True;self._reset_input_buffer()
   def _reset_input_buffer(self):events.append(('FLUSH',))
   def fileno(self):return 42
   def close(self):events.append(('close',));self.is_open=False
   def write(self,data):raise AssertionError('No UART payload during open')
  def attr(fd):
   self.assertEqual(fd,42);baud=holder[0].baudrate
   speed=termios.B9600 if wrong_initial else (termios.B57600 if baud==57600 else termios.B115200)
   return [0,0,termios.CS8|termios.HUPCL,0,speed,speed,[]]
  def validate(port):
   if wrong_final:raise RuntimeError('Final settings mismatch')
   self.assertEqual(port.baudrate,115200);self.assertFalse(port.dtr or port.rts)
   events.append(('settings',115200));return {'MOCK_ONLY':True}
  with patch.object(serial,'Serial',Port),patch.object(termios,'tcgetattr',side_effect=attr),patch.object(termios,'tcsetattr',side_effect=lambda *a:events.append(('termios',))),patch('m10_rf5_serial_rx.serial_settings',side_effect=validate):
   try:return c.open_console('hand'),events
   except RuntimeError:return None,events
 def test_one_open_explicit_baud_edge_no_payload_flush_or_line_pulse(self):
  port,events=self.open_fake();self.assertIsNotNone(port)
  self.assertEqual([e for e in events if e[0]=='open'],[('open',False,False,57600)])
  self.assertEqual([e for e in events if e[0]=='baud'],[('baud',115200)])
  self.assertNotIn(('FLUSH',),events);self.assertNotIn(('close',),events)
  self.assertEqual(port.m10_connection_setup['baud_sequence'],[57600,115200])
  self.assertEqual(port.m10_connection_setup['serial_opens'],1)
 def test_failed_configuration_closes_once_without_retry(self):
  for kw in [dict(wrong_initial=True),dict(wrong_final=True)]:
   with self.subTest(kw=kw):
    port,events=self.open_fake(**kw);self.assertIsNone(port)
    self.assertEqual(sum(e[0]=='open' for e in events),1);self.assertEqual(sum(e[0]=='close' for e in events),1)
 def test_exact_failed_bytes_still_abort_after5s(self):
  rows=o.rows(P/'console/rx.jsonl');start=rows[0]['monotonic_s'];policy=c.ConsoleInitialization(start)
  with self.assertRaisesRegex(RuntimeError,'hand/corrupt_bytes'):
   for row in rows:policy.raw(row['role'],bytes.fromhex(row['hex']),row['monotonic_s'])
  self.assertFalse(policy.locked);self.assertGreater(rows[-1]['monotonic_s']-start,5)
 def test_post_admission_reset_corruption_and_stale_still_fail(self):
  for action in ('raw','reset','stale'):
   p=c.ConsoleInitialization(0)
   for t in (3,3.5,4,4.5,5):p.line('hand','CONTROL_INPUT state=NEUTRAL reason=OK cal=1 need_neutral=0',t)
   self.assertTrue(p.ready_to_request(5));p.actual_ack(5)
   with self.subTest(action=action),self.assertRaises(RuntimeError):
    if action=='raw':p.raw('hand',b'\x8c',5.1)
    elif action=='reset':p.line('hand','rst:0x1 (POWERON_RESET)',5.1)
    else:p.health(7.1)
 def test_offline_label_is_held_source_without_rewriting_original(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);o.save(p/'pins.json',dict(independent_scope='held',standalone_phase='triple'))
   o.review(o.Session(p,o.IO()));v=o.load(p/'offline_review.json')
   self.assertEqual(v['declared_phase'],'held');self.assertEqual(v['capture']['fault'],'NOT PLANNED IN HELD-SOURCE PHASE')
if __name__=='__main__':unittest.main()
