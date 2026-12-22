"""Focused pure guard and assembly failure checks, no physical IO."""
from pathlib import Path
import copy,json,os,subprocess,sys,tempfile,time,unittest
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
from m10_rf5_operator import Session,IO,CampaignAbort
F=R/'docs/testing/evidence/M10_RF5/operator_mock_20261217_03/normal'
class Guards(unittest.TestCase):
 def setUp(self):
  self.s=Session(F,IO());self.row=json.loads((F/'capture/idle/snapshots.jsonl').read_text().splitlines()[-1]);self.row['monotonic_s']=time.monotonic();self.base=copy.deepcopy(self.row['snapshot'])
 def test_valid_zero_start(self):self.assertEqual(self.s.guard(self.row,self.base,'idle'),0)
 def test_each_missing_safety_condition_aborts(self):
  changes=[('snapshot','ccr1',161),('snapshot','stby',1),('snapshot','profile',1),('snapshot','version',0),('snapshot','feedback_valid',0),('snapshot','uart_errors',self.base['uart_errors']+1),('snapshot','starts',self.base['starts']+1),('snapshot','icr_fault',4),('diagnostics','selected',0),('diagnostics','ack',-1),('diagnostics','service_gap_max',21)]
  for part,key,value in changes:
   with self.subTest(key=key):
    r=copy.deepcopy(self.row);r[part][key]=value
    with self.assertRaises(CampaignAbort):self.s.guard(r,self.base,'idle')
 def test_late_snapshot_rejected(self):
  self.row['requested_monotonic_s']=time.monotonic()-2
  with self.assertRaises(CampaignAbort):self.s.guard(self.row,self.base,'idle')
 def test_mode_request_published_complete_once(self):
  with tempfile.TemporaryDirectory(prefix='m10_atomic_request_') as d:
   s=Session.__new__(Session);s.p=Path(d);(s.p/'console/requests').mkdir(parents=True)
   self.assertEqual(s.command(4),1);self.assertEqual(s.command(1),2)
   self.assertEqual(json.loads((s.p/'console/requests/01.json').read_text())['mode'],4)
   self.assertFalse(list((s.p/'console/requests').glob('*.pending')))
 def test_mock_session_cannot_fall_back_to_physical_IO(self):
  env={k:v for k,v in os.environ.items() if k!='M10_RF5_MOCK_BACKEND'}
  p=subprocess.run([sys.executable,'-B',str(R/'tools/m10_rf5_operator.py'),'--session',str(F),'preflight'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
  self.assertNotEqual(p.returncode,0);self.assertIn(b'Mock session cannot access real hardware',p.stdout)
if __name__=='__main__':unittest.main()
