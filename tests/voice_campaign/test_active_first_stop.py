"""Exact diagnostic adapter/supervisor with fake console, RAM, mic and network."""
import contextlib
import io
import json
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'tools'),str(R/'tools/voice')]
import run_voice_active_first_stop as diag
from test_feedback_once import Fake as Legacy


def trace_wire(reason,phase):
    names=diag.schema()['fields'];v={n:0 for n in names}
    v.update(version=0x42540101,reason=reason,detail=3 if reason==1 else 0,voice_mode=4,voice_phase=phase,voice_bound=int(phase==4),voice_source_valid=int(phase==4),tx_attempted=1,tx_ok=1)
    raw=struct.pack('<'+'I'*len(names),*(v[n] for n in names));h=2166136261
    for b in raw:h=((h^b)*16777619)&0xffffffff
    lines=[f'BT_BEGIN version=42540101 words={len(names)} hash={h:08x}']
    for i in range(0,len(names),8):lines.append('BT_DATA '+str(i)+' '+' '.join(f'{v[n]:08x}' for n in names[i:i+8]))
    lines.append(f'BT_END hash={h:08x}')
    return ('\n'.join(lines)+'\n').encode()


class Port:
    m10_connection_setup={'MOCK_ONLY':True,'serial_opens':1,'baud_sequence':[57600,115200]}
    def __init__(self,hw):self.hw=hw;self.data=[b'partial startup line'];self.used=False;self.tx=[]
    def write(self,raw):
        self.tx.append(raw)
        if raw==b'\ntrace arm\n':self.data.append(b'\nBT_ARM result='+ (b'0' if self.hw.case=='arm_rejected' else b'1')+(b' at=1000\n' if self.hw.case=='arm_reboot' else b' at=2000000\n'))
        elif raw==b'\nmode voice\n':
            self.hw.selected=4;self.data.append(b'MODE_RESULT request=1 outcome=10 selected='+ (b'1' if self.hw.case=='wrong_mode' else b'4')+b' state=0\n')
            if self.hw.case=='early_event':self.data.append(trace_wire(1,0))
        else:raise AssertionError('Unexpected hardware command')
        return len(raw)
    def read(self,n):
        if self.data:return self.data.pop(0)
        if hasattr(self.hw,'voice') and not self.used:
            elapsed=self.hw.t-self.hw.voice.began
            early=self.hw.case in ('rf_expiry','hand_STOP','UART_line')
            if elapsed >= (.16 if early else .28) and self.hw.case!='missing_trace':
                self.used=True
                if self.hw.case=='reset':return b'rst:0x3 (SW_RESET)\n'
                return trace_wire({'rf_expiry':1,'hand_STOP':6,'UART_line':5}.get(self.hw.case,7),4 if early else 0)
        return b''
    def flush(self):pass
    def close(self):self.hw.io.append('serial_close')


class RAM:
    def __init__(self,hw):self.hw=hw
    def privileges(self):pass
    def network(self,p):return 'wlo9'
    def sample(self,p,name,m,b):
        out=p/name;out.mkdir();self.hw.t+=.03
        s={n:0 for _,n in b['snapshot']['fields']}
        s.update(profile=2,initialized=1,output_inhibited=1,icr_state=1 if self.hw.selected==1 else 0,tick=int(self.hw.t*1000),session_lo=23 if self.hw.selected==1 else 24,starts=int(self.hw.accepted),icr_starts=int(self.hw.accepted))
        sample=dict(snapshot=s,diagnostic=dict(mode=self.hw.selected,status_done=int(self.hw.t*100)))
        diag.base.save(out/'sample.json',sample);return sample


class Fake(diag.Hardware):
    def __init__(self,p,case='normal'):
        super().__init__(p);old=Legacy(p,'normal');self.t=old.t;self.case=case;self.io=[];self.asks=0;self.events=old.events;self.selected=1
    now=Legacy.now
    ask=Legacy.ask
    discard_input=Legacy.discard_input
    start_capture=Legacy.start_capture
    capture_ready=Legacy.capture_ready
    udp_stop=Legacy.udp_stop
    start_voice=Legacy.start_voice
    interrupt_voice=Legacy.interrupt_voice
    interrupt_capture=Legacy.interrupt_capture
    anchor=Legacy.anchor
    def forward_input(self):pass
    def current_network(self):return {'status':'BLOCKED','MOCK_ONLY':True}
    def network_path_ready(self,p):self.io.append('network_path_ready')
    def released_proof(self,name):
        sample=self.sample(name);s=sample['snapshot']
        return sample,dict(accepted=int(self.t*1000),seq=int(self.t*1000),packet_bridge_hi=0,packet_bridge_lo=33),True
    def sleep(self,t):self.t+=t;self.poll()
    def poll(self):self.t+=.01;super().poll()


