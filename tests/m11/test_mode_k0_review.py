"""Focused retained-fixture recovery checks and one mocked operator workflow."""
import contextlib,copy,io,json,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import verify_m11_k0_once as m

def fixture():
    source=json.loads((m.SOURCE/'runtime_pairs.jsonl').read_text().splitlines()[-1]);b=source['snapshot'];before=copy.deepcopy(source)
    before['snapshot']['tick']+=1000;before['diagnostics']['tick']+=1000
    for k in ('accepted_rx_at','accepted_beacon'):before['diagnostics'][k]+=1000
    after=[]
    for i in range(3):
        row=copy.deepcopy(before);s,h=row['snapshot'],row['diagnostics'];s.update(tick=s['tick']+100+i*100,icr_fault=0,icr_state=1,recoveries=1,session_lo=s['session_lo']+1)
        h.update(tick=s['tick'],packet_session_lo=s['session_lo'],accepted_rx_at=s['tick']-8,accepted_beacon=s['tick']-52,flags=9,accepted=h['accepted']+10+i)
        row['published_runtime_non_atomic']['runtime.input_seen']=1;after.append(row)
    return b,before,after

class Tests(unittest.TestCase):
    def test_retained_fault_eligible_and_exact_one_recovery_no_restart(self):
        b,pre,rows=fixture();m.check_before(pre['snapshot'],pre['diagnostics'],b)
        self.assertEqual(m.check_after(rows,pre['snapshot'])['recoveries_delta'],1)
    def test_preproof_new_fault_error_epoch_or_output_blocks_K0(self):
        for key in ('icr_fault','uart_errors','session_lo','stby'):
            b,pre,_=fixture();pre['snapshot'][key]+=1
            with self.assertRaises(RuntimeError):m.check_before(pre['snapshot'],pre['diagnostics'],b)
        b,pre,_=fixture();pre['diagnostics']['accepted_rx_at']=pre['snapshot']['tick']-41
        with self.assertRaises(RuntimeError):m.check_before(pre['snapshot'],pre['diagnostics'],b)
    def test_failed_recovery_fault_new_start_or_stale_proof_never_passes(self):
        for key,value in (('recoveries',0),('icr_fault',2),('icr_starts',1),('stby',1),('uart_errors',2808),('first_valid',1)):
            b,pre,rows=fixture();rows[-1]['snapshot'][key]=value
            with self.assertRaises(RuntimeError):m.check_after(rows,pre['snapshot'])
        b,pre,rows=fixture();rows[-1]['diagnostics']['accepted_live']=0
        with self.assertRaises(RuntimeError):m.check_after(rows,pre['snapshot'])
    def test_one_operator_cue_then_existing_reader_no_serial_or_recovery_command(self):
        b,pre,rows=fixture();v,layout=m.read.inputs();calls=[]
        class Reader:
            def __init__(self,*a):pass
            def cli(self,args):
                self.asserted=True;calls.append(args);assert args==['-r32','0x1FFF7A10',12]
                return '0x1FFF7A10: '+' '.join(f'{x:08X}' for x in m.read.retained.mode.f.STM_UID)
            def sample(self):return pre['snapshot'],pre['diagnostics']
        def collect(p,*args):
            (p/'runtime_pairs.jsonl').write_text(''.join(json.dumps(row)+'\n' for row in rows));return 0
        with tempfile.TemporaryDirectory(dir=R/'.m11-deps') as tmp:
            p=Path(tmp)/'MOCK_ONLY'
            with patch.object(m,'OUT',p),patch.object(m.read,'Reader',Reader),patch.object(m.d,'Hardware',return_value=SimpleNamespace(preflight=lambda role:{'mock_only':True})),patch.object(m.read,'collect',side_effect=collect) as c,patch('serial.Serial',side_effect=AssertionError('No ESP')),patch('subprocess.run',side_effect=AssertionError('No hardware')),patch('builtins.input',return_value='') as prompt,contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(m.main(),0);self.assertEqual(prompt.call_count,2);self.assertEqual(c.call_count,1)
            self.assertEqual(m.d.load(p/'operator_k0.json')['attested_physical_presses'],1)
            self.assertFalse(m.d.load(p/'pins.json')['hardware_recovery_command_sent'])
            self.assertEqual(len(calls),1)

if __name__=='__main__':unittest.main(verbosity=2)
