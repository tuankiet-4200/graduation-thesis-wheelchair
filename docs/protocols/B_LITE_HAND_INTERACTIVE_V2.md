# HAND Interactive V2 — paired opt-in candidate14December2026

Source of truth: operator-approved natural held-dead-man Neutral transitions.
`ICR_HAND_INTERACTIVE_V2=1` is selected only in the new Hand and powered STM32
builds. Default0 preserves V1. Bridge binary retained unchanged; UDPv2 unchanged.
Wire3 remains46 raw bytes, same COBS/CRC/IDs/flags/seq/session/beacon/age fields.
This is a paired HAND semantic adjustment, not a new UDP/wire format. Do not
operate mixed candidates as an accepted demo configuration. V1 remains exact
`demo-hand-interactive-v1`/31c3c963…/36308-byte STM32 +770784-byte Hand rollback.

## Control versus motion

`hand_control` means a fresh released/Neutral report and subsequent debounced
press have qualified the continuous control hold. It is never a motor permit.
`hand_neutral` means the current, unused intent was established by fresh valid
Neutral. `authorized` remains individual directional permission; STM32 Motion,
200ms stationary and all Monitor/feedback/output gates still decide actual output.
No pending command queue: only the current sequence-checked fresh source state.

| Existing COMMAND representation | V2 effect |
|---|---|
| VALID, no PRESS/ENABLE, command0/intent0 | Released Neutral; qualifies fresh deliberate press after revocation |
| VALID+ENABLE+PRESS, command0, newer nonzero intent | Valid held Neutral: output restricted/old intent retired, control retained, next intent prepared |
| PRESS only, command0, same nonzero current intent | Fresh Hand classifier transition: restrict output; not a valid Neutral or motion permission |
| VALID+ENABLE+PRESS, direction1..4, current prepared intent | Select motion; execute only after current stationary/safety gates, while still fresh/valid |
| ICR_STOP / real INVALID intent0 / loss / session-peer change / fault | Full revoke; no held-button restoration |

Hand increments intent once at initial qualified press and once at valid Neutral
following a directional selection. Initial qualified press-in-Neutral and ordinary Neutral are published urgently (without waiting
for the ordinary20ms publisher slot), as is the onset of classifier transition.
A transition's invalid/no-ENABLE report never fabricates a valid Neutral sample.
Every field remains schema-valid for the existing Bridge. Sequence/intent
exhaustion fails closed; clock arithmetic/freshness guards unchanged.

Central requires a fresh valid Neutral marker for the new intent; a lost marker
can cause a safe rejected direction. It does not infer Neutral from arrival time,
a newer directional intent or a stale cache. Return through recognized Neutral
again if that happens. No packet ACK/retry motion queue or automatic START replay.
Duplicate/reordered seq and old session/beacon are rejected. In the responsiveness
candidate, an ordinary direct direction change without Neutral stops/consumes the
intent while retaining the qualified control hold. Hand latches `need_neutral`;
even returning to the old direction cannot resume it. Only a genuine newly
qualified Neutral/new intent followed by a deliberate direction can recover.
True invalid/stale/nonfinite/FAST_MOTION input still globally revokes. Fresh
transient ambiguity stops and cannot resume the consumed gesture automatically.
New direction during settling stays inhibited;
Neutral, invalidity, release or expiry cancels it before output.

Genuine HAND90deg turn completion consumes current motion intent but retains
control. Repeated held direction cannot begin a second turn. Fresh valid Neutral
then direction is required. Duration30s expiry is different: global session/control
retirement, release/Neutral/fresh press required. A Neutral/new-intent packet at
an already-expired active cap cannot convert expiry into held reauthorization.
Explicit external STOP, mode command, true input failure, source/peer reset/loss,
hard fault all retain full revocation. Voice4s, its confirmation/ARM/source-age/
clock/publisher contract, normal bounded expiry and A startup assist are unchanged.

## Timing, unchanged protections and limitations

