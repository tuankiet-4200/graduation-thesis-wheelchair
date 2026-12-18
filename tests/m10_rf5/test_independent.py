"""Targeted pure host predicates; no board, socket, CLI, network or mic."""
from pathlib import Path
from unittest.mock import patch
import copy,json,sys,tempfile,time,unittest
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import m10_independent_operator as m
import m10_rf5_operator as o
class Tests(unittest.TestCase):
 def row(self):
  return dict(snapshot=dict(tick=1000,session_hi=1,session_lo=2),diagnostics=dict(selected=1,released=1,accepted_live=1,flags=1,command=0,source_age=40,received_at=960,accepted_rx_at=960,accepted_beacon=880,packet_session_hi=1,packet_session_lo=2))
 def test_actual_age_limits_and_context(self):
  r=self.row();self.assertTrue(m.fresh_released(r))
  for k,v in [('source_age',41),('received_at',959),('accepted_rx_at',959),('accepted_beacon',879),('packet_session_lo',3),('flags',3),('flags',5),('command',1),('released',0),('accepted_live',0),('selected',4)]:
   with self.subTest(k=k,v=v):
    x=copy.deepcopy(r);x['diagnostics'][k]=v;self.assertFalse(m.fresh_released(x))
 def test_counter_wrap_and_zero_epoch(self):
  r=self.row();r['snapshot']['tick']=10;r['diagnostics'].update(received_at=0xfffffff0,accepted_rx_at=0xfffffff0,accepted_beacon=0xfffffff0);self.assertTrue(m.fresh_released(r))
  r['snapshot'].update(session_hi=0,session_lo=0);r['diagnostics'].update(packet_session_hi=0,packet_session_lo=0);self.assertFalse(m.fresh_released(r))
 def test_missing_proof_or_required_field_is_not_fresh(self):
  for value in [None,{},dict(snapshot=None,diagnostics={})]:self.assertFalse(m.fresh_released(value))
  for section in ('snapshot','diagnostics'):
   for key in self.row()[section]:
    with self.subTest(section=section,key=key):
     r=self.row();del r[section][key];self.assertFalse(m.fresh_released(r))
 def test_invalid_unsigned_fields_and_future_ticks_fail(self):
  for value in [-1,0x100000000,None,'1',True]:
   r=self.row();r['diagnostics']['received_at']=value;self.assertFalse(m.fresh_released(r))
  for key in ('received_at','accepted_rx_at','accepted_beacon'):
   r=self.row();r['diagnostics'][key]=1001;self.assertFalse(m.fresh_released(r))
 def test_wrap_stale_receipt_and_beacon_fail(self):
  r=self.row();r['snapshot']['tick']=10;r['diagnostics'].update(received_at=0xffffffe2,accepted_rx_at=0xffffffe2,accepted_beacon=0xffffff92)
  self.assertTrue(m.fresh_released(r)) # ages40/40/120 across wrap
  for key in ('received_at','accepted_rx_at','accepted_beacon'):
   x=copy.deepcopy(r);x['diagnostics'][key]-=1;self.assertFalse(m.fresh_released(x))
 def test_physical_proof_reads_raw_and_keeps_need_release_state(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);(p/'console').mkdir()
   line='I gesture: CONTROL_INPUT state=FORWARD reason=OK cal=1 need_neutral=0 btn[ok/raw/db/why/q/intent/age]=1/0/0/5/0/0/1\n'
   o.append(p/'console/rx.jsonl',dict(role='hand',hex=line.encode().hex(),monotonic_s=time.monotonic(),utc=o.UTC()))
   self.assertEqual(m.physical(p,True)['button'][2],0) # held physical pin despite revoked ordinary debounce
   with self.assertRaises(o.CampaignAbort):m.physical(p,False)
 def test_stale_and_malformed_hand_diagnostics_fail(self):
  for line,age in [('I gesture: CONTROL_INPUT state=NEUTRAL reason=OK cal=1 need_neutral=0\n',0),('I gesture: CONTROL_INPUT state=NEUTRAL reason=OK cal=1 need_neutral=0 btn[ok/raw/db/why/q/intent/age]=1/1/1/5/1/0/1\n',2)]:
   with tempfile.TemporaryDirectory() as d:
    p=Path(d);(p/'console').mkdir();o.append(p/'console/rx.jsonl',dict(role='hand',hex=line.encode().hex(),monotonic_s=time.monotonic()-age,utc=o.UTC()))
    with self.assertRaises(o.CampaignAbort):m.hand_input(p)
 def test_mock_backend_forbidden_in_real_session(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);o.save(p/'pins.json',dict(mock_only=False))
   with patch.dict(m.os.environ,M10_RF5_MOCK_BACKEND=str(m.MOCK)):
    with self.assertRaises(o.CampaignAbort):m.backend(p)
if __name__=='__main__':unittest.main()
