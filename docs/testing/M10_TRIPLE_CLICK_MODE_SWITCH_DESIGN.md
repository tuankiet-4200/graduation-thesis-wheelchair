# Triple Click HAND/VOICE request — design for separate review

17December2026 · **HISTORICAL APPROVED DESIGN.** The subsequent explicit approval
has now been implemented as the [uncommitted software candidate](M10_TRIPLE_CLICK_SOFTWARE_CLOSEOUT.md).
The proposal text below records the design at F-01 checkpoint eee3941d, when the
feature was not implemented. It is not the current implementation/build verdict.
Independent of F-01.
Retain deployed RF4, frozen Voice V3, unbuilt M10.3 and unbuilt F-01 identities.
No button, RF protocol, Hand/Bridge/PC source or hardware change in this proposal.

## Existing facts that constrain the design

- GPIO27 is active-low. `momentary_button.h` uses MB_DEBOUNCE_MS=20: a press is
  emitted only after20ms LOW; **first HIGH releases immediately**, followed by
 20ms HIGH qualification before another press. Boot/reset requires release first.
- Hand dead-man press in Neutral can establish a local/control hold before any
  direction. A release still emits priority STOP. Mode recognition must observe
  this path, not defer/suppress it or add a click-wait to STOP.
- RF4 has46-byte CHALLENGE/REPORT/STOP, CRC over44 bytes, genuine challenge120ms
  TTL/history4, Hand20ms slots and post-challenge sample/age checks. There is no
  RF mode request/result. Challenge's state marker is deliberately IDLE even in
  central FAULT, allowing released input for K0; it is **not actual selected mode**.
- STM32 actual MODE_RESULT carries requested sequence, outcome, selected mode,
  state and epoch. Bridge `vbl_mode`/single UART owner already queues an absolute
  MODE request; actual central stationary/fault gates decide. Queued20ms and
  response120ms limits stay unchanged. `vbl_init` starts a HAND cache, which alone
  is not authoritative after an independent Bridge reboot.
- Each ordinary Hand release STOP can change the central session. Therefore a
  click tracker that resets on EVERY session change may never reach three clicks;
  treating that changed session as an actual mode ACK is also wrong.

## Recommended minimal interaction

1. Operator performs the existing PC `/pause`, confirms STOPPED/output-off and
   current settled state. Keep it paused for a HAND selection; no pending Voice
   confirmation may survive this procedure.
2. Remain in fresh calibrated Neutral. Make three short presses/releases. One or
   two do not switch mode. Existing press/hold/dead-man behavior continues; every
   release of an established dead-man hold retains immediate STOP. No movement direction may occur
   anywhere in the qualified series.
3. After the third **qualified release**, generate one control request. Hand
   shows REQUESTED, not a new selected mode. Bridge first obtains fresh actual
   central context using an existing nonmoving STOP/result round trip, then sends
   ONE absolute HAND↔VOICE MODE request. Central off/stationary/fault admission
   remains final; ACTIVE/coasting/refused requests are not retried after settling.
4. Only a matching actual MODE_RESULT is reported as ACKNOWLEDGED. On selected
   HAND, old hold/intent is discarded: fresh HIGH qualification, Neutral/new press
   and direction are required. On selected VOICE, operator observes the actual
   ACK then `/resume`; new speech and explicit confirmation are required.
5. Fault, OFF/unknown selection, lost result or competing transaction gives
   REFUSED/UNKNOWN. No automatic mode assumption, restart, reset, K0 or new toggle.
   F-01 recovery remains its separate explicit HAND/K0 workflow; Triple Click is
   not a fault-clear or recovery gesture in the initial design.

This removes Bridge-console **selection input**, not PC pause/resume coordination.
Frozen V3 pending speech has no mode subscription and no device connection. Hand/
Bridge cannot prove it was canceled. An automatic replacement would need a separate
PC notification/audio-boundary feature/checkpoint. Do not claim that guarantee
from a new RF gesture alone.

## Candidate gesture timing — not measured acceptance

