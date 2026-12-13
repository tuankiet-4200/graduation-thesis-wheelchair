# Hand Mount V2 — logical mapping hardware acceptance

13 December 2026. **PASS4/4 under VM-OFF on the final mounting.** No further Hand
revalidation is required. Full Hand SHA256 readback and Neutral/button qualification
also PASS. This closes the Hand admission gate for controlled powered bench
preflight, not powered operation, physical motor direction or full B2 acceptance.

Current combined manifest:
`evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json`, SHA256
`12cb340f838e79f7901e06ca31e65174fc0eb06a32e50dc22fb83395ac254204`.
Hand770784 bytes/SHA256 `de743027cc15e32ae51e738a38a8ddfbed1ac6405e46f2664eb2c43f55e62761`.
Bridge756784 and STM32 VM-OFF33984/powered34156 bytes are retained unchanged;
wire3/snapshotv3 unchanged. No firmware build/modification/device access in this task.

| Intuitive gesture | Logical targets right/left RPM | Hardware evidence | Verdict |
|---|---|---|---|
| Lower fingertips: FORWARD |+30/+30 |3 coherent snapshots in `f2y8dsse` and4 in `smnvxzgx` | PASS |
| Raise fingertips: BACKWARD |−30/−30 |4 coherent snapshots in `smnvxzgx` | PASS |
| Lower left edge: LEFT |+30/−30 |3 coherent snapshots in `smnvxzgx` | PASS |
| Lower right edge: RIGHT |−30/+30 |4 coherent snapshots in `right_w5aht6tr/capture_8ek43w6a` | PASS |

Paths are under `evidence/B_LITE/hardware/comm_recovery_retest/final_hand_mount_v2_revalidation/`;
earlier directory prefixes are `hand-functional_f2y8dsse` and
`hand-functional_smnvxzgx`. Their interrupted overall procedures do not invalidate
the independently qualified mapping records. All previous failures/interrupted
captures and old-mount4/4 evidence remain unchanged.

RIGHT contains90 snapshots spanning11678 target milliseconds. Fresh Neutral intent
verified at tick17819016, in session2547091266:1835493062, intent1; START17823359.
First coherent mapping sample17823399 (40ms after START), followed by17823526,
17823654,17823781. Starts/generation/request each4→5. Command4/motion_state5/
motion_reasonSTARTED2, ICR RUNNING2/authorized1/drive1, PI mask3, feedback valid,
no current fault and correct signed targets are coherent in those atomic samples.
VM-OFF inhibit1 and STBY/CCR1/CCR2=0 hold across all90 snapshots.

RX+34006 bytes; UART/parser/overflow and soft/resync/hard deltas0. No retry or K0
was cued in this RIGHT case. Accepted source sequence progresses within the intent
session; session renews after the stop/fault transition. Final tick17825450:
command/intent/authorization/drive/PI/duties/STBY/CCRs0, starts/generation5 unchanged,
feedback valid and received traffic still progresses. Operator explicitly confirms
RIGHT gesture and RELEASE/Neutral completed. All manifest/file/CLI hashes and
33984-byte STM32 identity readback match; raw dump re-decode matches saved rows.

Final ICR MOTION fault4/backend Monitor8 is retained. Current startup Monitor trip
17823800 − START17823359 = **441ms observed**, consistent with the unchanged
440ms startup protection plus evaluation timing; do not report an exact440ms
measurement here. The original first-fault record tick16167701 remains immutable.
Safe ending and operator release do not prove an independent release STOP cause:
Monitor preemption means active release STOP remains PARTIAL; Neutral STOP and
other essential powered safety cases remain OPEN. No physical stopping latency
or motor direction is inferred from VM-OFF.

[Reproducible offline verifier and JSON acceptance](evidence/B_LITE/HAND_MOUNT_V2/final_acceptance_20261213_01/)
combine the earlier readback/Neutral/button/F/B/L proof without changing original
acquisition evidence. The prior [operator revalidation review](B_LITE_HAND_MOUNT_V2_OPERATOR_REVALIDATION.md)
is the historical3/4 checkpoint.

**Next phase:** [controlled powered bench preflight and exact commands](B_LITE_POWERED_BENCH_RUNBOOK.md).
Physical/source/cutoff gates and powered-profile VM-OFF baseline are still pending.
The operator must install only the existing powered STM32 image with VM physically
OFF; Hand/Bridge stay unchanged. Powered helper now uses actual stable READY,
fresh intent and START, not absolute gesture times. It aborts on a powered fault
or incident without K0/retry and never switches motor power. Its short host pulse
budget is separate from unchanged firmware safety deadlines. 45 focused tooling tests PASS (26 powered helper +19 single-direction compatibility);
verification is recorded alongside this closeout; the new powered sequence is
not yet hardware-executed. Full B2, powered/ground acceptance and MOTOR-STARTUP-01
remain OPEN. No legacy communication, manual-encoder or VM-OFF STOP campaign resumes.
No commit/push.
