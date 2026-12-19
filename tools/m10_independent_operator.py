"""Two small independent operator workflows. prepare/check are offline only.
run/abort are OPERATOR ONLY. Reuses unchanged RF5 console/capture/guards and V3.
No firmware build, reset, flash, readback, microphone or Triple Click operation.
"""
from pathlib import Path
import argparse, importlib.util, json, os, re, shlex, signal, subprocess, sys, threading, time
import m10_rf5_operator as o
from prepare_m10_rf5_vmoff import prepare as assemble
from m10_rf5_console_view import tail_rows
R=o.ROOT
PY='/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python'
DEPLOY=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_eligibility_diag_20261218_01'
MANIFEST=R/'docs/testing/evidence/M10_TRIPLE_CLICK/hand_diag_build_20261218_01/candidate_manifest.json'
MOCK=R/'tests/m10_rf5/independent_mock.py'

TRUSTED_REVIEW=R/'docs/testing/evidence/M10_TRIPLE_CLICK/stationary_closeout_20261218_01/actual_review.json'
TRUSTED_REVIEW_SHA='9b5a78164622c4d44245075bc445098800fc3bfeee621b19bd629c263b7efbb5'

def references():
    # Historical source pins describe the tools used THEN; newer host tools must
    # not pretend those old pins changed. Reuse the reviewed, committed identity
    # record and actual full image files, not the old mutable-code verifier.
    o.need(o.sha(TRUSTED_REVIEW)==TRUSTED_REVIEW_SHA,'Reviewed deployment identity record changed')
    refs=o.load(TRUSTED_REVIEW)['readback_refs'];o.need(len(refs)==7,'Need seven reviewed image files')
    images={role+'/'+Path(v['path']).name:v for role,b in o.load(MANIFEST)['boards'].items()
            for v in b['artifacts'] if v['path'].endswith('.bin')}
    o.need(set(images)=={v['name'] for v in refs},'Reviewed image set mismatch')
    for ref in refs:
        image=images[ref['name']];f=Path(ref['path'])
        o.need(f.resolve().is_relative_to((R/'docs/testing/evidence/B_LITE/hardware/m10_rf5').resolve()),'Readback provenance path mismatch')
        o.need(f.stat().st_size==image['bytes'] and o.sha(f)==ref['sha256']==image['sha256']
               and f.read_bytes()==(R/image['path']).read_bytes(),'Retained full readback/artifact mismatch')
    return refs

def prepare(p, scope, mock_only=False):
    refs=references()  # file-only validation of all retained actual identities
    p=assemble(p,MANIFEST,mock_only=mock_only,requires_audio=False); pin=o.load(p/'pins.json')
    pin.update(independent_scope=scope, single_console=True, initial_mode=4,
               standalone_phase='triple' if scope=='held' else 'fault',
               rf_only=scope=='held', require_p0=True,
               planned_STARTs=0 if scope=='held' else 1,
               mock_backend_sha256=o.sha(MOCK) if mock_only else None)
    provenance=dict(scope='Existing complete deployment readbacks, not new device access',
                    Hand_source='5b6f6d88536625b90e866f728d4ce334c7960685',
                    deployment_root=str(DEPLOY), readbacks=refs)
    o.save(p/'identity_provenance.json',provenance)
    pin['files'][str((p/'identity_provenance.json').relative_to(R))]=o.sha(p/'identity_provenance.json')
    for f in [Path(__file__),R/'tools/m10_rf5_console_init.py',R/'tools/m10_rf5_serial_rx.py',
              R/'tools/m10_hand_timing_operator.py',R/'tools/m10_rf5_deploy.py',
              R/'tools/prepare_m10_rf5_resume.py',DEPLOY/'deploy/pins.json',
              DEPLOY/'deploy/hand/result.json',DEPLOY/'deploy/hand/worker_exit.json']:
        pin['files'][str(f.relative_to(R))]=o.sha(f)
    pin['files'][str(TRUSTED_REVIEW.relative_to(R))]=TRUSTED_REVIEW_SHA
    for ref in refs: pin['files'][str(Path(ref['path']).relative_to(R))]=ref['sha256']
    for name,action in [('run.sh','run'),('check.sh','check'),('abort.sh','abort')]:
        cmd=[PY,'-B','-u',str(Path(__file__).resolve()),'--session',str(p),action]
        (p/name).write_text('#!/usr/bin/env bash\nset -euo pipefail\ncd '+shlex.quote(str(R))+'\nexec '+shlex.join(cmd)+'\n')
    # Old C2/C3 workflows are not part of either new independent scope.
    for name in ['terminal_c2_pc_idle.sh','terminal_c3_f01.sh']: (p/name).unlink()
    pin['scripts']={f.name:o.sha(f) for f in p.glob('*.sh')}
    o.save(p/'pins.json',pin);o.save(p/'script_hashes.json',pin['scripts'])
    check(p)
    return p

