"""Targeted M10.1 host regressions. Files/fake authority/harmless subprocesses only."""
import ast
from copy import deepcopy
import json
from pathlib import Path
import signal
import subprocess
import sys
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools'))
from voice_campaign import CampaignAbort, FirstAbnormality, RecorderLifecycle, TurnSequence, classify_end
from voice_campaign.recorder import interrupt_timeout
P = ROOT/'docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_feedback_once_20261216_01'
event = lambda name, **kw: dict(event=name, **kw)


def legacy_class():
    # Load only the retained pure observer class, never its session hardware imports.
    tree = ast.parse((P/'turn_sequence.py').read_text())
    cls = next(x for x in tree.body if isinstance(x, ast.ClassDef))
    namespace = {'StopSession': CampaignAbort}
    exec(compile(ast.Module(body=[cls], type_ignores=[]), str(P/'turn_sequence.py'), 'exec'), namespace)
    return namespace['TurnSequence']


def prefix():
    s = TurnSequence()
    for e in [event('STARTUP'), event('READY'),
              event('PENDING_CONFIRMATION', command=dict(intent='TURN_LEFT', angle_deg=90)),
              event('CONFIRM_RESULT', response=dict(authority='ACCEPTED', state='ACTIVE', mode='VOICE', active=2)),
              event('TERMINAL', state='COMPLETED', response=dict(authority='COMPLETED')),
              event('TRANSPORT_END', request_trace=[dict(type='START', authority='ACCEPTED')]),
              event('STOP', confirmed=True, reason='operator pause before mode change'),
              event('PAUSED', STOP_confirmed=True)]:
        s.feed(e)
    return s


class EventPolicyTests(unittest.TestCase):
    def test_historical_failure_reproduces_late_at_shutdown(self):
        es = [json.loads(s) for s in (P/'pc/turns/events.jsonl').read_text().splitlines()]
        gate = json.loads((P/'pc/turns/right_gate.json').read_text())['monotonic_s']
        s = legacy_class()(); released = False
        for e in es:
            if not released and e['at_monotonic_s'] > gate:
                s.permit_right(gate); released = True
            try:s.feed(e)
            except CampaignAbort:
                self.assertEqual(e['event'], 'WORKER_DIAGNOSTICS')
                self.assertEqual(s.phase, 'COMPLETE'); break
        else:self.fail('Historical defect no longer reproduced')

    def test_same_raw_stream_stops_on_first_actual_idle_timeout_before_any_start(self):
        s = TurnSequence()
        for line in (P/'pc/turns/events.jsonl').read_text().splitlines():
            e = json.loads(line)
            try:s.feed(e)
            except CampaignAbort:
                self.assertEqual(e['event'], 'ASR_TIMEOUT')
                self.assertEqual(e['at_utc'], '2026-12-16T16:21:44.569498+00:00')
                self.assertEqual((s.pending, s.confirmed, len(s.starts)), (0, 0, 0)); break
        else:self.fail('Strict campaign did not abort promptly')

    def test_recovery_event_cannot_clear_first_error_or_release_gate(self):
        s = prefix()
        with self.assertRaises(CampaignAbort):s.feed(event('ASR_TIMEOUT'))
        original = deepcopy(s.policy.first_abnormality)
        for action in [lambda:s.feed(event('ASR_RECOVERED')), lambda:s.permit_right(100), s.finish]:
            with self.assertRaisesRegex(CampaignAbort, 'ASR_TIMEOUT'):action()
        self.assertEqual(s.policy.first_abnormality, original)

    def test_orphan_recovered_event_aborts(self):
        with self.assertRaisesRegex(CampaignAbort, 'ASR_RECOVERED'):FirstAbnormality().feed(event('ASR_RECOVERED'))

    def test_old_aliases_remain_restrictive(self):
        for name in ('INFERENCE_TIMEOUT', 'ASR_TIMEOUT_RECOVERABLE', 'ASR_TIMEOUT_RECOVERED', 'UNCERTAIN', 'FAIL_CLOSED'):
            with self.subTest(name=name), self.assertRaises(CampaignAbort):FirstAbnormality().feed(event(name))

    def test_historical_counter_without_event_is_not_misnamed_shutdown_worker_crash(self):
        for counters in (dict(asr_timeout_serial=1, asr_resume_serial=1), dict(asr_resume_serial=1)):
            with self.subTest(counters=counters), self.assertRaisesRegex(CampaignAbort, 'Historical ASR timeout'):
                FirstAbnormality().feed(event('WORKER_DIAGNOSTICS', diagnostics=dict(first_exception=None, unhandled_timeout=None, **counters)))

    def test_real_worker_exception_timeout_or_nonzero_exit_aborts(self):
        for d in [dict(first_exception={'component':'capture'}), dict(unhandled_timeout={'pid':3}), dict(processes=[dict(exitcode=7)])]:
            with self.subTest(d=d), self.assertRaises(CampaignAbort):FirstAbnormality().feed(event('WORKER_DIAGNOSTICS', diagnostics=d))

    def test_clean_postclose_workers_do_not_invent_runtime_failure(self):
        FirstAbnormality().feed(event('WORKER_DIAGNOSTICS', diagnostics=dict(first_exception=None, unhandled_timeout=None, asr_timeout_serial=0, asr_resume_serial=0, health_failure='worker process not alive', processes=[dict(exitcode=0, alive=False)])))

    def test_two_confirmed_turns_keep_original_gate_and_start_limits(self):
        s = prefix(); s.permit_right(100)
        for e in [event('LISTENING', at_monotonic_s=101), event('PENDING_CONFIRMATION', command=dict(intent='TURN_RIGHT', angle_deg=90)), event('CONFIRM_RESULT', response=dict(authority='ACCEPTED', state='ACTIVE', mode='VOICE', active=3)), event('TERMINAL', state='COMPLETED', response=dict(authority='COMPLETED')), event('TRANSPORT_END', request_trace=[dict(type='START', authority='ACCEPTED')])]:s.feed(e)
        s.feed(event('WORKER_DIAGNOSTICS', diagnostics=dict(asr_timeout_serial=0)));s.finish()
        self.assertEqual(len(s.starts), 2)
        with self.assertRaises(CampaignAbort):s.feed(event('TRANSPORT_END', request_trace=[dict(type='START', authority='ACCEPTED')]))

    def test_early_resume_or_wrong_direction_latches(self):
        for e in [event('LISTENING', at_monotonic_s=99), event('PENDING_CONFIRMATION', command=dict(intent='TURN_RIGHT', angle_deg=90))]:
            s = prefix()
            with self.assertRaises(CampaignAbort):s.feed(e)
            with self.assertRaises(CampaignAbort):s.permit_right(100)


