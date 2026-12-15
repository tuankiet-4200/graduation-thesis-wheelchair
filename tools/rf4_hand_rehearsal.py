#!/usr/bin/env python3
"""Operator-side limited HAND demo only. No flash/reset/motion/VM APIs.
Capture reuses b2_hardware and the frozen Hand companion reader. Import/tests
are device-free. Original zero-incident baseline is never reclassified.
"""
import argparse
import datetime
import json
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time
import hand_v2_capture as capture

ROOT=Path(__file__).resolve().parents[1]
MANIFEST=ROOT/'docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01/final_manifest.json'
SESSION=ROOT/'docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/two_stage_20261215_01/bounded_idle_rehearsal_once_20261215_01'
CONTROL_CREATED=False
M_SHA='6316f535774e1f1ecbc0b3f8bf7bb224aed077706714f4eba744867434254025'
COUNTERS=('comm_soft','comm_hard','uart_errors','parse_errors','overflows','recoveries')
MOVES={'M1':1,'M2':2,'M3':3,'M4':4,'M5':1}
NEXT={'N1':'M2','N2':'M3','N3':'M4'}
NAMES={1:'Forward',2:'Backward',3:'Left',4:'Right'}
OFF=('authorized','drive_permit','stby','ccr1','ccr2','pi_enabled_mask')
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def save(p,v):
    q=p.with_suffix('.tmp');q.write_text(json.dumps(v,indent=2)+'\n');q.replace(p)
class Abort(RuntimeError):pass
class CommandRejected(ValueError):pass
def need(ok,reason):
    if not ok:raise Abort(reason)
def epoch(s):return (s['session_hi']<<32)|s['session_lo']
def peers(d):return tuple(d[k] for k in ('packet_bridge_hi','packet_bridge_lo','packet_hand_hi','packet_hand_lo'))
def off(s):return all(s[k]==0 for k in OFF) and s['output_inhibited']==1
def released(s,d):return off(s) and s['icr_state']==1 and not s['comm_hold'] and d['released']==1 and d['control']==0 and d['flags']==1 and d['command']==0 and d['accepted_live']==1
def neutral(s,d):return off(s) and d['control']==d['neutral']==1 and s['stationary_ms']>=200 and s['motion_state'] in (0,1)
def fresh(s,d):
    return (d['accepted_live']==1 and not s['comm_hold'] and
            (d['packet_session_hi'],d['packet_session_lo'])==(s['session_hi'],s['session_lo']) and
            ((s['tick']-d['accepted_beacon'])&0xffffffff)<160 and
            ((s['tick']-d['accepted_rx_at'])&0xffffffff)<200 and d['source_age']<=40)

