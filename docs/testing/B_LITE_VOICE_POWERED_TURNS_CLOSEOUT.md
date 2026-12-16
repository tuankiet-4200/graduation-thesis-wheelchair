# Powered Left/Right — functional closeout with campaign ABORT retained

Session: `evidence/B_LITE/hardware/m9_2_voice/powered_turns_feedback_once_20261216_01/`.
**Both unloaded-wheel turn functions are supported independently. The campaign
remains ABORT/FAIL**, with non-normal recorder status and incomplete C4. No repeat
of either direction is justified solely to obtain a clean campaign verdict.
Operator reports correct physical directions, manual confirmation of each turn,
both stops and VM disconnection. There is no instrumented VM-cutoff timestamp.

[Read-only raw verifier](evidence/B_LITE/M9_2_VOICE/powered_turns_closeout_20261216_01/review.py),
[correlation](evidence/B_LITE/M9_2_VOICE/powered_turns_closeout_20261216_01/correlate.py),
[verification](evidence/B_LITE/M9_2_VOICE/powered_turns_closeout_20261216_01/verification.json),
[original hashes](evidence/B_LITE/M9_2_VOICE/powered_turns_closeout_20261216_01/original_artifact_hashes.json).
Verifier writes exclusively to the derived review directory; for another run copy
its scripts to a fresh sibling review directory. It never invokes hardware commands.

## Identity and two accepted movements

Verified 1635 operator-inventoried hashes, 1559 capture hashes, 1558 CLI exit0
records, all519 raw88-word snapshot/45-word companion pairs against JSONL,
preparation script pins,62 PC source hashes, clean Voice V3 checkpoint854c032c,
RF4 retained artifact/deployment-receipt hashes. This reuses prior identities;
it is no new live readback. All samples satisfy the existing output/fault gates.

| Central-clock evidence | Left | Right |
|---|---:|---:|
| Generation / intent / command | 2 / 3 / 3 | 3 / 45 / 4 |
| Signed RIGHT/A, LEFT/B targets, RPM | +30, −30 | −30, +30 |
| Motion start_ms | 4484167 | 4539912 |
| Motion stop_ms | 4486097 | 4541833 |
| Motion interval | 1930ms | 1921ms |
| COMPLETED report tick | 4486110 | 4541867 |
| Seven ACTIVE samples: CCR1 / CCR2 range | 108–156 / 90–120 | 104–151 / 89–120 |
| Raw encoder change to first settled sample: A32 / B16 | −952 / −1064 | +970 / +1058 |
| Normalized RIGHT/A / LEFT/B encoder change | +952 / −1064 | −970 / +1058 |
| First sampled output-off tick | 4486352 | 4542061 |
| First settled tick | 4486669 | 4542366 |

All ACTIVE rows have authorized/drive/STBY1, PI mask3 and expected signed targets.
PWM, encoder response and operator observations agree with opposite-wheel pivot
directions. Counts include settling/coast to the first settled sample, not a
precise speed/angle calibration. Source `MotionControl/Src/motion_controller.c`
requires signed odometry progress>=π/2 and minimum contribution from EACH wheel
for COMPLETED. Actual `COMPLETED / TURN_COMPLETED / VOICE / IDLE / active0 /
empty token` is present in both PC events and pcap. Snapshot schema does not
export the controller's crossing/final heading. Nominal endpoint count geometry
cannot establish physical ground90deg accuracy, traction or loaded performance.

Left ARM→START uses session3ff2a879…01d/token…ddbf; Right session9bc63f00…657/
token…ddc0. Separate manual `/confirm 1` and `/confirm 2`; central epoch advances
…1550→…1551→…1552. Exactly two outgoing START packets, two accepted traces,
two confirmation events, starts/icr_starts1→3 and generations1→3. No additional
or unauthorized START appears. Neither idle recognition recovery nor /quit
causes movement. Report and Motion start_ms can differ by a millisecond through
central processing; they are different fields, not synchronized-PC timestamps.

PC event timeline (UTC; only host clocks correlated directly with host pcap):

