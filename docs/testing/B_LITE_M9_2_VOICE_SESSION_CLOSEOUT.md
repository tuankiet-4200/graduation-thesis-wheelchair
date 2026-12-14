# M9.2 Voice session/publisher — software closeout,14/12/2026

**Latest hardware supersedes NOT FLASHED/next-trial below:** Bridge full readback
PASS, required source-loss gate scoped PASS, both wheels physically rotated per
operator. FORWARD18/explicit STOP preempted by Motor Monitor STARTUP_FAILURE at
440ms with transport still fresh. See the
[hardware fault review/proposal](B_LITE_M9_2_VOICE_SESSION_HARDWARE_REVIEW.md).
No repeat accepted gates/current powered trial; motor correction requires approval.
The remainder is the preserved software checkpoint, not new hardware acceptance.

**Implemented / Host-tested / Bridge-built PASS. New candidate NOT FLASHED;
hardware acceptance PENDING.** Operator approved replacing the old PC end-to-end
proof roundtrip. This is a new Voice-specific trust/freshness contract, not another
KEEP scheduling optimization. Hand/common/STM32 sources/config and exact artifacts
remain unchanged. No motor A tuning, board access, flash, commit/push.

[Deployment manifest](evidence/B_LITE/M9_2_VOICE/voice_session_20261214_01/final_manifest.json),
[tests](evidence/B_LITE/M9_2_VOICE/voice_session_20261214_01/tests.json),
[bounds proof/host observations](evidence/B_LITE/M9_2_VOICE/voice_session_20261214_01/bounds_final.json),
[Bridge build](evidence/B_LITE/M9_2_VOICE/voice_session_20261214_01/bridge/verification.json),
[one-session operator runbook](B_LITE_M9_2_VOICE_SESSION_RETEST_RUNBOOK.md).

## Contract and implementation

- **UDP Voice v2**, ARM/START/KEEP/STOP/CLOSE; old v1 device motion fails closed,
  v1 restrictive STOP remains available. MOCK_ONLY v1 unchanged. Hand wire3 and
  STM32 UART types/layout/codec unchanged. PC API Session/UDPClient/UDPSink stays;
  device keep/service now nonblocking, not a per-heartbeat RPC.
- ARM response only after actual STM32 AUTHORIZED. Nonce is Bridge boot64+
  monotonically allocated connection64, bound to peer/PC UUID/central epoch.
  ARM500ms starts before emission, renews only nonmoving central OPEN every50ms,
  never starts motion. Consumed once by START; nonce then identifies only that
  active intent. Explicit confirmation remains before ARM/START; START is never
  retried and ACCEPTED must be an actual matching STM32 RESULT. Running observation
  arriving before ACCEPTED cannot substitute for it.
- PC heartbeat50ms carries nonce/active/strict request sequence and relative
  generation elapsed0..5000ms from nonce receipt. Bridge generation lower bound
  `B0+floor(elapsed/1.01)-2ms`; validity ends at lower+300ms, not arrival+300ms.
  B0 precedes PC receipt, so one-way uncertainty shortens available age safely.
  Reject future/regressing/out-of-window timestamps. Duplicate/reordered heartbeat
  is discarded without age renewal or a negative ACK that would kill a valid
  one-way stream. Counter/timestamp wrap cannot create a new session.
- Requires cooperative monotonic clocks with pairwise relative rate≤1.01 over
  the bounded epoch. This is an explicit model assumption, not a measured clock
  specification and not fully inferable from a single nonce. Observable clock
  regression/future/window faults stop. Noncooperative/falsified timestamps and
  clocks outside the model do not get a claimed460/610ms guarantee. The existing
  unencrypted bench link is not sender authentication.
- Bridge owns wire sequence/active mapping, publishes every50ms from one latest
  source cache only while valid, with genuine latest STM32 STATUS session/beacon.
  No per-KEEP RESULT wait. One exclusive transaction, one reply and one latest
  feedback slot; no backlog. Expiry checked immediately before every UART take.
  Central still enforces admission120/source160/RX200, source selection, output
  gates, Motor Monitor/startup440ms and4s backend cap. No STM32 incompatibility
  was demonstrated in the full platform tests, so its firmware was not changed.
- STOP/expiry/mode/reset/central retirement/uncertainty invalidate cache/nonce first.
  Priority STOP supersedes all normal publication. A single retained-outcome query
  uses **session0**, which cannot renew an active central context even if STOP is
  lost and the central clock wraps near0. Terminal ACKs come from actual RESULT;
  lost results remain uncertainty. No automatic START/resumption after any barrier.
- Feedback is advancing actual central STATUS in the accepted context, or actual
  terminal RESULT. `CONTINUING/CENTRAL_STATUS` is an observation, not KEEP ACK.
  JSON epoch/elapsed/report prevent rollback; observation timestamp stays original
  even if emission is delayed. PC checks feedback age≤300ms conservatively from
  ARM RPC send, then uses148pc-ms silence guard (≤150bridge-ms under clock model).
  Recent correlation bounded8, RX budget16/poll, trace bounded256/in RAM until end.
  Close also invalidates unused ARM state. No active microphone listening change.

