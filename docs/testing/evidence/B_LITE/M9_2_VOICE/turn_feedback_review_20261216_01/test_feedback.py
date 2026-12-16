"""Focused retained V3 DeviceSession tests with fake socket/clock; no network/devices."""
from pathlib import Path
import copy,json,sys,unittest
from unittest.mock import patch
R=Path('/home/kietnt/Projects/graduation-thesis-wheelchair');V=Path('/home/kietnt/Projects/graduation-thesis-voice')
sys.path.insert(0,str(V/'tools/voice'))
from voice_control.udp_transport import UDPClient,TransportError
P=R/'docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_persistent_v3_20261216_01'
ES=list(map(json.loads,(P/'pc/turns/events.jsonl').read_text().splitlines()));END=next(e for e in ES if e['event']=='TRANSPORT_END');OBS=END['last_response'];TRACE=END['request_trace']
class Clock:
    def __init__(self):self.now=24541.698237404 # synthetic receipt inside evidenced interval; NOT a recovered timestamp
    def __call__(self):return self.now
class Socket:
    def __init__(self):self.queue=[];self.sent=[]
    def setblocking(self,x):pass
    def recv(self,n):
        if not self.queue:raise BlockingIOError()
        return json.dumps(self.queue.pop(0)).encode()
    def send(self,b):self.sent.append(json.loads(b));return len(b)
    def close(self):pass
class Tests(unittest.TestCase):
    def setUp(self):
        self.clock=Clock();self.mock_time=patch('voice_control.device_session.time.monotonic',self.clock);self.mock_time.start();self.addCleanup(self.mock_time.stop)
        self.c=UDPClient('192.168.4.1',8765,.15,'B_LITE_DEVICE');self.s=Socket();self.c.socket=self.s
        self.c.session=OBS['session'];self.c.token=OBS['token'];self.c.active=2;self.c.request=5;self.c.state='ACTIVE'
        self.c.request_trace=copy.deepcopy(TRACE);d=self.c.device;d.epoch=OBS['epoch'];d.arm_sent=TRACE[0]['send_monotonic_s'];d.arm_received=TRACE[0]['receive_monotonic_s'];d.report=218501;d.health_received=TRACE[1]['receive_monotonic_s'];d.last_server_elapsed=21;d.last_elapsed=0
        d.recent={t['request']:t for t in self.c.request_trace if t['type']!='ARM'};d.due=self.clock()+1
    def observation(self):
        self.s.queue.append(copy.deepcopy(OBS));return self.c.pump_keep(False)
    def test_advancing_feedback_on_START_updates_health_but_not_first_reply_trace(self):
        old=self.c.request_trace[1]['receive_monotonic_s'];self.observation()
        self.assertEqual(self.c.device.health_received,self.clock());self.assertEqual(self.c.device.report,218512)
        self.assertEqual(self.c.request_trace[1]['receive_monotonic_s'],old)
        self.assertTrue(all(t['receive_monotonic_s'] is None for t in self.c.request_trace if t['type']=='KEEP'))
    def test_exact_148ms_guard_remains_fail_closed_no_heartbeat(self):
        self.observation();h=self.c.device.health_received;self.clock.now=h+.147999;self.c.pump_keep(False);self.assertEqual(self.c.state,'ACTIVE')
        self.clock.now=h+.148001
        with self.assertRaisesRegex(TransportError,'central feedback silence'):self.c.pump_keep()
        self.assertEqual(self.c.state,'UNCERTAIN');self.assertEqual(self.c.active,0);self.assertEqual(self.c.token,'');self.assertEqual([x['type'] for x in self.s.sent],['STOP'])
        self.assertEqual(self.c.pump_keep(),[]);self.assertEqual(len(self.s.sent),1)
    def test_admitted_feedback_continuity_prevents_silence_without_timeout_change(self):
        self.observation()
        for i in range(1,4):
            self.clock.now+=.05;r=copy.deepcopy(OBS);r.update(request=3,report=218512+i*40,elapsed=31+i*40);self.s.queue.append(r);self.c.pump_keep(False)
        self.assertEqual(self.c.state,'ACTIVE');self.assertEqual(self.c.device.health_received,self.clock())
    def test_duplicate_report_is_received_but_not_freshness_renewal(self):
        self.observation();h=self.c.device.health_received;self.clock.now+=.1;self.observation();self.assertEqual(self.c.device.health_received,h)
    def test_wrong_session_silently_filtered(self):
        h=self.c.device.health_received;r=copy.deepcopy(OBS);r['session']='1'*32;self.s.queue.append(r);self.c.pump_keep(False);self.assertEqual(self.c.device.health_received,h)
    def test_untracked_request_filtered_but_actual_ids_2_to_5_all_present(self):
        self.assertEqual(set(self.c.device.recent),{2,3,4,5})
        h=self.c.device.health_received;r=copy.deepcopy(OBS);r['request']=999;self.s.queue.append(r);self.c.pump_keep(False);self.assertEqual(self.c.device.health_received,h)
    def test_context_mismatch_has_different_failure_reason(self):
        r=copy.deepcopy(OBS);r['token']='2'*32;self.s.queue.append(r)
        with self.assertRaisesRegex(TransportError,'feedback context changed'):self.c.pump_keep(False)
    def test_300ms_source_age_rejection_cannot_occur_in_evidenced_window(self):
        # Most conservative legal elapsed=0, evaluated no later than UNCERTAIN event.
        max_age=END['at_monotonic_s']-(TRACE[0]['send_monotonic_s']-.002)
        self.assertLess(max_age,.300)
if __name__=='__main__':unittest.main()
