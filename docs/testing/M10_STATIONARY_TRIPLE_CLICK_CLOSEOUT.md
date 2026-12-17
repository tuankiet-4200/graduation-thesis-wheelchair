# M10 stationary Triple Click — functional closeout

18 December 2026. **SCOPED HARDWARE FUNCTIONAL PASS. Both original campaigns remain ABORT.**

The scope is stationary, calibrated-Neutral, physically VM-disconnected mode
selection with zero movement STARTs. It is closed; do not repeat it merely to
obtain a clean campaign ending. No firmware correction, build or hardware action
was performed for this closeout.

| Independent observation | Verified evidence | Boundary |
|---|---|---|
| VOICE → HAND | `hand_timing_20261218_01`: presses192/187/167ms, gaps148/229ms, total943ms; COMPLETE n3; matching Hand/Bridge CONFIRMED and actual central HAND ACK; zeroSTART/output | Timing-only Hand app06c4e9c3…8dea37. Original host settling race ABORT retained; its tail was6788ms, not a full7s PASS. |
| HAND → VOICE | `hand_eligibility_diag_20261218_01`: presses156/129/105ms, gaps146/80ms, total636ms; COMPLETE n3, gesture1/attempt1; matching Hand/Bridge CONFIRMED and actual central VOICE ACK | Diagnostic-only Hand appf463b1d8…475ee56. No eligibility rejection occurred in this trial; earlier intermittent cause remains unknown. |
| HAND → VOICE settled gate |23 post-ACK requested raw snapshot/diagnostic pairs, STM32 ticks19523801–19530961 =7160ms; largest gap338ms. ModeVOICE throughout, stationary/output-inhibited, authorization/drive/STBY/CCR/PI zero; no START/generation/fault | Actual gate receipt20:56:12.373317Z. No physical motor or active-source acceptance. |

Latest fresh central HAND ACK:20:55:45.532699Z, request1/epoch9ada91a5726871b5.
VOICE ACK:20:56:05.093531Z, request2/outcome10/selected4/state0,
epoch9ada91a5726871ba. These are PC receipt times, not inferred central tick times.
Gesture durations use Hand time; settled duration uses STM32 ticks. Clocks are not
assumed synchronized. Third-release completion precedes the correlated request.

Offline review verified all305 latest deployment/trial files and291 files in the
prior VOICE→HAND inventory, all seven retained image readbacks, exact source and
script pins, serial binary/chunk reconstruction,82 decoded snapshot/companion ACK
pairs and247 successful CLI receipts. Snapshot deltas: starts/icr_starts/generation0;
icr_stops+5, comm_soft+2, comm_resyncs+3; comm_hard/UART/parser/overflow unchanged.
Counter transitions and last-cause fields are retained in the
[derived review](evidence/M10_TRIPLE_CLICK/stationary_closeout_20261218_01/actual_review.json).
Soft events include proof expiries while no motion was authorized; last cause1
has RX age120/beacon age160. Sparse samples/last-cause fields cannot uniquely map
every stop increment to each physical release or Bridge retirement. These are not
five movement STOPs or a communication reliability PASS. Historical UART count1144
is present at admission and unchanged, not zeroed or relabeled.

The phase marker and full settled gate precede the intentional A capture closure
at20:56:12.528768Z. At20:56:29.894361Z the launcher latched
`CampaignAbort: Final VM attestation missing`. Console ending remains planned=false;
actual exits are preflight0, capture0, console-2. No finish receipt is fabricated.
The later [operator addendum](evidence/M10_TRIPLE_CLICK/stationary_closeout_20261218_01/operator_VM_addendum.json)
records the user's confirmation that VM remained physically disconnected throughout.
It does not replace the failed closing receipt or invent a disconnect timestamp.

Current retained deployment: Hand5b6f6d88 diagnostic app776816/f463b1d8…475ee56;
BridgeRF5 app813728/a66b6413…488c; STM32F-01 app38628/d839cf56…627a,
STM32_OBSTACLE=0; Voice indoor V3 unchanged. Three Hand images match byte-for-byte
and SHA256, MAC38:18:2b:2e:e9:d4, workerexit0/application-reset receipt preserved.
Bridge/STM32 identity uses prior complete readbacks; no device read was repeated.
The diagnostic delta is logging-only by the retained source review. This closeout
combines independent transitions on two identified images; it does not claim a
new bidirectional pair performed on the diagnostic image.

Still open: intermittent ELIGIBILITY_LOST predicate/root cause; HAND-mode UDP STOP
confirmation timeout M10-XSTOP-ACK-01; central feedback silence/reliability limits;
held-source/active arbitration, F-01 controlled recovery and system fault coverage.
Do not adjust timing/eligibility/deadlines, rebuild/reflash, or repeat powered
F/B/L/R/spokenSTOP because of this administrative campaign failure.

Next: [independent remaining tests](M10_REMAINING_INDEPENDENT_VM_OFF_PLAN.md).

Checkpoint review reran only12 focused host cases (settling gate7, diagnostic
decoder5):12/12 PASS. The first run's display-only AST expectation failure is
retained separately; the assertion now matches the exact known RF-only/normal
closing messages and still compares every preceding safety statement unchanged.
No production/helper runtime was altered. Retained54 native Hand-loop cases and
three assembled diagnostic operator mocks are reused, not rerun or relabeled.
