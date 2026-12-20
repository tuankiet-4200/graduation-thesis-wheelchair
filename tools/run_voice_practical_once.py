"""One practical elevated-wheel Voice/HAND/Voice sequence, normal persistent mic.
No flash/build/reset/readback/trace arm. Operator executes all physical actions.
"""
import argparse
from pathlib import Path
import re
import select
import signal
import subprocess
import sys
import time
import run_voice_operational_continue as prior
sys.path.insert(0,str(prior.R/'tools/voice'))
from voice_control.core import Parser,Intent
b=prior.b;R=b.R;ram=prior.ram
SESSION=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_practical_stability_20261221_01'
PLAN=('FORWARD','BACKWARD','TURN_LEFT','TURN_RIGHT','FORWARD','BACKWARD')


class Sequence:
    def __init__(self,p):
        self.p=p;self.phase='VOICE';self.index=0;self.voices=0;self.hand=0
        self.started=False;self.confirmed=False;self.pending=None;self.speech=None;self.stop=None;self.transport=None
        self.sessions=set();self.last_mode=None;self.mode_boundary=0;self.sample_due=0;self.off_proofs=0
        self.hand_seen=False;self.deadline=None;self.completed=False;self.pause_seen=False
    @property
    def count(self):return self.voices+self.hand
    def note(self,event,**details):b.append(self.p/'sequence.jsonl',dict(utc=b.utc(),event=event,phase=self.phase,index=self.index,**details))
    def cue(self):
        name={'FORWARD':'Forward → nói Stop ngay khi quay','BACKWARD':'Go back → nói Stop ngay khi quay','TURN_LEFT':'Turn left → chờ COMPLETED','TURN_RIGHT':'Turn right → chờ COMPLETED'}[PLAN[self.index]]
        print(f'ACTION [{self.index+1}/6 VOICE] — {name}. Đúng pending: /confirm ID MỘT lần.',flush=True)
        self.note('VOICE_CUE',intent=PLAN[self.index])
    def event(self,e,h):
        name=e['event']
        if name=='PENDING_CONFIRMATION':
            b.need(self.phase=='VOICE' and not self.started,'Unexpected movement pending')
            b.need(e['command']['intent']==PLAN[self.index],'Wrong recognized direction; no confirmation')
            m=re.fullmatch(r'/confirm (\d+)',e.get('prompt',''));b.need(m,'Missing actual confirmation ID')
            self.pending=int(m[1]);self.note('PENDING',pending=self.pending,intent=PLAN[self.index])
        elif name=='CONFIRM_RESULT':
            r=e.get('response') or {}
            b.need(self.phase=='VOICE' and self.confirmed and not self.started,'Unexpected/repeated START')
            b.need(r.get('authority')=='ACCEPTED' and r.get('state')=='ACTIVE' and r.get('mode')=='VOICE','START not confirmed')
            b.need(r['session'] not in self.sessions,'Reused old Voice session')
            self.sessions.add(r['session']);self.voices+=1;self.started=True;h.accepted=True
            self.note('START_ACCEPTED',response=r)
        elif name=='STOP':
            b.need(e.get('confirmed') and not e.get('blocked') and not e.get('failed'),'STOP unconfirmed/BLOCKED')
            if self.phase=='VOICE' and self.started:
                b.need(PLAN[self.index] in ('FORWARD','BACKWARD'),'Turn stopped before central COMPLETED')
                b.need(e.get('central_mode')=='VOICE' and e.get('central_state')=='IDLE','STOP actual mode/state wrong')
                self.stop=e
            elif self.phase=='PAUSE_WAIT':b.need(e.get('paused'),'Pause STOP expected')
            elif self.pending is not None:b.need(False,'Pending canceled; stop sequence, no retry')
        elif name=='TRANSCRIPT':
            try:intent=Parser().parse(e['text']).intent
            except ValueError:return
            if intent==Intent.STOP and self.started:self.speech=e
        elif name=='TRANSPORT_END' and self.phase=='VOICE' and self.started:
            self.transport=e
            if PLAN[self.index] in ('TURN_LEFT','TURN_RIGHT'):
                r=e.get('last_response') or {}
                b.need(e.get('state')=='COMPLETED' and r.get('authority')=='COMPLETED' and r.get('state')=='IDLE' and not r.get('active') and not r.get('token'),'Turn did not reach actual central COMPLETED')
                self.settle(h)
        elif name=='TERMINAL':
            b.need(self.phase=='VOICE' and self.started and PLAN[self.index] in ('TURN_LEFT','TURN_RIGHT') and e.get('state')=='COMPLETED','Unexpected terminal/LIMIT/revocation')
        elif name=='PAUSED':
            b.need(self.phase=='PAUSE_WAIT' and e.get('STOP_confirmed'),'Actual paused STOP required')
            self.phase='SWITCH_HAND';self.mode_boundary=h.now();self.deadline=h.now()+60;self.last_mode=None
            print('VERIFIED — PAUSED/STOP. Hand đặt Neutral, thả deadman; Triple Click để sang HAND. Chưa nghiêng/giữ nút.',flush=True)
        elif name=='LISTENING' and self.phase=='RESUME_WAIT':
            self.phase='VOICE';self.deadline=None;self.cue()
        if self.phase=='VOICE' and self.started and PLAN[self.index] in ('FORWARD','BACKWARD') and self.stop and self.speech and self.transport:
            tr=self.transport.get('request_trace',[]);a=next((v for v in tr if v['type']=='START'),None);z=next((v for v in tr if v['type']=='STOP'),None)
            r=self.transport.get('last_response') or {}
            b.need(a and z and a['send_monotonic_s']<self.speech['audio_started_monotonic_s']<self.speech['audio_ended_monotonic_s']<z['send_monotonic_s'],'STOP speech not during current active movement')
            b.need(r.get('authority')=='STOPPED' and r.get('state')=='IDLE' and r.get('mode')=='VOICE' and not r.get('active') and not r.get('token'),'Actual STOPPED terminal required')
            self.note('ACTIVE_SPOKEN_STOP',transport=self.transport,speech=self.speech)
            self.settle(h)
    def settle(self,h):
        self.phase='SETTLE';self.off_proofs=0;self.deadline=h.now()+7;self.sample_due=h.now()
        print('VERIFIED — terminal; WAIT bánh dừng/output-off. Không nói hướng mới.',flush=True)
    def counts(self,s,h):
        b.need(all(((s[n]-h.admitted['snapshot'][n])&0xffffffff)==self.count for n in ('starts','icr_starts')),'Unexpected/missing central START count')
    def tick(self,h):
        if self.deadline is not None:b.need(h.now()<self.deadline,'Current operator/settled gate expired; no retry')
        if self.phase not in ('SETTLE','SWITCH_HAND','HAND_ACTION','HAND_RELEASE','SWITCH_VOICE') or h.now()<self.sample_due:return
        self.sample_due=h.now()+.3
        sample=h.sample('step_'+str(h.sample_index));h.sample_index+=1;s=sample['snapshot'];mode=sample['diagnostic']['mode']
        b.need(all(s[n]==h.admitted['snapshot'][n] for n in ('uart_errors','parse_errors','overflows','comm_hard')),'New central UART/parser/hard communication error')
        if self.phase in ('SWITCH_HAND','SWITCH_VOICE'):
            ram.safe(sample);self.counts(s,h)
            target=1 if self.phase=='SWITCH_HAND' else 4
            results=h.mode_results_since(self.mode_boundary,target)
            if mode!=target:return
            if not results:return
            b.need(len(results)==1 and results[0]['outcome']==1,'Need exactly one actual central-confirmed mode result')
            epoch=(s['session_hi'],s['session_lo'])
            b.need(epoch!=h.mode_epoch,'Old mode epoch not revoked')
            if s['stationary_ms']<200:return
            if target==1:
                hand_proof=h.hand_proof('hand_admit_'+str(h.sample_index));h.sample_index+=1
                if not hand_proof[2]:return
            h.mode_epoch=epoch;self.note('ACTUAL_MODE_CONFIRMED',mode=mode,result=results[0],sample=sample)
            if target==1:
                self.phase='HAND_ACTION';self.deadline=h.now()+35
                h.hand_baseline=s;h.hand_mode_sample=sample
                print('ACTION HAND — đúng MỘT Forward: giữ deadman, nghiêng Forward. Khi bánh quay, THẢ DEADMAN NGAY rồi về Neutral. Không hướng khác.',flush=True)
            else:
                self.phase='RESUME_WAIT';self.deadline=h.now()+60
                print('VERIFIED — actual VOICE ACK/idle/off. Gõ /resume một lần; sau LISTENING mới nói Forward.',flush=True)
            return
        if self.phase in ('HAND_ACTION','HAND_RELEASE'):
            b.need(mode==1 and not s['faults'] and not s['icr_fault'],'HAND mode/fault abnormality')
            delta=(s['starts']-h.admitted['snapshot']['starts'])&0xffffffff
            b.need(delta in (self.voices,self.voices+1),'Extra/unexpected HAND START')
            if delta==self.voices+1:
                if not self.hand_seen:
                    self.hand_seen=True;self.hand=1
                    b.need(s['generation']==h.hand_baseline['generation']+1,'Unexpected HAND generation')
                    self.phase='HAND_RELEASE';self.deadline=h.now()+7
                    self.note('HAND_START_SEEN',sample=sample)
                    print('ACTION — THẢ DEADMAN NGAY, về Neutral; chờ motor dừng.',flush=True)
                self.counts(s,h)
                if s['icr_state']==2:
                    b.need(s['command']==1 and s['target_left_millirpm']==30000 and s['target_right_millirpm']==30000,'Wrong HAND Forward target')
                    return
                ram.safe(sample)
                proof=h.hand_proof('hand_release_'+str(h.sample_index));h.sample_index+=1
                # Existing companion proof uses same snapshot ACK and tick ages.
                ps=proof[0]['snapshot'];pd=proof[1]
                if not proof[2] or pd['stop_source']!=1 or not pd['stop_at'] or s['stationary_ms']<200:return
                b.need(0<((pd['stop_at']-h.hand_baseline['tick'])&0xffffffff)<60000,'HAND STOP predates action')
                self.note('HAND_RELEASE_STOP',sample=sample,proof=pd)
                self.phase='SWITCH_VOICE';self.mode_boundary=h.now();self.deadline=h.now()+60
                print('VERIFIED — HAND release STOP/off/Neutral. Triple Click để về VOICE; giữ thả/Neutral, mic vẫn PAUSED.',flush=True)
            else:ram.safe(sample)
            return
        ram.safe(sample);b.need(mode==4,'VOICE settling mode changed');self.counts(s,h)
        if s['stationary_ms']<200:self.off_proofs=0;return
        self.off_proofs+=1
        if self.off_proofs<2:return
        self.note('SETTLED',sample=sample)
        self.index+=1;self.started=self.confirmed=False;self.pending=self.stop=self.speech=self.transport=None
        self.deadline=None
        if self.index==4:
            self.phase='PAUSE_WAIT';self.deadline=h.now()+60
            print('PASS 4 hướng VOICE. Gõ /pause; chờ PAUSED rồi mới Triple Click.',flush=True)
        elif self.index==6:
            self.phase='DONE';self.completed=True
            print('PASS chuỗi chức năng dự kiến. Cutoff OFF/RÚT VM, rồi /quit. Không thêm movement.',flush=True)
        else:self.phase='VOICE';self.cue()


