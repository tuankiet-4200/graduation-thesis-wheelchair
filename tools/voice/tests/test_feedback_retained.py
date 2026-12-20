"""Replay retained admitted feedback, never invent missing raw datagrams."""
import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from voice_control.udp_transport import UDPClient, TransportError

R=Path(__file__).resolve().parents[3]
REVIEW=R/'docs/testing/evidence/M10_SYSTEM/voice_active_feedback_review_20261220_02/review.json'


class FakeSocket:
    def __init__(self):self.inbox=[];self.sent=[]
    def setblocking(self,v):pass
    def recv(self,n):
        if not self.inbox:raise BlockingIOError()
        return json.dumps(self.inbox.pop(0)).encode()
    def send(self,raw):self.sent.append(json.loads(raw));return len(raw)


class RetainedFeedbackTests(unittest.TestCase):
    def setup_case(self,episode):
        self.now=episode['feedback_clock']['last_accepted_monotonic_s']
        p=patch('voice_control.device_session.time.monotonic',lambda:self.now)
        p.start();self.addCleanup(p.stop)
        p=patch('socket.socket',side_effect=AssertionError('No network'))
        p.start();self.addCleanup(p.stop)
        r=copy.deepcopy(episode['last_response']);c=UDPClient(profile='B_LITE_DEVICE')
        c.socket=FakeSocket();c.session=r['session'];c.token=r['token'];c.active=r['active'];c.state='ACTIVE'
        c.request=max(x['request'] for x in episode['request_trace'])
        d=c.device;d.epoch=r['epoch'];d.arm_sent=episode['ARM']['send_monotonic_s'];d.arm_received=episode['ARM']['receive_monotonic_s']
        d.recent={t['request']:copy.deepcopy(t) for t in episode['request_trace'][-8:]};d.due=self.now+1
        self.assertTrue(d.feedback(r,self.now))
        return c,r

    def episodes(self):return json.loads(REVIEW.read_text())['episodes']

    def test_all_seven_actual_H_T_failures_reproduce_with_unchanged_148ms_guard(self):
        for e in self.episodes():
            if e['outcome']!='UNCERTAIN':continue
            with self.subTest(directory=e['directory'],intent=e['intent']):
                c,r=self.setup_case(e);h=c.device.health_received
                self.now=e['feedback_clock']['last_check_monotonic_s']
                with self.assertRaisesRegex(TransportError,'central feedback silence'):c.pump_keep()
                self.assertEqual(c.device.health_received,h)
                self.assertEqual([x['type'] for x in c.socket.sent],['STOP'])
                self.assertEqual(c.state,'UNCERTAIN');self.assertEqual(c.active,0);self.assertEqual(c.token,'')
                self.assertEqual(c.pump_keep(),[])

    def test_same_request_id_advancing_report_refreshes_health_but_preserves_first_RTT(self):
        e=next(e for e in self.episodes() if e['outcome']=='UNCERTAIN')
        c,r=self.setup_case(e);entry=c.device.recent[r['request']];first=entry['receive_monotonic_s']
        self.now+=.040;r.update(report=r['report']+40,elapsed=r['elapsed']+40)
        c.socket.inbox.append(r);c.pump_keep(False)
        self.assertEqual(c.device.health_received,self.now)
        self.assertEqual(entry['receive_monotonic_s'],first)
        self.assertEqual(c.device.feedback_diagnostics['accepted'],2)

    def test_duplicate_unknown_session_request_and_old_age_do_not_renew(self):
        e=next(e for e in self.episodes() if e['outcome']=='UNCERTAIN')
        c,r=self.setup_case(e);h=c.device.health_received;self.now+=.010
        c.socket.inbox.extend([r,{**r,'session':'1'*32},{**r,'request':999}]);c.pump_keep(False)
        self.assertEqual(c.device.health_received,h)
        diag=c.device.feedback_diagnostics
        self.assertEqual([diag[k] for k in ['nonadvancing_report','wrong_session_or_source','unknown_request']],[1,1,1])
        self.now=c.device.arm_sent+.400
        self.assertFalse(c.device.feedback({**r,'report':r['report']+1,'elapsed':0},self.now))
        self.assertEqual(c.device.health_received,h);self.assertEqual(diag['age_expired'],1)

    def test_wrong_token_or_epoch_remains_immediate_fail_closed(self):
        e=next(e for e in self.episodes() if e['outcome']=='UNCERTAIN')
        for field,value in [('token','1'*32),('epoch','1'*16)]:
            c,r=self.setup_case(e);c.socket.inbox.append({**r,field:value})
            with self.assertRaisesRegex(TransportError,'feedback context changed'):c.pump_keep(False)
            self.assertEqual(c.device.feedback_diagnostics['context_mismatch'],1)
            self.assertEqual(c.state,'UNCERTAIN');self.assertEqual(c.active,0)


if __name__=='__main__':unittest.main(verbosity=2)