def check(p):
    p=Path(p);s=o.Session(p,o.IO());o.verify_local(s)
    pin=s.pins;o.need(pin.get('independent_scope') in ('held','f01'),'Not an independent scope')
    refs=references()
    o.need(o.load(p/'identity_provenance.json')['readbacks']==refs,'Retained deployment identity changed')
    byname={r['name']:r for r in refs}
    for image in pin['identity_images']:
        ref=byname[image['name']];f=Path(ref['path'])
        o.need(ref['sha256']==image['sha256'] and f.stat().st_size==image['bytes'] and o.sha(f)==image['sha256'],'Deployed image mismatch')
    o.need(len(refs)==7 and any(r['sha256']=='f463b1d8c84b375e578729571a6225a25d3fa5d60c28329279b68e413475ee56' for r in refs),'Diagnostic Hand identity absent')
    return refs

def backend(p):
    pin=o.load(p/'pins.json');name=os.getenv('M10_RF5_MOCK_BACKEND')
    if name:
        o.need(pin['mock_only'] and Path(name).resolve()==MOCK and o.sha(name)==pin['mock_backend_sha256'],'Mock forbidden for real session')
        spec=importlib.util.spec_from_file_location('m10_independent_mock',name);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m.IO(p)
    o.need(not pin['mock_only'],'Mock session cannot access real hardware')
    return o.IO()

def hand_input(p):
    buf='';latest=None
    for chunk in tail_rows(p/'console/rx.jsonl',65536):
        if chunk['role']!='hand':continue
        buf+=bytes.fromhex(chunk['hex']).decode(errors='replace')
        while '\n' in buf:
            line,buf=buf.split('\n',1)
            if 'CONTROL_INPUT' not in line:continue
            m=re.search(r'state=(\w+) reason=(\w+) cal=(\d+) need_neutral=(\d+)',line)
            b=re.search(r'btn\[ok/raw/db/why/q/intent/age\]=(\d+)/(\d+)/(\d+)/(\d+)/(\d+)/(\d+)/(\d+)',line)
            latest=dict(monotonic_s=chunk['monotonic_s'],utc=chunk['utc'],line=line,
                        state=m[1] if m else None,reason=m[2] if m else None,
                        cal=int(m[3]) if m else None,need_neutral=int(m[4]) if m else None,
                        button=list(map(int,b.groups())) if b else None)
    o.need(latest and time.monotonic()-latest['monotonic_s']<1,'Fresh Hand diagnostic telemetry missing')
    o.need(latest['cal']==1 and latest['button'] and latest['button'][0]==1 and latest['button'][6]<=60,'Hand calibrated/button diagnostic proof invalid')
    return latest

def physical(p,held):
    r=hand_input(p);b=r['button']
    if held:
        o.need(b[1]==0 and r['state'] in ('FORWARD','BACKWARD','LEFT','RIGHT') and r['reason']=='OK' and r['need_neutral']==0,'Need actual held deadman + valid directional Hand telemetry')
    else:
        o.need(b[1:3]==[1,1] and r['state']=='NEUTRAL' and r['reason']=='OK' and r['need_neutral']==0,'Need actual released/calibrated Neutral telemetry')
    return r

