"""Bounded recorder lifecycle/provenance for future campaigns, never packet sending.

Keep the original independent GNU timeout600s/INT/+3s KILL wrapper and capture
limits. This helper observes/signal-closes an already-owned process; it does not
start capture, change interfaces, open hardware or implement a retry.
"""
from copy import deepcopy
import math
import signal
import subprocess
import time

MAX_SECONDS = 600
SIGNAL_TIMEOUT_SECONDS = 3


def _number(value):
    return isinstance(value, (float, int)) and not isinstance(value, bool) and math.isfinite(value)


def classify_end(record):
    """Separate process termination from file/drop quality; legacy provenance fails closed."""
    result = dict(actual_exit=record.get('actual_exit'), termination='UNKNOWN',
                  capture_ok=False, reason='Missing/invalid monotonic provenance')
    start, end, budget = (record.get(k) for k in ('started_monotonic_s', 'ended_monotonic_s', 'budget_s'))
    if not all(_number(x) for x in (start, end, budget)) or not 0 < budget <= MAX_SECONDS or end < start:
        return result
    deadline = start + budget
    if record.get('deadline_monotonic_s') != deadline:
        return result
    actual = record.get('actual_exit')
    if not isinstance(actual, int) or isinstance(actual, bool) or not record.get('closed'):
        result['reason'] = 'Recorder not closed with an actual exit status'
        return result
    stop = record.get('stop')
    if stop is not None and not isinstance(stop, dict):
        result['reason'] = 'Malformed cleanup provenance'
        return result
    if end >= deadline:
        if stop is not None:
            result['reason'] = 'Cleanup/deadline race; intentional cause not isolated'
        else:
            result.update(termination='TIMEOUT', reason='Declared host monotonic capture budget expired; exact child trigger not inferred from exit code')
        return result
    if stop is None:
        result.update(termination='UNEXPECTED_TERMINATION', reason='Recorder ended before operator cleanup and before capture deadline')
        return result
    times = [stop.get(k) for k in ('requested_monotonic_s', 'signal_started_monotonic_s', 'signal_finished_monotonic_s')]
    if not all(_number(x) for x in times) or not start <= times[0] <= times[1] <= times[2] <= end < deadline:
        result['reason'] = 'Missing/out-of-order cleanup signal timing'
        return result
    if (stop.get('reason') != 'operator' or stop.get('signal') != int(signal.SIGINT)
            or stop.get('running_before_signal') is not True
            or type(stop.get('signal_returncode')) is not int or stop['signal_returncode'] != 0
            or stop.get('signal_error') is not None
            or not isinstance(record.get('recorder_pid'), int)
            or record['recorder_pid'] <= 1
            or type(record.get('owner_pid')) is not int or record['owner_pid'] <= 1
            or stop.get('owner_pid') != record['owner_pid']
            or stop.get('recorder_pid') != record['recorder_pid']):
        result['reason'] = 'Cleanup request lacks successful signal/owned-process provenance'
        return result
    if actual not in (0, 130, 124, -int(signal.SIGINT)):
        result.update(termination='UNEXPECTED_TERMINATION', reason='Recorder error despite operator cleanup request')
        return result
    result.update(termination='INTENTIONAL_INTERRUPTION', reason='Recorded operator INT and closed process before independent capture deadline')
    quality = (record.get('packet_file_complete') is True
               and type(record.get('kernel_drops')) is int and record['kernel_drops'] == 0
               and not record.get('prior_failure'))
    result['capture_ok'] = quality
    if not quality:
        result['reason'] += '; invalid/incomplete packet evidence, drop statistics or prior failure'
    return result


def interrupt_timeout(recorder_pid):
    """Same bounded operator cleanup command as the retained recorder; never retry."""
    return subprocess.run(['/usr/bin/sudo', '-n', '--', '/bin/kill', '-INT', str(recorder_pid)],
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          timeout=SIGNAL_TIMEOUT_SECONDS, check=False)


class RecorderLifecycle:
    def __init__(self, *, clock=time.monotonic, budget_s=MAX_SECONDS, emit=lambda _: None):
        if not _number(budget_s) or not 0 < budget_s <= MAX_SECONDS:
            raise ValueError('Capture bound must be positive and at most600s')
        self.clock, self.emit = clock, emit
        self.record = dict(started_monotonic_s=clock(), budget_s=budget_s,
                           recorder_pid=None, stop=None)
        self.record['deadline_monotonic_s'] = self.record['started_monotonic_s'] + budget_s
        self.finished = False
        self._publish('RECORDER_START')  # Construct immediately BEFORE original Popen.

    def _publish(self, event):
        self.emit(dict(event=event, provenance=deepcopy(self.record)))

    def bind_pid(self, recorder_pid, process):
        if self.finished or self.record['recorder_pid'] is not None or type(recorder_pid) is not int or recorder_pid <= 1:
            raise ValueError('Require exactly one validated bounded-timeout PID handshake')
        self.record['recorder_pid'] = recorder_pid
        if type(process.pid) is not int or process.pid <= 1:
            raise ValueError('Require owned Popen process')
        self.process = process
        self.record['owner_pid'] = process.pid
        self._publish('RECORDER_BOUND')

    def request_stop(self, *, reason, send_interrupt=interrupt_timeout):
        if self.finished:
            raise ValueError('Recorder already finished')
        if self.record['stop'] is not None:
            return deepcopy(self.record['stop'])  # Idempotent cleanup; never signal twice.
        stop = dict(reason=reason, requested_monotonic_s=self.clock(),
                    owner_pid=self.record.get('owner_pid'),
                    recorder_pid=self.record['recorder_pid'], signal=int(signal.SIGINT),
                    running_before_signal=hasattr(self, 'process') and self.process.poll() is None,
                    signal_returncode=None, signal_error=None)
        self.record['stop'] = stop
        self._publish('RECORDER_STOP_REQUEST')
        stop['signal_started_monotonic_s'] = self.clock()
        try:
            if not stop['running_before_signal'] or stop['recorder_pid'] is None:
                raise RuntimeError('No live owned recorder; do not signal an unknown PID')
            response = send_interrupt(stop['recorder_pid'])
            stop['signal_returncode'] = response.returncode
            stop['signal_output'] = response.stdout.decode(errors='replace') if isinstance(response.stdout, bytes) else response.stdout
        except Exception as exc:
            stop['signal_error'] = type(exc).__name__ + ': ' + str(exc)
        finally:
            stop['signal_finished_monotonic_s'] = self.clock()
            self._publish('RECORDER_SIGNAL_RESULT')
        return deepcopy(stop)

    def finish(self, actual_exit, *, closed, packet_file_complete, kernel_drops, prior_failure=None):
        if self.finished:
            raise ValueError('No second ending or automatic retry')
        self.finished = True
        self.record.update(ended_monotonic_s=self.clock(), actual_exit=actual_exit,
                           closed=closed, packet_file_complete=packet_file_complete,
                           kernel_drops=kernel_drops, prior_failure=prior_failure)
        self.record['classification'] = classify_end(self.record)
        self._publish('RECORDER_END')
        return deepcopy(self.record)