Deployed original V2: acquisition20ms, enter12deg/Neutral10deg, filter tau80ms,
recognition dwell120ms. Responsiveness candidate: enter14deg/Neutral12deg preserves
2deg hysteresis; Neutral dwell40ms (at least3 distinct20ms samples), direction
dwell120ms. Both axes must be within Neutral; direction ambiguity/dominance rules
unchanged. The paired thresholds are deliberate: no overlapping direction/Neutral
region. `neutral_dwell_ms=0` preserves legacy shared dwell. Model filter uses
alpha=dt/(80+dt);80ms is a time constant, not an added fixed wait.
Dead-man stable release qualification20ms/press20ms; first raw HIGH revokes
immediately. After qualified Neutral no separate500ms dwell exists. Stationary is
200ms of valid measured zero-speed/unchanged counts, not200ms since hand pose.
Estimator window/coast, filter and task/radio/UART service add variable latency;
no physical Neutral-to-motion or release-to-STOP latency is certified by host tests.
Hand freshness40ms, Bridge residence20ms, beacon acceptance120ms, central expiry
160/200ms, startup440ms, settle1000ms, PWM20percent and source exclusion retained.

A host-reproduced publication race was corrected: the genuine Neutral report at
initial press could miss its20ms slot before the gesture became transitional.
The V2 publisher now submits that real Neutral report urgently at the qualified
press edge;20 publisher phases are covered. This removes a software race, not a
measured2s timer. Approximately2s initial authorization remains unproven. Code has no2s dead-man or
Neutral authorization timer. Boot sensor wake100ms + calibration settle200ms /
window1000ms + Neutral/filter qualification may explain part of startup only;
recurring soft communication incidents can also delay readiness, but the V1
capture has no synchronized input/calibration/radio trace to uniquely attribute
that observation. Neutral dwell optimization is based on classifier trajectories
and mounting evidence, not an assumed2s timer. No communication deadline changes.

## Targeted readiness diagnostics

Responsiveness STM32 keeps snapshot v3/88 words unchanged and adds a frozen
29-word companion `g_b2_hand_diag`, version0xB2D20001, published under the same
request/ACK. Manifest records the actual ELF address/schema. It records selected
mode, control/Neutral/release flags, last *received* Hand packet tuple/flags/age,
accepted/rejected counters, last wire STOP source/time, service gaps, and first
observed communication classification per incident: proof1/UART2/service3/RX
residence4/parser5/unknown0. It changes no wire field, deadline or authority.
Received tuple is not proof of acceptance; use counters/current session together.
Classification is the first software restriction observed, not a physical RF/USB
root-cause claim. Capture reads are sampled; a later incident can replace an older
record. A full CPU halt cannot publish its own diagnosis. No calibration success
is inferred from garbled serial output or mere packet arrival.

## 15December Option C runtime follow-up (approved, software built only)

Fixed maximum64 bytes per service step replaces the frame extension below.
Partial frames retain original byte timestamps across ordinary steps; all per-byte
time/residence/error and complete-frame integrity/source checks stay unchanged.
Full output restriction occurs on decoded packets, new revocation/errors and
control boundaries; redundant off/PI-stop for every undecoded byte is removed.
Unauthorized state still checks real CCR/STBY and active software. No wire, source
semantics, reauthorization or deadline changes. Companion45/snapshot88 unchanged.
Candidate38092 NOT FLASHED;37980 hardware baseline FAIL/powered rejected.
[Closeout](../testing/B_LITE_HAND_RX_RUNTIME_CLOSEOUT.md).

## 15December STM32 frame-completion candidate (historical, superseded)

Wire3/49-byte framing, fields, CRC, source/session/sequence and original freshness
constraints unchanged. Nominal64-byte RX service may complete only its partial
frame, max49 extra bytes/113 total and while elapsed RX<20ms; every byte still has
its original residence/deadline/STOP checks. This is a scheduling adjustment, not
an age relaxation. No unbounded queue drain or automatic intent replay. The new
candidate companion is45 words/version0xB2D20002 with queue/phase/current-proof
fields; old29-word captures retain their exact old manifests. Neither diagnostic
schema grants authority. See [closeout](../testing/B_LITE_HAND_RX_FRAME_CLOSEOUT.md).
