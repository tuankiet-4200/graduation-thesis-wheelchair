"""Pure host evidence observer. Never sends commands, input, confirmations or resumes."""
from .events import CampaignAbort as StopSession, FirstAbnormality
class TurnSequence:
    def __init__(self):
        self.policy=FirstAbnormality()
        self.phase='LEFT';self.stage=1;self.pending=0;self.confirmed=0;self.completed=0
        self.gate_at=None;self.ready=0;self.startups=0;self.starts=[];self.left_pending=None;self.right_pending=None
    def feed(self,e):
        self.policy.ensure_clear()
        try:self._feed(e)
        except StopSession as exc:self.policy.reject(str(exc),e)
    def _feed(self,e):
        name=e['event']
        self.policy.feed(e)
        if name=='STARTUP':
            self.startups+=1
            if self.startups!=1:raise StopSession('Application restarted')
        elif name=='READY':
            self.ready+=1
            if self.ready!=1 or e.get('keyboard_stop_only',False):raise StopSession('Unexpected READY/fallback')
        elif name=='PENDING_CONFIRMATION':
            expected='TURN_LEFT' if self.stage==1 else 'TURN_RIGHT'
            if self.phase not in ('LEFT','RIGHT') or self.pending!=self.stage-1 or self.confirmed!=self.stage-1 or e['command'].get('intent')!=expected or e['command'].get('angle_deg')!=90 or self.ready!=1:
                raise StopSession('Wrong/repeated/out-of-gate pending movement')
            self.pending+=1
            if self.stage==1:self.left_pending=e
            else:self.right_pending=e
        elif name=='CONFIRM_RESULT':
            response=e.get('response') or {}
            if self.phase not in ('LEFT','RIGHT') or self.pending!=self.stage or self.confirmed!=self.stage-1 or response.get('authority')!='ACCEPTED' or response.get('state')!='ACTIVE' or response.get('mode')!='VOICE' or not response.get('active'):
                raise StopSession('Wrong/repeated/unaccepted confirmation')
            self.confirmed+=1
        elif name=='TERMINAL':
            if self.phase not in ('LEFT','RIGHT') or self.confirmed!=self.stage or self.completed!=self.stage-1 or e.get('state')!='COMPLETED' or e.get('response',{}).get('authority')!='COMPLETED':
                raise StopSession('Turn did not independently reach central COMPLETED')
            self.completed+=1;self.phase='WAIT_PAUSE' if self.stage==1 else 'COMPLETE'
        elif name=='STOP':
            if self.phase not in ('WAIT_PAUSE','SETTLING','COMPLETE') or not e.get('confirmed'):
                raise StopSession('Unexpected/fallback/unconfirmed STOP during turn stage')
            if self.phase!='COMPLETE' and e.get('reason')!='operator pause before mode change':raise StopSession('Unexpected pre-gate STOP cause')
        elif name=='PAUSED':
            if self.phase!='WAIT_PAUSE' or not e.get('STOP_confirmed'):raise StopSession('Pause not after successful Left completion')
            self.phase='SETTLING'
        elif name=='LISTENING':
            if self.phase!='WAIT_RESUME' or e.get('at_monotonic_s',-1)<self.gate_at:raise StopSession('Early/unexpected resume; gate not released')
            self.phase='RIGHT'
        elif name=='TRANSPORT_END':
            for t in e.get('request_trace',[]):
                if t['type']=='START':
                    if t.get('authority')!='ACCEPTED':raise StopSession('START not accepted')
                    self.starts.append(t)
            if len(self.starts)>self.confirmed or len(self.starts)>2:raise StopSession('Unexpected START trace count')
    def permit_right(self,at):
        self.policy.ensure_clear()
        if self.phase!='SETTLING' or self.completed!=1 or len(self.starts)!=1:
            self.policy.reject('Right gate before completed/paused Left',{'event':'RIGHT_GATE_REQUEST','at':at})
        self.gate_at=at;self.stage=2;self.phase='WAIT_RESUME'
    def finish(self):
        self.policy.ensure_clear()
        if (self.phase,self.ready,self.startups,self.pending,self.confirmed,self.completed,len(self.starts))!=('COMPLETE',1,1,2,2,2,2):
            self.policy.reject('Incomplete persistent two-turn session',{'event':'CAMPAIGN_FINISH'})