class Tests(unittest.TestCase):
    def trial(self,case):
        td=tempfile.TemporaryDirectory();self.addCleanup(td.cleanup);p=Path(td.name)
        for n in ('pc','setup','network','console','stm'):(p/n).mkdir()
        shutil.copyfile(diag.SESSION/'pins.json',p/'pins.json');hw=Fake(p,case);port=Port(hw)
        # The preserved real session stays immutable; mock copy pins the exact
        # corrected adapter under test instead of rewriting historical receipts.
        pins=json.loads((p/'pins.json').read_text());pins['files']={n:diag.base.sha(R/n) for n in pins['files']};diag.base.save(p/'pins.json',pins)
        def opener(role):self.assertEqual(role,'bridge');hw.io.append('serial_open');return port
        # No real process, socket, serial or SWD access; retained identity checks
        # themselves are file-only and run against actual preserved receipts.
        with contextlib.redirect_stdout(io.StringIO()),patch.object(diag,'open_console',side_effect=opener),patch.object(diag,'serial_settings',return_value={'MOCK_ONLY':True}),patch.object(diag.ram,'Hardware',return_value=RAM(hw)),patch.object(diag.ram.deploy.dep.Hardware,'preflight',return_value={'MOCK_ONLY':True}),patch.object(diag.base.Hardware,'close_handles',return_value=None),patch.object(diag.time,'sleep',return_value=None),patch('socket.socket',side_effect=AssertionError('Real network forbidden')),patch('subprocess.Popen',side_effect=AssertionError('Real process forbidden')):
            code=diag.base.run(p,hw)
        return code,p,hw,port
    def test_exact_success_manual_only_oneSTART_and_frozen_trace(self):
        code,p,h,port=self.trial('normal');self.assertEqual(code,0)
        self.assertEqual(port.tx,[b'\ntrace arm\n',b'\nmode voice\n'])
        self.assertEqual(h.io.count('serial_open'),1);self.assertEqual(h.io.count('voice'),1)
        self.assertTrue(json.loads((p/'console/first_incident.json').read_text())['tx_ok'])
        self.assertEqual(diag.base.json.loads((p/'result.json').read_text())['observed_START_ACKs'],1)
        self.assertEqual(json.loads((p/'console/first_incident.json').read_text())['reason'],7)
        self.assertTrue((p/'stm/after_MODE_ACK/sample.json').exists())
        self.assertTrue((p/'stm/powered_idle/sample.json').exists())
        before=list(h.io)
        with self.assertRaisesRegex(RuntimeError,'consumed'):diag.base.run(p,h)
        self.assertEqual(before,h.io)
    def test_arm_rejected_no_mode_or_voice(self):
        code,p,h,port=self.trial('arm_rejected');self.assertEqual(code,2);self.assertEqual(len(port.tx),1);self.assertNotIn('voice',h.io)
    def test_mode_rejected_no_movement(self):
        code,p,h,_=self.trial('wrong_mode');self.assertEqual(code,2);self.assertNotIn('voice',h.io)
    def test_pre_admission_boot_is_requalified_not_trusted_by_fixed_delay(self):
        code,p,h,port=self.trial('arm_reboot');self.assertEqual(code,0)
        self.assertTrue((p/'stm/post_open_0/sample.json').exists());self.assertTrue((p/'stm/post_open_1/sample.json').exists())
        self.assertEqual(len(port.tx),2)
    def test_preACTIVE_event_saved_no_voice(self):
        code,p,h,_=self.trial('early_event');self.assertEqual(code,2);self.assertNotIn('voice',h.io);self.assertTrue((p/'console/first_incident.json').exists())
    def test_three_first_causal_origins_preserved(self):
        for case,reason in [('rf_expiry',1),('hand_STOP',6),('UART_line',5)]:
            with self.subTest(case=case):
                code,p,h,_=self.trial(case);self.assertEqual(code,2)
                self.assertEqual(json.loads((p/'console/first_incident.json').read_text())['reason'],reason)
                self.assertEqual(json.loads((p/'result.json').read_text())['observed_START_ACKs'],1)
                self.assertTrue((p/'ABORT.json').exists());self.assertEqual(h.io.count('voice'),1)
    def test_reset_aborts(self):
        code,p,h,_=self.trial('reset');self.assertEqual(code,2);self.assertTrue((p/'ABORT.json').exists())
    def test_missing_trace_remains_incomplete(self):
        code,p,h,_=self.trial('missing_trace');self.assertEqual(code,0);self.assertIsNotNone(h.trace_failure);self.assertFalse(h.collector.done)
    def test_keyboard_proxy_requires_powered_gate_and_actual_manual_line(self):
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            p=Path(tmp);(p/'setup').mkdir();h=diag.Hardware(p);h.voice=SimpleNamespace(stdin=io.StringIO());h.pending_id=1
            with patch.object(diag.select,'select',return_value=([1],[],[])),patch.object(sys,'stdin',io.StringIO('/confirm 1\n')):
                h.forward_input();self.assertEqual(h.voice.stdin.getvalue(),'')
                h.power_ready=True;h.forward_input();self.assertEqual(h.voice.stdin.getvalue(),'/confirm 1\n')
            with patch.object(diag.select,'select',return_value=([1],[],[])),patch.object(sys,'stdin',io.StringIO('/confirm 1\n/stop\n')):
                h.forward_input();h.forward_input()
            self.assertEqual(h.voice.stdin.getvalue(),'/confirm 1\n/stop\n')
    def test_EOF_never_confirms(self):
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as tmp:
            h=diag.Hardware(Path(tmp));h.voice=SimpleNamespace(stdin=io.StringIO());h.power_ready=True;h.pending_id=1
            with patch.object(diag.select,'select',return_value=([1],[],[])),patch.object(sys,'stdin',io.StringIO('')),self.assertRaisesRegex(RuntimeError,'EOF'):h.forward_input()
            self.assertFalse(h.confirm_forwarded);self.assertEqual(h.voice.stdin.getvalue(),'')


if __name__=='__main__':unittest.main(verbosity=2)
