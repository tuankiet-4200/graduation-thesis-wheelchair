#!/usr/bin/env python3
"""Prepared operator-only powered-profile capture. Never flashes/resets/cuts power.
Baseline requires physical VM OFF. First FORWARD requires completed physical gates.
idle-vm-on observes an already stable VM supply; never cues K0 or motion.
Host cues are not an emergency stop; the operator controls an independent VM cutoff.
"""
from pathlib import Path
import argparse,json,select,sys,tempfile,termios
from types import SimpleNamespace
import b2_hardware as hw
import b2_policy_retest as policy

R=Path(__file__).resolve().parents[1]
M=R/'docs/testing/evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json'
GATES=('new_hand_mount_vmoff_pass','chassis_fixed_wheels_clear','cutoff_independent_tested_reachable',
       'fuse_type_rating_location_reviewed','source_current_limit_reviewed','VM_5V_polarity_verified',
       'logic_3V3_common_ground_verified','decoupling_verified','external_STBY_pulldown_verified')
TRIALS={'first-forward':'forward','first-backward':'backward','first-left':'left','first-right':'right'}

def terminal_cue(op,key,text,event,out):
    """Same saved events as Operator.cue, plain terminal text only."""
    if key in op.done:return
    op.done.add(key);op.events.append({'cue':key,'text':text,'host_utc':event['host_utc'],'snapshot':event['snapshot']})
    (out/'operator_events.json').write_text(json.dumps(op.events,indent=2)+'\n')
    print(text,flush=True)

def preflight(path,manifest):
    p=json.loads(path.read_text())
    assert all(p.get('gates',{}).get(k) is True for k in GATES),'Physical/Hand gates incomplete; no device access'
    for key in ['hand_vmoff_evidence','power_protection_record']:
        assert p.get(key) and (R/p[key]).exists(),'Missing physical/Hand evidence: '+key
    allowed={hw.sha(manifest)};candidate=json.loads(manifest.read_text())
    retained=candidate.get('retained_peers',{})
    if retained.get('update')=='bridge-only':
        policy.retained_peers(candidate) # Exact Hand AND both STM32 profiles must match the verified parent.
        allowed.add(retained['parent_manifest_sha256'])
        p['candidate_provenance']={'retained_parent_sha256':retained['parent_manifest_sha256'],
            'scope':'Hand4/4 and unchanged STM32 baseline history only; new Bridge still requires the live same-capture READY/source gate before VM/motion'}
    hand=json.loads((R/p['hand_vmoff_evidence']).read_text())
    assert hand['manifest_sha256'] in allowed and all(hand['combined_logical_mapping'].get(k)=='Logical direction mapping Hardware PASS' for k in policy.DIRECTIONS),'Current Hand4/4 acceptance missing'
    baseline=R/p['powered_profile_VM_OFF_baseline']
    b=json.loads(baseline.read_text())
    assert b['mode']=='baseline-vm-off' and b['manifest_sha256'] in allowed and b['baseline_gate_pass'] and not b['error'],'Powered-profile VM-OFF baseline not accepted'
    saved=json.loads((baseline.parent/'operator_manifest.json').read_text())
    assert saved['manifest_sha256']==b['manifest_sha256'],'Baseline candidate differs'
    for name,record in saved['files'].items():
        file=baseline.parent/name
        assert file.stat().st_size==record['bytes'] and hw.sha(file)==record['sha256'],'Baseline evidence changed: '+name
    return p

