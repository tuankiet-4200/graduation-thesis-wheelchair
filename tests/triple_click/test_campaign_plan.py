"""Plan-only walkthrough of M10.1 policy/provenance. No hardware launcher exists yet.
Do not interpret these modeled events as telemetry or electrical/firmware results.
"""
from pathlib import Path
import signal
import subprocess
import sys
import unittest
from unittest.mock import Mock
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from voice_campaign import FirstAbnormality, CampaignAbort, RecorderLifecycle

# Expected central Monitor is distinct from an unexpected PC/runtime event.
PHASES=(
    ('A_CAPTURE_START', 'B_ACTUAL_VOICE_ACK', 'C_CONNECTIVITY_STOP'),
    ('PENDING_CONFIRMATION', 'STOP', 'PAUSED', 'SETTLED'),
    ('SINGLE_NO_MODE', 'DOUBLE_NO_MODE', 'NEUTRAL_RELEASE_STOP'),
    ('TRIPLE_REQUEST', 'ACTUAL_HAND_ACK', 'HELD_SOURCE_REVOKED'),
    ('TRIPLE_REQUEST', 'ACTUAL_VOICE_ACK', 'RESUMED', 'NO_START', 'PAUSED'),
    ('TEXT_MANUAL_CONFIRM', 'ONE_START', 'EXPECTED_CENTRAL_MONITOR_FAULT'),
    ('TRIPLE_FAULT_REFUSAL', 'RECOVERY_HAND_ACK_FAULT_LATCHED', 'MANUAL_K0', 'NO_START'),
    ('SETTLED', 'PC_CLOSED', 'B_CLOSED', 'A_CLOSED', 'RECORDER_CLOSED', 'HOME'),
)
class PlanContract(unittest.TestCase):
    def test_expected_order_has_one_start_and_keeps_strict_policy(self):
        policy=FirstAbnormality();seen=[]
        for phase in PHASES:
            for event in phase:
                policy.feed(dict(event=event));seen.append(event)
        self.assertEqual(seen.count('ONE_START'),1)
        self.assertLess(seen.index('PAUSED'),seen.index('TRIPLE_REQUEST'))
        self.assertLess(seen.index('RECORDER_CLOSED'),seen.index('HOME'))
        self.assertIsNone(policy.first_abnormality)

    def test_no_phase_can_hide_actual_runtime_failure_as_expected_monitor(self):
        for index in range(len(PHASES)):
            for abnormal in ('ASR_TIMEOUT','ASR_RECOVERED','UNCERTAIN','FAIL_CLOSED'):
                with self.subTest(phase=index,event=abnormal):
                    policy=FirstAbnormality()
                    for phase in PHASES[:index]:
                        for name in phase:policy.feed(dict(event=name))
                    with self.assertRaises(CampaignAbort):policy.feed(dict(event=abnormal))
                    with self.assertRaises(CampaignAbort):policy.feed(dict(event='ONE_START'))
                    self.assertEqual(policy.first_abnormality['event']['event'],abnormal)

    def test_cleanup_124_requires_owned_int_before_deadline(self):
        at=[10.0];events=[]
        recorder=RecorderLifecycle(clock=lambda:at[0],budget_s=600,emit=events.append)
        process=Mock(pid=1234);process.poll.return_value=None
        recorder.bind_pid(1235,process);at[0]=80.0
        signaler=Mock(return_value=subprocess.CompletedProcess([],0,b''))
        recorder.request_stop(reason='operator',send_interrupt=signaler)
        signaler.assert_called_once_with(1235);at[0]=81.0
        end=recorder.finish(124,closed=True,packet_file_complete=True,kernel_drops=0)
        self.assertEqual(end['classification']['termination'],'INTENTIONAL_INTERRUPTION')
        self.assertEqual(end['actual_exit'],124)
        recorder=RecorderLifecycle(clock=lambda:at[0],budget_s=600)
        at[0]=82.0
        end=recorder.finish(124,closed=True,packet_file_complete=True,kernel_drops=0)
        self.assertFalse(end['classification']['capture_ok'])
        self.assertEqual(end['classification']['termination'],'UNEXPECTED_TERMINATION')

if __name__=='__main__':unittest.main()