| Parameter | Initial candidate | Relation to existing sampling |
|---|---|---|
| Button debounce | Retain20ms | No change to mb_poll or immediate release |
| Short press |60–250ms from first qualified raw LOW onset to first HIGH | At least3 debounce intervals; debounce-confirmed press required |
| Inter-click gap |80–350ms from prior HIGH to next LOW | Stable HIGH≥20ms before next press;80ms gives margin |
| Entire three-click series |≤1500ms first LOW→third HIGH | Bounds3×250+2×350=1450ms plus release qualification |
| Third release qualification | HIGH stable20ms | STOP was already emitted at first HIGH; only mode recognition waits |
| Post-release fresh-control assembly |≤200ms candidate owner budget | Await a genuine current challenge + strictly newer Neutral acquisition; it does not extend RF TTL/sample age |
| Whole new control transaction |≤500ms candidate UI budget | Existing per-UART queue20ms/reply120ms gates remain shorter; no source/authority deadline extension |

Use the actual monotonic wrapping ms clock. Record raw LOW onset separately from
mb_poll's debounced pressed event; do not redefine existing dead-man duration.
Reset the click candidate on non-Neutral, ambiguous/invalid/old sample, source/link
loss, a long press, excessive gap, clock reversal or Bridge boot change. Any
movement-related press sets a sticky disqualifier for that series even if Neutral
returns before release. A long ordinary hold remains ordinary dead-man operation.
Do not hold up existing movement while waiting to decide whether it is a click.

Ordinary STOP-induced session changes may be followed while Neutral/released and
link fresh; do not reuse an old challenge for the final request. The gesture means
“toggle the actual mode at this fresh post-third-release transaction”, not a mode
latched at the first click. A concurrent console/PC mode-control transaction cancels
or rejects the request; it must not queue a second mode operation.

## Smallest transport/control extension

**Paired Hand+Bridge and shared RF schema changes are required.** RF4 currently has
no suitable mode message or actual-mode acknowledgement. Do not overload STOP or
ordinary REPORT as a movement-capable toggle. Initial proposal adds distinct
MODE_REQUEST/MODE_RESULT control types using the same bounded46-byte framing;
recommend a separately versioned paired RF5 extension (proposed control types4/5),
retaining the RF4 framing/freshness/STOP contract. Both ends change together; old
RF4 artifacts remain restorable. Do not silently reinterpret reserved fields or
deploy a mixed pair. Final wire layout/version still needs design approval.

Required request semantics: paired sender/MAC and Hand boot, current Bridge boot,
monotonic per-Hand-boot gesture ID, genuine recent challenge/current central epoch,
post-challenge valid **released Neutral** acquisition. Validate final age/sequence
before side effects. Mode-control qualification is separate from the Hand motion
release/lease gate, because ordinary reports are intentionally filtered in VOICE.
It grants no motion credit and never refreshes the motion source cache. Reuse
RF4 CRC, pairing, freshness history and single TX ownership; do not create an
extra periodic publisher, blocking send or callback owner.

Bridge control ledger: key by Hand boot + gesture ID, survive ordinary STOP/MODE
session rotations, reject retired boots and old/out-of-order IDs. Consume a new
ID BEFORE enqueueing any operation. Cache its target and terminal outcome. A
repeated packet returns that cached outcome; it must never recompute “opposite”
from the now-changed mode or enqueue another MODE. Counter exhaustion requires
explicit recovery; no wrapping into reused IDs. Bridge reboot cancels in-flight
requests; Hand drops the series on the new Bridge boot/challenge binding.

To avoid a new STM32 wire opcode or guessing Bridge's initial mode, use the
existing safe STOP RPC to establish actual selected mode/state/epoch first.
Correlate its ICR_RESULT by owned sequence/identity, require actual fault-free
output-off state, then wait for genuine post-result STATUS for the new current
session/beacon. Map HAND→VOICE or VOICE→HAND once; OFF/unknown is refused. Queue
one existing vbl_mode absolute request. STM32 still performs the actual stationary
check. This extra STOP is restrictive and must not be hidden in counters or
attributed to a user spoken/dead-man STOP. No fabricated UDP client/session or
synthesized central ACK is needed; add a small internal control request/result
adapter to the existing serial owner. If the initial STOP/result cannot be obtained
within existing bounds, report UNKNOWN and do not issue MODE.

