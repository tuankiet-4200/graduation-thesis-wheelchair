# M10.1 — minimal host tooling corrections, software closeout

Starting develop62840410febbb45ca69d70dcf818a3d0b0f2a915; new primary worktree only.
No firmware, Voice V3 runtime, VAD, communication deadline or motion-limit edit.
All historical campaign scripts/raw statuses remain byte-identical. No new
operator campaign or hardware execution. Dedicated local commit is approved; no push.

## Corrections

`tools/voice_campaign/` is a small reusable package for **future preparation**.
The [adoption contract](../../tools/voice_campaign/README.md) specifies exact
integration points; old consumed sessions keep the faulty observer/recorder as
evidence and remain reproducible. A new campaign must import/hash-pin the helpers
and mock its complete caller. This review does not grant hardware execution.

1. **Supervisor:** actual V3 ASR_TIMEOUT/ASR_RECOVERED names are classified under
   explicit strict `abort_on_first_abnormality`. The actual raw stream now raises
   at16:21:44.569498Z, before any pending/confirmation/START, rather than only at
   WORKER_DIAGNOSTICS after COMPLETE. The first anomaly is latched; recovered
   events, later counters, gate attempts and finish cannot clear it. A nonzero
   historical timeout/resume counter with a missed event remains a strict policy
   failure and is labeled historical, not a fresh shutdown worker crash. Worker
   exceptions/unhandled timeouts/nonzero exits still fail. Clean0/0 post-close
   diagnostics are not rejected for the normal “worker process not alive” text.
   The existing two-turn confirmation/COMPLETED/pause/settled/resume/count rules
   are retained; the live admission/output/telemetry guards remain caller-owned.
2. **Recorder:** record a conservative monotonic launch/deadline immediately
   before original Popen, bind timeout PID to its owned process, record stop
   request, live check, INT attempt/return/error/timestamps and actual ending.
   Intentional interruption requires successful explicit operator INT and a
   closed process **before** deadline, plus complete pcap/zero drops/no prior
   capture failure. Actual exit124 is preserved, not rewritten to0. No request
   before an early124 means unexpected termination; missing provenance/failed
   signal/deadline race means UNKNOWN; elapsed host budget means TIMEOUT/failure.
   The latter proves host budget expiry, not a unique child-level cause based
   on124. Original independent GNU600s timeout/+3s kill, permission/filter/file/
   liveness/byte/packet bounds remain mandatory. No retry, timeout extension or
   automatic continuation. Internal failure cleanup is not labeled operator.

Legacy recorder end.json has no monotonic/signal proof, so applying the pure
classifier returns UNKNOWN; **its historical non-normal124/ABORT is unchanged**.
The correction is not evidence that the old capture ended normally. New recorder
classification is distinct from campaign verdict, motor STOP cause and hardware
acceptance. A capture_ok flag never clears ABORT or authorizes movement.

## Reproduction and verification

[Focused receipts](evidence/M10_1_HOST_TOOLS/session_20261217_01/tests.json):

| Targeted verification | Result |
|---|---:|
| New event/lifecycle regressions, including actual historical failure replay |30/30 PASS |
| Existing source-ownership/STOP/mode/nonce/confirmation host tests |8/8 PASS |
| Existing RF4 Bridge mode/held-input/STOP/recovery native scenarios, normal+sanitized |8/8 PASS |

The old observer still reproduces late failure at final diagnostics/COMPLETE;
the new observer fails on the first actual idle ASR timeout. Tests preserve
wrong-direction/extra-START/early-resume rejection and demonstrate no recovery
or gate release after the first anomaly. Recorder tests cover manual INT124,
real short GNU timeout124, unexpected124/external INT, late cleanup, bad/missing
provenance, signal failure/timeout, no duplicate signal, malformed metadata,
corrupt/partial file flags, missing/nonzero drops and a preexisting failure.

No broad ASR/VAD retest. Python/C ownership tests use the retained14December
shared fixture, not a fresh RF4 adapter build; the known two-adapter-source
provenance limitation remains. Eight RF4 scenarios reuse hash-pinned native
engines, not newly compiled executables. No network/device access or model run;
the two process tests launch only GNU timeout and a harmless scripted Python
child. The default sudo kill adapter is mocked in tests, never executed.

The protected inventory covers40672 preexisting files in this worktree. Final
receipt verifies old evidence, payloads75, archives, refs and exact V3/RF4 source/
artifact identity, allowing only documented current status/handover/plan edits.
No historical file or verdict is rewritten. Status: **software-tested host-tool
candidate closed by this dedicated local commit, not a newly accepted hardware campaign**.


## Dedicated local checkpoint

Operator approved this M10.1-only local commit. Reviewed source hashes match the
30-test receipt; a focused30-test rerun passed before committing. The earlier
eight arbitration host cases/eight cached RF4 cases retain their PASS receipts.
Runtime and firmware remain unchanged. M10.2/obstacle planning changes are left
separate. The protected inventory and exact document preimages remain locally in
`archives/m10_1_host_tools_20261217_01/host_tool_evidence.tar.gz`, with tracked
`evidence/M10_OBSTACLE_PREPARATION/session_20261217_01/M10_1_archive_inventory.json`.
The existing generic archive verifier can restore this payload using that inventory;
original files remain in place. A clone needs the matching local archive.
