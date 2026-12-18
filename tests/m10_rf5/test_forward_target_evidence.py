"""Replay F-01 session06's exact paired raw snapshot; never access hardware."""
from pathlib import Path
from unittest.mock import patch
import ast,copy,importlib.util,json,sys,unittest
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import m10_rf5_operator as o
from b2_hardware import decode
E=R/'docs/testing/evidence/M10_SYSTEM/f01_targets_20261218_01'
P=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/f01_recovery_vmoff_20261218_06'
class Tests(unittest.TestCase):
 def setUp(self):
  self.row=o.load(E/'offending_row.json');self.base=o.load(E/'base_snapshot.json')
  self.s=o.Session.__new__(o.Session);self.s.state=lambda:dict(fault_armed=True)
 def guard(self,row=None,base=None):
  with patch.object(o.time,'monotonic',return_value=self.row['monotonic_s']):
   return self.s.guard(row or self.row,base or self.base,'fault')
 def test_exact_retained_raw_CLI_decode_and_companion(self):
  pin=o.load(P/'pins.json');schema=pin['snapshot'];diag=pin['diagnostics'];cli=o.rows(P/'capture/fault/cli.jsonl')
  for n in (154,155,156):self.assertEqual(o.sha(P/f'capture/fault/cli_{n:05}.txt'),cli[n]['sha256'])
  words=decode((P/'capture/fault/cli_00155.txt').read_text(),schema['addresses']['g_b2_snapshot'],schema['words'])
  actual={n:v if k=='uint32_t' or v<0x80000000 else v-0x100000000 for (k,n),v in zip(schema['fields'],words)}
  words=decode((P/'capture/fault/cli_00156.txt').read_text(),diag['address'],diag['words'])
  companion=dict(zip([n for _,n in diag['fields']],words))
  self.assertEqual(actual,self.row['snapshot']);self.assertEqual(companion,self.row['diagnostics'])
  self.assertEqual(actual['ack'],companion['ack']);self.assertEqual(actual['tick'],companion['tick'])
  self.assertEqual((actual['target_left_millirpm'],actual['target_right_millirpm']),(30000,30000))
 def test_old_guard_reproduces_exact_failure(self):
  spec=importlib.util.spec_from_file_location('before_targets',E/'before_m10_rf5_operator.py');before=importlib.util.module_from_spec(spec);spec.loader.exec_module(before)
  with patch.object(before.time,'monotonic',return_value=self.row['monotonic_s']):
   with self.assertRaisesRegex(before.CampaignAbort,'^Wrong Forward targets$'):before.Session.guard(self.s,self.row,self.base,'fault')
 def test_reviewed_active_row_passes_unchanged_pair(self):self.assertEqual(self.guard(),1)
 def test_wrong_magnitude_sign_zero_asymmetry_still_abort(self):
  for right,left in [(18000,18000),(30001,30000),(30000,29999),(-30000,-30000),(30000,-30000),(-30000,30000),(0,0)]:
   with self.subTest(right=right,left=left):
    row=copy.deepcopy(self.row);row['snapshot'].update(target_right_millirpm=right,target_left_millirpm=left)
    with self.assertRaisesRegex(o.CampaignAbort,'Wrong Forward targets'):self.guard(row)
 def test_other_active_safety_guards_unchanged(self):
  changes=[('snapshot','starts',2),('snapshot','ccr1',161),('snapshot','command',2),('snapshot','pi_enabled_mask',1),('snapshot','comm_soft',self.base['comm_soft']+1),('snapshot','uart_errors',self.base['uart_errors']+1),('diagnostics','selected',1),('diagnostics','ack',414),('diagnostics','service_gap_max',21)]
  for part,k,v in changes:
   with self.subTest(key=k):
    row=copy.deepcopy(self.row);row[part][k]=v
    with self.assertRaises(o.CampaignAbort):self.guard(row)
  row=copy.deepcopy(self.row);row['requested_monotonic_s']-=2
  with self.assertRaises(o.CampaignAbort):self.guard(row)
 def fault_row(self):
  row=copy.deepcopy(self.row);s=row['snapshot']
  for k in o.OFF:s[k]=0
  s.update(icr_fault=4,faults=8,first_valid=1,first_origin=8,first_stage=4,first_monitor_reason=1,first_monitor_start_ms=s['start_ms'],first_monitor_trip_ms=s['start_ms']+440,output_inhibited=1)
  return row
 def test_monitor_first_cause_timing_and_output_off_guards_remain(self):
  row=self.fault_row();self.assertEqual(self.guard(row),1)
  for k,v in [('first_origin',9),('first_stage',3),('first_monitor_reason',2),('first_monitor_trip_ms',row['snapshot']['start_ms']+439),('first_monitor_trip_ms',row['snapshot']['start_ms']+461),('output_inhibited',0),('stby',1)]:
   with self.subTest(key=k,value=v):
    r=copy.deepcopy(row);r['snapshot'][k]=v
    with self.assertRaises(o.CampaignAbort):self.guard(r)
 def test_source_diff_is_only_exact_target_and_failure_diagnostic(self):
  def guard(path):return next(n for n in ast.walk(ast.parse(path.read_text())) if isinstance(n,ast.FunctionDef) and n.name=='guard')
  before=guard(E/'before_m10_rf5_operator.py');after=guard(R/'tools/m10_rf5_operator.py')
  old=next(n for n in ast.walk(before) if isinstance(n,ast.Call) and len(n.args)==2 and isinstance(n.args[1],ast.Constant) and n.args[1].value=='Wrong Forward targets')
  current=next(n for n in ast.walk(after) if isinstance(n,ast.Call) and len(n.args)==2 and isinstance(n.args[1],ast.JoinedStr))
  for n in ast.walk(old.args[0]):
   if isinstance(n,ast.Constant) and n.value==18000:n.value=30000
  self.assertEqual(ast.dump(old.args[0]),ast.dump(current.args[0]));old.args[1]=copy.deepcopy(current.args[1])
  self.assertEqual(ast.dump(before),ast.dump(after))
if __name__=='__main__':unittest.main()
