"""Persistent UI + unchanged production UDPv2 + actual STM32 UART platform.
Audio results injected, network/peripherals virtual; no microphone/device access.
"""
import sys
import unittest
from unittest.mock import patch
from test_voice_session import Network
from voice_control.interactive import Interactive
from voice_control.udp_transport import UDPClient
from types import SimpleNamespace
import threading

class Signals:
    def __init__(self):
        self.stop_serial=SimpleNamespace(value=0);self.voice_since=SimpleNamespace(value=0.)
        self.enabled=threading.Event();self.enabled.set()
    def stop(self):self.stop_serial.value+=1

class InteractivePlatformTests(unittest.TestCase):
    def setUp(self):
        self.n=Network();self.addCleanup(self.n.directory.cleanup)
        self.patch=patch('voice_control.udp_transport.time.monotonic',self.n.clock);self.patch.start();self.addCleanup(self.patch.stop)
        self.workers=SimpleNamespace(signals=Signals(),good=True)
        self.workers.healthy=lambda now:self.workers.good
        self.clients=[];self.logs=[];self.sequence=0
        def factory():
            c=UDPClient(profile='B_LITE_DEVICE');c.socket=self.n;self.clients.append(c);return c
        self.app=Interactive(self.workers,factory,self.logs.append,self.n.clock)
    def speech(self,text='forward'):
        started=self.n.clock();self.n.advance(.4);self.sequence+=1
        self.app.recognition(dict(sequence=self.sequence,started=started,ended=self.n.clock(),text=text))
    def confirm(self):self.app.key(f'/confirm {self.app.session.pending_id}',self.n.clock())
    def drive(self,seconds):
        end=self.n.real+seconds
        while self.n.real<end:
            self.n.advance(.001);self.app.poll()
    def test_measured_RTT_and_slow_ASR_no_block_of_regular_KEEP(self):
        self.speech();self.confirm();self.assertTrue(self.app.client.active)
        self.n.down=.113  # delayed observations, no blocking ASR in owner
        self.drive(.6)
        sends=[t for t,r in self.n.sent if r['type']=='KEEP']
        self.assertGreater(len(sends),10)
        self.assertTrue(all(.049<=b-a<=.052 for a,b in zip(sends,sends[1:])))
        self.assertEqual(self.n.lib.vs_starts(),1);self.assertFalse(self.n.lib.vs_fault())
        self.workers.signals.stop();self.app.poll();self.n.advance(.2)
        self.assertFalse(self.n.lib.vs_authorized())
    def test_STOP_during_actual_ARM_never_transmits_START(self):
        self.speech();self.n.later(.02,self.workers.signals.stop);self.confirm()
        self.assertNotIn('START',[r['type'] for _,r in self.n.sent]);self.assertEqual(self.n.lib.vs_starts(),0)
    def test_STOP_during_actual_START_ACK_wait_no_KEEP_replay(self):
        self.speech();self.n.later(.16,self.workers.signals.stop);self.confirm();self.app.poll();self.n.advance(.3)
        types=[r['type'] for _,r in self.n.sent]
        self.assertEqual(types.count('START'),1);self.assertNotIn('KEEP',types)
        self.assertFalse(self.n.lib.vs_authorized())
    def test_failure_during_ACTIVE_no_further_KEEP_and_central_stop(self):
        self.speech();self.confirm();self.drive(.1);self.workers.good=False;self.app.poll()
        count=sum(r['type']=='KEEP' for _,r in self.n.sent);self.drive(.5)
        self.assertEqual(sum(r['type']=='KEEP' for _,r in self.n.sent),count)
        self.assertFalse(self.n.lib.vs_authorized());self.assertTrue(self.app.failed)
    def test_explicit_STOP_and_repeated_fresh_intent_without_reset(self):
        self.speech();self.confirm();self.drive(.6)
        self.workers.signals.stop();self.app.poll();self.drive(.4)
        self.assertIsNone(self.app.client);self.assertFalse(self.n.lib.vs_fault())
        self.speech('backward');self.confirm();self.drive(.1)
        self.assertEqual(self.n.lib.vs_starts(),2);self.assertEqual(self.n.lib.vs_command(),2)
        self.workers.signals.stop();self.app.poll();self.n.advance(.2)
        self.assertFalse(self.n.lib.vs_authorized())
    def test_approved_four_second_limit_stops_and_requires_fresh_action(self):
        self.speech();self.confirm();self.drive(4.4)
        self.assertIsNone(self.app.client);self.assertFalse(self.n.lib.vs_authorized());self.assertEqual(self.n.lib.vs_starts(),1)
        self.assertFalse(self.app.blocked);self.assertFalse(self.n.lib.vs_fault())
        self.speech('backward');self.confirm();self.drive(.1)
        self.assertEqual(self.n.lib.vs_starts(),2);self.assertEqual(self.n.lib.vs_command(),2)
        self.workers.signals.stop();self.app.poll();self.n.advance(.2)
        self.assertFalse(self.n.lib.vs_authorized())

if __name__=='__main__':unittest.main()