Bridge files: `voice_b_lite.c/.h`, `voice_udp_protocol.c/.h`, `app_b_lite.c`.
PC production in `/home/kietnt/Projects/graduation-thesis-voice`: new
`tools/voice/voice_control/device_session.py`, updated `udp_transport.py`,
`pc_protocol.py`, `__main__.py`. Actual installed source hashes are in tests and
manifest; files are not only under /tmp. Parser/ASR/core confirmation unchanged.

## Bounds: exact scope

Logical nominal-rate source-loss bound is **300+160=460ms from last genuine PC
source generation**, provided publisher never emits after source deadline and
STM32 guard executes. Conditional feedback-loss bound is **150+300+160=610ms from
last valid advancing feedback receipt if STOP is also lost**. This is not a bound
from an unknown physical RF failure instant; buffered expired feedback is rejected.

With a **20ms STM32 safety-service allowance**, equal-rate envelopes become
**480/630ms**. Converting STM32 ticks conservatively with a further pairwise1%
clock ratio gives `300+(160+20)*1.01=481.8`, and `150+300+181.8=631.8`:
**482/632 Bridge-clock ms** rounded up. PC guard148*1.01=149.48<150.
Bridge service delay does not grant more age: next UART take rechecks expiry,
and every genuine central beacon was minted before its publication. A paused
Bridge cannot make a newer post-expiry proof from cached source. Source packet
queued/delayed age and clock quantization are already included conservatively.

No measured absolute oscillator accuracy, electrical inhibit latency or physical
motor coast was obtained. These are conditional software/clock-domain envelopes,
not certified wall-clock/physical STOP guarantees. CPU halt or STM32 service beyond
20ms has no claimed bound here. Hand safety limits are not enlarged by these values.

## Validation

- **33 PC+Bridge+actual STM32 UART owner/Motion/Monitor/PI/output tests**, fake HAL/
  encoder/network only. ARM130.74ms/START56.49ms, delayed113ms feedback;18 heartbeat
  pulse, missing KEEP RESULT, PC disconnect, STOP loss, delayed/duplicate/replayed
  heartbeat, rollover, clock rate endpoints, lost ACCEPTED, mode/source exclusion,
  Bridge reset/pause, UART loss/blocked TX, late results/feedback and4s limit PASS.
- **8 native scenarios×2 profiles×normal/ASan/UBSan =32 executions** PASS.
  Covers ARM-only, active run, RESULT loss, wrap, source loss, UART loss, replay,
  future/overflow timestamp. All use production Bridge and actual STM32 UART/HAL
  integration seam, not a separate authority mock.
- **68 existing PC tests** PASS: core/confirmation, MOCK_ONLY v1 UDP and adapted
  device-profile/CLI tests. Lost KEEP RESULT now correctly permits continued
  publication while real central observations remain fresh. After terminal the
  pump sends nothing. CLI source-loss test omits heartbeat while still receiving
  observations, then reports actual terminal; it does not replay a query START.
- Existing backend13 cases/2764 checks normal+sanitizer, STM32 UART/output gates
  both profiles normal+sanitizer,35 Bridge recovery cases×2 and14 retained valid
  Hand wire frames byte-identical PASS. Historical end-to-end proof-chain tests
  remain retained as source/evidence, not normative for device v2.
- Legacy C v1 protocol5575 checks normal+ASan/UBSan and11 C-server/PC loopback
  interoperability tests PASS. No hardware socket or RF acceptance is implied.
- Twelve exported loss-bound fixtures (three PC clock ratios×two STM32 service
  periods×two loss directions) PASS. Max observed host inhibit299ms source loss /
  451ms conditional feedback loss in those cases; these are **host examples**,
  not worst physical measurements. Algebra/property checks cover2145 clock points
  and service0/1/20ms. Host wire completions model5ms for49-byte UART frames.

Development FAIL logs are retained. Initial fixture faults (old STATUS immediately
after MODE; simulated encoder movement before backend drive) were corrected in
host-only test plumbing, not in firmware or safety gates. Actual platform tests
identified no need to rebuild/change STM32. The single Bridge target build started
only after software gates passed; production source frozen since that point.

## Build and hardware next step

One Bridge configure/build, jobs1, ESP-IDF5.4.1/ESP32 PASS. App **806384 bytes**:
`c8ba16ba2745a44c7de726d1eb5151787fd882c229d00c41712599c8447872ba`.
SDK config SHAae8b76ed…0628b1 exactly matches the prior approved config. Existing
BT Kconfig visible-if warning only, no new C warning. Full artifact hashes stored.
Retained powered STM3235,556-byte SHA63774c70…cdd3, VM-OFF and Hand770,784-byte
SHAde743027…e62761 unchanged; no target build or flash of either peer.

Candidate not deployed. After separate operator deployment approval: Bridge-only
MAC/flash/full readback VM disconnected, one essential source-expiry gate for this
new contract in the same capture/session, then one secured unloaded powered pulse
if baseline/gate passes. Prepare all A/B/C instructions before Wi-Fi switch. No
old VM-OFF acceptance batch or diagnostic powered retry loop. Motor A startup /
MOTOR-STARTUP-01 stays separately OPEN/untuned; powered Voice/physical STOP/
cross-source STOP/microphone/full B2/ground acceptance remains pending.