- READY16:21:28.098670; capture/ASR workers78493/78494 remain one process pair.
- Idle ASR_TIMEOUT16:21:44.569498; ASR_RECOVERED16:21:44.569602.
- Left pending16:21:55.044600; accepted confirmation16:22:00.664819;
  COMPLETED16:22:02.592050.
- Manual /pause confirmed16:22:15.129174; independent7s tail/current5s admission
  saved tick4505621; RIGHT GATE PASS16:22:22.290389; manual /resume LISTENING
  16:22:29.776305; new Right pending16:22:51.366282.
- Right COMPLETED16:22:57.858897; later /quit cleanup STOP sent16:23:14.585436,
  STOPPED report4558769/RTT21.321ms. This is after both turn completions.

Left has171 off samples/170 settled, settled span52.978s before Right. Right
has54 off samples/53 settled, settled span16.327s through last tick4558693.
All these rows have inhibited outputs, zero authority/intent/command/targets/
STBY/CCRs/PI. These are available raw tails, not fabricated final procedure gates.

## Completion, freshness and counters

Left last accepted proof4486012 expires4486172: Motion stop75ms and COMPLETED
report62ms before expiry. Right proof4541766 expires4541926: stop93ms and report
59ms before expiry. Both stop well before the unchanged4s run cap. Saved
comm_cause1/comm_at records identify the later160ms expiry after authority has
already ended. Post-completion Bridge STOP can overwrite Motion reason with3;
it does not invalidate the retained central terminal outcome.

| Counter delta | Attribution |
|---|---|
| starts+2 / icr_starts+2 | Planned Left and Right only |
| comm_resyncs+2 | Two fresh ARM authorizations |
| comm_soft+2 | Post-completion expiries4486172 and4541926; no active proof expiry |
| icr_stops+7 | C1 idle+1; Left completion/Bridge restrictive stop+2; pause idle+1; Right completion/Bridge restrictive stops+3 |
| comm_hard/UART/parser/overflow | No increase; absolute UART count559 is historical, not zero |

STOP counter changes occur rows43 (+1),287 (+2),327 (+1),465 (+3). Quit STOP
report4558769 is beyond last telemetry4558693, so is outside this delta. Pcap has
no active PC STOP during either turn: both terminate through COMPLETED. CLOSE
requests are STALE_SESSION after completion; Right's final KEEP39 similarly
races terminal retirement and is rejected, without reactivation.

The extra Right restrictive stop is consistent with the existing Bridge
`vbl_status` idle STATUS→`retire`→`vbl_reset` queuing STOP, then ENDING terminal
query/result→reset queuing another STOP. Direct terminal-result retirement can
queue only one, consistent with Left. Counter increments, stop_source2 and
retained `stop_at`4486123/4541880 support that class of post-completion handling.
Individual UART STOP producer timestamps were not captured: the exact ordering
of those two Right Bridge executions is source-supported inference, not a saved
per-packet trace. No invented UART trace or firmware correction follows.

## Passive UDP evidence and previous silence incident

Pcap SHA256 `a796d8c5bae014df5135449cc3a9a7267bce34fc5d3e712a2d3a28a5b89bbbda`,
61003bytes,195 complete Ethernet/IPv4/UDP records, full payloads/no trailing bytes,
closed=true/kernel drops0. Visibility is at host capture, not radio delivery or
application receive proof. PC trace matching supplies the application boundary.

| Packet timing | Left | Right |
|---|---:|---:|
| KEEP count / median interval / maximum interval | 36 / 53.451ms / 54.634ms | 37 / 53.114ms / 54.268ms |
| CONTINUING messages | 48 | 47 |
| Central report increment median / maximum | 40 / 44ms | 40 / 44ms |
| Largest host advancing feedback gap, including ACCEPTED→COMPLETED | 71.278ms | 87.039ms |
| PC first-associated reply RTT median / maximum | 27.238 / 68.469ms | 32.318 / 75.543ms |

Asynchronous CONTINUING observations are not per-KEEP acknowledgments; these
RTTs must not be converted into a packet loss ratio. Initial STOP PC RTT38.632ms
(host wire interval38.264ms), Left ARM/START21.198/20.823ms. Terminal packets92/187
carry the actual COMPLETED payloads and are admitted by PC. No UNCERTAIN recurs.

