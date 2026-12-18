# Session02 sequencing ABORT and fresh session03

17December2026 · **Offline only; historical ABORT unchanged.**

Session `m10_rf5_vmoff_20261217_02` contains the actual first-cause record:

```json
{"utc":"2026-12-17T09:58:21.614461+00:00","actor":"pc-idle","reason":"CampaignAbort: UDP STOP required"}
```

`pc_idle.once` was written at09:58:21.614211 UTC. The retained source places the
marker before the UDP receipt prerequisite; child creation comes later. There is
no UDP exit record, network receipt, PC/microphone/event/transport output. Source
and filesystem evidence support the operator-confirmed **C2-before-C1 sequencing
error**, not a firmware/runtime failure. No microphone or UDP client was launched
by that C2 invocation. A/B ending records are subsequent ABORT guard propagation.

[141-file immutable inventory](evidence/M10_RF5/vmoff_order_20261217_03/session02_inventory.json)
and [offline review](evidence/M10_RF5/vmoff_order_20261217_03/actual_review.json) retain
the entire session, marker, raw ABORT and endings.103 CLI receipts exit0/hash PASS,
34 raw snapshot/companion pairs decode exactly with matching ACKs, console binary
reconstruction and ending-artifact hashes PASS. No new START/generation/STOP or
transport error counter change in that interval. Do not rewrite this campaign
as NOT_STARTED or remove its already consumed marker. Source/helper/runbook
preimages are preserved alongside the review.

## Minimal orchestration correction

The operator helper distinguishes a **missing declared prior stage** from a
genuine campaign failure. Only the former raises `PrerequisiteNotReady`, prints
`NOT STARTED`, records exit3 in `sequence_rejections.jsonl` and returns without a
marker, ABORT, serial/SWD/UDP/microphone action. The operator completes that prior
stage and can invoke the still-unstarted phase. Existing live budgets continue.

- P0 writes an offline pin-bound receipt before C0. No hardware execution marker.
- B requires C0; A requires B actual ACK; A fault requires completed C2 and normal
  A idle ending. Checks precede serial/SWD access and phase markers.
- C1 has a pure order check before its network/error-trap section. Thus C1 before
  A is also NOT_STARTED rather than an abort disguised as a network failure.
- C2 requires a successful C1 UDP receipt and current idle capture. Its marker is
  created only after existing live admission and260s reserve checks pass.
- C3 requires C2 and A fault; marker creation follows current admission and manual
  authorization, before arming/child creation. C4 requires C3 before its marker.
- **Consumed markers are checked before missing prerequisites.** Existing ABORT,
  nonzero/malformed STOP receipt, pin mismatch, ended/stale processes/telemetry,
  insufficient live budget and actual runtime failures remain fatal/latched.
  No clearing, fallback retry or automatic movement authorization was added.

Session/IO guard methods, UDP STOP, mode handling, first-abnormality policy,
communication and motion deadlines, Monitor limits, confirmation/STOP behavior
and firmware/Voice source stay unchanged. The only PC edits concern host operator
sequencing and marker placement; the Voice indoor V3 runtime is untouched.

## Focused validation

[9 pure regressions](evidence/M10_RF5/vmoff_order_20261217_03/order_tests.json) PASS:
C2-before-C1, missing other stages, missing/wrong P0 pins, consumed markers,
existing ABORT, failed/malformed STOP receipts, pending ACK vs ended B,
exhausted budget and AST identity of retained safety/IO/transport functions.

[Four assembled mock scenarios](evidence/M10_RF5/vmoff_order_20261217_03/mock_01/scope.json)
PASS: full normal retained-identity P0/C0/B/A/C1/C2/A fault/C3/C4/C5 with11 premature
invocations interleaved; first ASR timeout; repeated START; preexisting ABORT.
Wrong-order calls return3 without markers/actions/ABORT, then the legitimate flow
completes on that same mock session. Actual-start failures keep raw exits and
block reentry; the consumed-marker fixture checks the specific fatal reason.
Expected Monitor text exit2, sole manual confirmation and normal A/B cleanup
remain checked. No broad direction, VAD or firmware regression was repeated.

## Operator continuation

Use only [the numbered session03 runbook](M10_RF5_VM_OFF_RESUME_RUNBOOK.md).
Reuse original verified Hand3/Bridge3/STM321 files; no deployment/reset/readback.
Exactly zero STARTs in button/pending/held-source phase; exactly one explicitly
authorized logical START in F-01. Keep all deadlines and physical VM isolation.
No hardware execution by Codex, powered test, firmware build, commit or push.
