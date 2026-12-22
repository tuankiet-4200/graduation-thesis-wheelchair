"""Actual symbolic nmcli regression; disabled profile AND runtime off stay required."""
from pathlib import Path
import ast,json,subprocess,sys,unittest
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import m10_rf5_nm_powersave as n
E=R/'docs/testing/evidence/M10_RF5/nm_powersave_20261217_06'
class Powersave(unittest.TestCase):
 def test_disabled_supported_representations(self):
  for raw in ['2','disable','2 (disable)','2(disable)','disable (2)','disable(2)',' disable\n','DISABLE']:
   with self.subTest(raw=raw):self.assertEqual(n.require_disabled(raw),2)
 def test_other_enum_states_understood_but_rejected(self):
  for name,value in n.VALUES.items():
   for raw in [name,str(value),f'{value} ({name})',f'{name} ({value})']:
    with self.subTest(raw=raw):
     self.assertEqual(n.parse_profile(raw),value)
     if value!=2:
      with self.assertRaises(ValueError):n.require_disabled(raw)
 def test_unknown_contradictory_and_multivalue_fail_closed(self):
  for raw in ['','off','disabled','false','4','-1','0x2','2 (enable)','enable (2)','0 (disable)','2 (disable) junk','disable\nenable','2\n3','disable\n2','2 (unknown)']:
   with self.subTest(raw=raw),self.assertRaises(ValueError):n.require_disabled(raw)
 def test_observed_disable_CLI_passes_old_literal_fails(self):
  old=subprocess.run(['bash','-c','test "$1" = 2','old-condition','disable']);self.assertEqual(old.returncode,1)
  q=subprocess.run([sys.executable,'-B',str(R/'tools/m10_rf5_nm_powersave.py'),'disable'],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);self.assertEqual(q.returncode,0);self.assertIn('PASS: disable (2)',q.stdout);self.assertIn('runtime power-save-off check still required',q.stdout)
  for raw in ['default','ignore','enable','2 (enable)']:
   q=subprocess.run([sys.executable,'-B',str(R/'tools/m10_rf5_nm_powersave.py'),raw],stdout=subprocess.PIPE,stderr=subprocess.STDOUT);self.assertEqual(q.returncode,1)
 def test_existing_runtime_off_and_all_other_steps_unchanged(self):
  old=ast.parse((E/'preimages/tools/prepare_m10_rf5_vmoff.py').read_text());new=ast.parse((R/'tools/prepare_m10_rf5_vmoff.py').read_text())
  def network_template(tree):
   return next(x.value for x in ast.walk(tree) if isinstance(x,ast.Constant) and isinstance(x.value,str) and 'm10_c1_stage actual_powersave' in x.value)
  before,after=network_template(old),network_template(new)
  self.assertEqual(before[before.index('m10_c1_stage actual_powersave'):],after[after.index('m10_c1_stage actual_powersave'):])
  self.assertIn('test "$M10_C1_ACTUAL" = \'Power save: off\'',after)
  self.assertEqual(before[:before.index('m10_c1_stage profile_powersave')],after[:after.index('m10_c1_stage profile_powersave')])
if __name__=='__main__':
 result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Powersave));(E/'parser_tests.json').write_text(json.dumps(dict(tests=result.testsRun,errors=len(result.errors),failures=len(result.failures),hardware_execution=False),indent=2)+'\n');sys.exit(not result.wasSuccessful())
