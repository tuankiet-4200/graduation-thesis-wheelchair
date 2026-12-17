"""Focused host checks: real PC STOP supports HAND; RF-only scope excludes UDP.
All transport IO is an in-memory socket double. No real socket or hardware access.
"""
from pathlib import Path
from unittest.mock import patch
import json,sys,tempfile,unittest
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'));sys.path.insert(0,str(R/'tools/voice'))
import m10_rf5_operator as o
from voice_control.udp_transport import UDPClient,TransportError
from voice_control.pc_protocol import encode_response
E=R/'docs/testing/evidence/M10_TRIPLE_CLICK/rf_only_voice_20261218_01'
P=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_to_voice_20261218_01/triple'
class FakeSocket:
 def __init__(self,mode,timeout=False):self.mode=mode;self.timeout=timeout;self.sent=[]
 def send(self,data):self.sent.append(json.loads(data));return len(data)
 def settimeout(self,n):self.deadline=n
 def recv(self,n):
  if self.timeout:raise TimeoutError('timed out')
  request=self.sent[-1]
  return encode_response(dict(v=2,kind='B_LITE_DEVICE',bridge='RECEIVED',session=request['session'],request=request['request'],source='VOICE',status='ACK',authority='STOPPED',reason='OK',mode=self.mode,state='IDLE',active=0,token='',epoch='1'*16,elapsed=0,report=100),'B_LITE_DEVICE')
class Tests(unittest.TestCase):
 def test_actual_attempt_sent_direct_STOP_no_ARM_and_timed_out(self):
  lines=(P/'pc/udp_stop/console.log').read_text().splitlines();raw=json.loads(next(line for line in lines if line.startswith('{')))
  self.assertEqual([r['type'] for r in raw['request_trace']],['STOP']);self.assertIsNone(raw['request_trace'][0]['receive_monotonic_s']);self.assertEqual(raw['transport_state'],'UNCERTAIN');self.assertEqual(o.load(P/'pc/udp_stop/exit.json')['actual_exit'],2)
 def test_unchanged_device_client_accepts_hand_or_voice_STOP_without_open(self):
  for mode in ['HAND','VOICE']:
   with self.subTest(mode=mode):
    client=UDPClient('192.168.4.1',profile='B_LITE_DEVICE');sock=FakeSocket(mode);client.socket=sock
    with patch.object(client,'open',side_effect=AssertionError('must not ARM')):reply=client.stop()
    self.assertEqual(reply['mode'],mode);self.assertEqual(client.state,'STOPPED');self.assertEqual([x['type'] for x in sock.sent],['STOP'])
 def test_timeout_stays_uncertain_no_fake_success_or_retry(self):
  client=UDPClient('192.168.4.1',profile='B_LITE_DEVICE');sock=FakeSocket('HAND',True);client.socket=sock
  with self.assertRaises(TransportError):client.stop()
  self.assertEqual(client.state,'UNCERTAIN');self.assertEqual(len(sock.sent),1);self.assertIsNone(client.request_trace[0]['receive_monotonic_s'])
 def test_RF_only_rejects_udp_voice_fault_before_consuming_markers(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);o.save(p/'pins.json',dict(rf_only=True));s=o.Session(p,o.IO())
   for action in ['udp-stop','check-c1','pc-idle','fault','capture-fault']:
    with self.subTest(action=action),self.assertRaisesRegex(o.CampaignAbort,'RF-only'):o.require_order(s,action)
   self.assertFalse(list(p.glob('*.once')));self.assertFalse((p/'ABORT.json').exists())
if __name__=='__main__':
 result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests));o.save(E/'focused_tests.json',dict(tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),hardware_execution=False,transport_socket='in-memory only'));sys.exit(not result.wasSuccessful())
