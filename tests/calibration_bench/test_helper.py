"""Fake SWD and local files/locks only; no ST-LINK or device invocation."""
from pathlib import Path
import json
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
import m71_calibration as h


def status(vm=0,**kw):
    s = dict.fromkeys(h.FIELDS,0)
    s.update(version=h.VERSION,profile_id=vm+1,allow_vm=vm,a_valid=1,b_valid=1,
             a_samples=100,b_samples=100,a_tick_ms=1000,b_tick_ms=1000,
             a_gap_ms=10,b_gap_ms=10,tick_ms=1000,publish_seq=2,duration_ms=100,requested_duty=200)
    s.update(kw)
    return s


class Fake(h.Probe):
    def __init__(self,folder,vm=0,**kw):
        self.folder = folder
        self.info = {'profile_id':vm+1,'profile_vm':vm,'elf_sha256':'a'*64}
        self.symbols = {'g_m71_input':0x20000100,'g_m71_status':0x20000200,
                        'g_m71_snapshot':0x20000300,'g_m71_snapshot_request':0x20000400}
        self.live = status(vm,**kw);self.stop=1;self.request=0;self.capture_id=0
        self.duration=100;self.duty=200;self.binding=0;self.writes=[];self.reads=0
        self.torn=False;self.first_bad_id=False;self.short_lease=False;self.fail_after=False

    def read(self,address,size):
        self.reads += 1
        if address == self.symbols['g_m71_input']:
            return struct.pack('<5I',self.stop,self.request,self.duration,self.duty,self.binding)
        s = dict(self.live)
        if address == self.symbols['g_m71_snapshot']:
            s['snapshot_id'] = 0 if self.first_bad_id else self.capture_id
            self.first_bad_id=False
        return struct.pack(h.FORMAT,*(s[f] for f in h.FIELDS))

    def word(self,address):
        if address == self.symbols['g_m71_snapshot_request']:return self.capture_id
        return 4 if self.torn else 2

    def write(self,address,value):
        self.writes.append((address,value));base=self.symbols['g_m71_input']
        if address == self.symbols['g_m71_snapshot_request']:
            self.capture_id=value
            if self.fail_after and self.live['run_started']:self.live['b_error']=1
        elif address == base:
            self.stop=value
            if value:self.live.update(state=0,enabled=0,running=0,compare_a=0,compare_b=0,active_motor=0)
        elif address == base+8:self.duration=value
        elif address == base+12:self.duty=value
        elif address == base+16:self.binding=value
        elif address == base+4:
            self.request=value;seq=value>>8;code=value&255
            self.live.update(last_sequence=seq,acknowledged=value)
            if code==1:
                self.live.update(state=1,enabled=1,enable_deadline_ms=self.live['tick_ms']+(1 if self.short_lease else 5000))
            else:
                _,a,b=next(v for v in h.MOTIONS.values() if v[0]==code)
                self.live.update(state=2,enabled=1,running=1,requested_a=a,requested_b=b,
                                 active_motor=1 if a else 2,requested_motor=1 if a else 2,
                                 requested_direction=a or b,requested_duty=self.duty,duration_ms=self.duration,
                                 compare_a=800*self.duty//1000 if a else 0,compare_b=800*self.duty//1000 if b else 0,
                                 run_started=1,run_sequence=seq,run_start_ms=self.live['tick_ms'])


def report(path,**kw):
    kw.setdefault('snapshot_id',1)
    s=status(**kw)
    r={'status':s,'human_stationary_confirmed':True,'elf_sha256':'a'*64,'profile_id':1,'profile_vm':0}
    path.write_text(json.dumps(r));path.with_suffix('.bin').write_bytes(struct.pack(h.FORMAT,*(s[f] for f in h.FIELDS)))
    return r


