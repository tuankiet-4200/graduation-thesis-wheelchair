"""Keep complete inventories/PC receipts in files; present concise operator output."""
from pathlib import Path
import contextlib,io,json,sys,tempfile,unittest
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import m10_rf5_operator as o
import m10_independent_operator as m
class Tests(unittest.TestCase):
 def test_summary_keeps_full_capture_inventory_in_file(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);(p/'capture/fault').mkdir(parents=True);o.save(p/'pins.json',dict(independent_scope='f01',standalone_phase='fault'))
   o.save(p/'capture/fault/ending.json',dict(status='INTENTIONAL_OPERATOR_CLOSURE',files={'cli_00001.txt':'a'*64}))
   stream=io.StringIO()
   with contextlib.redirect_stdout(stream):o.review(o.Session(p,o.IO()))
   self.assertNotIn('cli_00001',stream.getvalue());self.assertIn('INTENTIONAL_OPERATOR_CLOSURE',stream.getvalue())
   self.assertIn('cli_00001.txt',o.load(p/'offline_review.json')['capture']['fault']['files'])
 def test_PC_transport_receipt_is_full_in_file_and_buffer_only(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);line=json.dumps(dict(transport_state='FAULT',request_trace=[{'type':'START','payload':'retained'}]))+'\n';child=type('Child',(),dict(stdout=iter([line])))();buf=[];stream=io.StringIO()
   with contextlib.redirect_stdout(stream):o.copy_output(child,p/'console.log',p,buf,emit=lambda x:m.display_pc_line(x,p/'console.log'))
   self.assertEqual((p/'console.log').read_text(),line);self.assertEqual(buf,[line]);self.assertNotIn('request_trace',stream.getvalue());self.assertIn('PC RESULT: FAULT',stream.getvalue())
if __name__=='__main__':unittest.main()
