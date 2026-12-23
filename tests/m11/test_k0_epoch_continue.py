"""Retained epoch/STOP regression and mocked one-press continuation; no hardware."""
import contextlib,copy,io,json,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import continue_m11_k0_once as m

def pair(healthy=False):
    baseline=m.d.load(m.SOURCE/'before_k0.json');pre=copy.deepcopy(baseline);s,h=pre['snapshot'],pre['diagnostics']
    s['tick']+=1000;s['sample_id']+=100;s['rx_bytes']+=1024;s['sequence']+=3
    h.update(tick=s['tick'],seq=s['sequence'],accepted_rx_at=s['tick']-1,accepted_beacon=s['tick']-23,received_beacon=s['tick']-23)
    if healthy:s.update(icr_state=1,icr_fault=0,recoveries=1,session_lo=s['session_lo']+1);h['packet_session_lo']=s['session_lo']
    return baseline,pre

def after_rows(pre):
    rows=[]
    for i in range(3):
        p=copy.deepcopy(pre);s,h=p['snapshot'],p['diagnostics']
        s.update(tick=s['tick']+200+i*100,icr_state=1,icr_fault=0,recoveries=s['recoveries']+1,session_lo=s['session_lo']+1)
        h.update(tick=s['tick'],packet_session_lo=s['session_lo'],accepted_rx_at=s['tick']-8,accepted_beacon=s['tick']-23,received_beacon=s['tick']-23,accepted=h['accepted']+10+i)
        p['published_runtime_non_atomic']={'runtime.input_seen':1};rows.append(p)
    return rows

class Tests(unittest.TestCase):
    def test_actual_old_to_new_capture_epoch15_STOP15_not_boot_identity_change(self):
        original=json.loads((m.old.SOURCE/'snapshots.jsonl').read_text().splitlines()[-1]);new=m.d.load(m.SOURCE/'before_k0.json')
        self.assertEqual(m.epoch(new['snapshot'])-m.epoch(original['snapshot']),15)
        self.assertEqual(m.check_current(new['snapshot'],new['diagnostics'],original),'RECOVERABLE_TRANSPORT_WITH_CURRENT_PROOF')
        baseline,pre=pair();pre['snapshot']['session_lo']+=2;pre['snapshot']['icr_stops']+=2;pre['diagnostics']['packet_session_lo']+=2
        self.assertEqual(m.check_current(pre['snapshot'],pre['diagnostics'],baseline),'RECOVERABLE_TRANSPORT_WITH_CURRENT_PROOF')
    def test_unexplained_epoch_reboot_counter_peer_or_stale_session_still_block(self):
        for case in ('epoch','tick','sample','hard','peer','packet','seq'):
            baseline,pre=pair();s,h=pre['snapshot'],pre['diagnostics']
            if case=='epoch':s['session_lo']+=1;h['packet_session_lo']+=1
            if case=='tick':s['tick']=10
            if case=='sample':s['sample_id']=1
            if case=='hard':s['comm_hard']+=1
            if case=='peer':h['packet_bridge_lo']+=1
            if case=='packet':h['packet_session_lo']+=1
            if case=='seq':h['seq']+=1
            with self.subTest(case=case),self.assertRaises(RuntimeError):m.check_current(s,h,baseline)
    def test_exact_launcher_one_physical_cue_or_already_idle_no_K0(self):
        for healthy in (False,True):
            baseline,pre=pair(healthy);v,layout=m.read.inputs()
            class Reader:
                def __init__(self,*a):pass
                def cli(self,args):
                    assert args==['-r32','0x1FFF7A10',12]
                    return '0x1FFF7A10: '+' '.join(f'{x:08X}' for x in m.read.retained.mode.f.STM_UID)
                def sample(self):return pre['snapshot'],pre['diagnostics']
            def collect(p,*args):
                (p/'runtime_pairs.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in after_rows(pre)));return 0
            with tempfile.TemporaryDirectory(dir=R/'.m11-deps') as tmp:
                p=Path(tmp)/'MOCK_ONLY'
                with patch.object(m,'OUT',p),patch.object(m.read,'Reader',Reader),patch.object(m.d,'Hardware',return_value=SimpleNamespace(preflight=lambda _:dict(mock_only=True))),patch.object(m.read,'collect',side_effect=collect) as collector,patch('serial.Serial',side_effect=AssertionError('No serial')),patch('subprocess.run',side_effect=AssertionError('No hardware')),patch('builtins.input',return_value='') as prompt,contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(m.main(),0)
                self.assertEqual(prompt.call_count,1 if healthy else 2);self.assertEqual(collector.call_count,0 if healthy else 1)
                self.assertEqual((p/'operator_k0.json').exists(),not healthy)
                self.assertFalse((p/'ABORT.json').exists())

if __name__=='__main__':unittest.main(verbosity=2)