class Clock:
    def __init__(self):self.now = 10.
    def __call__(self):return self.now


class RecorderTests(unittest.TestCase):
    def begin(self):
        self.clock = Clock(); self.emitted = []
        life = RecorderLifecycle(clock=self.clock, emit=self.emitted.append)
        self.process = Mock(pid=123);self.process.poll.return_value = None
        life.bind_pid(456, self.process)
        return life

    def stopped(self):
        life = self.begin();self.clock.now = 385.
        self.sender = Mock(return_value=subprocess.CompletedProcess([], 0, b''))
        life.request_stop(reason='operator', send_interrupt=self.sender)
        self.clock.now += .2
        return life

    def finish(self, life, actual=124, **kw):
        return life.finish(actual, **(dict(closed=True, packet_file_complete=True, kernel_drops=0) | kw))

    def test_legacy_exit124_without_monotonic_signal_provenance_stays_unknown(self):
        old = json.loads((P/'network/end.json').read_text())
        result = classify_end(old)
        self.assertEqual(result['termination'], 'UNKNOWN');self.assertFalse(result['capture_ok']);self.assertEqual(result['actual_exit'], 124)

    def test_recorded_375s_operator_INT124_is_separate_from_timeout(self):
        result = self.finish(self.stopped())
        self.assertEqual(result['classification']['termination'], 'INTENTIONAL_INTERRUPTION')
        self.assertTrue(result['classification']['capture_ok']);self.assertEqual(result['actual_exit'], 124)
        self.assertEqual([x['event'] for x in self.emitted], ['RECORDER_START','RECORDER_BOUND','RECORDER_STOP_REQUEST','RECORDER_SIGNAL_RESULT','RECORDER_END'])

    def test_other_int_statuses_require_same_provenance(self):
        for actual in (0, 130, -2):
            with self.subTest(actual=actual):self.assertTrue(self.finish(self.stopped(), actual)['classification']['capture_ok'])

    def test_actual_monotonic_budget_expiry_is_failure_even_exit0(self):
        for actual in (124, 0):
            life = self.begin();self.clock.now = 610.
            d = self.finish(life, actual)['classification']
            self.assertEqual(d['termination'], 'TIMEOUT');self.assertFalse(d['capture_ok'])

    def test_early_exit124_without_request_is_unexpected(self):
        d = self.finish(self.begin())['classification']
        self.assertEqual(d['termination'], 'UNEXPECTED_TERMINATION');self.assertFalse(d['capture_ok'])

    def test_unknown_external_INT_is_not_operator_cleanup(self):
        self.assertEqual(self.finish(self.begin(), -2)['classification']['termination'], 'UNEXPECTED_TERMINATION')

    def test_cleanup_deadline_race_never_passes(self):
        life = self.stopped();self.clock.now = 610.
        self.assertEqual(self.finish(life)['classification']['termination'], 'UNKNOWN')

    def test_failed_or_timed_out_signal_is_unknown_and_not_retried(self):
        for response in [subprocess.CompletedProcess([], 1, b'denied'), subprocess.TimeoutExpired('kill', 3)]:
            life = self.begin();sender = Mock(side_effect=response) if isinstance(response, Exception) else Mock(return_value=response)
            life.request_stop(reason='operator', send_interrupt=sender)
            life.request_stop(reason='operator', send_interrupt=sender)
            self.assertEqual(sender.call_count, 1)
            self.assertEqual(self.finish(life)['classification']['termination'], 'UNKNOWN')

    def test_already_ended_process_is_not_signaled(self):
        life = self.begin();self.process.poll.return_value = 124;sender = Mock()
        life.request_stop(reason='operator', send_interrupt=sender);sender.assert_not_called()
        self.assertEqual(self.finish(life)['classification']['termination'], 'UNKNOWN')

    def test_missing_pid_never_signals(self):
        life = RecorderLifecycle(clock=Clock());sender = Mock()
        life.request_stop(reason='operator', send_interrupt=sender);sender.assert_not_called()
        self.assertEqual(self.finish(life)['classification']['termination'], 'UNKNOWN')

    def test_incomplete_file_drops_missing_stats_or_prior_failure_never_pass(self):
        for kw in [dict(packet_file_complete=False), dict(kernel_drops=1), dict(kernel_drops=None), dict(prior_failure='size bound')]:
            with self.subTest(kw=kw):self.assertFalse(self.finish(self.stopped(), **kw)['classification']['capture_ok'])

    def test_recorder_error_during_cleanup_remains_failure(self):
        d = self.finish(self.stopped(), 7)['classification'];self.assertEqual(d['termination'], 'UNEXPECTED_TERMINATION')

    def test_internal_abort_is_not_operator_success(self):
        life = self.begin();life.request_stop(reason='capture_size_exceeded', send_interrupt=Mock(return_value=subprocess.CompletedProcess([],0,b'')))
        self.assertFalse(self.finish(life)['classification']['capture_ok'])

    def test_nonclosed_or_unknown_exit_is_unknown(self):
        self.assertEqual(self.finish(self.stopped(), None, closed=False)['classification']['termination'], 'UNKNOWN')

    def test_corrupt_timing_or_identity_fails_closed(self):
        original = self.finish(self.stopped())
        for key, value in [('started_monotonic_s', float('nan')), ('budget_s', 601), ('deadline_monotonic_s', 999), ('recorder_pid', 999)]:
            r = deepcopy(original);r[key] = value
            with self.subTest(key=key):self.assertFalse(classify_end(r)['capture_ok'])

    def test_malformed_or_falsely_typed_signal_metadata_stays_unknown(self):
        original = self.finish(self.stopped())
        bad = deepcopy(original);bad['stop'] = ['operator']
        self.assertEqual(classify_end(bad)['termination'], 'UNKNOWN')
        bad = deepcopy(original);bad['stop']['signal_returncode'] = False
        self.assertEqual(classify_end(bad)['termination'], 'UNKNOWN')

    def test_close_is_once_only_and_bound_cannot_extend(self):
        life = self.stopped();self.finish(life)
        with self.assertRaises(ValueError):self.finish(life)
        with self.assertRaises(ValueError):life.request_stop(reason='operator')
        for budget in (0, 601, float('nan')):
            with self.assertRaises(ValueError):RecorderLifecycle(budget_s=budget)

    def test_signal_command_retains_original_3s_bound_without_execution(self):
        with patch('voice_campaign.recorder.subprocess.run') as run:
            interrupt_timeout(456)
        self.assertEqual(run.call_args.args[0], ['/usr/bin/sudo','-n','--','/bin/kill','-INT','456'])
        self.assertEqual(run.call_args.kwargs['timeout'], 3)