class Run:
    def __init__(self,p,io):
        self.p=p;self.io=io;self.s=o.Session(p,io);self.children=[];self.streams=[]
        self.segment=None;self.allowed_modes=1;self.deadline=None
        self.prompt_active=False;self.display_lock=threading.Lock()
    def health(self):
        self.s.clear()
        if self.deadline:o.need(time.monotonic()<self.deadline,'Independent phase240s budget; no extension')
        for name,c,_ in self.children:
            if c.poll() is not None:
                allowed=(name in ('pc-fault','expected-pc-fault') and c.returncode==2) or c.returncode==0
                o.need(allowed,'Background '+name+' exit='+str(c.returncode))
        modes=o.rows(self.p/'console/modes.jsonl')
        o.need(len(modes)<=self.allowed_modes,'Unrequested MODE result')
        o.need(not any('REQUEST gesture=' in r['line'] for r in o.rows(self.p/'console/hand_mode.jsonl')),'Unplanned Triple Click request')
        return self.s.live(self.segment) if self.segment else None
    def wait(self,fn,budget=12):
        start=time.monotonic()
        while True:
            self.health();value=fn()
            if value:return value
            o.need(time.monotonic()-start<budget,'Bounded evidence wait expired')
            self.io.sleep(.05)
    def say(self,message):
        with self.display_lock:print(message,flush=True)
    def show_console_line(self,line):
        # Raw console output is always saved by start(); normal boot/RX stays quiet.
        # Unexpected resets/corruption still latch ABORT inside the unchanged owner.
        if re.search(r'ABORT|FAULT|ERROR|Traceback|corrupt|stale|MODE_RESULT',line,re.I):
            with self.display_lock:print(line,end='',flush=True)
    def reject_input(self,value,scope):
        o.append(self.p/'input_rejections.jsonl',dict(utc=o.UTC(),scope=scope,actual=value,classification='NOT_AUTHORIZED; no command forwarded'))
    def discard_queued_input(self,scope):
        # Require a new line after the visible action cue; no queued Enter/confirm.
        for _ in range(32):
            value=self.io.input_line()  # EOF raises, never becomes Enter.
            if value is None:return
            self.reject_input(value,scope)
        raise o.CampaignAbort('Input flood; no command sent')
    def ask(self,message,expected,*,initial_vm=False):
        if initial_vm:
            o.need(expected=='VM OFF' and self.segment is None and not self.children and not (self.p/'run.once').exists(),
                   '120s attestation is only allowed before execution/IO')
        budget=120 if initial_vm else 35
        self.health();start=time.monotonic()
        self.discard_queued_input('BEFORE ACTION CUE: '+message)
        self.prompt_active=True
        try:
            self.say(f'\n=== HÀNH ĐỘNG / ACTION REQUIRED — tối đa{budget}s ===\n'+message)
            if self.io.mock:self.io.begin_prompt(message,expected)
            while True:
                self.health();o.need(time.monotonic()-start<budget,f'Operator gate{budget}s expired; no retry')
                value=self.io.input_line()
                if value is None:self.io.sleep(.05);continue
                if value!=expected:
                    self.reject_input(value,message)
                    self.say('CHƯA XÁC NHẬN — '+('chỉ nhấn Enter.' if expected=='' else 'nhập đúng '+expected+'.')+
                             ' Sửa dòng nhập trong hạn cũ; KHÔNG bấm lại K0 hoặc lặp thao tác phần cứng.')
                    continue
                o.append(self.p/'operator_inputs.jsonl',dict(utc=o.UTC(),prompt=message,actual=value,expected=expected))
                return
        finally:self.prompt_active=False
    def start(self,action):
        f=(self.p/(action+'_launcher.log')).open('x');self.streams.append(f)
        c=subprocess.Popen([PY,'-B','-u',str(R/'tools/m10_rf5_operator.py'),'--session',str(self.p),action],cwd=R,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
        def copy():
            for line in c.stdout:
                f.write(line);f.flush()
                if action=='console':self.show_console_line(line)
        t=threading.Thread(target=copy,daemon=True);t.start();self.children.append((action,c,t));return c
    def stop_capture(self,c):
        o.save(self.p/f'capture/{self.segment}/operator_stop.json',dict(utc=o.UTC(),actor='independent operator phase ending'))
        self.segment=None;o.need(c.wait(timeout=6)==0,'Capture cleanup not normal')
    def mode(self,selected,fault=False):
        before=o.rows(self.p/'console/modes.jsonl')[-1];self.allowed_modes+=1
        ack=self.s.mode(selected)
        o.need(ack['epoch']!=before['epoch'] and ack['state']==(3 if fault else 0),'Mode ACK epoch/state mismatch')
        self.say('VERIFIED — actual '+('HAND' if selected==1 else 'VOICE')+' ACK / '+('FAULT còn latched' if fault else 'IDLE')+'. WAIT: đang thu settled telemetry.')
        return ack
    def settle(self,mode,fault=False,since=None,held=None,seconds=7):
        boundary=time.monotonic() if since is None else since
        def proof():
            rs=self.health()
            if held is not None:physical(self.p,held)
            post=[r for r in rs if r.get('requested_monotonic_s',r['monotonic_s'])>=boundary]
            for r in post:
                a=r['snapshot'];o.need(r['diagnostics']['selected']==mode and bool(a['icr_fault'])==fault,'Settled mode/fault mismatch')
                o.need(not any(a[k] for k in o.OFF) and a['output_inhibited'] and a['stationary_ms']>=200,'Not output-off/stationary')
            o.need(all(0<((b['snapshot']['tick']-a['snapshot']['tick'])&0xffffffff)<=1000 for a,b in zip(post,post[1:])),'Settled telemetry gap')
            if len(post)<3 or (post[-1]['snapshot']['tick']-post[0]['snapshot']['tick'])&0xffffffff<seconds*1000:return None
            # Host duration AND central sampled duration must both pass.
            if time.monotonic()-boundary<seconds:return None
            # Validate only this post-boundary proof. Session.admit's broader
            # seconds+1 lookback can include the preceding ACTIVE/fault phase.
            for key in (*o.HARD,'starts','icr_starts','generation'):
                o.need(len({r['snapshot'][key] for r in post})==1,'Settled counter changed: '+key)
            return dict(utc=o.UTC(),samples=len(post),first_tick=post[0]['snapshot']['tick'],last_tick=post[-1]['snapshot']['tick'],selected=mode,fault=fault,seconds=seconds)
        return self.wait(proof,budget=12)
    def finish(self,capture,phase):
        self.ask('[7/7] ĐÓNG PHIÊN — Final closing gate: nhập VM OFF, xác nhận VM KHÔNG BAO GIỜ được nối: ','VM OFF')
        o.once(self.p/'finish.once');o.save(self.p/'operator_finished.json',dict(utc=o.UTC(),VM='NEVER CONNECTED',scope='Independent '+phase))
        self.stop_capture(capture)
        for name,c,_ in self.children:
            if name=='console':o.need(c.wait(timeout=6)==0,'Console cleanup not normal')
    def cleanup(self):
        for _,c,_ in self.children:
            if c.poll() is None:c.send_signal(signal.SIGINT)
        exits=[]
        for name,c,t in self.children:
            try:c.wait(timeout=6)
            except subprocess.TimeoutExpired:c.kill();c.wait();o.latch(self.p,'launcher',name+' cleanup exceeded6s')
            if t:t.join(1)
            exits.append(dict(action=name,actual_exit=c.returncode))
        for f in self.streams:f.close()
        o.save(self.p/'launcher_exit.json',dict(utc=o.UTC(),ABORT=(self.p/'ABORT.json').exists(),processes=exits))

def wait_physical(r,held,budget=8):
    def ready():
        hi=hand_input(r.p);b=hi['button']
        if held and (b[1]!=0 or hi['state'] not in ('FORWARD','BACKWARD','LEFT','RIGHT') or hi['reason']!='OK' or hi['need_neutral']):return None
        if not held and (b[1:3]!=[1,1] or hi['state']!='NEUTRAL' or hi['reason']!='OK' or hi['need_neutral']):return None
        return physical(r.p,held)
    return r.wait(ready,budget=budget)

def fresh_released(row):
    """Current released Hand proof, using the deployed ICR recovery limits.

    accepted_live is have_rx, not an age. All subtractions use STM32 uint32
    ticks only; host receipt time is checked separately by Session.live().
    """
    if not isinstance(row,dict):return False
    a=row.get('snapshot');d=row.get('diagnostics')
    if not isinstance(a,dict) or not isinstance(d,dict):return False
    required_a=('tick','session_hi','session_lo')
    required_d=('selected','released','accepted_live','flags','command','source_age',
                'received_at','accepted_rx_at','accepted_beacon',
                'packet_session_hi','packet_session_lo')
    if any(type(obj.get(k)) is not int or not 0<=obj[k]<=0xffffffff
           for obj,keys in ((a,required_a),(d,required_d)) for k in keys):return False
    session=(a['session_hi']<<32)|a['session_lo']
    packet=(d['packet_session_hi']<<32)|d['packet_session_lo']
    return (d['selected']==1 and d['released']==1 and d['accepted_live']==1
            and d['flags']==1 and d['command']==0 and d['source_age']<=40
            and session!=0 and packet==session
            and ((a['tick']-d['received_at'])&0xffffffff)<=40
            and ((a['tick']-d['accepted_rx_at'])&0xffffffff)<=40
            and ((a['tick']-d['accepted_beacon'])&0xffffffff)<=120)

def wait_release(r):
    boundary=time.monotonic()
    def proof():
        row=r.health()[-1];hi=hand_input(r.p)
        if hi['button'][1:3]!=[1,1] or hi['state']!='NEUTRAL':return None
        physical(r.p,False)
        return row if row.get('requested_monotonic_s',row['monotonic_s'])>=boundary and fresh_released(row) else None
    return r.wait(proof)

def physical_action(r,held,receipt):
    # Reuse the former35s manual-action budget, not a larger control deadline.
    message=('GIỮ DEADMAN TỪ NEUTRAL, SAU ĐÓ NGHIÊNG FORWARD' if held
             else 'THẢ DEADMAN, VỀ NEUTRAL; CHƯA BẤM K0')
    r.prompt_active=True
    try:
        r.say('\n=== ACTION / TỰ KIỂM TRA TELEMETRY —35s ===\n'+message+'\nKhông gõ HELD/RELEASED. Chờ VERIFIED.')
        if r.io.mock:
            o.need(r.s.pins['mock_only'],'Physical simulation forbidden in real session')
            r.io.operator_physical_action(held)
        observed=wait_physical(r,held,budget=35);o.save(r.p/receipt,observed)
    finally:r.prompt_active=False
    r.say('VERIFIED: '+('HELD + VALID DIRECTION' if held else 'RELEASED + CALIBRATED NEUTRAL')+' — telemetry thực, còn mới.')
    return observed

def held_test(r):
    print('ADMISSION PASS — NOW PRESS AND HOLD DEADMAN, TILT FORWARD',flush=True)
    physical_action(r,True,'held_before.json')
    r.ask('Keep holding/tilted. Press ENTER to AUTHORIZE MODE HAND once (no movement START): ','')
    physical(r.p,True)
    ack=r.mode(1);o.save(r.p/'held_mode_ACK.json',ack)
    proof=r.settle(1,since=ack['monotonic_s'],held=True)
    o.save(r.p/'held_settled.json',proof);print('HELD GATE PASS: actual HAND ACK +7s, zero START/output. Release now.',flush=True)
    physical_action(r,False,'released_hand.json');o.save(r.p/'fresh_released_proof.json',wait_release(r))
    tail=r.settle(1,held=False);o.save(r.p/'released_settled.json',tail)
    o.save(r.p/'phase_idle_complete.json',dict(utc=o.UTC(),planned_STARTs=0,scope='Held-source restriction only; no fresh motion authorization claimed'))

def display_pc_line(line,path):
    if line.lstrip().startswith('{') and '"transport_state"' in line:
        try:value=json.loads(line);state=value.get('transport_state','UNKNOWN')
        except ValueError:state='UNPARSEABLE — runtime validation will reject'
        print('PC RESULT: '+state+'; full transport evidence: '+str(path),flush=True)
    else:print(line,end='',flush=True)

def f01_test(r):
    r.settle(4,held=False)
    r.say('F-01 START ADMISSION PASS — giữ deadman RELEASED/NEUTRAL. WAIT: chuẩn bị pending Forward; CHƯA gõ.')
    r.discard_queued_input('BEFORE Forward process; premature input')
    o.once(r.p/'fault.once');r.s.update(fault_armed=True);out=r.p/'pc/fault'
    env={**os.environ,'PYTHONPATH':str(R/'tools/voice'),'PYTHONDONTWRITEBYTECODE':'1'}
    argv=[PY,'-B','-u','-m','voice_control','--text','Forward','--udp','192.168.4.1:8765','--device-profile','B_LITE_DEVICE','--udp-timeout','.15']
    child=r.io.child(argv,env,out);buffer=[];pending=threading.Event()
    def display(line):
        if line.startswith('PENDING_CONFIRMATION:'):pending.set()
        elif 'STM32/transport result:' in line and '"authority": "ACCEPTED"' in line:
            r.say('VERIFIED — START ACCEPTED / ACTIVE. WAIT: chờ Monitor FAULT; KHÔNG bấm K0.')
        elif line.lstrip().startswith('{') and '"transport_state"' in line:display_pc_line(line,out/'console.log')
        elif re.search(r'UNCERTAIN|ERROR|Traceback',line):r.say(line.rstrip())
    t=threading.Thread(target=lambda:o.copy_output(child,out/'console.log',r.p,buffer,emit=display),daemon=True);t.start()
    r.children.append(('pc-fault',child,t));start=time.monotonic();confirmed=False;shown=False
    r.prompt_active=True
    try:
        while child.poll() is None:
            r.health();o.need(time.monotonic()-start<20,'Text confirmation/fault20s budget')
            if pending.is_set() and not shown:
                r.discard_queued_input('BEFORE visible START cue; premature input')
                r.say('\n[2/7] HÀNH ĐỘNG — PENDING_CONFIRMATION: gõ /confirm 1 MỘT LẦN trong hạn10s của PC. Không có bước Enter trước đó.')
                shown=True
                if r.io.mock:r.io.begin_prompt('PENDING_CONFIRMATION: sole START authorization','/confirm 1')
            line=r.io.input_line()
            if line is not None:
                if line in ('/stop','/cancel','/quit'):raise o.CampaignAbort('Operator requested STOP/cancel; no restart')
                if not shown or confirmed or line!='/confirm 1':
                    r.reject_input(line,'START not ready' if not shown else 'START already confirmed' if confirmed else 'START correction')
                    r.say('CHƯA GỬI LỆNH — '+('chờ cue [2/7].' if not shown else 'đã xác nhận; chỉ CHỜ fault.' if confirmed else 'chỉ gõ /confirm 1; hạn10s KHÔNG được gia hạn.'))
                else:
                    confirmed=True;child.stdin.write(line+'\n');child.stdin.flush()
                    o.append(r.p/'operator_inputs.jsonl',dict(utc=o.UTC(),actual=line,scope='Explicit sole logical START confirmation'))
            r.io.sleep(.02)
        t.join(1);o.need(not t.is_alive(),'PC log writer stalled')
        results=[json.loads(x) for x in buffer if x.strip().startswith('{') and '"transport_state"' in x]
        o.need(results,'Missing raw text result');result=results[-1]
        o.need(confirmed and child.returncode==2 and result.get('transport_state')=='FAULT','Expected Monitor FAULT/actual exit2 not isolated')
        o.need(not any('UNCERTAIN' in x for x in buffer),'Feedback uncertainty before intended fault')
        o.need(sum(q['type']=='START' for q in result['request_trace'])==1,'PC START trace count mismatch')
        o.save(out/'exit.json',dict(utc=o.UTC(),actual_exit=child.returncode,classification='EXPECTED_MONITOR_FAULT_STIMULUS',result=result))
    finally:
        r.prompt_active=False
        if not (out/'exit.json').exists():o.save(out/'exit.json',dict(utc=o.UTC(),actual_exit=child.poll(),classification='INCOMPLETE/ABORT; no expected-fault PASS'))
    # An expected nonzero PC exit is recorded, not a new background crash.
    r.children.remove(('pc-fault',child,t));r.children.append(('expected-pc-fault',child,t))
    # health() handles this one specifically after validating its receipt.
    rs=r.health();base=rs[0]['snapshot'];last=rs[-1]['snapshot']
    o.need(last['starts']==base['starts']+1 and any(x['snapshot']['authorized'] for x in rs),'Need one actual central START/ACTIVE sample')
    r.settle(4,True);first=r.health()[-1]['snapshot'];o.save(r.p/'fault_latched.json',first)
    r.say('VERIFIED — EXPECTED MONITOR FAULT / output OFF. Không START thêm.\n[3/7] RECOVERY ADMISSION PASS — giữ deadman từ Neutral, nghiêng Forward; chờ VERIFIED.')
    physical_action(r,True,'recovery_held_before.json')
    r.ask('[3/7] Giữ/nghiêng. Enter cho phép AUTHORIZE MODE HAND một lần để recovery; fault phải còn latched: ','')
    physical(r.p,True)
    ack=r.mode(1,True);o.save(r.p/'recovery_mode_ACK.json',ack)
    r.settle(1,True,since=ack['monotonic_s'],held=True)
    r.ask('[4/7] Giữ deadman. Bấm/thả K0 MỘT LẦN, rồi Enter — CONFIRM K0 BLOCKED. Nếu nhập nhầm chỉ sửa nhập, không bấm K0 lại: ','')
    r.settle(1,True,held=True,seconds=2)
    before=r.health()[-1]['snapshot'];o.need(before['recoveries']==first['recoveries'],'Held K0 unexpectedly recovered')
    o.save(r.p/'held_k0_rejected.json',dict(utc=o.UTC(),recoveries=before['recoveries'],fault=before['icr_fault'],operator_K0='one press/release; electrical edge not independently recorded'))
    r.say('[5/7] THẢ DEADMAN, VỀ NEUTRAL. WAIT: chưa bấm K0, đang chờ fresh release proof.')
    physical_action(r,False,'recovery_released_hand.json')
    proof=wait_release(r);o.save(r.p/'fresh_released_proof.json',proof)
    current=r.health()[-1]['snapshot'];o.need(current['recoveries']==before['recoveries'] and current['icr_fault']==4,'Recovery occurred before explicit K0 gate')
    r.ask('[5/7] Fresh release proof PASS. Giữ released/Neutral. Bấm/thả K0 MỘT LẦN rồi Enter — CONFIRM RECOVERED: ','')
    def recovered():
        row=r.health()[-1];a=row['snapshot']
        o.need(a['recoveries'] in (before['recoveries'],before['recoveries']+1),'Unexpected recovery count')
        return row if a['recoveries']==before['recoveries']+1 and a['icr_fault']==a['faults']==0 else None
    after=r.wait(recovered);o.need(after['snapshot']['first_tick']==first['first_tick'],'First cause lost')
    r.settle(1,held=False);o.save(r.p/'recovered.json',after)
    r.ask('[6/7] Recovery PASS. Enter cho phép AUTHORIZE MODE VOICE rồi ARM-only → STOP, KHÔNG START: ','')
    ack=r.mode(4);r.settle(4,since=ack['monotonic_s'],held=False)
    authorization=r.io.authorize_only();o.save(out/'fresh_authorization.json',authorization)
    o.need(authorization['authorized']['authority']=='AUTHORIZED' and authorization['stopped']['authority']=='STOPPED','Fresh ARM/STOP not confirmed')
    o.need([q['type'] for q in authorization['request_trace']]==['ARM','STOP'],'ARM-only trace must have no START/replay')
    tail=r.settle(4,held=False);o.need(r.health()[-1]['snapshot']['starts']==base['starts']+1,'Automatic restart after recovery')
    o.save(r.p/'phase_fault_complete.json',dict(utc=o.UTC(),planned_STARTs=1,settled=tail,scope='Monitor F-01 restricted recovery/held K0/no-restart/fresh ARM-only; no hard-UART/CPU-hang acceptance'))

def run(p):
    refs=check(p);pin=o.load(p/'pins.json')
    print('VERIFIED — source/artifact pins PASS. Evidence: '+str(p),flush=True)
    o.need(not (p/'run.once').exists(),'Launcher consumed; no retry')
    io=backend(p)
    # Physical setup/prerequisites are checked before consuming the launcher marker.
    r=Run(p,io)
    r.ask('[1/7] VM đã NGẮT VẬT LÝ toàn phiên: nhập VM OFF: ','VM OFF',initial_vm=True);off='VM OFF'
    r.ask('[1/7] Nhập DEPLOYED RF5 xác nhận đúng các board đã kiểm tra, không nạp lại; AUTHORIZE initial MODE VOICE một lần, không START: ','DEPLOYED RF5');deployed='DEPLOYED RF5'
    home=None
    if pin['independent_scope']=='f01':
        home_info=io.home_profile();home=home_info['profile'];o.save(p/'network/home_profile.json',home_info)
        r.say('VERIFIED [1/7] — tự ghi nhận Home Wi-Fi: '+home+'. Không cần nhập tên profile.')
    io.usb();o.once(p/'run.once');home_attempted=False
    try:
        o.save(p/'p0_plan.json',dict(utc=o.UTC(),pins_sha256=o.sha(p/'pins.json'),scope='Integrated offline artifact check'))
        byname={x['name']:x for x in refs};answers=[off,*[byname[x['name']]['path'] for x in pin['identity_images']],deployed]
        if home:answers.append(home)
        env={**os.environ,'M10_MOCK_USE_REAL_C0_INPUT':'1'} if pin['mock_only'] else dict(os.environ)
        q=subprocess.run(['bash',str(p/'terminal_c0_preflight.sh')],input='\n'.join(answers)+'\n',text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env,timeout=20)
        (p/'preflight_launcher.log').write_text(q.stdout);o.need(q.returncode==0,'C0 failed; see preflight_launcher.log');r.say('VERIFIED [1/7] — identity/USB preflight PASS; chi tiết trong preflight_launcher.log.')
        r.say('WAIT [1/7] — mở console một lần. Giữ deadman THẢ/NEUTRAL; chưa gõ /confirm 1.')
        console=r.start('console');r.wait(lambda: o.load(p/'console/live.json').get('initial_ack') if (p/'console/live.json').exists() else None,40)
        capture=r.start('capture-idle');r.wait(lambda:(p/'capture/idle/live.json').exists(),10);r.segment='idle';r.deadline=time.monotonic()+240
        r.say('WAIT [1/7] — actual VOICE ACK đã có; giữ THẢ/NEUTRAL đến hết gate7s.')
        admission=r.settle(4,held=False)
        o.save(p/'initial_admission.json',dict(**admission,completed_monotonic_s=time.monotonic(),scope=pin['independent_scope'],deadman_press_permitted=pin['independent_scope']=='held'))
        if pin['independent_scope']=='held':held_test(r);r.finish(capture,'held')
        else:
            r.say('VERIFIED [1/7] — admission PASS. Giữ THẢ/NEUTRAL; WAIT: kiểm tra mạng/STOP, không gõ.')
            # Existing complete C1 script, actual150ms connectivity STOP in VOICE.
            q=subprocess.run(['bash',str(p/'terminal_c1_connect_stop.sh')],cwd=R,timeout=50,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
            (p/'c1_launcher.log').write_text(q.stdout)
            o.need(q.returncode==0,'C1 connectivity/powersave failure; no START; see c1_launcher.log')
            r.say('VERIFIED [1/7] — Wi-Fi/powersave/UDP STOP PASS. Giữ THẢ/NEUTRAL; chờ cue [2/7].')
            r.stop_capture(capture)
            capture=r.start('capture-fault');r.wait(lambda:(p/'capture/fault/live.json').exists(),10);r.segment='fault';r.deadline=time.monotonic()+240
            f01_test(r);r.finish(capture,'f01')
            home_attempted=True
            q=subprocess.run(['nmcli','--wait','20','connection','up','id',home],timeout=25)
            o.save(p/'home_cleanup.json',dict(utc=o.UTC(),actual_exit=q.returncode,profile=home));o.need(q.returncode==0,'Home cleanup failed')
        r.say('PASS — thủ tục hoàn tất. Giữ VM ngắt; lưu bằng chứng để review offline. Không tự chạy lại.')
    except BaseException as exc:
        o.latch(p,'independent/'+pin['independent_scope'],type(exc).__name__+': '+str(exc));print('ABORT. VM stays disconnected. No retry, K0, re-arm or additional movement.',flush=True);raise
    finally:
        r.cleanup()
        if home and not home_attempted:
            # Cleanup only after owned PC/consoles/captures have stopped; no STOP retry.
            try:
                q=subprocess.run(['nmcli','--wait','20','connection','up','id',home],timeout=25)
                o.save(p/'home_cleanup.json',dict(utc=o.UTC(),actual_exit=q.returncode,profile=home,after_abort=True))
            except BaseException as exc:o.save(p/'home_cleanup.json',dict(utc=o.UTC(),error=repr(exc),profile=home,after_abort=True))
        o.review(r.s)

def main():
    a=argparse.ArgumentParser();a.add_argument('--session',type=Path,required=True);a.add_argument('--scope',choices=['held','f01']);a.add_argument('action',choices=['prepare','check','run','abort']);v=a.parse_args();p=v.session.resolve()
    if v.action=='prepare':
        if not v.scope:a.error('--scope required')
        prepare(p,v.scope)
    elif v.action=='check':check(p);print('OFFLINE PIN/IDENTITY PASS; no hardware accessed')
    elif v.action=='abort':o.latch(p,'operator','Explicit independent-session abort; VM remains physically disconnected')
    else:run(p)
if __name__=='__main__':main()
