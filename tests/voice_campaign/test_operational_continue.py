"""Exact retained-firmware continuation; mocked USB/UART/SWD/network/mic only."""
import contextlib
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'tools'),str(R/'tools/voice'),str(Path(__file__).parent)]
import run_voice_operational_continue as c
from test_active_first_stop import Fake as Old,Port as OldPort,trace_wire
from test_feedback_once import Proc as OldProc


class Proc(OldProc):
    def poll(self):
        if self.kind!='voice':return super().poll()
        if self.returncode is None:
            for when,event in self.hw.events[self.i:]:
                if self.hw.t-self.began<when:break
                with (self.hw.p/'pc/voice_events.jsonl').open('a') as f:f.write(json.dumps(dict(at_monotonic_s=self.hw.t,**event))+'\n')
                self.i+=1
            if self.hw.t-self.began>=1.4:self.returncode=0
        return self.returncode


class Port(OldPort):
    def __init__(self,h):
        super().__init__(h);self.data=[b'B_LITE_BRIDGE wire3 boot='+h.boot.encode()+b'\nBT_READY export=1 version=42540101 words=114\n']
    def write(self,raw):
        if raw==b'\nmode voice\n':
            self.tx.append(raw);self.hw.selected=4;self.hw.epoch+=1
            epoch=self.hw.epoch+(1 if self.hw.case=='wrong_epoch' else 0)
            self.data.append(('MODE_RESULT request=7 outcome=10 selected=4 state=0 session=%016x\n'%epoch).encode());return len(raw)
        return super().write(raw)
    def read(self,n):
        if self.data:return self.data.pop(0)
        if self.hw.case=='captured_old' and not hasattr(self.hw,'voice') and not self.used:
            self.used=True;return trace_wire(1,0)
        if hasattr(self.hw,'voice') and not self.used and self.hw.t-self.hw.voice.began>=1.05 and self.hw.case!='missing_trace':
            self.used=True
            if self.hw.case=='reset':return b'rst:0x3 (SW_RESET)\n'
            return trace_wire(1 if self.hw.case=='rf_expiry' else 7,4)
        return b''


class RAM:
    def __init__(self,h):self.h=h
    def privileges(self):self.h.io.append('sudo')
    def network(self,p):
        assert self.h.port is not None
        assert (self.h.p/'stm/post_open_1/sample.json').exists()
        self.h.io.append('fresh_network');self.h.t+=1.6
        if self.h.case=='network':raise RuntimeError('Network not ready')
        return 'wlo9'
    def sample(self,p,name,m,layout):
        out=p/name;out.mkdir();self.h.t+=.03
        s={n:0 for _,n in layout['snapshot']['fields']}
        s.update(profile=2,initialized=1,output_inhibited=1,icr_state=1 if self.h.selected==1 else 0,tick=int(self.h.t*1000),session_lo=self.h.epoch,rx_bytes=int(self.h.t*1000),starts=int(self.h.accepted),icr_starts=int(self.h.accepted))
        if self.h.case=='output' and name=='powered_idle':s['stby']=1
        sample={'snapshot':s,'diagnostic':{'mode':self.h.selected,'status_done':int(self.h.t*100)}}
        c.b.save(out/'sample.json',sample);return sample