class GNUTimeoutMechanismTests(unittest.TestCase):
    child = 'import signal; signal.signal(signal.SIGINT,lambda *_:exit(0)); print("READY",flush=True); signal.pause()'

    def test_actual_external_INT124_with_early_provenance(self):
        life = RecorderLifecycle(budget_s=5)
        p = subprocess.Popen(['/usr/bin/timeout','--foreground','--signal=INT','--kill-after=3','5',sys.executable,'-u','-c',self.child], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            self.assertEqual(p.stdout.readline().strip(), 'READY');life.bind_pid(p.pid, p)
            def send(pid):
                self.assertEqual(pid,p.pid);p.send_signal(signal.SIGINT)
                return subprocess.CompletedProcess([],0,b'')
            life.request_stop(reason='operator',send_interrupt=send);p.communicate(timeout=2)
            end = life.finish(p.returncode, closed=True, packet_file_complete=True, kernel_drops=0)
            self.assertEqual(p.returncode,124);self.assertTrue(end['classification']['capture_ok'])
        finally:
            if p.poll() is None:p.kill();p.communicate()

    def test_actual_short_timeout124_stays_timeout(self):
        life = RecorderLifecycle(budget_s=.2)
        p = subprocess.Popen(['/usr/bin/timeout','--foreground','--signal=INT','--kill-after=3','.2',sys.executable,'-u','-c',self.child],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        life.bind_pid(p.pid,p);p.communicate(timeout=2)
        end = life.finish(p.returncode,closed=True,packet_file_complete=True,kernel_drops=0)
        self.assertEqual(p.returncode,124);self.assertEqual(end['classification']['termination'],'TIMEOUT');self.assertFalse(end['classification']['capture_ok'])


if __name__ == '__main__':unittest.main(verbosity=2)
