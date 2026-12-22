"""Fake D-Bus only; no radio/network/board operations."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

R=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('host_no_ht',R/'tools/voice/scripts/host_no_ht.py')
x=importlib.util.module_from_spec(spec);spec.loader.exec_module(x)


class Fake:
    owner=':1.42';ip=x.ROOT+'/Interfaces/0';np=ip+'/Networks/7'
    def __init__(self):
        self.props={'ssid':'"wheelchair-b-lite"','unrelated_secret':'never logged'}
        self.calls=[];self.t=0.;self.state='completed';self.stall=False;self.replace=False;self.reject=False;self.no_transition=False;self.no_current=False
    def interface(self,name):return self.ip
    def properties(self,path):return dict(self.props)
    def get(self,path,interface,name):
        if name=='CurrentNetwork':return '/' if self.no_current and self.state!='completed' else self.np
        return self.state
    def set_ht(self,path,value):
        self.calls.append(('disable_ht',path,value))
        if self.reject:raise RuntimeError('InvalidArgs')
        self.props['disable_ht']=str(value)
    def reassociate(self,path):
        self.calls.append(('Reassociate',path))
        if not self.no_transition:self.state='associating'
        if self.replace:self.np=self.ip+'/Networks/8'
    def clock(self):return self.t
    def sleep(self,n):
        self.t+=n
        if not self.stall:self.state='completed'


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.p=Path(self.tmp.name)/'host_override.json';self.b=Fake()
    def run_action(self,action):return x.change(action,self.p,self.b,clock=self.b.clock,sleep=self.b.sleep)
    def test_apply_restore_changes_only_one_key_and_reassociates_once_each(self):
        s=self.run_action('apply');self.assertEqual(s['status'],'APPLIED_PENDING_LINK_VERIFICATION')
        self.assertNotIn('unrelated_secret',self.p.read_text());self.assertEqual(self.b.props['disable_ht'],'1')
        s=self.run_action('restore');self.assertEqual(s['status'],'RESTORED')
        self.assertEqual([c[0] for c in self.b.calls],['disable_ht','Reassociate','disable_ht','Reassociate'])
        self.assertEqual(self.b.props['disable_ht'],'0')
    def test_no_repeated_apply_or_restore(self):
        self.run_action('apply');before=list(self.b.calls)
        with self.assertRaisesRegex(RuntimeError,'already exists'):self.run_action('apply')
        self.assertEqual(self.b.calls,before)
        self.run_action('restore');before=list(self.b.calls)
        with self.assertRaisesRegex(RuntimeError,'already restored'):self.run_action('restore')
        self.assertEqual(self.b.calls,before)
    def test_wrong_SSID_and_preexisting_noHT_block_before_write(self):
        self.b.props['ssid']='other'
        with self.assertRaisesRegex(RuntimeError,'Wrong SSID'):self.run_action('apply')
        self.assertFalse(self.p.exists());self.assertFalse(self.b.calls)
        self.b.props.update(ssid='wheelchair-b-lite',disable_ht='1')
        with self.assertRaisesRegex(RuntimeError,'already disabled'):self.run_action('apply')
        self.assertFalse(self.b.calls)
    def test_rejected_override_preserves_restoration_receipt_no_retry(self):
        self.b.reject=True
        with self.assertRaisesRegex(RuntimeError,'InvalidArgs'):self.run_action('apply')
        self.assertEqual(json.loads(self.p.read_text())['status'],'INCOMPLETE')
        self.assertEqual(len(self.b.calls),1)
    def test_association_timeout_is_bounded_and_not_retried(self):
        self.b.stall=True
        with self.assertRaisesRegex(RuntimeError,'20s expired'):self.run_action('apply')
        self.assertLess(self.b.t,20.3);self.assertEqual(len(self.b.calls),2)
    def test_old_completed_state_cannot_prove_fresh_association(self):
        self.b.no_transition=True
        with self.assertRaisesRegex(RuntimeError,'20s expired'):self.run_action('apply')
        self.assertEqual(len(self.b.calls),2)
    def test_restore_allowed_after_failed_association_without_new_network(self):
        self.b.stall=self.b.no_current=True
        with self.assertRaisesRegex(RuntimeError,'20s expired'):self.run_action('apply')
        self.b.stall=False
        self.assertEqual(self.run_action('restore')['status'],'RESTORED')
    def test_network_replacement_aborts_and_never_writes_different_network(self):
        self.b.replace=True
        with self.assertRaisesRegex(RuntimeError,'replaced'):self.run_action('apply')
        before=list(self.b.calls)
        with self.assertRaisesRegex(RuntimeError,'object changed'):self.run_action('restore')
        self.assertEqual(self.b.calls,before)
    def test_service_restart_blocks_restore(self):
        self.run_action('apply');before=list(self.b.calls);self.b.owner=':1.99'
        with self.assertRaisesRegex(RuntimeError,'object changed'):self.run_action('restore')
        self.assertEqual(self.b.calls,before)
    def test_fast_association_signal_is_fresh_even_when_poll_misses_transition(self):
        self.b.no_transition=True;self.b.association_states=lambda:['associating','completed']
        self.assertEqual(self.run_action('apply')['status'],'APPLIED_PENDING_LINK_VERIFICATION')
    def test_link_verification_requires_kernel_noHT_not_rate_or_HT20(self):
        self.run_action('apply')
        self.b.call=lambda *a:({'width':'20 MHz (no HT)','frequency':2437,'linkspeed':54},)
        self.assertEqual(x.verify_link(self.p,self.b)['status'],'KERNEL_NON_HT_VERIFIED')
        for width in ('20 MHz','40 MHz','unknown',None):
            self.b.call=lambda *a,w=width:({'width':w,'frequency':2437,'linkspeed':6},)
            with self.assertRaisesRegex(RuntimeError,'did not report non-HT'):x.verify_link(self.p,self.b)
        self.b.props['disable_ht']='0'
        with self.assertRaisesRegex(RuntimeError,'No live'):x.verify_link(self.p,self.b)
    def test_retained_comparison_reproduces_gap_and_batching_baseline(self):
        source=R/'docs/testing/evidence/M10_HAND_FINAL/voice_no_ht_preparation_20261222_01/compare_packets.py'
        spec=importlib.util.spec_from_file_location('no_ht_comparison',source)
        c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
        s=c.metrics(R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_vmoff_boundary_20261222_01')
        self.assertEqual(s['observer_packets'],295);self.assertEqual(s['host_gap_ms']['max'],215.349)
        self.assertEqual(s['gaps_ge148ms'],10);self.assertEqual(s['gaps_le5us'],105)
        self.assertEqual(s['same_timestamp_bursts'],53);self.assertEqual(s['missing_or_reordered'],0)


if __name__=='__main__':unittest.main(verbosity=2)