class Capture:
    """State-driven operator windows; first pulse energy budget starts at START.
    No retries, K0, or automatic resumption while VM may be on. No VM telemetry:
    independent physical cutoff and operator confirmation remain mandatory.
    """
    def __init__(self,mode,image,baseline_done_text=None,direction='forward',release_stop=False,report=None):
        self.mode=mode;self.op=policy.Operator('baseline',image)
        self.direction=direction;self.command,self.right,self.left,self.pose=policy.DIRECTIONS[direction]
        # MotionControl/Inc/motion_controller.h: states2..5 are directional,
        # unlike ICR RUNNING2 and Monitor RUNNING2 which are common to all.
        self.motion_state={'forward':2,'backward':3,'left':4,'right':5}[direction]
        self.release_stop=release_stop;self.report=report
        self.stop_proof=None;self.last_active=None;self.operator_report=None
        self.initial=None;self.last=None;self.ready_since=None;self.ready_ref=None
        self.since=None;self.phase='WAIT_READY';self.press_ref=None;self.intent_ref=None
        self.release_at=None;self.release_cued=False;self.safe_since=None;self.k0_cued=False
        self.recovery_ref=None
        self.baseline_done_text=baseline_done_text
        self.start_proof=None;self.feedback_proof=None;self.output_proof=None;self.ending=None
    def cue(self,key,text,e,out):terminal_cue(self.op,key,text,e,out)
    def change(self,phase,e):self.phase=phase;self.since=e['host_elapsed_s']
    def summary(self):
        return dict(phase=self.phase,start_proof=self.start_proof,feedback_proof=self.feedback_proof,
                    output_proof=self.output_proof,ending=self.ending,
                    host_windows_s={'READY':30,'Neutral_press':30,'gesture':15,'ending':30},
                    pulse_budget_from_target_START_s=1,minimum_Neutral_preparation_s=5,
                    direction=self.direction,release_STOP_required=self.release_stop,stop_proof=self.stop_proof,
                    operator_report=self.operator_report,report_window_s=60 if self.release_stop else None,
                    active_observation_abort_ms=3000 if self.release_stop else None,
                    physical_VM_cutoff='Operator-confirmed only; host cannot measure or switch motor power')
    def safe_terminal_stop(self,s):
        goal=self.start_proof['snapshot'] if self.start_proof else None
        return bool(self.release_stop and goal and not s['faults'] and not s['icr_fault']
                    and policy.inhibited(s) and s['output_inhibited'] and not s['intent'] and not s['command']
                    and s['starts']==goal['starts'] and s['generation']==goal['generation']
                    and s['icr_stops']>goal['icr_stops'])
    def observe_release_stop(self,e,out):
        s=e['snapshot'];t=e['host_elapsed_s'];goal=self.start_proof['snapshot']
        if self.safe_terminal_stop(s) and self.stop_proof is None:
            # A STOP may arrive before our cue. Never call the cue a release edge.
            self.stop_proof={'before':self.last_active,'inhibited':e,
                             'STOP_counter_delta':s['icr_stops']-goal['icr_stops'],
                             'snapshot_spacing_ms':s['tick']-self.last_active['snapshot']['tick'],
                             'physical_release_time_measured':False,
                             'attribution':'Requires operator confirmation: button released, pose held, VM ON until wheels stopped'}
            self.change('WAIT_END',e)
        if self.stop_proof is None:
            # Preserve the old worst-case powered observation bound (1s pulse
            # plus2s reaction), independently of the physical firmware STOP path.
            if s['tick']-goal['start_ms']>=3000:
                raise RuntimeError('Release not observed within bounded powered trial: CUT VM; STOP NOT VERIFIED')
            return
        if not policy.inhibited(s) or s['intent'] or s['command']:
            raise RuntimeError('Authority/output returned after STOP: CUT VM')
        if self.phase=='WAIT_REPORT':
            answer=self.report.poll(report=True)
            if answer is None:return
            self.operator_report=dict(direction_correct=answer[0],button_release_stopped_before_VM_cut=answer[1],
                                      statement='Operator observation/attestation; not VM or GPIO telemetry',event=e)
            if not all(answer):raise RuntimeError('Operator reports PARTIAL/FAIL; preserve direction and STOP evidence; no retry')
            if not (self.feedback_proof and self.output_proof):raise RuntimeError('Motion/Monitor proof incomplete: PARTIAL; no repeat automatically')
            self.ending=e;self.phase='DONE'
            self.cue('done','DONE: direction/STOP evidence and operator observations SAVED. VM OFF. Offline acceptance required; no automatic next case.',e,out)
            return False
        if not s['comm_hold'] and s['icr_state']==1 and s['stationary_ms']>=200:
            if self.safe_since is None:self.safe_since=t
            if t-self.safe_since>=1 and policy.progressed(s,self.stop_proof['inhibited']['snapshot']):
                self.report.arm();self.change('WAIT_REPORT',e)
                self.cue('cut_VM','STOP/output inhibition and stationary feedback SAVED. Now CUT VM, then Neutral. No new press. Take your time; report after power is OFF.',e,out)
                self.cue('report','VM OFF: within60s type two words, yes/no yes/no, then ENTER. First: both wheels matched the requested direction? Second: you released Dead-man while holding pose, kept VM ON until wheels stopped, and only then cut VM? If uncertain use no. A cue is not evidence of release.',e,out)
        else:self.safe_since=None
    def __call__(self,e,out,run):
        s=e['snapshot'];t=e['host_elapsed_s'];previous=self.last;self.last=s
        if self.phase=='DONE':return False
        if hw.safe_snapshot(s,'powered',0xB2000003) or any(abs(s[k])>200 for k in ['duty_right','duty_left']):
            raise RuntimeError('Output/profile/duty violation: RELEASE and CUT/KEEP VM OFF')
        if self.initial is None:
            self.initial=s;self.since=t
            if not policy.inhibited(s) or not s['output_inhibited'] or s['intent'] or s['command']:raise RuntimeError('Initial idle inhibition missing: CUT VM')
            self.cue('wait','WAIT: keep Dead-man RELEASED/Neutral. Up to30s for stable READY. '+('VM physically OFF; K0 only if explicitly cued.' if self.mode=='baseline-vm-off' else 'No K0/reset/retry; free hand stays at independent VM cutoff.'),e,out)
        if previous and any(s[k]<previous[k] for k in ['tick','starts','generation','comm_soft']):
            raise RuntimeError('Target reset/counter rollback: CUT/KEEP VM OFF')
        if not s['initialized'] or not s['feedback_valid']:raise RuntimeError('Invalid initialization/feedback: CUT/KEEP VM OFF')
        if self.mode=='baseline-vm-off':
            if not policy.inhibited(s) or s['intent'] or s['command'] or s['starts']!=self.initial['starts'] or s['generation']!=self.initial['generation'] or not s['output_inhibited']:
                raise RuntimeError('Powered-profile VM-OFF baseline output/authority violation')
        else:
            expected_stop_hold=(self.phase=='WAIT_END' and policy.inhibited(s) and not s['command'] and not s['intent']) or self.safe_terminal_stop(s)
            if s['icr_fault'] or s['faults'] or (s['comm_hold'] and not expected_stop_hold):
                names={1:'LINK_TIMEOUT',2:'TRANSPORT',3:'EXHAUSTED',4:'MOTION'}
                raise RuntimeError(f"Fault/communication hold: ICR={names.get(s['icr_fault'],'OK')}({s['icr_fault']}), backend={s['faults']}, comm_hold={s['comm_hold']}, session={s['session_hi']:08x}:{s['session_lo']:08x}, seq={s['sequence']}; RELEASE and CUT VM; no K0/retry")
            if any(s[k]>self.initial[k] for k in ['comm_soft','comm_hard','uart_errors','parse_errors','overflows']):raise RuntimeError('New communication incident: RELEASE and CUT VM; no retry')
            if s['starts']>self.initial['starts']+1 or s['generation']>self.initial['generation']+1:raise RuntimeError('Unexpected additional START: CUT VM')
        limit=60 if self.phase=='WAIT_REPORT' else 15 if self.phase=='WAIT_GESTURE' else 30
        if self.phase!='PULSE' and t-self.since>limit:raise RuntimeError(self.phase+' operator window expired: RELEASE and CUT/KEEP VM OFF')
        if self.phase=='WAIT_READY':
            if not policy.inhibited(s) or not s['output_inhibited'] or s['intent'] or s['command'] or s['starts']!=self.initial['starts'] or s['generation']!=self.initial['generation']:raise RuntimeError('Unexpected authority before PRESS cue: CUT VM')
            fault=s['icr_fault'] or s['faults']
            ready=s['icr_state']==1 and not(fault or s['comm_hold'])
            if ready:
                if self.ready_ref is None or policy.session(s)!=policy.session(self.ready_ref):self.ready_ref=s;self.ready_since=s['tick']
                if s['tick']-self.ready_since>=2000 and policy.progressed(s,self.ready_ref):
                    if self.mode=='baseline-vm-off':
                        self.phase='DONE';self.ending=e
                        self.cue('baseline_done',self.baseline_done_text or 'BASELINE READY/inhibited + source progress VERIFIED. Keep VM physically OFF; no Hand press. Save evidence for preflight.',e,out);return False
                    self.press_ref=s;self.change('WAIT_PRESS',e)
                    self.cue('press',f'READY. PRESS DEAD-MAN at Neutral and HOLD. Up to30s; at least5s preparation. WAIT for verified-intent {self.direction.upper()} cue. Other hand at cutoff.',e,out)
            else:
                self.ready_ref=None;self.ready_since=None
                if fault:
                    if s['icr_fault'] not in (1,2,4) or s['faults']&(1|32|64):raise RuntimeError('Nonrecoverable baseline fault: keep VM OFF; no reset loop')
                    if self.k0_cued and previous and not previous['icr_fault']:raise RuntimeError('New hard fault after baseline recovery: keep VM OFF')
                    # A legitimate retirement may change session before K0. Need
                    # two observations proving source progress IN that session;
                    # neither a session change nor RX bytes alone qualify K0.
                    if self.recovery_ref is None or policy.session(s)!=policy.session(self.recovery_ref):self.recovery_ref=s
                    progress=policy.progressed(s,self.recovery_ref)
                    if not self.k0_cued and not progress:
                        self.cue('wait_source','WAIT SOURCE: hard fault remains latched. K0 cue requires accepted source sequence AND RX progress in the current session; RX bytes alone are insufficient. Keep released/Neutral, VM OFF; no unscheduled reset/K0.',e,out)
                    if not self.k0_cued and s['stationary_ms']>=200 and progress:
                        self.cue('k0','VM OFF ONLY: keep RELEASED/Neutral; K0 ONCE (~0.5s), then WAIT. Do not press Dead-man. No reset loop.',e,out);self.k0_cued=True
        elif self.phase=='WAIT_PRESS':
            if policy.session(s)!=policy.session(self.press_ref) or not policy.inhibited(s) or not s['output_inhibited'] or s['command'] or s['icr_state']!=1:raise RuntimeError('Neutral press gate lost: RELEASE and CUT VM')
            if t-self.since>=5 and s['intent'] and policy.progressed(s,self.press_ref):
                self.intent_ref=s;self.change('WAIT_GESTURE',e)
                action=('Once wheels turn briefly (about1s), RELEASE the button while keeping this pose; keep VM ON until STOP SAVED, then cut on cue. Do not wait to read the screen. Any abnormality: cut immediately; STOP stays unverified.' if self.release_stop else 'Keep held until RELEASE/CUT cue. Observe wheels, free hand at cutoff; never wait for a RUNNING snapshot.')
                self.cue('direction','Fresh Neutral intent VERIFIED. '+self.pose+' naturally (up to15s). '+action,e,out)
        elif self.phase=='WAIT_GESTURE':
            if policy.session(s)!=policy.session(self.intent_ref) or s['intent']!=self.intent_ref['intent']:raise RuntimeError('Fresh intent/session lost: RELEASE and CUT VM')
            if s['command'] not in (0,self.command):raise RuntimeError('Wrong direction command: RELEASE and CUT VM')
            if s['starts']==self.initial['starts'] and s['generation']==self.initial['generation'] and any(s[k] for k in ['drive_permit','pi_enabled_mask','duty_right','duty_left','stby','ccr1','ccr2']):raise RuntimeError('Output without new START proof: RELEASE and CUT VM')
            if s['starts']!=self.initial['starts'] or s['generation']!=self.initial['generation']:
                if not (s['starts']==self.initial['starts']+1 and s['generation']==self.initial['generation']+1 and s['request']==self.press_ref['request']+1 and policy.progressed(s,self.intent_ref)
                        and s['icr_state']==2 and s['authorized']==s['drive_permit']==1 and s['pi_enabled_mask']==3 and s['command']==self.command and s['motion_state']==self.motion_state and s['motion_reason']==2
                        and s['target_right_millirpm']==self.right and s['target_left_millirpm']==self.left):raise RuntimeError('START/targets proof inconsistent: RELEASE and CUT VM')
                self.start_proof=e;self.change('PULSE',e)
                age=(s['tick']-s['start_ms'])&0xffffffff
                self.release_at=t+max(0,(1000-age)/1000)
        if self.release_stop and self.start_proof:
            # Wrong input/timeout/fault cannot be converted into a release PASS.
            # The general fault/error gates above execute before this branch.
            if self.phase in ('PULSE','WAIT_END') and not self.safe_terminal_stop(s):
                goal=self.start_proof['snapshot']
                if (s['starts']!=goal['starts'] or s['generation']!=goal['generation'] or
                    policy.session(s)!=policy.session(goal) or s['intent']!=goal['intent'] or s['command']!=self.command or
                    s['target_right_millirpm']!=self.right or s['target_left_millirpm']!=self.left or not s['authorized']):
                    raise RuntimeError('Motion changed without observed STOP: CUT VM; release STOP NOT VERIFIED')
                self.last_active=e
                if s['stby'] and not s['output_inhibited']:self.output_proof=e
                if (s['monitor_state']==2 and s['speed_right_millirpm']*self.right>0 and s['speed_left_millirpm']*self.left>0
                    and s['authorized']==s['drive_permit']==s['stby']==1 and s['pi_enabled_mask']==3 and not s['output_inhibited']):self.feedback_proof=e
                if not self.release_cued and (self.feedback_proof or t>=self.release_at):
                    self.release_cued=True;self.change('WAIT_END',e)
                    self.cue('release_button','RELEASE BUTTON; hold the direction pose. Keep VM ON for independent STOP observation. Do not watch the terminal. Cut immediately if abnormal; no K0/new press.',e,out)
            return self.observe_release_stop(e,out)
        if self.phase=='PULSE':
            goal=self.start_proof['snapshot']
            if not (s['starts']==goal['starts'] and s['generation']==goal['generation'] and policy.session(s)==policy.session(goal) and s['intent']==goal['intent'] and s['command']==1 and s['target_right_millirpm']==s['target_left_millirpm']==30000):raise RuntimeError('Pulse command/authority changed: RELEASE and CUT VM')
            if s['stby'] and not s['output_inhibited']:self.output_proof=e
            if (s['monitor_state']==2 and s['speed_right_millirpm']>0 and s['speed_left_millirpm']>0
                    and s['authorized']==s['drive_permit']==s['stby']==1 and s['pi_enabled_mask']==3 and not s['output_inhibited']):self.feedback_proof=e
            if self.feedback_proof or t>=self.release_at:
                self.release_cued=True;self.change('WAIT_END',e)
                self.cue('release_cut_VM',('Real encoder feedback/Monitor confirmation SAVED. ' if self.feedback_proof else 'Short pulse budget reached; startup feedback NOT confirmed. ')+'RELEASE NOW and CUT VM with the other hand. Keep pose, then Neutral. No K0/new press/retry.',e,out)
        elif self.phase=='WAIT_END':
            goal=self.start_proof['snapshot']
            if s['starts']!=goal['starts'] or s['generation']!=goal['generation']:raise RuntimeError('Additional START after release: CUT VM')
            if t-self.since>=2 and not policy.inhibited(s):raise RuntimeError('Output/authority remains after release cue: CUT/KEEP VM physically OFF')
            if policy.inhibited(s) and not s['comm_hold'] and not s['intent'] and not s['command'] and s['rx_bytes']>goal['rx_bytes']:
                if self.safe_since is None:self.safe_since=t
                if t-self.safe_since>=1 and t-self.since>=2:
                    self.ending=e;self.phase='DONE'
                    self.cue('done','DONE: safe inhibited ending SAVED. Keep VM physically OFF and Hand released/Neutral. Report actual wheel directions and cutoff; offline review, no automatic powered PASS.',e,out);return False
            else:self.safe_since=None
    def baseline_pass(self):
        return bool(self.mode=='baseline-vm-off' and self.phase=='DONE' and self.ending)