Any STOP/fault/source/boot/console-mode conflict retires pending control work;
ordinary STOP priority and UART command admission remain unchanged. An ACK must
match the same pending gesture and Bridge boot and originate from the actual
central MODE_RESULT; it is not permission. Result carries gesture ID, actual
selected mode, outcome, central epoch and control request sequence. It is never
used as fresh Hand sensor acquisition or as a Voice authorization token.

No automatic retransmission is needed initially. Lost result = UNKNOWN; never
allocate a new ID and toggle again to “repair” it. An explicit subsequent status
reconciliation may retransmit the SAME ID to retrieve the cached outcome without
another MODE; otherwise use the existing console to reconcile. Hand must not
claim a confirmed mode until reconciliation. This fallback and its user indication
must be settled in review, not replaced by an automatic double toggle.

## Affected scope, kept separate from F-01

| Component | Proposed scope |
|---|---|
| ESP32 Hand `main/app_icr.c` | Small nonblocking gesture observer fed by existing raw/debounced button + fresh Neutral; control ledger/request and actual ACK indication. Never replace dead-man processing |
| Hand gesture/control input | Reuse existing calibrated Neutral/transition freshness; no classifier/VAD/tuning changes |
| Shared `common/icr/hand_rf.{h,c}` | Explicit mode-control schema/version, CRC/freshness/dedup validation; ordinary motion/STOP bytes and trust contract preserved or explicitly versioned |
| ESP32 Bridge `main/app_b_lite.c`, `voice_b_lite.{h,c}` | Separate bounded mode-control ledger and STOP/context→absolute-MODE adapter under current serial/TX owner; pairing and result correlation; no movement queue |
| STM32 | No new runtime or UART opcode required by recommended STOP/result + existing absolute MODE path; F-01 is reviewed independently. Central remains authoritative |
| Voice PC V3 | No code change in initial feature; coordinated /pause/actual ACK//resume required. Automatic cancellation/notification is a later separate scope |
| User feedback | Actual outcome in existing Hand diagnostic USB/Bridge logs; a wearable LED indication requires a verified existing pin/LED allocation. Do not invent a GPIO. Decide the visible mode/UNKNOWN indication before hardware implementation |

## Focused regression and later hardware gates

- Three qualifying Neutral clicks vs1/2, long hold, bounce/noise, boundary timing,
  timeout/wrap/regression, non-Neutral/transition/stale data on EACH press/gap/release.
- STOP emitted on first HIGH of every click, no waiting for click timeout; all four
  ordinary held movements, Neutral STOP, release and existing20ms press behavior
  unchanged. Motion-related sequences never toggle, including transient return
  to Neutral and rapid source/session changes.
- Natural STOP epoch changes do not make recognition impossible; fresh final
  challenge is required. Boot/peer change cancels; no stale acquisition is renewed.
- Duplicate/delayed/replayed request/result, lost ACK, restart, exhausted counters,
  concurrent serial mode/Voice ARM, STOP preemption, current mode unknown/OFF/FAULT.
  Exactly one central selection per accepted gesture ID, never a second toggle.
- Actual nonstationary central rejection, fault latching, physical off/PI/stationary
  gates, no local Hand mode assumption and no automatic selection after settling.
- Old held Hand/Voice token/queued pending audio cannot start; coordinated PC
  /pause then actual mode ACK and fresh /resume/speech/confirmation remain required.
- Native normal/sanitizer and full mocked operator scripts first. Only then seek
  separate paired Hand/Bridge build/deployment approval and bounded VM-OFF button/
  actual-MODE-result checks; any required powered mode-safety test is separately
  approved. Do not repeat accepted direction rehearsals to show a cleaner verdict.

Review decisions: RF version/layout; actual mode/UNKNOWN indication hardware;
manual lost-result reconciliation; confirm the required PC pause/resume interaction.
No Triple Click implementation, protocol assignment, build or execution is approved
or performed by this design review.
