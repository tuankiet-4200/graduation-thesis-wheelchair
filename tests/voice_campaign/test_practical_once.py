"""Exact practical launcher with virtual mic, glove, UART, RAM and pcap only."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'tools'),str(R/'tools/voice'),str(Path(__file__).parent)]
import run_voice_practical_once as x
from test_operational_continue import Fake as BaseFake,Port as BasePort
from test_feedback_once import Proc as Capture


class PC:
    def __init__(self,h):self.h=h;self.pid=13001;self.returncode=None;self.stdin=io.StringIO();self.pos=0;self.ready=False;self.moves={};self.paused_sent=False;self.resume_sent=False
    def emit(self,**v):
        x.b.append(self.h.p/'pc/voice_events.jsonl',dict(at_monotonic_s=self.h.t,**v))
    def poll(self):
        h=self.h;q=h.sequence
        if self.returncode is not None:return self.returncode
        if not self.ready:self.ready=True;self.emit(event='READY');return None
        if h.case=='worker' and h.awaiting_power:self.emit(event='ASR_TIMEOUT');return None
        commands=self.stdin.getvalue()[self.pos:].splitlines();self.pos=len(self.stdin.getvalue())
        if '/quit' in commands:
            self.emit(event='WORKER_DIAGNOSTICS',diagnostics={'first_exception':None,'unhandled_timeout':None,'asr_timeout_serial':0,'processes':[{'exitcode':0},{'exitcode':0}]});self.returncode=0;return 0
        if '/pause' in commands:
            self.emit(event='STOP',confirmed=True,paused=True,central_mode='VOICE',central_state='IDLE');self.emit(event='PAUSED',STOP_confirmed=True)
        if '/resume' in commands:self.emit(event='LISTENING')
        if q.phase=='VOICE' and h.power_ready:
            move=self.moves.setdefault(q.index,dict(pending=False,accepted=False,finished=False))
            if not move['pending']:
                move['pending']=True;self.emit(event='PENDING_CONFIRMATION',command={'intent':'BACKWARD' if h.case=='wrong_intent' and q.index==0 else x.PLAN[q.index]},prompt='/confirm '+str(q.index+1))
            if commands and any(v.startswith('/confirm ') for v in commands) and not move['accepted']:
                move.update(accepted=True,at=h.t);h.central_starts+=1;h.active=True;h.active_command=(1,2,3,4,1,2)[q.index]
                self.emit(event='CONFIRM_RESULT',response={'authority':'ACCEPTED','state':'ACTIVE','mode':'VOICE','session':f'{q.index+1:032x}','active':2,'epoch':f'{h.epoch:016x}'})
            if move['accepted'] and not move['finished'] and h.t-move['at']>=.20:
                move['finished']=True;h.active=False;h.epoch+=1
                if h.case=='uncertain' and q.index==1:self.emit(event='UNCERTAIN',reason='central feedback silence');return None
                turn=x.PLAN[q.index] in ('TURN_LEFT','TURN_RIGHT')
                terminal='LIMIT' if h.case=='turn_limit' and turn else 'COMPLETED' if turn else 'STOPPED'
                r={'authority':terminal,'state':'IDLE','mode':'VOICE','active':0,'token':''}
                if turn:self.emit(event='TERMINAL',state=terminal,response=r)
                else:self.emit(event='STOP',confirmed=True,paused=False,central_mode='VOICE',central_state='IDLE')
                self.emit(event='TRANSPORT_END',state=terminal,last_response=r,request_trace=[{'type':'START','send_monotonic_s':move['at']},{'type':'STOP','send_monotonic_s':h.t}])
                if not turn:self.emit(event='TRANSCRIPT',text='Stop.',audio_started_monotonic_s=move['at']+.03,audio_ended_monotonic_s=move['at']+.12)
        return None
    def send_signal(self,s):self.returncode=2
    def wait(self,timeout=None):return self.returncode
    def kill(self):self.returncode=-9


class RAM:
    def __init__(self,h):self.h=h
    def privileges(self):self.h.io.append('sudo')
    def network(self,p):self.h.io.append('fresh_network');return 'wlo9'
    def sample(self,p,name,m,layout):
        h=self.h;out=p/name;out.mkdir();h.t+=.03;q=h.sequence
        if q.phase=='HAND_ACTION' and not h.hand_started:
            h.hand_started=True;h.central_starts+=1;h.active=True;h.active_command=1
        elif q.phase=='HAND_RELEASE' and h.case!='no_release':h.active=False
        s={n:0 for _,n in layout['snapshot']['fields']}
        s.update(profile=2,initialized=1,output_inhibited=int(not h.active),icr_state=2 if h.active else 1 if h.selected==1 else 0,tick=int(h.t*1000),session_lo=h.epoch,rx_bytes=int(h.t*1000),starts=h.central_starts,icr_starts=h.central_starts,generation=h.central_starts,stationary_ms=0 if h.active else 300,command=h.active_command if h.active else 0)
        if h.active:s.update(authorized=1,stby=1,drive_permit=1,pi_enabled_mask=3,target_left_millirpm=30000,target_right_millirpm=30000)
        if h.case=='extra_START' and q.phase=='SETTLE':s['starts']+=1;s['icr_starts']+=1
        v={'snapshot':s,'diagnostic':{'mode':h.selected,'status_done':int(h.t*100)}};x.b.save(out/'sample.json',v);return v


class H(x.Hardware):
    now=BaseFake.now;discard_input=BaseFake.discard_input;capture_ready=BaseFake.capture_ready;udp_stop=BaseFake.udp_stop;interrupt_capture=BaseFake.interrupt_capture;anchor=BaseFake.anchor
    def __init__(self,p,case):
        super().__init__(p);self.t=1.;self.case=case;self.io=[];self.asks=0;self.selected=1;self.epoch=23;self.boot='0000000000000021';self.central_starts=0;self.active=False;self.active_command=0;self.hand_started=False;self.switched_hand=False;self.switched_voice=False
    def poll(self):
        self.t+=.01
        if self.port is not None:
            q=self.sequence
            if q.phase=='SWITCH_HAND' and not self.switched_hand:
                self.switched_hand=True
                if self.case!='mode_missing':
                    self.selected=1;self.epoch+=1;self.port.data.append(b'hand_mode: RESULT gesture=1 attempt=1 outcome=1 actual=1 submitted=1\n')
            if q.phase=='SWITCH_VOICE' and not self.switched_voice:
                self.switched_voice=True;self.selected=4;self.epoch+=1;self.port.data.append(b'hand_mode: RESULT gesture=2 attempt=1 outcome=1 actual=4 submitted=1\n')
        super().poll()
    def sleep(self,t):self.t+=t;self.poll();self.forward_input()
    def current_network(self):return {'status':'BLOCKED'}
    def network_path_ready(self,p):self.io.append('ping')
    def command(self,a,p):return BaseFake.command(self,a,p)
    def released_proof(self,name):
        sample=self.sample(name);s=sample['snapshot'];proof={'stop_source':1,'stop_at':s['tick'],'packet_bridge_hi':0,'packet_bridge_lo':33}
        return sample,proof,self.selected==1 and not self.active
    def ask(self,text):
        self.asks+=1;self.io.append('ask:'+str(self.asks))
        if self.awaiting_power:
            self.live_gate_guard()
            if self.case=='deny_power':raise RuntimeError('Operator ABORT')
    def start_capture(self,p,interface):
        out=BaseFake.start_capture(self,p,interface);self.capture_process=out[0];return out
    def start_voice(self,p):self.io.append('voice');self.voice=PC(self);return self.voice
    def interrupt_voice(self,p):p.send_signal(2)
    def forward_input(self):
        q=self.sequence;cmd=None
        if q.phase=='VOICE' and q.pending and not q.confirmed:cmd='/confirm '+str(q.pending)
        elif q.phase=='PAUSE_WAIT':cmd='/pause'
        elif q.phase=='RESUME_WAIT':cmd='/resume'
        elif q.phase=='DONE':cmd='/quit'
        if cmd:
            with patch.object(x.select,'select',return_value=([1],[],[])),patch.object(sys,'stdin',io.StringIO(cmd+'\n')):super().forward_input()


class Tests(unittest.TestCase):
    def trial(self,case='normal'):
        td=tempfile.TemporaryDirectory();self.addCleanup(td.cleanup);p=Path(td.name)
        for n in ('pc','setup','network','console','stm'):(p/n).mkdir()
        pins=json.loads((x.SESSION/'pins.json').read_text());pins['files']={n:x.b.sha(R/n) for n in pins['files']};x.b.save(p/'pins.json',pins)
        h=H(p,case);port=BasePort(h);port.used=True
        with contextlib.redirect_stdout(io.StringIO()),patch.object(x.prior.active,'open_console',return_value=port),patch.object(x.prior.active,'serial_settings',return_value={}),patch.object(x.ram,'Hardware',return_value=RAM(h)),patch.object(x.ram.deploy.dep.Hardware,'preflight',return_value={}),patch.object(x.b.Hardware,'close_handles',return_value=None),patch.object(x.prior.active.time,'sleep',return_value=None),patch('subprocess.run',return_value=SimpleNamespace(returncode=0)),patch('subprocess.Popen',side_effect=AssertionError('Real process forbidden')),patch('socket.socket',side_effect=AssertionError('Real socket forbidden')):
            code=x.run(p,h)
        return code,p,h,port
    def test_exact_single_process_sixVOICE_oneHAND_pause_resume_sequence(self):
        code,p,h,port=self.trial();self.assertEqual(code,0);self.assertEqual(h.io.count('voice'),1)
        self.assertEqual(h.central_starts,7);self.assertEqual(port.tx,[b'\nmode voice\n'])
        r=json.loads((p/'result.json').read_text());self.assertEqual(r['VOICE_START_ACKs'],6);self.assertEqual(r['HAND_STARTs_observed'],1);self.assertTrue(r['VM_disconnected_operator_attested'])
        keys=[json.loads(v)['line'] for v in (p/'setup/manual_input.jsonl').read_text().splitlines()]
        self.assertEqual(keys,['/confirm 1','/confirm 2','/confirm 3','/confirm 4','/pause','/resume','/confirm 5','/confirm 6','/quit'])
        before=list(h.io)
        with self.assertRaisesRegex(RuntimeError,'consumed'):x.run(p,h)
        self.assertEqual(before,h.io)
    def test_abnormalities_abort_without_extra_trials_or_worker_restart(self):
        for case in ('uncertain','wrong_intent','turn_limit','extra_START','no_release','mode_missing'):
            with self.subTest(case=case):
                code,p,h,_=self.trial(case);self.assertEqual(code,2);self.assertTrue((p/'ABORT.json').exists());self.assertEqual(h.io.count('voice'),1)
                self.assertLess(h.central_starts,7)
    def test_power_denial_blocks_START(self):
        code,p,h,_=self.trial('deny_power');self.assertEqual(code,2);self.assertEqual(h.central_starts,0);self.assertFalse(h.power_ready)
    def test_keyboard_STOP_is_always_restrictive_not_spoken_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'setup').mkdir();h=x.Hardware(p);h.power_ready=True;h.voice=SimpleNamespace(stdin=io.StringIO())
            with patch.object(x.select,'select',return_value=([1],[],[])),patch.object(sys,'stdin',io.StringIO('/stop\n')),self.assertRaisesRegex(RuntimeError,'restrictive'):
                h.forward_input()
            self.assertEqual(h.voice.stdin.getvalue(),'/stop\n')


if __name__=='__main__':unittest.main(verbosity=2)