class Hardware(prior.Hardware):
    capture_budget_s=600
    def __init__(self,p):super().__init__(p);self.sequence=Sequence(p);self.sample_index=0;self.mode_rows=[];self.mode_line_offset=0;self.operator_interrupt=False
    def check_trace(self):pass # Immutable trace diagnostic only; no arm requirement.
    def poll(self):
        if self.operator_interrupt and not self.in_cleanup:raise KeyboardInterrupt('Operator Ctrl+C')
        old=self.warned;super().poll()
        if self.warned and not old:raise RuntimeError('New UART/fault console event; CUT VM')
    def mode_results_since(self,boundary,target):
        f=self.p/'console/lines.jsonl'
        if not f.exists():return []
        rows=[b.json.loads(s) for s in f.read_text().splitlines()]
        out=[]
        for row in rows:
            m=re.search(r'hand_mode: RESULT gesture=(\d+) attempt=(\d+) outcome=(\d+) actual=(\d+) submitted=(\d+)',row['text'])
            if m and row['monotonic_s']>=boundary:
                v=dict(zip(('gesture','attempt','outcome','actual','submitted'),map(int,m.groups())))
                b.need(v['outcome']==1 and v['actual']==target and v['submitted']==1,'Mode request rejected/unknown/wrong target; no retry')
                if v['actual']==target:out.append(v)
        return out
    def hand_proof(self,name):return self.released_proof(name)
    def ready_gate(self,p):
        super().ready_gate(p);self.mode_epoch=(self.admitted['snapshot']['session_hi'],self.admitted['snapshot']['session_lo']);self.sequence.cue()
    def forward_input(self):
        if not self.power_ready or not hasattr(self,'voice') or self.in_cleanup:return
        if not select.select([sys.stdin],[],[],0)[0]:return
        line=sys.stdin.readline();b.need(line!='','EOF; stop, no authorization');cmd=line.strip();q=self.sequence
        if cmd.startswith('/confirm'):
            expected=None if q.pending is None else '/confirm '+str(q.pending)
            if q.phase!='VOICE' or q.started or q.confirmed or cmd!=expected:
                print('WAIT — chỉ /confirm ID pending đúng hướng hiện tại, một lần; không confirm ở gate mode.',flush=True);return
            q.confirmed=True
        elif cmd=='/pause':b.need(q.phase=='PAUSE_WAIT','Pause outside planned gate; abort')
        elif cmd=='/resume':b.need(q.phase=='RESUME_WAIT','Resume only after actual VOICE ACK; no auto restart')
        elif cmd in ('/stop','/quit'):
            b.append(self.p/'setup/manual_input.jsonl',dict(utc=b.utc(),monotonic_s=self.now(),line=cmd));self.voice.stdin.write(cmd+'\n');self.voice.stdin.flush()
            b.need(cmd=='/quit' and q.completed,'Operator restrictive stop/early quit; preserve partial result');return
        else:print('Lệnh đang chờ được ghi tại ACTION. Không gõ Enter khi đang giữ Hand.',flush=True);return
        b.append(self.p/'setup/manual_input.jsonl',dict(utc=b.utc(),monotonic_s=self.now(),line=cmd));self.voice.stdin.write(cmd+'\n');self.voice.stdin.flush()
    def close_handles(self):
        prior.active.Hardware.close_handles(self)
        if self.trace_failure and self.trace_failure.startswith('No complete first-stop trace'):self.trace_failure=None
        b.save(self.p/'console/trace_coverage.json',dict(complete_export=self.collector.done,mandatory=False,no_arm_command=True))
        f=self.p/'stm/after_run/sample.json'
        if f.exists():
            try:
                v=b.json.loads(f.read_text());ram.safe(v)
                if self.sequence.completed:self.sequence.counts(v['snapshot'],self)
            except BaseException as exc:self.trace_failure='Ending guard: '+str(exc)