Prior session's148ms PC feedback guard failure remains unresolved: no prior pcap
locates Bridge forwarding, UDP arrival, filtering or PC scheduling. Successful
feedback here does not prove that earlier cause repaired, nor establish Wi-Fi
interference. New first snapshot carries prior generation1 start218505,
stop218695/Bridge stop_at218695, confirming190ms logical motion and stop97ms
before proof expiry218792. This is later carry-forward evidence, absent from
the earlier truncated capture. It does not grant that failed turn a physical
operator observation or COMPLETED verdict.

## Supervisor rejection and recorder124

Actual final rejection is **the earlier recovered idle inference timeout**.
Whisper child sequence4 exceeded2s (2.023017s), was killed/reaped with−9; no pending
or movement existed. V3 correctly logs ASR_TIMEOUT then ASR_RECOVERED, clears
pending and demands fresh speech/confirmation. Several other misrecognized or
incomplete utterances were safely rejected; no recognition reliability claim.

Executed `turn_sequence.py` rejects names INFERENCE_TIMEOUT /
ASR_TIMEOUT_RECOVERABLE / ASR_TIMEOUT_RECOVERED, which do not match V3's actual
ASR_TIMEOUT / ASR_RECOVERED. It therefore misses the campaign's first-abnormality
gate when the timeout happens, then rejects cumulative asr_timeout_serial1 in
final WORKER_DIAGNOSTICS after phase COMPLETE. Replay reproduces this exact
rejection. This is an operator-supervisor event-contract defect and a deviation
from the approved stop-on-first-abnormality procedure. It does not grant a clean
campaign pass or erase the separately evidenced manual functional results.

Final first_exception=null, unhandled_timeout=null, timeout/resume serial1/1,
both worker exitcodes0. `interactive.py` closes workers before diagnostics;
`health_failure='worker process not alive'` describes that post-close state.
No separate shutdown worker fault is demonstrated. Supervisor failure cleanup
can SIGINT the still-exiting application; actual PC exit−2 is preserved, not
rewritten as0. ABORT C/turns16:23:14.688722 remains. Failure precedes result/tail
writes, explaining missing pc/right/result.json, settled.json and aggregate
result.json; C4 requires right/result and correctly cannot complete. No normal
disconnection marker or exact physical disconnection time may be invented.

Recorder spec16:20:47.211991, operator stop request16:27:02.488555, recorder end
16:27:02.675915:375.463924s total by retained wall clock; end0.187360s after stop
request. Last packet16:23:14.616520 is quit cleanup. This does not support a600s
budget expiry. Actual code sends INT to the root GNU timeout process on cleanup.
A host-only subprocess test reproduces exit124 from external manual INT long
before its5s deadline even when the child handles INT and exits0; natural timer
expiry also returns124. Thus124 alone cannot distinguish those causes.
Timing, stop_request and source strongly support requested cleanup classification
mismatch. Exact signal success/monotonic lifetime were not retained; do not claim
those nonexistent records or infer cause from124 alone. Recorder raw124/non-normal
status and packet_review limitation remain intact.

[Seven host characterization tests/receipt](evidence/B_LITE/M9_2_VOICE/powered_turns_closeout_20261216_01/host_classification_tests.json)
pass: actual event-name mismatch, recovered counter rejection, true error/timeout
rejection, clean post-close diagnostics, external INT124 and real timer124. No
sudo/tcpdump/socket/microphone/board access or build. Executed session scripts and
Voice V3 are unchanged.

Future tooling review should align the strict supervisor with real V3 event names
and fail on the FIRST ASR_TIMEOUT, preserving its historical count; never erase
timeouts to pass a session. Recorder needs monotonic start/stop/deadline and signal
attempt/result provenance, classifying requested pre-deadline INT separately
while preserving actual status and hard bounds. Blindly allowing every124 is
incorrect. Neither change is implemented in this consumed session. No runtime,
VAD, communication-deadline or firmware change is justified here.

Next: [consolidated functional scope](M9_2_VOICE_INTEGRATION_SUMMARY.md) and
[selective Git integration proposal](M9_2_VOICE_GIT_INTEGRATION_PROPOSAL.md).
No further powered direction campaign required. VM remains disconnected.
