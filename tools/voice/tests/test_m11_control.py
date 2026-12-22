import json
import unittest
from unittest.mock import patch
from voice_control.control import ControlClient,validate_control
from voice_control.pc_protocol import ProtocolError
import test_interactive as b

class ControlTests(unittest.TestCase):
    def response(self,c,request=1,**changes):
        return dict(v=2,kind='B_LITE_CONTROL',session=c.session,request=request,type='QUERY_STATUS',status='ACK',reason='OK',mode='VOICE',state='IDLE',epoch='1'*16,report=5,stationary=True,output_off=True,authority=False,fault=False,hand_released=True,**changes)
    def test_strict_actual_context(self):
        c=ControlClient();r=self.response(c);self.assertIs(validate_control(r,c.session,1),r)
        for key,value in [('session','a'*32),('request',2),('v',1),('stationary',1),('epoch','x'*16)]:
            bad=dict(r);bad[key]=value
            with self.subTest(key=key),self.assertRaises(ProtocolError):validate_control(bad,c.session,1)
    def test_query_no_STOP_no_motion_and_timeout_does_not_retry(self):
        c=ControlClient();sent=[];incoming=[]
        class Sock:
            def send(self,raw):sent.append(json.loads(raw))
            def recv(self,n):
                if incoming:return incoming.pop(0)
                raise BlockingIOError()
            def close(self):pass
        c.sock=Sock();c.poll(100);incoming.append(json.dumps(self.response(c)).encode());self.assertIsNotNone(c.poll(100.01))
        c.poll(100.51);self.assertIsNone(c.poll(100.67));self.assertEqual([r['type'] for r in sent],['QUERY_STATUS','QUERY_STATUS']);c.close()
    def test_mode_boundary_discards_old_audio(self):
        x=b.InteractiveTests();x.setUp();app=x.app
        class Control:
            last=None;last_at=0;pending=None
            def poll(self,now):self.last_at=now;self.last={'mode':'VOICE','epoch':'1'*16};return self.last
            def close(self):pass
        app.control=Control();app.poll();old=x.clock();x.clock.advance(.5);app.control.poll=lambda now:dict(mode='HAND',epoch='1'*16);app.poll()
        app.recognition(dict(sequence=1,text='Forward',started=old+.1,ended=old+.2));self.assertFalse(x.calls)
