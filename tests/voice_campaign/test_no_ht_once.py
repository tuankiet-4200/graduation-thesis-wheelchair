"""Exact glue plus real retained observer/control codecs, all IO fake."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import run_voice_no_ht_once as x
from test_vmoff_boundary_once import Hardware as Base


class Fake(Base):
    def __init__(self,p,case='normal'):
        super().__init__(case);self.p=p;self.actions=[];self.mode=4;self.power_value='off';self.prompt_count=0
    def prompt(self,text):
        self.prompt_count+=1;self.actions.append(('prompt',text[:5]));return ''
    def connect(self):self.actions.append(('connect',))
    def profile(self):return 'immutable wireless profile; disable'
    def power(self,mode=None):
        if mode:self.power_value=mode;self.actions.append(('power',mode))
        return 'Power save: '+self.power_value
    def host(self,action):
        self.actions.append(('host',action))
        if action=='apply':
            x.d.save(self.p/'override.json',dict(status='APPLIED_PENDING_LINK_VERIFICATION'))
            if self.case=='apply_failed':raise RuntimeError('mock Set denied')
        elif action=='verify':
            if self.case=='HT20':raise RuntimeError('Kernel did not report non-HT association:20MHz')
            return {'status':'KERNEL_NON_HT_VERIFIED'}
        elif action=='restore':
            if self.case=='restore_failed':raise RuntimeError('mock restore failure')
            x.d.save(self.p/'override.json',dict(status='RESTORED'))
    def network(self,p):self.host('verify');return 'mockwifi'
    def receive(self,sock,timeout):
        if self.case=='interrupted' and self.control:raise KeyboardInterrupt('mock operator interrupt')
        return super().receive(sock,timeout)
    def central(self,name,build):
        self.advance(.1)
        s={n:0 for _,n in build['snapshot']['fields']}
        s.update(version=build['snapshot']['version'],profile=2,initialized=1,output_inhibited=1,
            icr_state=0,feedback_valid=1,stationary_ms=300,tick=self.tick(),session_lo=self.epoch,starts=5,icr_starts=5)
        h=dict(selected=1 if name.startswith('hand_') else 4,accepted_live=1,flags=1,command=0,
            packet_hand_hi=1,packet_hand_lo=42,packet_session_hi=0,packet_session_lo=self.epoch,
            accepted_rx_at=self.tick()-5,accepted_beacon=self.tick()-10,accepted=int(self.t*25),seq=int(self.t*25))
        if self.case=='hand_stale' and name.startswith('hand_'):
            h['accepted_live']=0;self.advance(25)
        if self.case=='new_start' and name=='post_restart':s['starts']+=1
        out=self.p/name;out.mkdir();x.d.save(out/'sample.json',dict(snapshot=s,hand=h));return s,h
    def sample(self,p,name,manifest,build):
        result=super().sample(p,name,manifest,build);result['snapshot']['version']=build['snapshot']['version']
        return result
    def bridge(self):
        result=super().bridge();result.update(observer_seq=self.q,observer_ok=self.q,observer_error=0,rf_callbacks=int(self.t*25))
        if self.case=='RF_error' and self.q:result['rf_send_errors']=1
        return result


class Tests(unittest.TestCase):
    def invoke(self,case='normal',expected=0):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);p=Path(tmp.name)/'once';hw=Fake(p,case)
        with patch('builtins.input',return_value=''),patch('voice_control.udp_transport.time.monotonic',hw.now),patch('serial.Serial',side_effect=AssertionError('No serial')),patch('subprocess.run',side_effect=AssertionError('No real commands')):
            code=x.main([],root=p,hw_factory=lambda _:hw)
        self.assertEqual(code,expected)
        return p,hw
    def test_complete_entry_point_uses_one_ARM_STOP_and_restores_after_HAND_proof(self):
        p,h=self.invoke()
        self.assertEqual([v['type'] for v in h.control],['ARM','STOP'])
        self.assertEqual([a for a in h.actions if a==('host','apply')],[('host','apply')])
        self.assertEqual([a for a in h.actions if a==('host','restore')],[('host','restore')])
        result=x.d.load(p/'result.json');self.assertEqual(result['host_HT_restoration'],'RESTORED')
        self.assertEqual(result['HAND']['status'],'FRESH_RELEASED_HAND_PROOF_PASS')
        self.assertEqual(result['HAND']['START_delta'],0)
        self.assertTrue((p/'comparison.json').exists());self.assertFalse((p/'ABORT.json').exists())
    def test_HT_not_proven_and_apply_failure_stop_before_OBS_ARM_and_restore(self):
        for case in ('HT20','apply_failed'):
            with self.subTest(case=case):
                p,h=self.invoke(case,1)
                self.assertFalse(h.control);self.assertFalse(h.observer.started)
                self.assertEqual(x.d.load(p/'override.json')['status'],'RESTORED')
    def test_ARM_timeout_preserves_ABORT_then_restores_without_retry(self):
        p,h=self.invoke('arm_timeout',1)
        self.assertEqual([v['type'] for v in h.control],['ARM','STOP'])
        self.assertTrue((p/'ABORT.json').exists());self.assertTrue((p/'measurement/ABORT.json').exists())
        self.assertEqual(x.d.load(p/'override.json')['status'],'RESTORED')
        self.assertNotIn('HAND',x.d.load(p/'result.json'))
    def test_Hand_freshness_failure_and_unexpected_START_are_not_ignored(self):
        p,h=self.invoke('hand_stale',1)
        self.assertNotIn('HAND',x.d.load(p/'result.json'))
        self.assertEqual(x.d.load(p/'override.json')['status'],'RESTORED')
        p,h=self.invoke('new_start',1);self.assertFalse(h.control)
    def test_new_RF_error_is_not_clean_comparative_or_HAND_PASS(self):
        p,h=self.invoke('RF_error',1)
        r=x.d.load(p/'result.json');self.assertNotIn('HAND',r)
        self.assertEqual(r['RF_UART']['send_errors_delta'],1)
        self.assertEqual(x.d.load(p/'override.json')['status'],'RESTORED')
    def test_restore_failure_is_explicit_ABORT_not_normal_ending(self):
        p,h=self.invoke('restore_failed',1)
        r=x.d.load(p/'result.json');self.assertIn('NOT_CONFIRMED',r['host_HT_restoration'])
        self.assertTrue((p/'ABORT.json').exists())
    def test_repeated_launcher_blocked_before_IO(self):
        p,h=self.invoke()
        with self.assertRaisesRegex(RuntimeError,'already exists'):
            x.main([],root=p,hw_factory=lambda _:self.fail('No new IO'))
    def test_interrupt_after_control_restores_and_does_not_repeat(self):
        p,h=self.invoke('interrupted',1)
        self.assertEqual([v['type'] for v in h.control],['ARM','STOP'])
        self.assertEqual(x.d.load(p/'override.json')['status'],'RESTORED')
    def test_HAND_proof_age_wrap_and_flags_use_actual_protocol_guards(self):
        s=dict(tick=15,session_hi=1,session_lo=2)
        h=dict(selected=1,accepted_live=1,flags=1,command=0,packet_hand_hi=0,packet_hand_lo=42,
               packet_session_hi=1,packet_session_lo=2,accepted_rx_at=0xfffffff0,accepted_beacon=0xfffffff0)
        self.assertTrue(x.hand_fresh(s,h))
        for field,value in [('flags',7),('accepted_live',0),('accepted_beacon',(15-160)&0xffffffff),
                            ('accepted_rx_at',(15-200)&0xffffffff),('packet_session_lo',3)]:
            with self.subTest(field=field):self.assertFalse(x.hand_fresh(s,{**h,field:value}))
    def test_real_network_adapter_does_not_modify_profile_or_reconnect(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);hw=x.Hardware(p)
            with patch.object(hw,'host',return_value={'status':'KERNEL_NON_HT_VERIFIED'}) as host,patch.object(hw,'command',side_effect=AssertionError('No profile mutation/reconnect')),patch.object(x.boundary,'inspect',return_value={'status':'PASS','interface':'wlo1'}):
                self.assertEqual(hw.network(p),'wlo1')
            host.assert_called_once_with('verify')


if __name__=='__main__':unittest.main(verbosity=2)
