# Reviewed-candidate host helpers for future operator campaigns

M10.1 changes only campaign observation/recorder classification. Frozen
`tools/voice`, firmware and consumed `docs/testing/evidence/...` scripts remain
unchanged. Import these helpers in **new** preparation, hash-pin them, then mock
the assembled operator scripts before any separately approved hardware session.
Old runbooks/once markers are historical; do not rerun them or dynamically patch
their imports to make an old outcome pass. No new powered campaign is prepared.

## Strict first-abnormality policy

With repository `tools` on PYTHONPATH:

```python
from voice_campaign import CampaignAbort, TurnSequence
observer = TurnSequence()  # policy: abort_on_first_abnormality
observer.feed(event)       # consume sequentially before accepting later events/gates
```

Catch CampaignAbort at the supervisor's existing failure boundary: latch ABORT,
end the application through existing bounded fail-closed cleanup, and require
physical cutoff as the approved procedure specifies. Never continue, auto-input,
resume, retry or re-arm after catching it. The observer sends no device commands.
Keep the existing live STM32/console/one-START/target/generation/budget gates in
the caller; this observer supplements them, it does not replace admission.

The actual V3 ASR_TIMEOUT event aborts immediately, even if V3 could safely recover
while idle. ASR_RECOVERED also aborts if it appears alone. The first reason/event
is latched and retained. Historical nonzero timeout/resume counters are a strict
campaign policy violation if their event was missed, not a newly invented worker
crash. Actual worker exception/unhandled timeout/nonzero worker exit still aborts.
Clean post-close diagnostics do not fault merely because workers are no longer
alive. Left/Right count/confirmation/COMPLETED/manual pause/gate/resume rules are
retained. No alternative recovery-allowing policy is introduced.

## Recorder lifecycle integration contract

Keep the original bounded sudo→GNU timeout→tcpdump launch, timeout600 seconds,
INT/+3s KILL, permission/interface/filter checks, packet/byte limits, liveness,
connectivity STOP proof, file hashing and full pcap decoding. **Do not replace the
independent timeout with this parent-side observer.** Construct the lifecycle
immediately before the original Popen; journal emitted records durably to NEW
session files. Bind the validated timeout PID handshake to the owned Popen object:

```python
from voice_campaign import RecorderLifecycle

life = RecorderLifecycle(emit=append_exclusive_session_journal)
child = start_original_bounded_recorder()  # existing unchanged launch/limits
life.bind_pid(validated_timeout_pid, child)
# On the explicit operator stop request (not an internal failure):
life.request_stop(reason='operator')      # original sudo kill -INT, timeout3s, once only
# Existing wait/flush/bounded-finally logic remains responsible for child closure.
end = life.finish(child.returncode, closed=child.poll() is not None,
                  packet_file_complete=full_original_pcap_decoder_passed,
                  kernel_drops=parsed_original_drop_count,
                  prior_failure=existing_capture_failure)
save_new_end_record(end)                  # preserves actual_exit, including124
if not end['classification']['capture_ok']:
    latch_original_capture_failure(end['classification']['reason'])
```

The names for launch, journal, decoder, wait and latch above stand for the
existing caller's operations, not new hardware commands or a runnable campaign.
Journal writes must be exclusive to the fresh session; write the final result
even on failure. Do not retain the obsolete `(0,130)`-only exit check alongside
the new result, and do not blindly allow124. Internal error/size-limit cleanup
uses its actual reason, never `operator`; a prior failure cannot be cleared.

| Classification | Required meaning |
|---|---|
| INTENTIONAL_INTERRUPTION | Explicit operator request; same owned process; live before signal; recorded successful INT; ordered monotonic request/signal/end before the declared deadline; compatible actual exit (including124). File completeness and drops independently determine capture_ok |
| TIMEOUT | Host monotonic capture budget elapsed without a cleanup request. This proves the declared budget expired, not the unique child signal/physical cause from an exit code alone. Always failure |
| UNEXPECTED_TERMINATION | Recorder ended before requested cleanup, or incompatible recorder error even after a request. Always failure |
| UNKNOWN | Missing/invalid provenance, failed signal, unclosed process, or cleanup/deadline race. Always failure |

Only an intentional pre-deadline ending with complete decoded pcap, integer zero
kernel drops and no prior failure is capture_ok. Empty/partial files, missing drop
stats, malformed timing, other exit codes or uncertain signal delivery never pass.
Old exit124 records lack this provenance; retain their original status and scope.
A recorder ending classification never clears a campaign ABORT or grants motion.

## Focused host verification

```bash
python3 -B tests/voice_campaign/test_tools.py
```

Tests replay actual retained events and use fake processes/virtual clocks. Two
tiny GNU timeout subprocesses have scripted Python children to demonstrate both
early manual INT124 and real timer124. No sudo, tcpdump, microphone, UDP socket,
serial, ST-Link, motor, model execution or firmware compilation occurs.
