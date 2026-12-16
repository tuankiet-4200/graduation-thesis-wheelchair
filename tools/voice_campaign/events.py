"""Declared strict campaign policy, independent of V3's permitted idle recovery."""
from copy import deepcopy


class CampaignAbort(RuntimeError):
    pass


class FirstAbnormality:
    policy = 'abort_on_first_abnormality'
    abnormal = frozenset((
        'FAIL_CLOSED', 'UNCERTAIN', 'CONFIRMATION_EXPIRED',
        'CONFIRMATION_REJECTED', 'RESUME_REJECTED',
        'ASR_TIMEOUT', 'ASR_RECOVERED',  # Actual frozen V3 event contract.
        'INFERENCE_TIMEOUT', 'ASR_TIMEOUT_RECOVERABLE', 'ASR_TIMEOUT_RECOVERED',
    ))

    def __init__(self):
        self.first_abnormality = None

    def ensure_clear(self):
        if self.first_abnormality is not None:
            raise CampaignAbort(self.first_abnormality['reason'])

    def reject(self, reason, event):
        if self.first_abnormality is None:
            self.first_abnormality = dict(reason=reason, event=deepcopy(event))
        self.ensure_clear()

    def feed(self, event):
        self.ensure_clear()
        name = event['event']
        if name in self.abnormal:
            self.reject('Unexpected runtime event: ' + name, event)
        if name != 'WORKER_DIAGNOSTICS':
            return
        d = event['diagnostics']
        if d.get('first_exception') or d.get('unhandled_timeout'):
            self.reject('Worker exception/unhandled timeout', event)
        # Historical serials describe prior events, not a new shutdown crash.
        # If an event was missed, strict policy must still reject that history.
        if d.get('asr_timeout_serial', 0) or d.get('asr_resume_serial', 0):
            self.reject('Historical ASR timeout/recovery violates first-abnormality policy', event)
        # V3 emits diagnostics after workers.close(): clean exited workers are
        # expected then. Preserve the diagnostic, rather than inventing a fault
        # from its post-close health_failure description.
        if any(p.get('exitcode') not in (None, 0) for p in d.get('processes', ())):
            self.reject('Nonzero worker exit', event)
