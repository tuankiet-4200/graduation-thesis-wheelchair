"""Characterize retained supervisor and GNU timeout; no sockets, audio or hardware."""
from pathlib import Path
import json,signal,subprocess,sys,time,unittest
P=Path(__file__).resolve().parents[6]/'docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_feedback_once_20261216_01'
sys.path.insert(0,str(P))
from turn_sequence import TurnSequence
from session_support import StopSession

class SupervisorTests(unittest.TestCase):
 def test_actual_event_contract_misses_early_timeout(self):
  seq=TurnSequence()
  events=[json.loads(s) for s in (P/'pc/turns/events.jsonl').read_text().splitlines()]
  for e in events:
   if e['event'] in ('ASR_TIMEOUT','ASR_RECOVERED'):seq.feed(e)
  self.assertEqual(seq.phase,'LEFT')
 def test_historical_recovered_count_rejected_at_final_diagnostics(self):
  seq=TurnSequence();seq.phase='COMPLETE'
  e=next(json.loads(s) for s in (P/'pc/turns/events.jsonl').read_text().splitlines() if json.loads(s)['event']=='WORKER_DIAGNOSTICS')
  self.assertIsNone(e['diagnostics']['unhandled_timeout'])
  self.assertTrue(all(p['exitcode']==0 for p in e['diagnostics']['processes']))
  with self.assertRaisesRegex(StopSession,'Worker error/timeout'):seq.feed(e)
 def test_new_exception_is_rejected(self):
  with self.assertRaises(StopSession):TurnSequence().feed(dict(event='WORKER_DIAGNOSTICS',diagnostics=dict(first_exception=dict(component='capture'))))
 def test_unhandled_timeout_is_rejected(self):
  with self.assertRaises(StopSession):TurnSequence().feed(dict(event='WORKER_DIAGNOSTICS',diagnostics=dict(unhandled_timeout=dict(pid=1))))
 def test_clean_post_close_health_description_is_not_worker_fault(self):
  TurnSequence().feed(dict(event='WORKER_DIAGNOSTICS',diagnostics=dict(first_exception=None,unhandled_timeout=None,asr_timeout_serial=0,health_failure='worker process not alive',processes=[dict(exitcode=0,alive=False)])))

class TimeoutMechanismTests(unittest.TestCase):
 child='import signal; signal.signal(signal.SIGINT,lambda *_:exit(0)); print("READY",flush=True); signal.pause()'
 def test_external_manual_INT_can_return_124_before_deadline(self):
  child=subprocess.Popen(['/usr/bin/timeout','--foreground','--signal=INT','--kill-after=3','5',sys.executable,'-u','-c',self.child],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
  try:
   self.assertEqual(child.stdout.readline().strip(),'READY');begin=time.monotonic();child.send_signal(signal.SIGINT);child.communicate(timeout=2)
   self.assertEqual(child.returncode,124);self.assertLess(time.monotonic()-begin,2)
  finally:
   if child.poll() is None:child.kill();child.communicate()
 def test_actual_timer_expiry_also_returns_124(self):
  r=subprocess.run(['/usr/bin/timeout','--foreground','--signal=INT','--kill-after=3','.2',sys.executable,'-u','-c',self.child],capture_output=True,text=True,timeout=2)
  self.assertEqual(r.returncode,124)

if __name__=='__main__':unittest.main(verbosity=2)