class Fake(c.Hardware):
    now=Old.now;sleep=Old.sleep;discard_input=Old.discard_input
    capture_ready=Old.capture_ready;udp_stop=Old.udp_stop
    interrupt_voice=Old.interrupt_voice;interrupt_capture=Old.interrupt_capture;anchor=Old.anchor
    def __init__(self,p,case):
        super().__init__(p);old=Old(p)
        self.t=old.t;self.case=case;self.io=[]
        self.events=list(zip((.02,.50,.65,.90,1.10,1.20),(e for _,e in old.events)))
        self.selected=4 if case in ('already_voice','captured_old') else 1;self.epoch=23
        self.boot='d6eca5f8c20cf602' if case in ('reuse','captured_old') else '0000000000000021'
        self.asks=0;self.capture_process=None
    def poll(self):self.t+=.01;super().poll()
    def start_capture(self,p,interface):
        result=Old.start_capture(self,p,interface);self.capture_process=result[0];return result
    def released_proof(self,name):
        sample=self.sample(name)
        return sample,{'accepted':int(self.t*1000),'seq':int(self.t*1000),'packet_bridge_hi':0,'packet_bridge_lo':33},self.case!='stale_proof' and self.selected==1
    def current_network(self):
        self.io.append('inspect_after_open');assert self.port is not None
        return {'status':'PASS','interface':'wlo9'}
    def network_path_ready(self,p):
        self.io.append('ping');assert 'fresh_network' in self.io
        if self.case=='ping':raise RuntimeError('IP path not ready')
    def command(self,argv,p):
        # Actual read-only network preflight commands, fake supported outputs.
        from test_feedback_once import Fake as Network
        return Network.command(self,argv,p)
    def start_voice(self,p):
        self.io.append('voice');self.voice=Proc(self,'voice');self.voice.stdin=io.StringIO()
        if self.case=='worker_before_power':
            self.events.insert(1,(.061,{'event':'ASR_TIMEOUT'}))
        return self.voice
    def forward_input(self):pass
    def ask(self,text):
        self.asks+=1;self.io.append('ask:'+str(self.asks))
        if self.awaiting_power:
            self.live_gate_guard()
            if self.case=='deny_power':raise RuntimeError('Operator ABORT')
        if self.asks==2:
            assert (self.p/'network/connectivity_capture.json').exists()
            assert self.power_ready is False
        if self.asks==3:assert (self.p/'VM_connection_approval.json').exists()