class TerminalConfirm:
    """Only the user's terminal, never a board serial port. No blocking wait."""
    def arm(self):termios.tcflush(sys.stdin.fileno(),termios.TCIFLUSH)
    def poll(self,report=False):
        if not select.select([sys.stdin],[],[],0)[0]:return None if report else False
        line=sys.stdin.readline()
        if line=='':raise RuntimeError('Operator terminal closed: CUT VM')
        if report:
            words=line.strip().lower().split()
            if len(words)!=2 or any(w not in ('yes','no') for w in words):
                raise RuntimeError('Expected yes/no yes/no after VM OFF; preserve evidence, no automatic acceptance')
            return tuple(w=='yes' for w in words)
        return line.strip()==''

class IdleVMOn:
    """No-motion observation after operator-controlled boot with VM stable.
    Does not power/reset a board, recover a hard latch, or enter a press phase.
    Physical VCC-before-VM sequencing and cutoff remain operator requirements.
    """
    def __init__(self,image):
        self.op=policy.Operator('baseline',image)
        self.initial=None;self.last=None;self.phase='WAIT_READY';self.since=None
        self.reference=None;self.ready_at=None;self.check_pass=None
    def summary(self):
        return dict(phase=self.phase,VM_idle_check=self.check_pass,READY_window_s=30,
                    stable_READY_observation_s=10,motion_during_check=False,
                    K0_allowed=False,VM_state='Operator-confirmed; no physical VM telemetry')
    def __call__(self,e,out,run):
        if self.phase=='DONE':return False
        s=e['snapshot'];t=e['host_elapsed_s'];previous=self.last;self.last=s
        if self.initial is None:
            self.initial=s;self.since=t
            terminal_cue(self.op,'idle_wait','VM already ON/stable: keep Hand RELEASED/Neutral. WAIT up to30s for READY, then10s idle observation. NO K0, press, gesture or reset. Free hand at cutoff.',e,out)
        if hw.safe_snapshot(s,'powered',0xB2000003) or not s['initialized'] or not s['feedback_valid']:
            raise RuntimeError('Idle profile/initialization/feedback violation: CUT VM')
        if not policy.inhibited(s) or not s['output_inhibited'] or any(s[k] for k in ['intent','command','starts','generation']):
            raise RuntimeError('Idle output/authority/START violation: CUT VM')
        if s['icr_fault'] or s['faults']:
            raise RuntimeError(f"Idle fault: ICR={s['icr_fault']}, backend={s['faults']}; CUT VM, no K0/reset/retry")
        if previous and any(s[k]<previous[k] for k in ['tick','sample_id','rx_bytes','recoveries','comm_soft','comm_hard','uart_errors','parse_errors','overflows']):
            raise RuntimeError('Idle runtime/counter rollback: CUT VM')
        if policy.session(s)!=policy.session(self.initial) or s['recoveries']!=self.initial['recoveries'] or any(s[k]!=self.initial[k] for k in ['comm_soft','comm_hard','uart_errors','parse_errors','overflows']):
            raise RuntimeError('Idle session/recovery/communication incident: CUT VM; no K0/retry')
        ready=s['icr_state']==1 and not s['comm_hold'] and s['stationary_ms']>=200
        if self.phase=='WAIT_READY':
            if t-self.since>30:raise RuntimeError('Idle READY window expired: CUT VM; no K0/retry')
            if ready:
                self.reference=e;self.ready_at=t;self.phase='OBSERVE'
                terminal_cue(self.op,'idle_ready','READY with VM ON. Continue RELEASED/Neutral for10s; NO press/K0/motion.',e,out)
        elif not ready or s['comm_resyncs']!=self.reference['snapshot']['comm_resyncs']:
            raise RuntimeError('Idle READY/source context lost: CUT VM; no retry')
        if self.phase=='OBSERVE' and t-self.ready_at>=10:
            b=self.reference['snapshot']
            if not policy.progressed(s,b):raise RuntimeError('No idle accepted-source progress: CUT VM')
            self.check_pass=dict(status='PASS observed READY/communication/output inhibition with VM already ON; requires operator confirmation/offline review',
                                 reference=self.reference,ending=e,observation_s=t-self.ready_at,
                                 delta={k:s[k]-b[k] for k in ['tick','sample_id','rx_bytes','sequence','comm_soft','comm_resyncs','comm_hard','uart_errors','parse_errors','overflows','recoveries','starts','generation']},
                                 motion_during_check=False,VM_voltage_measured_by_helper=False,
                                 limitation='Does not capture the physical boot/power edge or establish powered motion/STOP acceptance')
            (out/'VM_idle_check.json').write_text(json.dumps(self.check_pass,indent=2)+'\n')
            self.phase='DONE'
            terminal_cue(self.op,'idle_PASS','IDLE VM-ON PASS: READY/source progress, STBY/CCRs/authority/START0 SAVED. No motion phase. CUT VM; return evidence for FORWARD admission.',e,out)
            return False