class Speech:
    """One running utterance + one latest cue; capture never waits for speech."""
    def __init__(self):
        need(shutil.which('spd-say') is not None,'spd-say unavailable; do not power')
        self.p=None;self.pending=None;self.started=0;self.dead=False;self.lock=threading.Lock()
        self.cancel=None;self.cancel_at=0;self.discarding=False
    def say(self,text):
        with self.lock:
            if not self.dead:self.pending=text
    def replace(self,text):
        """Cancel obsolete server speech without blocking the capture loop."""
        with self.lock:
            if self.dead:return
            self.pending=text;self.discarding=True
            if self.p and self.p.poll() is None:self.p.terminate()
            if self.cancel is None:
                self.cancel=subprocess.Popen(['spd-say','-C'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                self.cancel_at=time.monotonic()
    def poll(self):
        with self.lock:
            if self.dead:return
            if self.cancel is not None:
                if self.cancel.poll() is None:
                    need(time.monotonic()-self.cancel_at<1,'Speech cancellation stalled');return
                need(self.cancel.returncode==0,'Speech cancellation failed');self.cancel=None
            if self.p and self.p.poll() is None:
                need(time.monotonic()-self.started<10,'Speech worker stalled');return
            if self.p and not self.discarding:need(self.p.returncode==0,'Speech worker failed')
            self.p=None;self.discarding=False
            if self.pending:
                self.p=subprocess.Popen(['spd-say','-w','-l','en','-P','text','-N','RF4Bench',self.pending],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                self.started=time.monotonic();self.pending=None
    def alarm(self):
        print('\a\a ABORT — NHA DEAD-MAN / CAT VM NGAY. KHONG RE-ARM/RETRY.',flush=True)
        with self.lock:
            self.dead=True;self.pending=None
            if self.p and self.p.poll() is None:self.p.terminate()
        try:
            subprocess.run(['spd-say','-C'],timeout=1,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            subprocess.Popen(['spd-say','-l','en','-P','important','Abort. Release button. Cut motor power now. No retry.'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        except Exception:pass

class Judge:
    """Pure paired-data judge. Idle retirements pause and require explicit renewal.
    Original anchor/incidents are immutable history; motion stays strict from PRESS.
    The fixed idle budget starts with the first live pair, never with a renewal.
    """
    def __init__(self):
        self.phase='ADMIT';self.anchor=None;self.prev=None;self.start=None;self.entered=None
        self.releases=0;self.release_phase=None;self.active_at=None;self.run_seen=False
        self.cut=False;self.moves=[];self.events=[];self.cue=None
        self.paused_generations=set();self.strict=False;self.strict_anchor=None
        self.admission_epoch=1;self.renewals=0;self.vm='OFF';self.ever_vm_cue=False
        self.qualified_at=None;self.qual_tick=None;self.qual_anchor=None
        self.incidents=[];self.rejections=[];self.history=[];self.status=None
    def go(self,phase,now,text):
        self.phase=phase;self.entered=now;self.active_at=None;self.run_seen=False;self.cue=text
        self.events.append({'phase':phase,'at_mono':now,'admission_epoch':self.admission_epoch,'cue':text})
    def qualify(self,phase,s,d,now,text):
        self.admission_epoch+=1
        self.qualified_at=now;self.qual_tick=s['tick'];self.qual_anchor=s.copy()
        self.go(phase,now,text)
    def reject(self,command,reason,now):
        self.rejections.append({'command':command,'reason':reason,'at_mono':now,'admission_epoch':self.admission_epoch})
    def command_current(self,c,now):
        if not isinstance(c,dict):return False
        return (c.get('admission_epoch')==self.admission_epoch and
                0<=now-c.get('mono',-1)<=1 and
                any(c.get('sample_ack')==v['ack'] and c.get('status_mono')==v['sample_mono'] and
                    c.get('phase')==v['phase'] and v['admission_epoch']==self.admission_epoch and
                    0<=now-v['sample_mono']<=1 for v in self.history))
    def idle(self,s,d,now,commands,incident):
        a,_=self.anchor
        need(now-self.start<=90,'Fixed 90s idle qualification budget exhausted')
        need(released(s,d) and s['stationary_ms']>=200 and not s['intent'] and not d['intent'] and not d['command'] and
             all(s[k]==a[k] for k in ('starts','icr_starts','generation')),
             'Idle qualification lacks fresh released source/safe inhibition/no authority')
        if incident:
            ps,pd,_=self.prev
            self.incidents.append({'tick':s['tick'],'ack':s['ack'],'at_mono':now,
                'before_session':epoch(ps),'after_session':epoch(s),'vm_state':self.vm,
                'before':{k:ps[k] for k in (*COUNTERS,'comm_resyncs','icr_stops')},
                'after':{k:s[k] for k in (*COUNTERS,'comm_resyncs','icr_stops')},
                'stop_source':d['stop_source'],'stop_at':d['stop_at'],
                'comm_cause':d['comm_cause'],'comm_at':d['comm_at']})
            need(self.renewals<2,'Two renewed admissions already used')
            self.admission_epoch+=1;self.qualified_at=None;self.qual_anchor=None
            self.go('PAUSED',now,'Paused. Keep released neutral. Wheels must stay still. Confirm requalification in C.')
        for c in commands:
            action=c.get('action') if isinstance(c,dict) else None
            # Physical observation is not a grant. A raced VM_ON can only pause.
            if action=='VM_ON' and self.ever_vm_cue:self.vm='ON'
            if not self.command_current(c,now):
                self.reject(c,'Stale command, revoked epoch or unverified status reference',now);continue
            if action=='VM_ON' and self.phase=='VM_READY':
                self.vm='ON'
                self.qualify('IDLE',s,d,now,'Power reported on. Keep released neutral. Observe stationary wheels. Qualifying ten seconds.')
            elif action in ('REQUALIFY_OFF','REQUALIFY_ON') and self.phase=='PAUSED':
                need(self.renewals<2,'Renewal count exhausted')
                need(c.get('released_neutral_confirmed') and c.get('stationary_observed'),'Renewal physical observations not confirmed')
                if action=='REQUALIFY_ON' and not self.ever_vm_cue:
                    self.reject(c,'No initial VM-OFF admission; cut VM',now);continue
                self.renewals+=1;self.vm='OFF' if action=='REQUALIFY_OFF' else 'ON'
                self.qualify('ADMIT' if self.vm=='OFF' else 'IDLE',s,d,now,
                             'Renewal acknowledged. Keep released neutral. New ten second qualification.')
            elif action=='IDLE_OK' and self.phase=='IDLE_ACK' and self.vm=='ON':
                need(c.get('stationary_observed') and c.get('released_neutral_confirmed'),'Stationary wheels not operator-confirmed')
                need(self.qualified_at is not None and now-self.qualified_at>=10 and
                     ((s['tick']-self.qual_tick)&0xffffffff)>=10000,'Post-power qualification incomplete')
                self.strict=True;self.strict_anchor=s.copy();self.admission_epoch+=1
                self.go('ARM1',now,'At neutral, press and hold. Wait for forward.')
            else:self.reject(c,'Action unavailable in current phase',now)
        if not self.strict and self.phase in ('ADMIT','IDLE'):
            if self.qualified_at is None:
                self.qualified_at=now;self.qual_tick=s['tick'];self.qual_anchor=s.copy()
            need(all(s[k]==self.qual_anchor[k] for k in (*COUNTERS,'comm_resyncs','icr_stops','session_hi','session_lo')),
                 'Qualification window changed without recorded retirement')
            if now-self.qualified_at>=10 and ((s['tick']-self.qual_tick)&0xffffffff)>=10000:
                if self.phase=='ADMIT':
                    self.ever_vm_cue=True;self.vm='UNCERTAIN'
                    self.go('VM_READY',now,'Initial admission passed. You may power VM while released. Report VM ON in C. Do not press.')
                else:self.go('IDLE_ACK',now,'Idle qualification passed. If wheels stayed still, enter IDLE OK in C. Do not press yet.')
    def finish_pair(self,s,d,now):
        self.prev=(s.copy(),d.copy(),now)
        self.status={'phase':self.phase,'admission_epoch':self.admission_epoch,'sample_mono':now,
                     'ack':s['ack'],'tick':s['tick'],'strict':self.strict,'vm_state':self.vm,
                     'safe_idle':released(s,d) and s['stationary_ms']>=200 and not s['intent'] and not d['intent'],
                     'renewals':self.renewals,'idle_budget_remaining_s':max(0,90-(now-self.start))}
        self.history.append(self.status.copy());self.history=self.history[-4:]
        return self.phase=='DONE'
    def step(self,s,d,now,commands=()):
        self.cue=None
        need(s['version']==0xB2000003 and s['profile']==2 and s['initialized']==1 and d['version']==0xB2D20002,'Wrong live image/schema')
        need(s['ack']==d['ack'] and s['tick']==d['tick'],'Unpaired frozen snapshot')
        need(not any(s[k] for k in ('faults','icr_fault','first_valid','monitor_reason','monitor_trip_ms')),'Fault/Monitor event')
        need(s['feedback_valid']==1 and d['selected']==1,'Feedback/mode invalid')
        need(not capture.hw.safe_snapshot(s,'powered',0xB2000003),'Output safety invariant')
        need(s['authorized'] or off(s),'Unauthorized output-state inconsistency')
        need(not s['stby'] or s['output_inhibited']==0,'STBY/inhibition inconsistency')
        need(max(s['ccr1'],s['ccr2'])<=160 and max(abs(s['duty_right']),abs(s['duty_left']))<=200,'Output cap exceeded')
        need(d['service_gap']<=20 and d['rx_slice_bytes_max']<=64 and not d['rx_tail_batches'] and not d['rx_tail_bytes'],'Runtime/RX invariant')
        if self.anchor is None:
            self.anchor=(s.copy(),d.copy());self.start=self.entered=now
        a,ad=self.anchor
        need(epoch(s)!=0 and (d['packet_bridge_hi']|d['packet_bridge_lo'])!=0 and (d['packet_hand_hi']|d['packet_hand_lo'])!=0,'Missing source/session identity')
        need(peers(d)==peers(ad),'Source boot identity changed')
        if not self.strict:need(fresh(s,d),'Idle source/proof invalid or stale; cut VM')
        hard_counters=('comm_hard','uart_errors','parse_errors','overflows','recoveries')
        need(all(s[k]==a[k] for k in hard_counters),'UART/parser/hard communication counter changed')
        incident=False
        if self.prev:
            ps,pd,pnow=self.prev
            need(0<now-pnow<=1.0 and 0<((s['tick']-ps['tick'])&0xffffffff)<1500,'Live pair gap/stale clock')
            need(d['accepted']>pd['accepted'] and s['rx_bytes']>ps['rx_bytes'],'Accepted reports not progressing')
            need(0<((d['accepted_beacon']-pd['accepted_beacon'])&0xffffffff)<0x80000000,'Accepted proof not progressing')
            bridge_stop=d['stop_at']!=pd['stop_at'] and d['stop_source']==2
            incident=bridge_stop or epoch(s)!=epoch(ps) or any(s[k]!=ps[k] for k in ('comm_soft','comm_resyncs','icr_stops'))
            if not self.strict:
                need(epoch(s) in (epoch(ps),epoch(ps)+1) and all(s[k]>=ps[k] for k in ('comm_soft','comm_resyncs','icr_stops')),'Idle session/counter discontinuity')
        if not self.strict:
            self.idle(s,d,now,commands,incident)
            if not self.strict:return self.finish_pair(s,d,now)
            commands=()  # IDLE_OK was independently validated; never replay it.
        a=self.strict_anchor
        need(all(s[k]==a[k] for k in COUNTERS),'Communication counter changed after PRESS cue')
        if self.prev:
            ps,pd,pnow=self.prev
            need(not (d['stop_at']!=pd['stop_at'] and d['stop_source']==2),'Bridge-origin STOP after PRESS cue')
            if epoch(s)!=epoch(ps):
                need(self.phase in ('REL1','REL2') and self.release_phase!=self.phase and epoch(s)==epoch(ps)+1 and d['stop_source']==1 and d['stop_at']!=pd['stop_at'],'Uncommanded session retirement')
                self.release_phase=self.phase;self.releases+=1
            stop_delta=s['icr_stops']-ps['icr_stops']
            need(stop_delta in (0,1),'Unexpected/missed STOP count')
            if stop_delta and epoch(s)==epoch(ps):
                need(self.phase in (*MOVES,*NEXT) and self.moves and s['generation']==self.moves[-1]['generation'] and s['generation'] not in self.paused_generations and d['control']==1 and off(s),'Unexpected same-session STOP')
                self.paused_generations.add(s['generation'])
            delta=s['starts']-ps['starts']
            need(delta in (0,1),'Unexpected/missed START count')
            if delta:
                need(self.phase in MOVES and s['command']==MOVES[self.phase],'Unexpected START/direction')
                need(len(self.moves)==int(self.phase[1:])-1,'START order mismatch')
                self.moves.append({'step':self.phase,'command':s['command'],'generation':s['generation'],'start_ms':s['start_ms'],'ack':s['ack']})
                self.active_at=now
        need(0<=s['comm_resyncs']-a['comm_resyncs']<=self.releases,'Uncommanded communication resync')
        need(s['icr_stops']-a['icr_stops']==self.releases+len(self.paused_generations),'Unexpected or unpaired STOP counter')
        if s['drive_permit']:
            need(((s['tick']-s['start_ms'])&0xffffffff)<=5000,'Movement exceeded rehearsal window; cut VM')
        in_release=self.phase in ('REL1','REL2','CUT')
        if not in_release:
            need(not s['comm_hold'] and d['accepted_live']==1,'Source hold/loss')
            need((d['packet_session_hi'],d['packet_session_lo'])==(s['session_hi'],s['session_lo']),'Old-session report')
        if d['accepted_live']:
            need(((s['tick']-d['accepted_beacon'])&0xffffffff)<160 and ((s['tick']-d['accepted_rx_at'])&0xffffffff)<200 and d['source_age']<=40,'Source/proof stale')
        for c in commands:
            if not self.command_current(c,now):
                self.reject(c,'Stale command or revoked admission epoch',now);continue
            if c['action']=='CUT' and self.phase in ('REL2','CUT') and released(s,d):self.cut=True
            else:self.reject(c,'Action unavailable after PRESS cue',now)
        if self.phase.startswith('ARM'):
            need(not s['authorized'],'Direction before Neutral press authorization')
            if d['control']==d['neutral']==1:
                target='M1' if self.phase=='ARM1' else 'M5';self.go(target,now,'Forward. Hold.')
        elif self.phase in MOVES:
            cmd=MOVES[self.phase]
            if s['authorized']:need(s['command']==cmd and d['control']==1,'Wrong direction/control loss')
            if self.active_at is not None:
                self.run_seen|=s['monitor_state']==2 and s['drive_permit']==1
                need(now-self.active_at<=5,'Movement held too long; cut VM')
                early=not s['authorized']
                if early:need(d['control']==1 and (d['neutral']==1 or (cmd in (3,4) and s['motion_reason']==4)),'Uncommanded STOP')
                if early or (now-self.active_at>=.7 and self.run_seen):
                    need(self.run_seen,'No sampled Monitor RUNNING; scope incomplete')
                    self.moves[-1]['monitor_running']=True
                    if self.phase in ('M4','M5'):
                        phase='REL1' if self.phase=='M4' else 'REL2'
                        text='Release now. Return to neutral.' if phase=='REL1' else 'Release now. Cut motor power. Return to neutral.'
                        self.go(phase,now,text)
                    else:self.go('N'+self.phase[1:],now,'Neutral. Hold.')
        elif self.phase in NEXT:
            need(d['control']==1,'Same-hold control lost')
            if neutral(s,d):
                nxt=NEXT[self.phase]
                text=NAMES[MOVES[nxt]]+'. Hold.'
                self.go(nxt,now,text)
        elif in_release:
            if self.release_phase!=self.phase and self.phase!='CUT':
                cmd=4 if self.phase=='REL1' else 1
                need(not s['authorized'] or (s['command']==cmd and d['control']==1),'Unexpected state while awaiting physical release')
            else:need(off(s),'Output remains active after release retirement')
            if released(s,d) and s['stationary_ms']>=200 and self.release_phase==self.phase:
                need(s['comm_resyncs']-a['comm_resyncs']==self.releases,'Release resync not confirmed')
                if self.phase=='REL1':self.go('ARM2',now,'Release stop confirmed. At neutral, press and hold again. Wait for forward cue.')
                else:self.go('CUT',now,'Keep released neutral. Confirm physical power cutoff with CUT in C.')
            if self.phase=='CUT' and self.cut and released(s,d) and s['stationary_ms']>=200:self.go('DONE',now,'Capture complete. Keep motor power physically disconnected.')
        limit=60 if self.phase in ('VM_READY','IDLE_ACK','CUT') else 25
        need(self.phase=='DONE' or now-self.entered<=limit,'Preparation/step window ended; no retry')
        return self.finish_pair(s,d,now)

def control_command(status,action,now,abort_latched=False):
    """C validates current published permission. A revalidates on a newer pair."""
    need(not abort_latched and not status.get('abort_latched') and status['phase']!='ABORT','Abort latched; release/cut VM')
    need(0<=now-status['sample_mono']<=1,'Telemetry stale; release/cut VM')
    allowed={'VM_ON':('VM_READY',),'IDLE_OK':('IDLE_ACK',),
             'REQUALIFY_OFF':('PAUSED',),'REQUALIFY_ON':('PAUSED',),'CUT':('REL2','CUT')}
    if action not in allowed or status['phase'] not in allowed[action]:
        raise CommandRejected('Command unavailable/revoked; follow current cue, never an old permission')
    if action=='REQUALIFY_ON' and status['vm_state']=='OFF':
        raise CommandRejected('VM-OFF admission still required; keep/cut VM OFF')
    if action!='CUT':need(status['safe_idle'],'Safe idle evidence missing; release/cut VM')
    return {'action':action,'admission_epoch':status['admission_epoch'],'sample_ack':status['ack'],
            'status_mono':status['sample_mono'],'phase':status['phase'],'mono':now,'host_utc':utc(),
            'stationary_observed':action in ('IDLE_OK','REQUALIFY_OFF','REQUALIFY_ON'),
            'released_neutral_confirmed':action in ('IDLE_OK','REQUALIFY_OFF','REQUALIFY_ON')}

def control():
    global CONTROL_CREATED
    print('Home Wi-Fi; VM PHYSICALLY DISCONNECTED; fixture secured, wheels raised, no rider; cutoff reachable.')
    need(shutil.which('spd-say') is not None,'spd-say missing; stop')
    subprocess.run(['spd-say','-w','-l','en','-P','important','Audio check. Release button. Cut motor power.'],check=True,timeout=15)
    need(input('Chỉ nhập PREPARED nếu nghe rõ cue, VM ngắt và mọi gate vật lý sẵn sàng: ').strip()=='PREPARED','Preflight not confirmed')
    SESSION.mkdir(parents=True,exist_ok=False);CONTROL_CREATED=True
    save(SESSION/'operator_setup.json',{'host_utc':utc(),'created_mono':time.monotonic(),'prepared':True,'audio_heard':True,'home_wifi':True,'fixture_wheels_raised_no_rider':True,'cutoff_reachable':True,'VM_initial':'PHYSICALLY DISCONNECTED','manifest_sha256':capture.hw.sha(MANIFEST)})
    print('Mở B rồi A. C ghi xác nhận vật lý, KHÔNG cấp motion authority. Fixed idle budget90s từ pair đầu.')
    while True:
        line=input('C: VM_ON / IDLE_OK / REQUALIFY_OFF / REQUALIFY_ON / CUT: ').strip()
        status=json.loads((SESSION/'live_status.json').read_text())
        if line in ('VM_ON','CUT'):
            with (SESSION/'physical_observations.jsonl').open('a') as f:
                f.write(json.dumps({'action':line,'host_utc':utc(),'mono':time.monotonic(),'physical_report_only':True})+'\n')
        try:
            command=control_command(status,line,time.monotonic(),(SESSION/'abort.json').exists())
            # Re-read latch and epoch after preparing the request; still not atomic with physical VM switching.
            current=json.loads((SESSION/'live_status.json').read_text())
            need(not (SESSION/'abort.json').exists() and not current.get('abort_latched') and current['phase']!='ABORT','Abort latched; release/cut VM')
            if current['admission_epoch']!=command['admission_epoch'] or current['phase']!=command['phase']:
                raise CommandRejected('Admission changed while typing; no command submitted')
            command=control_command(current,line,time.monotonic(),(SESSION/'abort.json').exists())
        except CommandRejected as exc:
            with (SESSION/'control_rejections.jsonl').open('a') as f:
                f.write(json.dumps({'action':line,'host_utc':utc(),'reason':str(exc),'status':status})+'\n')
            if line=='VM_ON' and status['vm_state']=='OFF':raise Abort('VM reported before initial admission; cut VM')
            print('REJECTED:',exc,'; nếu PAUSED: giữ released/Neutral, xác nhận VM OFF hoặc ON bằng REQUALIFY tương ứng.',flush=True)
            continue
        with (SESSION/'operator_commands.jsonl').open('a') as f:f.write(json.dumps(command)+'\n')
        if line=='CUT':
            end=time.monotonic()+3
            while time.monotonic()<end:
                need(not (SESSION/'abort.json').exists(),'Abort latched; VM must remain cut')
                if json.loads((SESSION/'live_status.json').read_text())['phase']=='DONE':
                    print('Giữ VM ngắt; đợi A kết thúc, rồi đóng B và offline review.');return
                time.sleep(.05)
            raise Abort('CUT not confirmed by live A; keep VM cut, preserve evidence')

def acquire():
    need(capture.hw.sha(MANIFEST)==M_SHA,'Manifest changed')
    setup=json.loads((SESSION/'operator_setup.json').read_text());ack=json.loads((SESSION/'hand_ack.json').read_text())
    need(setup['prepared'] and setup['audio_heard'] and ack['outcome']==10 and ack['selected']==1 and ack['state']==0,'Physical/audio/HAND ACK gates missing')
    need(setup['manifest_sha256']==M_SHA and ack['host_mono']>setup['created_mono'] and 0<=time.monotonic()-ack['host_mono']<600,'Old ACK/setup')
    guard=SESSION/'capture_started.json';need(not guard.exists(),'One rehearsal already attempted; no retry')
    with guard.open('x') as f:json.dump({'host_utc':utc(),'manifest_sha256':M_SHA},f)
    m=json.loads(MANIFEST.read_text());layout=m['profiles']['powered']['hand_diagnostics']
    judge=Judge();speech=Speech();failed=threading.Event();stop=threading.Event();clock={'last':None};seen=0;outpath=None;error=None
    publish_lock=threading.RLock()
    def persist_sequence():
        save(SESSION/'sequence.json',{'phase':judge.phase,'admission_epoch':judge.admission_epoch,
             'events':judge.events,'moves':judge.moves,'releases':judge.releases,'strict':judge.strict,
             'incidents':judge.incidents,'command_rejections':judge.rejections,'renewals':judge.renewals,
             'abort_latched':failed.is_set(),'VM_cut_operator_reported':judge.cut})
    def alarm(reason):
        with publish_lock:
            if failed.is_set():return
            failed.set()
            save(SESSION/'abort.json',{'reason':reason,'host_utc':utc(),'admission_epoch':judge.admission_epoch+1})
            status=dict(judge.status or {})
            status.update(phase='ABORT',admission_epoch=judge.admission_epoch+1,abort_latched=True,reason=reason)
            save(SESSION/'live_status.json',status)
            persist_sequence()
        speech.alarm()  # Latch and invalid status are visible BEFORE audio work.
    def watchdog():
        while not stop.wait(.1):
            if clock['last'] is not None and time.monotonic()-clock['last']>1.5:alarm('Live capture data stalled')
    thread=threading.Thread(target=watchdog,daemon=True);thread.start()
    def on_snapshot(event,out,run):
        nonlocal seen,outpath
        outpath=out;s=event['snapshot'];begin=time.monotonic()
        d=capture.unpack(run(['-r32',hex(layout['address']),layout['words']*4]),layout,s['ack'])
        now=time.monotonic();clock['last']=now
        with (out/'hand_diagnostics.jsonl').open('a') as f:f.write(json.dumps({'host_utc':event['host_utc'],'snapshot_ack':s['ack'],'read_elapsed_s':now-begin,'diagnostics':d})+'\n')
        need(not failed.is_set(),'Watchdog/audio abort')
        need(not (SESSION/'control_abort.json').exists(),'Operator console ended/aborted')
        need(not (SESSION/'console_ended.json').exists(),'Bridge console ended during capture')
        need(event['sample_delay_bound_s']<=.5 and now-begin<=.5,'Stale snapshot/companion delivery')
        commands=[];p=SESSION/'operator_commands.jsonl'
        if p.exists():
            need(p.stat().st_size<=16384,'Operator command queue capacity')
            rows=[json.loads(x) for x in p.read_text().splitlines()];need(len(rows)<=16,'Operator command count')
            commands=rows[seen:];seen=len(rows)  # Preserve epoch/ACK/observation metadata for A.
        with (SESSION/'judgments.jsonl').open('a') as f:
            f.write(json.dumps({'ack':s['ack'],'mono':now,'commands':commands})+'\n')
        with publish_lock:
            need(not failed.is_set(),'Abort latch set before phase transition')
            need(not (SESSION/'control_abort.json').exists() and not (SESSION/'console_ended.json').exists(),'Operator/console ended before phase transition')
            try:done=judge.step(s,d,now,commands)
            except BaseException as exc:
                alarm(str(exc));raise
            status={**judge.status,'abort_latched':False,'capture':str(out)}
            save(SESSION/'live_status.json',status)  # PAUSED immediately; no old VM_READY permission.
            persist_sequence()
            if judge.cue:
                print('CUE:',judge.cue,flush=True);speech.replace(judge.cue)
            speech.poll()
        if done:return False
        need(event['host_elapsed_s']<295,'Capture budget ending; release/cut VM')
    old=sys.argv
    try:
        sys.argv=['rf4-hand-rehearsal','--capture','--phase','powered','--startup-vm-off-confirmed','--manifest',str(MANIFEST),'--stlink','37FF71064E57343643E71443','--seconds','300','--interval','0.25','--quiet','--session',str(SESSION/'capture')]
        capture.hw.main(on_snapshot=on_snapshot)
        need(judge.phase=='DONE' and not failed.is_set(),'Capture ended before sequence/cutoff acknowledgment')
    except BaseException as exc:error=f'{type(exc).__name__}: {exc}';alarm(error)
    finally:
        sys.argv=old;stop.set();thread.join(timeout=1)
        inputs={p.name:{'sha256':capture.hw.sha(p),'bytes':p.stat().st_size} for p in SESSION.iterdir() if p.is_file() and p.name not in ('rehearsal_result.json','console.log','console_ended.json')}
        save(SESSION/'rehearsal_result.json',{'status':'SEQUENCE COMPLETE; OFFLINE + PHYSICAL REVIEW REQUIRED' if error is None else 'ABORT/INCOMPLETE — NO RETRY','error':error,'phase':judge.phase,'capture':str(outpath) if outpath else None,'hardware_motion_commands_sent':False,'VM_cut_operator_reported':judge.cut,'baseline120':'FAIL, unchanged','previous_rehearsal':'FAIL/INTERRUPTED, unchanged','host_utc':utc(),'files':inputs})
    if error:raise SystemExit(error)

def review():
    """Offline only: check original logs and replay every paired decision."""
    need(capture.hw.sha(MANIFEST)==M_SHA,'Manifest changed')
    result=json.loads((SESSION/'rehearsal_result.json').read_text())
    need(result['error'] is None and result['phase']=='DONE' and result['VM_cut_operator_reported'],'Rehearsal incomplete/aborted; preserve raw status, no retry')
    for name,a in result['files'].items():
        p=SESSION/name;need(p.stat().st_size==a['bytes'] and capture.hw.sha(p)==a['sha256'],'Wrapper evidence changed: '+name)
    p=Path(result['capture']);m=json.loads((p/'manifest.json').read_text());fm=json.loads(MANIFEST.read_text())
    need(m['status'].startswith('CAPTURE COMPLETE') and m['started_manifest_sha256']==M_SHA,'Original capture not complete/exact manifest')
    image=next(a for a in fm['profiles']['powered']['artifacts'] if a['path'].endswith('.bin'))
    need(m['firmware_identity']=={'bytes':image['bytes'],'sha256':image['sha256']} and capture.hw.sha(p/'stm32_readback.bin')==image['sha256'],'Live STM32 identity missing')
    for name,a in m['files'].items():
        f=p/name;need(f.stat().st_size==a['bytes'] and capture.hw.sha(f)==a['sha256'],'Original evidence changed: '+name)
    layout=fm['profiles']['powered']['snapshot'];dl=fm['profiles']['powered']['hand_diagnostics'];raw_s={};raw_d={}
    for c in m['commands']:
        log=p/c['log'];need(c['exit_code']==0 and capture.hw.sha(log)==c['sha256'],'CLI failure/hash')
        argv=c['argv'];need('mode=HOTPLUG' in argv and not any(x in argv for x in ('-d','-rst','-e')),'Unexpected device command')
        if '-w32' in argv:
            need(int(argv[argv.index('-w32')+1],0)==layout['addresses']['g_b2_snapshot_request'],'Non-diagnostic write')
        if '-r32' not in argv:continue
        at=int(argv[argv.index('-r32')+1],0);size=int(argv[argv.index('-r32')+2])
        if at==layout['addresses']['g_b2_snapshot'] and size==layout['words']*4:
            values=capture.hw.decode(log.read_text(),at,layout['words'])
            s={name:x if kind=='uint32_t' or x<0x80000000 else x-0x100000000 for (kind,name),x in zip(layout['fields'],values)}
            raw_s[s['ack']]=s
        elif at==dl['address'] and size==dl['words']*4:
            values=capture.hw.decode(log.read_text(),at,dl['words'])
            d=dict(zip((name for _,name in dl['fields']),values));raw_d[d['ack']]=d
    rows=[json.loads(x) for x in (p/'snapshots.jsonl').read_text().splitlines()]
    companion=[json.loads(x) for x in (p/'hand_diagnostics.jsonl').read_text().splitlines()]
    need(all(x['read_elapsed_s']<=.5 for x in companion),'Stale companion delivery')
    dd=[x['diagnostics'] for x in companion]
    jj=[json.loads(x) for x in (SESSION/'judgments.jsonl').read_text().splitlines()]
    queued=[json.loads(x) for x in (SESSION/'operator_commands.jsonl').read_text().splitlines()]
    need(queued==[c for v in jj for c in v['commands']],'Missing/changed/unconsumed operator command metadata')
    need(len(rows)==len(dd)==len(jj)>25,'Missing/unpaired samples; preserve all')
    judge=Judge()
    for event,d,v in zip(rows,dd,jj):
        s=event['snapshot'];need(s['ack']==v['ack'] and s==raw_s.get(s['ack']) and d==raw_d.get(d['ack']),'Raw/frozen pair mismatch')
        need(event['sample_delay_bound_s']<=.5,'Stale snapshot delivery')
        judge.step(s,d,v['mono'],v['commands'])
    need(judge.phase=='DONE' and [x['command'] for x in judge.moves]==[1,2,3,4,1] and judge.releases==2,'Sequence/release incomplete')
    need(rows[-1]['snapshot']['icr_starts']-rows[0]['snapshot']['icr_starts']==5,'Unexpected logical START count')
    summary=[]
    for move in judge.moves:
        frames=[e['snapshot'] for e in rows if e['snapshot']['generation']==move['generation']]
        active=[s for s in frames if s['drive_permit']]
        stopped=next((s for s in frames if not s['authorized'] and off(s) and 0<((s['stop_ms']-move['start_ms'])&0xffffffff)<10000),None)
        need(active and stopped,'Missing powered output/STOP sample')
        need(any(s['stby']==1 and s['pi_enabled_mask']==3 and min(s['ccr1'],s['ccr2'])>0 for s in active),'No sampled two-motor drive output')
        targets={tuple(s[k] for k in ('target_right_millirpm','target_left_millirpm')) for s in active}
        signs={1:(1,1),2:(-1,-1),3:(1,-1),4:(-1,1)}[move['command']]
        need(all(all(t*v>0 for t,v in zip(pair,signs)) for pair in targets),'Target direction mismatch')
        summary.append({**move,'stop_ms':stopped['stop_ms'],'duration_ms':(stopped['stop_ms']-move['start_ms'])&0xffffffff,'target_millirpm':sorted(targets),
            'measured_right_millirpm_range':[min(s['speed_right_millirpm'] for s in active),max(s['speed_right_millirpm'] for s in active)],
            'measured_left_millirpm_range':[min(s['speed_left_millirpm'] for s in active),max(s['speed_left_millirpm'] for s in active)],
            'raw_encoder_first_last':[[active[0]['raw_a'],active[0]['raw_b']],[stopped['raw_a'],stopped['raw_b']]],
            'max_CCR':[max(s['ccr1'] for s in active),max(s['ccr2'] for s in active)],'STOP_sample_ack':stopped['ack']})
    record={'software_scoped_checks':'PASS','physical_observations':'REQUIRED; operator must confirm actual wheel directions, Neutral/release STOP, same-hold transitions and fresh-press movement',
            'overall_acceptance':'NOT CLOSED until physical observations and offline review','baseline120':'FAIL, unchanged','previous_rehearsal':'FAIL/INTERRUPTED, unchanged','full_safety_acceptance':'UNVERIFIED',
            'idle_incidents':judge.incidents,'renewed_admissions':judge.renewals,'command_rejections':judge.rejections,
            'pairs':len(rows),'moves':summary,'comm_delta':{k:rows[-1]['snapshot'][k]-rows[0]['snapshot'][k] for k in (*COUNTERS,'comm_resyncs','icr_stops')},'host_utc':utc()}
    dest=SESSION/'offline_review.json'
    with dest.open('x') as f:f.write(json.dumps(record,indent=2)+'\n')
    print(json.dumps(record,indent=2));print('Evidence:',dest,'; no hardware accessed')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--control',action='store_true');g.add_argument('--capture',action='store_true');g.add_argument('--review',action='store_true');a=p.parse_args()
    try:control() if a.control else review() if a.review else acquire()
    except BaseException:
        if a.control and CONTROL_CREATED:
            save(SESSION/'control_abort.json',{'host_utc':utc(),'reason':'Operator control ended before normal completion'})
        print('\a NHA DEAD-MAN / CAT VM. Khong retry.',flush=True);raise