def check(p):
    pin=b.json.loads((p/'pins.json').read_text());b.need(pin['planned_VOICE_STARTs']==6 and pin['planned_HAND_STARTs']==1,'Wrong scope')
    for n,h in pin['files'].items():b.need(b.sha(R/n)==h,'Pinned source changed: '+n)
    for n,h in pin['external_files'].items():b.need(b.sha(Path(n))==h,'Pinned mic dependency changed: '+n)
    prior.retained()


def prepare(p):
    prior.retained();p.mkdir(parents=True,exist_ok=False)
    for n in ('pc','setup','network','console','stm'):(p/n).mkdir()
    pins=b.json.loads((prior.SESSION/'pins.json').read_text());files={n:b.sha(R/n) for n in pins['files']};files[str(Path(__file__).relative_to(R))]=b.sha(Path(__file__))
    b.save(p/'pins.json',dict(files=files,external_files=pins['external_files'],planned_VOICE_STARTs=6,planned_HAND_STARTs=1,capture_budget_s=600,runtime_deadline_changes=False,scope=list(PLAN),manual_confirmation_required=True))


def run(p,hw=None):
    check(p);b.need(not any((p/n).exists() for n in ('practical.once','ABORT.json','result.json')),'Attempt consumed; no IO/retry')
    (p/'practical.once').write_text(b.utc()+'\n');h=hw or Hardware(p);q=h.sequence
    capture=voice=life=None;error=None;app_exit=None;recorder=None;VM_final=False;policy=b.FirstAbnormality();sigint=False
    def interrupted(*_):
        nonlocal sigint;sigint=True;h.operator_interrupt=True
    old=signal.signal(signal.SIGINT,interrupted)
    try:
        h.ask('VM RỜI/cutoff OFF; mô hình kê chắc/bánh nâng, không người, cutoff trong tầm tay. Hand Neutral/thả. Enter đồng ý chuỗi6VOICE+1HAND; không thêm hướng.')
        net=h.preflight(p)
        life=b.RecorderLifecycle(clock=h.now,budget_s=600,emit=lambda e:b.append(p/'network/recorder_events.jsonl',e))
        capture,pid=h.start_capture(p,net['interface']);life.bind_pid(pid,capture)
        end=h.now()+7
        while not h.capture_ready(p,net['interface']):b.need(capture.poll() is None and h.now()<end,'Capture not ready');h.sleep(.05)
        b.need(capture.poll() is None,'Recorder ended before STOP');reply=h.udp_stop(p)
        b.need(reply['status']=='ACK' and reply['authority']=='STOPPED' and reply['mode']=='VOICE' and reply['state']=='IDLE' and reply['active']==0 and reply['token']=='','Actual central idle STOP required')
        end=h.now()+1
        while True:
            try:proof=b.verify_connectivity(p,reply);break
            except (ValueError,RuntimeError):b.need(h.now()<end and capture.poll() is None,'STOP absent in pcap');h.sleep(.02)
        b.save(p/'network/connectivity_capture.json',proof);h.discard_input();b.append(p/'network/clock_anchors.jsonl',h.anchor());voice=h.start_voice(p);tail=b.EventTail(p/'pc/voice_events.jsonl')
        while True:
            b.need(not sigint,'Operator Ctrl+C');b.need(capture.poll() is None,'Passive recorder ended; cut VM')
            b.need((p/'network/traffic.pcap').stat().st_size<b.pcap.MAX_BYTES,'Capture byte budget')
            exit_code=voice.poll()
            for e in tail.read():
                name=e['event'];policy.feed(e) if name!='CONFIRMATION_REJECTED' else None
                if name=='READY':h.ready_gate(p)
                q.event(e,h)
            if exit_code is not None:app_exit=exit_code;break
            q.tick(h);h.sleep(.02)
        b.need(app_exit==0 and q.completed and q.voices==6 and q.hand==1,'Incomplete/abnormal sequence; no retry')
    except BaseException as exc:
        error=type(exc).__name__+': '+str(exc);b.save(p/'ABORT.json',dict(utc=b.utc(),reason=error));print('ABORT — CẮT/RÚT VM NGAY. Không retry/re-arm. '+error,flush=True)
    finally:
        if voice is not None and voice.poll() is None:
            try:h.interrupt_voice(voice);app_exit=voice.wait(timeout=3)
            except BaseException:
                voice.kill();app_exit=voice.wait(timeout=2);error=error or 'Voice required kill'
        if voice is not None:b.save(p/'pc/exit.json',dict(actual_exit=app_exit,utc=b.utc()))
        if capture is not None:
            try:
                if capture.poll() is None:life.request_stop(reason='operator',send_interrupt=h.interrupt_capture)
                actual=capture.wait(timeout=4);meta,packets=b.pcap.read_pcap(p/'network/traffic.pcap')
                log=(p/'network/tcpdump.stderr.log').read_text();drops=re.search(r'(\d+) packets dropped by kernel',log)
                recorder=life.finish(actual,closed=actual is not None,packet_file_complete=True,kernel_drops=int(drops[1]) if drops else None)
                b.save(p/'network/recorder_end.json',recorder);b.save(p/'network/packet_inventory.json',dict(meta=meta,sha256=b.sha(p/'network/traffic.pcap')))
                b.need(recorder['classification']['capture_ok'],'Recorder provenance/coverage incomplete')
            except BaseException as exc:error=error or 'Capture cleanup: '+str(exc)
        elif getattr(h,'capture_process',None) is not None:
            try:h.capture_process.terminate();h.capture_process.wait(timeout=4)
            except BaseException:pass
        h.close_handles();signal.signal(signal.SIGINT,old)
        if h.trace_failure:error=error or h.trace_failure
    try:h.ask('VM PHẢI ĐÃ RÚT, cutoff OFF. Enter xác nhận đóng nguồn; không thử lại.');VM_final=True
    except BaseException as exc:error=error or str(exc)
    if error and not (p/'ABORT.json').exists():b.save(p/'ABORT.json',dict(utc=b.utc(),reason=error))
    b.save(p/'result.json',dict(classification='ABORT/INCOMPLETE' if error else 'PRACTICAL_SEQUENCE_COMPLETE; OFFLINE REVIEW REQUIRED',failure=error,VOICE_START_ACKs=q.voices,HAND_STARTs_observed=q.hand,completed=q.completed,app_actual_exit=app_exit,VM_disconnected_operator_attested=VM_final,operational_blocker='OPEN pending evidence review',physical_VM_timestamp=None))
    b.save(p/'inventory.json',{str(f.relative_to(p)):b.sha(f) for f in p.rglob('*') if f.is_file() and f.name!='inventory.json'})
    print('Evidence: '+str(p),flush=True);return 2 if error else 0


if __name__=='__main__':
    sys.path.insert(0,str(R/'tools/voice'));ap=argparse.ArgumentParser();ap.add_argument('--prepare',action='store_true');ap.add_argument('--check',action='store_true');a=ap.parse_args()
    if a.prepare:prepare(SESSION)
    if a.prepare or a.check:check(SESSION);print('FILE/API PASS — no hardware access;6VOICE+1HAND, one mic process.')
    else:raise SystemExit(run(SESSION))
