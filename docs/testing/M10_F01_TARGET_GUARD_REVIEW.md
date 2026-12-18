# F-01 session06 — exact-target host defect, original ABORT retained

18 December 2026. VM physically disconnected. Offline review only; no build,
firmware change, reset, readback or hardware execution. Operator sequence was valid.

**Verdict:** the host required +18000 millirpm per wheel although the reviewed,
deployed RF5 STM32 uses +30000. The shared fake hardware repeated the incorrect
+18000 expectation, so earlier self-consistent mocks did not expose the discrepancy.
This is a demonstrated host expectation/fixture defect. No firmware defect or
snapshot-transition mismatch is supported by this evidence.

Original session: `evidence/B_LITE/hardware/m10_rf5/f01_recovery_vmoff_20261218_06/`.
All359 original files are inventoried and unchanged.47 idle +52 fault-phase pairs
were decoded from299 exit0 CLI receipts; companion tick/ACK match every snapshot.
Raw Hand/Bridge .bin streams match the timestamped RX chunks byte-for-byte.
[Machine review](evidence/M10_SYSTEM/f01_targets_20261218_01/review.json),
[reproducer](evidence/M10_SYSTEM/f01_targets_20261218_01/review.py),
[original inventory](evidence/M10_SYSTEM/f01_targets_20261218_01/session06_inventory.json).

## Offending evidence and clocks

Fault-phase row51 (zero-based), raw CLI154 request /155 snapshot /156 companion:

| Field | Actual | Old host expectation / interpretation |
|---|---|---|
| Left/B target | +30000 millirpm (+30RPM) | +18000 (+18RPM), incorrect |
| Right/A target | +30000 millirpm (+30RPM) | +18000 (+18RPM), incorrect |
| Snapshot/companion | ACK415, tick5595106, selected4 | Same request and central tick |
| Backend | generation1, command1, MOTION_FORWARD(2), STARTED(2) | Authorized Forward, not ARM/settle transition |
| Central authority | ICR_ACTIVE(2), authorized1, drive1 | Actual VOICE START accepted |
| Backend start | tick5594907 | Sample is199ms after start |
| Output | STBY1, PI3, CCR1=160/CCR2=138 | Existing cap160 retained |
| Feedback | both0RPM, feedback_valid1, sample_ms5595097 | No physical rotation inferred, VM-OFF |
| Fault | faults0, icr_fault0, first_valid0 | Intended Monitor fault not yet reached |
| Service | maximum5ms | Below unchanged20ms host guard |

Companion command0/previous Hand packet session describes retained RF input,
not the accepted VOICE backend command. Its selected mode/tick/ACK agree with the
primary snapshot. Normalized logical RPM signs are positive on both wheels;
electrical-A inversion is not a negative logical Forward target.

Host UTC and central ticks are separate clock domains; do not subtract them.
The receive UTC below is derived from that request's host send UTC plus measured
host monotonic RTT, not synchronized to STM32 time.

| Event | Host UTC,18December | STM32 evidence |
|---|---|---|
| Explicit manual `/confirm 1` |09:15:02.193381Z|Exactly once; prior Enter authorization recorded |
| START sent |09:15:02.229299Z|ARM already AUTHORIZED |
| ACCEPTED received (derived) |09:15:02.264659Z|Report5594902; RTT35.359794ms |
| Backend START |Not independently host-timestamped|start_ms5594907; report precedes backend start by5ms |
| Offending paired snapshot received |09:15:02.515096Z|tick5595106, generation1 |
| First ABORT A/fault |09:15:02.515301Z|`CampaignAbort: Wrong Forward targets` |
| Cleanup STOP sent |09:15:02.517827Z|After ABORT, not an operator STOP or Monitor fault |
| STOPPED received (derived) |09:15:02.557405Z|IDLE/active0/empty token, report5595196; RTT39.577680ms |

Five KEEP requests were sent; four have correlated responses in request_trace.
KEEP7 is still unpaired at cleanup. Additional STATUS feedback reports remain
CONTINUING through5595132. No communication loss cause is
needed to explain this abort. STOPPED report is289ms after backend START, before
the earliest intended440ms Monitor trip. Exact backend stop_ms and a settled tail
were not captured;5595196 must not be relabeled as an observed backend stop_ms.

Sampled deltas through the last raw snapshot: starts/icr_starts/generation+1,
icr_stops+1 (connectivity STOP), comm_resyncs+1, recoveries0; comm_soft/hard,
UART/parser/overflow unchanged. Historical cumulative UART errors are not new errors.
The final cleanup STOP occurs after the last sampled delta and is not included in it.

## Compiled identity and previous functional evidence

The reviewed source commit15e72f781694528d7d95ac03d8ff646de6bb00b1 and actual build
manifest hashes agree for motion_controller, differential_drive, icr_motion and
icr_motion_hw. Actual compile/configuration records retain STM32_OBSTACLE=0.
`motion_defaults()` selects nominal30RPM; b2_init uses it without a speed override.
Equal .043m wheel diameters and Forward mapping produce +30/+30RPM.
All seven retained deployed image files match their reviewed candidates, including
STM32 app d839cf560dbeee142273c2a742f16621cd583b6a7859db2708b6c2de538b627a.
No new device readback was used.

The accepted powered Forward/spoken-STOP session of16December has eight authorized
raw samples with +30000/+30000. Its retained snapshots file hash matches its prior
inventory. RF5 therefore agrees with existing Forward behavior; +18RPM is not the
reviewed RF5 target. This comparison does not repeat or extend physical acceptance.

## Minimal correction and bounded continuation

Only the shared host exact-target predicate changes18000→30000, plus a diagnostic
showing actual right/left values. The mock uses independently specified30000.
Negative sign, unequal, zero, off-by-one and18RPM targets still abort. AST comparison
confirms all other guard code unchanged; tests retain authority, generation, PWM,
source/mode, freshness, integrity, fault cause,440–460ms Monitor and output-off checks.
The old guard fails on the exact retained row; the corrected guard passes that row.
Focused host results are in `evidence/M10_SYSTEM/f01_targets_20261218_01/host_tests.json`;
assembled launcher results are in `mock_final/results.json` beside them.

Fresh **f01_recovery_vmoff_20261218_07** repeats only necessary fresh admission and
the still-unverified F-01 scope: one explicit logical START, expected Monitor fault,
restricted HAND/held-K0 rejection, released/Neutral fresh proof, manual K0 recovery,
no restart, fresh ARM-only/STOP. No Held-source/Triple/direction retest.
[Single-terminal commands](M10_INDEPENDENT_VM_OFF_OPERATOR_RUNBOOK.md).
No automatic retry, mode/START/K0 confirmation, deadline extension or firmware change.

## Original incomplete outcomes

Original ABORT remains unchanged. `pc/fault/exit.json` retains actual_exit=null and
INCOMPLETE/ABORT because the receipt was written before child cleanup finished;
launcher_exit records actual PC exit2, console/capture-fault−2. STOPPED transport
cleanup does not turn that exit2 into EXPECTED_MONITOR_FAULT_STIMULUS.
Missing capture/fault/ending.json remains missing. No synthesized ending, result,
completion marker, Monitor fault, K0 verification or F-01 PASS is created.
