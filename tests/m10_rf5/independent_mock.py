"""File-only devices for the exact two independent launchers; no real IO."""
from pathlib import Path
import os,sys,time
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tests/m10_rf5'))
from mock_io import IO as OldIO
from m10_rf5_operator import load,save,UTC
class IO(OldIO):
    mock=True
    def prompt(self,text):
        self.trace('prompt',text=text)
        if os.getenv('M10_MOCK_USE_REAL_C0_INPUT')=='1':return input(text)
        if 'physically disconnected throughout' in text:return 'VM OFF'
        if 'DEPLOYED RF5' in text:return 'DEPLOYED RF5'
        if 'Home NetworkManager' in text:return 'MockHome'
        if 'Final closing gate' in text:return 'BAD' if self.role_case=='missing_vm' else 'VM OFF'
        if 'AUTHORIZE MODE HAND' in text or 'AUTHORIZE MODE VOICE' in text:
            self.trace('manual_mode_authorization',target='HAND' if 'MODE HAND' in text else 'VOICE');return ''
        if 'CONFIRM K0 BLOCKED' in text:
            self.trace('manual_K0',held=True)
            if self.role_case=='held_k0_recovers':self.set('fault',False);self.set('recoveries',1)
            return ''
        if 'CONFIRM RECOVERED' in text:
            self.trace('manual_K0',held=False)
            if self.role_case!='recovery_missing':self.set('fault',False);self.set('recoveries',1)
            return ''
        if 'AUTHORIZE ONE MONITOR START' in text:self.trace('manual_START_authorization');return ''
        if 'ONE MONITOR START' in text:return 'ONE MONITOR START VM OFF'
        if 'Type ARM ONLY' in text:return 'ARM ONLY'
        raise AssertionError('Unexpected prompt '+text)
    def operator_physical_action(self,held):
        self.trace('mock_operator_physical_action',held=held)
        if self.role_case=='physical_missing' and held:return
        self.set('held',held)
    def serial(self,role):
        port=super().serial(role);owner=self
        class Port:
            last_hand=0
            replay_start=None
            replay_index=0
            def read(self,n):
                # Reuse early cold-open corruption, fault/reset and queue model;
                # substitute production-shaped periodic CONTROL_INPUT diagnostics.
                if owner.role_case=='console_replay' or (owner.role_case=='admission_early_press' and role=='hand'):
                    import m10_rf5_operator as op
                    root=op.ROOT/'docs/testing/evidence/B_LITE/hardware/m10_rf5'/('held_source_vmoff_20261218_02' if owner.role_case=='admission_early_press' else 'held_source_vmoff_20261218_01')
                    rows=op.rows(root/'console/rx.jsonl');origin=rows[0]['monotonic_s'];rows=[x for x in rows if x['role']==role]
                    if self.replay_start is None:self.replay_start=time.monotonic()
                    if self.replay_index<len(rows) and time.monotonic()-self.replay_start>=rows[self.replay_index]['monotonic_s']-origin:
                        row=rows[self.replay_index];self.replay_index+=1;return bytes.fromhex(row['hex'])
                    return b''
                data=port.read(n)
                if role=='hand' and b'CONTROL_INPUT' in data:
                    held=owner.get('held',False);state='FORWARD' if held else 'NEUTRAL'
                    raw=0 if held else 1;db=2 if held else 1
                    if owner.role_case=='bad_held_proof' and held:raw=1;db=1
                    return f'I gesture: CONTROL_INPUT state={state} reason=OK cal=1 need_neutral=0 btn[ok/raw/db/why/q/intent/age]=1/{raw}/{db}/5/1/0/1\n'.encode()
                return data
            def write(self,data):
                owner.trace('serial_write',role=role,hex=data.hex());assert role=='bridge'
                mode=1 if b'hand' in data else 4
                req=owner.get('requests')+1;owner.set('requests',req)
                if owner.role_case=='mode_no_ack' and req==2:return len(data)
                if owner.role_case=='no_ack':return len(data)
                owner.set('selected',mode)
                if owner.role_case=='held_start' and mode==1:owner.set('starts',1)
                epoch=16+req
                owner.send('bridge',f'I voice: MODE_RESULT request={req} outcome=10 selected={mode} state={3 if owner.get("fault",False) else 0} session={epoch:016x}\n')
                return len(data)
            def close(self):port.close()
        return Port()
    def child(self,argv,env,out):
        assert '--interactive-mic' not in argv
        scope=load(self.p/'pins.json')['independent_scope'];assert scope=='f01','Held scope cannot start PC/UDP'
        if self.role_case=='stop_timeout' and '--text' in argv and 'Stop' in argv:
            c=super().child(argv,env,out)
            def communicate(timeout=None):c.returncode=2;return ('UNCERTAIN: UDP STOP timed out\n',None)
            c.communicate=communicate;return c
        c=super().child(argv,env,out)
        if 'Forward' in argv:
            original=c.poll
            def poll():
                if self.role_case=='unexpected_pc_exit':
                    if c.returncode is None:c.stdout.q.put(None)
                    c.returncode=7;return 7
                return original()
            c.poll=poll
        return c
    def input_line(self):
        if self.actions:
            self.trace('operator_input_line',line=self.actions[0]);return self.actions.pop(0)
        return None
    def snapshot_reader(self,s,segment):
        sample=super().snapshot_reader(s,segment)
        def read():
            row=sample();row['requested_monotonic_s']=row['monotonic_s']
            # Keep a realistic bounded sample count, while retaining real7s waits.
            time.sleep(.08)
            if self.get('ever_fault',False):
                a=row['snapshot'];a['first_monitor_start_ms']=a['start_ms'];a['first_monitor_trip_ms']=a['start_ms']+440;a['first_tick']=a['start_ms']+440;a['stop_ms']=a['start_ms']+440
            if self.role_case=='stale_telemetry':row['requested_monotonic_s']-=2
            a=row['snapshot'];d=row['diagnostics'];session=16+self.get('requests',1)
            a.update(session_lo=session,session_hi=0)
            d.update(flags=7 if self.get('held',False) else 1,command=1 if self.get('held',False) else 0,source_age=1,received_at=a['tick']-1,accepted_rx_at=a['tick']-1,accepted_beacon=a['tick']-1,packet_session_lo=session,packet_session_hi=0)
            if self.role_case=='released_proof_stale':d['received_at']=a['tick']-121
            if self.role_case=='wrong_fault' and self.get('ever_fault',False):a['first_origin']=9
            return row
        return read
    def authorize_only(self):
        if self.role_case=='arm_fails':raise RuntimeError('MOCK fresh ARM failure')
        return super().authorize_only()
