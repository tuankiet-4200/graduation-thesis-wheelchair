# M10 held-source restriction — scoped hardware PASS

18December2026. Operator session `held_source_vmoff_20261218_04` completed normally.
**CLOSED: idle VOICE→HAND while deadman/direction remain held, zero automatic START,
release/Neutral and output-off ending, VM physically disconnected.** No repetition
is required for a cleaner verdict. All earlier failed sessions remain ABORT.

167 raw STM32 snapshot/companion pairs and502 CLI receipts rehashed and decoded;
serial binaries reconstruct exactly from RX records. Actual central VOICE ACK
08:22:07.893441Z, request1/epoch08a5b35c6e02c398. Fresh actual Hand held/FORWARD proof
preceded operator ENTER authorization08:22:27.131805Z. Actual central HAND ACK
08:22:27.181770Z, request2/outcome10/selected1/state0 and new epoch…c399.
These are PC receipt times; STM32/Hand clocks are not assumed synchronized.

| Gate | Samples | STM32 span |
|---|---:|---:|
| Initial actual VOICE/released admission |23 |7160ms |
| Actual HAND ACK, glove remains held/directional |23 |7159ms |
| Released/Neutral settled tail |23 |7171ms |

Current raw Hand records during the held gate remain fresh (<1s PC receipt age),
calibrated FORWARD/raw-held. All167 samples show output inhibited, zero authorization,
drive/STBY/CCR/PI, stationary feedback and no fault. starts/icr_starts/generation,
icr_stops/comm_soft/comm_hard/UART/parser/overflow deltas0. comm_resyncs+1 occurs at
STM32 tick2424846 after release: the previous comm_hold1 clears to0 with selectedHAND
and accepted_live1. It is not a new soft expiry or active communication failure.
The held phase does not isolate the internal rejection/forwarding stage; no
manually injected fresh held frame is claimed. Release proof shows the Hand path
becoming current without a START. No general RF reliability guarantee follows.

Operator final VM OFF receipt08:23:02.047255Z, console planned=true, both actual
process exits0, capture INTENTIONAL_OPERATOR_CLOSURE and ABORT=null. No physical
VM disconnect timestamp is inferred; its never-connected condition is attested.
All source/artifact identity is retained: Hand diagnostic5b6f6d88/f463b1d8…475ee56,
BridgeRF5a66b6413…488c, STM32F-01d839cf56…627a/OBSTACLE0, VoiceV3 unchanged.

Not closed: active mode changes, cross-source STOP, successful fresh post-transition
movement authorization, arbitrary stale/replay injection, F-01 recovery, power/
ground motion or whole-system safety. Retain all previous functional acceptances,
intermittent eligibility/UDP STOP/feedback limitations, deferred sensors and IWDG gap.
Next is independent F-01; no firmware rebuild/reflash/readback is needed.

[Raw reconstruction and inventory](evidence/M10_REPOSITORY_CHECKPOINT/held_closeout_20261218_01/held_closeout.json).
[Current operator runbook](M10_INDEPENDENT_VM_OFF_OPERATOR_RUNBOOK.md).