class HelperTests(unittest.TestCase):
    def test_full_abi_signed_multiword_fields(self):
        s=status(a_position=-0x100000001,b_position=0x100000005,requested_direction=-1)
        raw=struct.pack(h.FORMAT,*(s[f] for f in h.FIELDS));self.assertEqual(len(raw),208)
        self.assertEqual(h.decode(raw),s);self.assertEqual(struct.unpack_from('<i',raw,160)[0],-1)
        with self.assertRaises(RuntimeError):h.decode(raw[:152])

    def test_parameter_and_both_rejection_before_access(self):
        for duration,duty in [(0,200),(-1,200),(4001,200),(True,200),(1.5,200),(100,0),(100,-1),(100,1),(100,201)]:
            with self.assertRaises(RuntimeError):h.parameters(duration,duty)
        with tempfile.TemporaryDirectory() as p:
            probe=Fake(Path(p))
            with self.assertRaises(RuntimeError):h.operate(probe,'BOTH_PP',stationary=True)
            self.assertEqual(probe.reads,0);self.assertEqual(probe.writes,[])

    def test_power_and_stationary_gates_before_access(self):
        with tempfile.TemporaryDirectory() as p:
            for action in ('enable',*h.MOTIONS):
                probe=Fake(Path(p),1)
                with self.assertRaises(RuntimeError):h.operate(probe,action,stationary=True)
                self.assertEqual(probe.reads,0);self.assertEqual(probe.writes,[])
                with self.assertRaises(RuntimeError):h.operate(probe,action,protection=True)
                self.assertEqual(probe.reads,0)

    def test_cli_gate_before_inspection_or_probe(self):
        with patch.object(sys,'argv',['helper','A_FORWARD','--profile','powered','--stationary-confirmed']),patch.object(h,'inspect') as inspect:
            with self.assertRaises(RuntimeError):h.main()
            inspect.assert_not_called()

    def test_all_single_motor_submissions_return_active_no_sleep(self):
        for vm in (0,1):
            for action,(code,a,b) in h.MOTIONS.items():
                with tempfile.TemporaryDirectory() as p,patch('builtins.print'),patch.object(h.time,'sleep',side_effect=AssertionError('must not block')):
                    probe=Fake(Path(p),vm)
                    h.operate(probe,action,4000,200,vm==1,True)
                    base=probe.symbols['g_m71_input'];writes=probe.writes
                    requests=[v for addr,v in writes if addr==base+4]
                    self.assertEqual(requests,[(1<<8)|1,(2<<8)|code])
                    self.assertEqual(probe.binding,requests[-1]);self.assertEqual(probe.duration,4000)
                    self.assertEqual(probe.stop,0);self.assertEqual(probe.live['state'],2)
                    self.assertTrue((Path(p)/'before.json').exists() and (Path(p)/'after_submit.json').exists())
                    self.assertFalse(json.loads((Path(p)/'after_submit.json').read_text())['human_stationary_confirmed'])
                    self.assertLess(writes.index((base+16,requests[-1])),writes.index((base+4,requests[0])))

    def test_stop_without_authorization_or_healthy_encoder(self):
        with tempfile.TemporaryDirectory() as p,patch('builtins.print'):
            probe=Fake(Path(p),1,state=2,running=1,enabled=1,compare_a=160,a_error=4,faults=2)
            h.operate(probe,'stop')
            self.assertEqual(probe.writes[0],(probe.symbols['g_m71_input'],1))
            self.assertEqual(probe.stop,1)

    def test_capture_without_authorization_and_boot(self):
        with tempfile.TemporaryDirectory() as p,patch('builtins.print'):
            probe=Fake(Path(p),1);h.operate(probe,'boot');h.operate(probe,'capture')
            self.assertFalse(any(addr==probe.symbols['g_m71_input']+4 for addr,_ in probe.writes))

    def test_wrong_abi_never_cleanup_writes(self):
        with tempfile.TemporaryDirectory() as p:
            for kw in ({'version':0x60401},{'profile_id':2},{'allow_vm':1}):
                probe=Fake(Path(p),**kw)
                with self.assertRaises(RuntimeError):h.operate(probe,'stop')
                self.assertEqual(probe.writes,[])

    def test_snapshot_retry_torn_and_capture_id_wrap(self):
        with tempfile.TemporaryDirectory() as p,patch('builtins.print'):
            probe=Fake(Path(p));probe.capture_id=0xFFFFFFFF;probe.first_bad_id=True
            self.assertEqual(probe.capture('ok')['snapshot_id'],1)
            probe.torn=True
            with self.assertRaises(RuntimeError):probe.capture('torn')
            self.assertFalse((Path(p)/'torn.json').exists())

    def test_short_lease_no_run_and_cleanup(self):
        with tempfile.TemporaryDirectory() as p,patch('builtins.print'):
            probe=Fake(Path(p));probe.short_lease=True
            with self.assertRaises(RuntimeError):h.operate(probe,'B_FORWARD',4000,200,False,True)
            self.assertEqual(probe.stop,1)
            self.assertEqual(len([v for addr,v in probe.writes if addr==probe.symbols['g_m71_input']+4]),1)

    def test_fault_after_submission_stops_no_retry(self):
        with tempfile.TemporaryDirectory() as p,patch('builtins.print'):
            probe=Fake(Path(p));probe.fail_after=True
            with self.assertRaises(RuntimeError):h.operate(probe,'B_FORWARD',100,200,False,True)
            self.assertEqual(probe.stop,1)
            self.assertEqual(len([v for addr,v in probe.writes if addr==probe.symbols['g_m71_input']+4]),2)

    def test_sequence_exhaustion_and_write_allowlist(self):
        with tempfile.TemporaryDirectory() as p,patch('builtins.print'):
            probe=Fake(Path(p),last_sequence=0xFFFFFE)
            with self.assertRaises(RuntimeError):h.operate(probe,'A_FORWARD',stationary=True)
            self.assertFalse(any(addr==probe.symbols['g_m71_input']+4 for addr,_ in probe.writes))
            with self.assertRaises(RuntimeError):h.Probe.write(probe,0x40000834,160)

    def test_lock_excludes_concurrent_probe_and_releases(self):
        with h.serial_lock('ABCDEF012345'):
            with self.assertRaises(RuntimeError):
                with h.serial_lock('abcdef012345'):self.fail('uncontrolled second writer')
        with h.serial_lock('ABCDEF012345'):pass
        with self.assertRaises(RuntimeError):
            with h.serial_lock('../../bad'):pass

    def test_cli_timeout_is_bounded_and_logged(self):
        with tempfile.TemporaryDirectory() as p,patch.object(h.subprocess,'run',side_effect=subprocess.TimeoutExpired('fake',3)) as run:
            probe=object.__new__(h.Probe);probe.calls=0;probe.cli='FAKE_NOT_EXECUTED';probe.serial='ABCDEF012345';probe.folder=Path(p)
            with self.assertRaises(subprocess.TimeoutExpired):probe.call('-u','0x20000000',4,'fake.bin')
            self.assertEqual(run.call_args.kwargs['timeout'],3)
            self.assertTrue((Path(p)/'transaction_latency.jsonl').exists())

    def test_cpr_signed_fractional_and_multiple_run_span(self):
        with tempfile.TemporaryDirectory() as p:
            a,b=Path(p)/'start.json',Path(p)/'end.json'
            report(a,a_position=100,last_sequence=2)
            report(b,a_position=-3900,last_sequence=20,snapshot_id=10,a_samples=500,b_samples=500,a_tick_ms=5000,b_tick_ms=5000)
            r=h.calculate(a,b,'A','2.5',True,'0.05','reverse','video and fractional endpoint')
            self.assertEqual(h.positive_decimal(r['calculated_cpr']),h.positive_decimal('1600'))
            self.assertEqual(r['firmware_evidence']['signed_delta_counts'],-4000)
            self.assertEqual(r['human_observation']['measured_wheel_revolutions'],'2.5')
            self.assertEqual(r['human_observation']['uncertainty_revolutions'],'0.05')

    def test_invalid_revolutions(self):
        for v in ('0','-1','NaN','Infinity','bad','',True,None):
            with self.assertRaises(RuntimeError):h.positive_decimal(v)

    def test_cpr_requires_stationarity_session_and_binary_integrity(self):
        with tempfile.TemporaryDirectory() as p:
            a,b=Path(p)/'a.json',Path(p)/'b.json';report(a);r=report(b,a_position=3,snapshot_id=2,a_samples=110,b_samples=110,a_tick_ms=1100,b_tick_ms=1100)
            with self.assertRaises(RuntimeError):h.calculate(a,b,'A','1',False)
            r['human_stationary_confirmed']=False;b.write_text(json.dumps(r))
            with self.assertRaises(RuntimeError):h.calculate(a,b,'A','1',True)
            r['human_stationary_confirmed']=True;r['status']['a_position']=4;b.write_text(json.dumps(r))
            with self.assertRaises(RuntimeError):h.calculate(a,b,'A','1',True)

    def test_zero_net_does_not_claim_no_motion_and_unknown_uncertainty(self):
        with tempfile.TemporaryDirectory() as p:
            a,b=Path(p)/'a.json',Path(p)/'b.json';report(a);report(b,snapshot_id=2,a_samples=110,b_samples=110,a_tick_ms=1100,b_tick_ms=1100)
            r=h.calculate(a,b,'B','2',True)
            self.assertEqual(r['calculated_cpr'],'0');self.assertTrue(r['zero_net_count'])
            self.assertIsNone(r['human_observation']['uncertainty_revolutions'])
            self.assertIn('do not prove',r['verification'])


if __name__ == '__main__':unittest.main()