class FirstForward:
    """One capture spans live VM-OFF recovery, physical VM confirmation and trial.
    No reset is sent; physical VM state remains an explicit operator attestation.
    A historical baseline file cannot replace the live same-runtime recovery gate.
    """
    def __init__(self,image,confirm=None,verify_vm_on=False,then_forward=False,vm_on_window=30,
                 direction='forward',release_stop=False,report=None):
        self.baseline=Capture('baseline-vm-off',image,'Live VM-OFF READY/source proof SAVED. Keep Hand RELEASED/Neutral; next cue is VM ON, not a press.')
        self.trial=Capture('first-forward',image,direction=direction,release_stop=release_stop,
                           report=(report or TerminalConfirm()) if release_stop else None)
        self.control=policy.Operator('baseline',image)
        self.op=SimpleNamespace(events=[]);self.confirm=confirm or TerminalConfirm()
        self.phase='VM_OFF_RECOVERY';self.last=None;self.reference=None;self.power_cue=None;self.power_confirmation=None;self.since=None;self.abort_context=None
        self.verify_vm_on=verify_vm_on;self.then_forward=then_forward;self.vm_on_window=vm_on_window
        self.check_reference=None;self.check_since=None;self.check_pass=None
    @property
    def release_cued(self):return self.trial.release_cued
    def baseline_pass(self):return False
    def summary(self):
        return dict(phase=self.phase,live_VM_OFF=self.baseline.summary(),power_on_cue=self.power_cue,
                    power_on_confirmation=self.power_confirmation,powered_trial=self.trial.summary(),
                    abort_context=self.abort_context,VM_state='Operator-confirmed; no physical VM telemetry',
                    VM_switch_check=self.check_pass,VM_on_operator_window_s=self.vm_on_window,
                    VM_on_observation_s=10 if self.verify_vm_on else None,
                    motion_after_check_authorized=self.then_forward if self.verify_vm_on else True,
                    no_reset_flash_or_auto_retry=True)
    def __call__(self,e,out,run):
        self.last=e['snapshot']
        try:return self.step(e,out,run)
        finally:
            self.op.events=sorted(self.baseline.op.events+self.control.events+self.trial.op.events,key=lambda x:x['host_utc'])
            (out/'operator_events.json').write_text(json.dumps(self.op.events,indent=2)+'\n')
    def step(self,e,out,run):
        s=e['snapshot'];t=e['host_elapsed_s']
        if self.phase=='DONE':return False
        if self.phase=='VM_OFF_RECOVERY':
            if self.baseline(e,out,run) is False:
                self.reference=s;self.since=t;self.phase='WAIT_VM_ON';self.confirm.arm();self.power_cue=e
                next_step='keep RELEASED/Neutral throughout the no-motion check.' if self.verify_vm_on else 'WAIT for PRESS cue.'
                terminal_cue(self.control,'enable_VM','LIVE VM-OFF recovery PASS. Hand stays RELEASED/Neutral. Enable ONLY motor VM once; watch for idle twitch. Then press ENTER to confirm VM ON, place free hand at cutoff and '+next_step+f' Up to{self.vm_on_window}s. No logic USB/reset changes.',e,out)
            return
        b=self.reference
        # Ordinary session renewal also retires the proof: never silently re-arm
        # across a source interruption or reboot after the physical VM-ON cue.
        changed=policy.session(s)!=policy.session(b)
        rollback=any(s[k]<b[k] for k in ['tick','sample_id','recoveries','uart_errors','comm_soft','comm_hard'])
        expected_release_retirement=(self.phase=='POWERED_TRIAL' and not rollback and
                                     ((self.trial.phase=='WAIT_END' and policy.inhibited(s) and not s['command'] and not s['intent'])
                                      or self.trial.safe_terminal_stop(s)))
        if (changed and not expected_release_retirement) or rollback:
            self.abort_context={'phase':self.phase,'reference':b,'current':s,'session_changed':changed,'counter_rollback':rollback,
                                'interpretation':'Runtime/source context changed after VM ON cue; restart is supported when counters also roll back. This does not uniquely prove electrical cause.'}
            raise RuntimeError('Runtime/session changed after VM ON cue: RELEASE and CUT VM; no reset/retry')
        if self.phase in ['WAIT_VM_ON','VM_ON_OBSERVE']:
            if self.phase=='WAIT_VM_ON' and t-self.since>self.vm_on_window:raise RuntimeError('VM ON confirmation window expired: CUT/KEEP VM OFF')
            if (not policy.inhibited(s) or not s['output_inhibited'] or s['command'] or s['intent'] or not s['initialized'] or not s['feedback_valid']
                    or s['icr_state']!=1 or s['icr_fault'] or s['faults'] or s['comm_hold']
                    or s['starts']!=b['starts'] or s['generation']!=b['generation']
                    or any(s[k]>b[k] for k in ['comm_soft','comm_resyncs','comm_hard','uart_errors','parse_errors','overflows'])):
                self.abort_context={'phase':self.phase,'reference':b,'current':s,'interpretation':'Fault/hold/error/authority after VM ON cue; capture does not independently measure switch timing.'}
                raise RuntimeError(f"Fault/unsafe state during VM ON: ICR={s['icr_fault']}, backend={s['faults']}, hold={s['comm_hold']}, seq={s['sequence']}; CUT VM, no K0/retry")
            if self.phase=='VM_ON_OBSERVE':
                if t-self.check_since>=10:
                    if not policy.progressed(s,self.check_reference):raise RuntimeError('No source progress during VM ON observation: CUT VM')
                    self.check_pass={'status':'PASS observed logical VM transition; requires operator confirmation/offline review',
                                     'reference':self.reference,'confirmation':self.power_confirmation,'ending':e,
                                     'observation_s':t-self.check_since,
                                     'delta':{k:s[k]-self.reference[k] for k in ['tick','sample_id','rx_bytes','sequence','comm_soft','comm_resyncs','comm_hard','uart_errors','parse_errors','overflows','starts','generation']},
                                     'motion_during_check':False,'VM_voltage_measured_by_helper':False}
                    (out/'VM_switch_check.json').write_text(json.dumps(self.check_pass,indent=2)+'\n')
                    terminal_cue(self.control,'VM_switch_check_PASS','VM OFF→ON CHECK PASS: same session, source progressing, no hold/error/authority/START. '+('Continue now to fresh Neutral press/FORWARD cues; no extra VM toggle.' if self.then_forward else 'No motion phase. Keep Hand RELEASED/Neutral and CUT VM; return evidence.'),e,out)
                    if self.then_forward:
                        self.phase='POWERED_TRIAL';self.trial(e,out,run)
                    else:self.phase='DONE';return False
                return
            if self.confirm.poll():
                self.power_confirmation=e
                if self.verify_vm_on:
                    self.phase='VM_ON_OBSERVE';self.check_reference=s;self.check_since=t
                    terminal_cue(self.control,'VM_ON_confirmed','VM ON confirmed. NO DEAD-MAN/GESTURE: keep RELEASED/Neutral for10s observation; free hand at cutoff. No K0/reset.',e,out)
                else:
                    self.phase='POWERED_TRIAL'
                    terminal_cue(self.control,'VM_ON_confirmed','VM ON confirmed by operator. Keep RELEASED/Neutral and free hand at cutoff; live READY/source is checked again before PRESS.',e,out)
                    self.trial(e,out,run)
            return
        if self.phase=='POWERED_TRIAL':
            result=self.trial(e,out,run)
            if result is False:self.phase='DONE';return False
        elif self.phase=='DONE':return False

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mode',choices=['verify-preflight','baseline-vm-off',*TRIALS,'vm-on-check','idle-vm-on'])
    ap.add_argument('--vm-off-confirmed',action='store_true')
    ap.add_argument('--vm-on-confirmed',action='store_true',help='idle-vm-on only: VM already stable; no K0 or motion')
    ap.add_argument('--preflight',type=Path)
    ap.add_argument('--manifest',type=Path,default=M)
    ap.add_argument('--session',type=Path,default=R/'docs/testing/evidence/B_LITE/hardware/powered_bench')
    ap.add_argument('--stlink',default='37FF71064E57343643E71443')
    ap.add_argument('--vm-on-window',type=int,help='new direction trials/vm-on-check:30..60s switch/Enter window (default60)')
    ap.add_argument('--then-forward',action='store_true',help='vm-on-check only: fresh FORWARD after a successful check')
    a=ap.parse_args();direction=TRIALS.get(a.mode);release_stop=bool(direction and direction!='forward')
    if a.mode=='baseline-vm-off' and not a.vm_off_confirmed:ap.error('Baseline requires physical VM OFF')
    if a.mode!='baseline-vm-off' and not a.preflight:ap.error('Completed physical preflight record required; no device access')
    if a.mode=='idle-vm-on' and (not a.vm_on_confirmed or a.vm_off_confirmed):ap.error('idle-vm-on requires --vm-on-confirmed and cannot declare VM OFF')
    if a.mode!='idle-vm-on' and a.vm_on_confirmed:ap.error('--vm-on-confirmed requires idle-vm-on')
    if (direction or a.mode=='vm-on-check') and (not a.vm_off_confirmed or not sys.stdin.isatty()):ap.error('Start VM physically OFF; interactive terminal and --vm-off-confirmed required')
    if not release_stop and a.mode!='vm-on-check' and a.vm_on_window is not None:ap.error('--vm-on-window requires a new direction trial or vm-on-check')
    if a.mode!='vm-on-check' and a.then_forward:ap.error('--then-forward requires vm-on-check')
    if a.vm_on_window is not None and not 30<=a.vm_on_window<=60:ap.error('VM ON window must be30..60s')
    v=policy.load(a.manifest);p=preflight(a.preflight,a.manifest) if a.mode!='baseline-vm-off' else None
    if a.mode=='verify-preflight':print('PASS recorded physical/Hand/baseline gates and full candidate hashes; no device accessed.');return
    image=next(x for x in v['profiles']['powered']['artifacts'] if x['path'].endswith('.bin'))
    if direction:
        observer=FirstForward(image,direction=direction,release_stop=release_stop,vm_on_window=(a.vm_on_window or 60) if release_stop else 30)
    elif a.mode=='vm-on-check':observer=FirstForward(image,verify_vm_on=True,then_forward=a.then_forward,vm_on_window=a.vm_on_window or 60)
    elif a.mode=='idle-vm-on':observer=IdleVMOn(image)
    else:observer=Capture(a.mode,image)
    a.session.mkdir(parents=True,exist_ok=True)
    out=Path(tempfile.mkdtemp(prefix=a.mode+'_',dir=a.session));error=None;old=sys.argv
    print('VM ON idle only; no K0/press.' if a.mode=='idle-vm-on' else 'START WITH VM OFF; Hand RELEASED/Neutral. Keep logic USB unchanged, wheels secured off ground and independent cutoff reachable.',flush=True)
    try:
        if release_stop:
            print(direction.upper()+': WAIT -> VM ON/Enter (60s) -> PRESS Neutral -> verified intent -> tilt naturally (15s). After about1s actual wheel rotation RELEASE BUTTON, keep pose and VM ON until STOP/CUT cue. Cut immediately if abnormal. Then Neutral and report with VM OFF. No retry.',flush=True)
            print('Identity readback first, VM OFF; existing bounded30s. No VM/press cue before full identity and live gates pass.',flush=True)
        seconds='300' if release_stop else '50' if a.mode=='idle-vm-on' else '35' if a.mode=='baseline-vm-off' else '240' if a.mode=='vm-on-check' else '180'
        sys.argv=['b2_hardware','--capture','--phase','powered','--manifest',str(a.manifest),'--session',str(out),'--stlink',a.stlink,'--seconds',seconds,'--interval','0.05','--quiet','--allow-fault','1','2','4']
        if release_stop:sys.argv+=['--startup-vm-off-confirmed']
        hw.main(observer)
        if a.mode=='baseline-vm-off' and not observer.baseline_pass():raise RuntimeError('No final stable READY/source proof; VM remains OFF')
        if direction and observer.phase!='DONE':raise RuntimeError('Trial incomplete; CUT VM; no hardware PASS')
        if a.mode in ['vm-on-check','idle-vm-on'] and (observer.phase!='DONE' or observer.check_pass is None):raise RuntimeError('Check incomplete; CUT VM; no acceptance')
    except (Exception,KeyboardInterrupt) as ex:error=repr(ex)
    finally:
        sys.argv=old;combined=None
        if release_stop:
            trial=observer.trial;report=trial.operator_report or {};motion=bool(trial.start_proof and trial.feedback_proof and trial.output_proof)
            combined={'direction':direction,'motion_evidence_saved':motion,'logical_STOP_and_inhibition_saved':bool(trial.stop_proof),
                      'physical_direction_operator_confirmed':report.get('direction_correct'),
                      'physical_release_before_VM_cut_operator_confirmed':report.get('button_release_stopped_before_VM_cut'),
                      'direction_evidence_complete_for_review':motion and report.get('direction_correct') is True,
                      'release_STOP_evidence_complete_for_review':motion and bool(trial.stop_proof) and report.get('button_release_stopped_before_VM_cut') is True,
                      'hardware_PASS_automatic':False,'physical_STOP_latency_measured':False}
        result={'mode':a.mode,'manifest_sha256':hw.sha(a.manifest),'error':error,
                'baseline_gate_pass':a.mode=='baseline-vm-off' and error is None and observer.baseline_pass(),
                'preflight':p,'events':observer.op.events,'last_snapshot':observer.last,'state_driven':observer.summary(),
                'trial_sequence_complete':bool(direction or (a.mode=='vm-on-check' and a.then_forward)) and error is None and observer.phase=='DONE',
                'direction':direction,'helper_sha256':hw.sha(Path(__file__)),'notifications':'terminal text only',
                'direction_STOP_evidence':combined,'VM_switch_check_pass':getattr(observer,'check_pass',None) if a.mode=='vm-on-check' else None,
                'then_forward_requested':a.then_forward,'VM_idle_check_pass':observer.check_pass if a.mode=='idle-vm-on' else None,
                'hardware_acceptance':'Actual actions and offline review required; no automatic powered PASS',
                'limitation':'Capture cannot cut VM. A cue is not a button edge. Independent release STOP needs source STOP/output inhibition and operator confirmation of held pose/VM ON until wheels stop. Firmware4s request/440ms Monitor/freshness/duty/hard faults unchanged. No physical STOP latency measured.'}
        (out/'operator_result.json').write_text(json.dumps(result,indent=2)+'\n')
        (out/'operator_manifest.json').write_text(json.dumps({'manifest_sha256':hw.sha(a.manifest),'files':{str(f.relative_to(out)):{'bytes':f.stat().st_size,'sha256':hw.sha(f)} for f in out.rglob('*') if f.is_file()}},indent=2)+'\n')
        print(('CASE EVIDENCE SAVED; VM OFF; offline review required. Evidence: ' if error is None else 'RELEASE Hand; CUT/KEEP VM OFF. No retry. Evidence: ')+str(out),flush=True)
    if error:raise SystemExit(error)

if __name__=='__main__':main()