class Tests(unittest.TestCase):
    def trial(self,case='normal'):
        td=tempfile.TemporaryDirectory();self.addCleanup(td.cleanup);p=Path(td.name)
        for n in ('pc','setup','network','console','stm'):(p/n).mkdir()
        pins=json.loads((c.SESSION/'pins.json').read_text());pins['files']={n:c.b.sha(R/n) for n in pins['files']};c.b.save(p/'pins.json',pins)
        h=Fake(p,case);port=Port(h)
        def opener(role):self.assertEqual(role,'bridge');h.io.append('serial_open');return port
        with contextlib.redirect_stdout(io.StringIO()),patch.object(c.active,'open_console',side_effect=opener),patch.object(c.active,'serial_settings',return_value={}),patch.object(c.ram,'Hardware',return_value=RAM(h)),patch.object(c.ram.deploy.dep.Hardware,'preflight',return_value={}),patch.object(c.b.Hardware,'close_handles',return_value=None),patch.object(c.active.time,'sleep',return_value=None),patch('subprocess.run',return_value=SimpleNamespace(returncode=0)),patch('subprocess.Popen',side_effect=AssertionError('Real processes forbidden')),patch('socket.socket',side_effect=AssertionError('Real socket forbidden')),patch.object(c.deployed.recovery,'run',side_effect=AssertionError('Deployment forbidden')):
            code=c.run(p,h)
        return code,p,h,port
    def test_exact_continue_sequence_and_one_manual_movement(self):
        code,p,h,port=self.trial();self.assertEqual(code,0)
        self.assertEqual(port.tx,[b'\nmode voice\n'])
        order=['serial_open','inspect_after_open','fresh_network','ping','capture','STOP','voice','ask:2','ask:3']
        positions=[h.io.index(n) for n in order];self.assertEqual(positions,sorted(positions))
        self.assertTrue((p/'VM_connection_approval.json').exists());self.assertTrue((p/'ending_output_off.json').exists())
        self.assertEqual(json.loads((p/'result.json').read_text())['observed_START_ACKs'],1)
        before=list(h.io)
        with self.assertRaisesRegex(RuntimeError,'consumed'):c.run(p,h)
        self.assertEqual(before,h.io)
    def test_same_boot_receipt_reused_without_rearm(self):
        code,p,h,port=self.trial('reuse');self.assertEqual(code,0)
        self.assertEqual(port.tx,[b'\nmode voice\n'])
        self.assertIn('FROZEN_STATE_NOT_EXPOSED',json.loads((p/'console/trace_state.json').read_text())['state'])
    def test_already_VOICE_needs_no_HAND_selection_or_HAND_proof(self):
        code,p,h,port=self.trial('already_voice');self.assertEqual(code,0)
        self.assertEqual(port.tx,[b'\nmode voice\n'])
    def test_historical_trace_is_preserved_without_being_called_current_cause(self):
        code,p,h,port=self.trial('captured_old');self.assertEqual(code,0)
        self.assertEqual(port.tx,[b'\nmode voice\n'])
        self.assertTrue(json.loads((p/'console/trace_coverage.json').read_text())['historical_before_admission'])
    def test_readiness_failure_blocks_mic_and_power(self):
        for case in ('network','ping','stale_proof','wrong_epoch','not_ready','capture_missing_reply'):
            with self.subTest(case=case):
                code,p,h,port=self.trial(case);self.assertEqual(code,2)
                self.assertNotIn('voice',h.io);self.assertFalse(h.power_approved)
                self.assertFalse((p/'VM_connection_approval.json').exists());self.assertTrue((p/'ABORT.json').exists())
    def test_power_denial_or_output_failure_does_not_authorize_START(self):
        for case in ('deny_power','output','worker_before_power'):
            with self.subTest(case=case):
                code,p,h,_=self.trial(case);self.assertEqual(code,2)
                self.assertFalse(h.power_ready)
                self.assertFalse((p/'setup/manual_input.jsonl').exists())
    def test_runtime_RF_and_reset_failure_preserved_without_retry(self):
        for case in ('rf_expiry','reset'):
            with self.subTest(case=case):
                code,p,h,_=self.trial(case);self.assertEqual(code,2)
                self.assertTrue((p/'ABORT.json').exists());self.assertEqual(h.io.count('voice'),1)
    def test_missing_trace_has_explicit_diagnostic_limit_not_fabricated_record(self):
        code,p,h,_=self.trial('missing_trace');self.assertEqual(code,0)
        self.assertFalse((p/'console/first_incident.json').exists())
        self.assertIn('NO_COMPLETE_EXPORT',json.loads((p/'console/trace_coverage.json').read_text())['coverage'])
    def test_actual_power_prompt_EOF_and_timeout_never_approve(self):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            h=c.Hardware(Path(tmp));h.awaiting_power=True
            with patch.object(h,'live_gate_guard'),patch.object(c.b,'selectors_wait',return_value=True),patch.object(sys,'stdin',io.StringIO('')),self.assertRaisesRegex(RuntimeError,'EOF'):
                h.ask('power permission')
            with patch.object(h,'live_gate_guard'),patch.object(h,'now',side_effect=[0,121]),self.assertRaisesRegex(RuntimeError,'expired'):
                h.ask('power permission')
            self.assertFalse(h.power_approved)
    def test_actual_power_prompt_typo_corrected_but_STOP_remains_restrictive(self):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            h=c.Hardware(Path(tmp));h.awaiting_power=True;h.voice=SimpleNamespace(stdin=io.StringIO())
            with patch.object(h,'live_gate_guard'),patch.object(c.b,'selectors_wait',return_value=True),patch.object(sys,'stdin',io.StringIO('/confirm 1\n\n')):
                h.ask('power permission')
            self.assertEqual(h.voice.stdin.getvalue(),'');self.assertFalse(h.confirm_forwarded)
            with patch.object(h,'live_gate_guard'),patch.object(c.b,'selectors_wait',return_value=True),patch.object(sys,'stdin',io.StringIO('/stop\n')),self.assertRaisesRegex(RuntimeError,'Operator STOP'):
                h.ask('power permission')
            self.assertEqual(h.voice.stdin.getvalue(),'/stop\n')


if __name__=='__main__':unittest.main(verbosity=2)
