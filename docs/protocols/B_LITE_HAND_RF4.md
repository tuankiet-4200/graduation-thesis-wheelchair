# HAND RF4 — two-stage freshness (approved15/12/2026)

Selected final thesis HAND architecture; implementation/host evidence is separate
from future hardware acceptance. STM32 Option C38092 and UART wire3 stay exact.
Voice UDPv2/PC, V2 classifier/calibration/Neutral transitions and motion limits
stay unchanged. RF4 Hand+Bridge must be deployed as a pair, VM disconnected.

## Wire and trust

Allowlisted source/destination STA MAC and channel are validated by ESP-NOW RX.
RF4 packets are exactly46 bytes, little endian, CRC16-CCITT-FALSE via retained
`proto_crc16`, initial0xffff, over bytes0..43; CRC at44. Incompatible versions fail
schema validation; no automatic wire3 fallback.

| Offset | Size | Field |
|---:|---:|---|
|0|1|Version4|
|1|1|CHALLENGE1 / REPORT2 / STOP3|
|2|1|REPORT legacy VALID1/ENABLE2/PRESS4 plus SAMPLE8; otherwise0|
|3|1|REPORT command0..4; CHALLENGE non-authorizing binding marker0 (decoder permits0..3,3 inhibits); STOP0|
|4|8|Central session|
|12|8|Bridge boot identity|
|20|8|Hand boot identity;0 in challenge|
|28|4|Bridge challenge serial, nonzero, never wraps within boot|
|32|4|Hand report sequence, nonzero, strictly increasing per central session|
|36|4|REPORT motion intent; CHALLENGE genuine central STATUS beacon|
|40|2|REPORT acquired_ms minus challenge RX callback time; strictly>0|
|42|2|REPORT now minus acquired_ms, at most40ms|
|44|2|CRC|

Challenge40ms, four-entry history, TTL120ms at **Bridge issue time**, never arrival.
Repeated/reordered challenges do not update Hand receive time or context. Samples
must have been acquired strictly after challenge reception; same-ms ordering is
uncertain and rejected. Hand performs local sample/time checks; Bridge validates
their representation, challenge history/TTL, exact boot/session, report sequence,
sample flag/age and command fields. No cross-domain absolute clock subtraction.
Fresh calibrated transitional samples may carry restrictive PRESS without VALID;
they preserve source liveness, never directional permission. Invalid/stale sensor
data cannot authorize or renew a report. Existing cooperative, unencrypted peer
trust remains: CRC/MAC checks are not cryptographic sensor attestation.

Only a fresh released valid Neutral report opens the Bridge release gate. Genuine
source expiry, STOP, mode/session change, UART recovery or fault invalidates lease,
challenge history and pending motion. Held reports cannot reopen that gate.
Sequence/challenge exhaustion fails closed; no modulo sequence restart. New boot/
session requires normal released Neutral/fresh press and central authorization.
STOP from the allowlisted Hand with valid RF4 CRC/current Bridge boot is restrictive
even with old session/challenge: it never grants or renews motion.

For each newly validated Hand report, Bridge forwards at most one UART COMMAND.
No autonomous HAND publisher/KEEP exists. It attaches genuine cached STM32 STATUS
proof, requires local STATUS age<40ms, and rechecks RF lease/session/sequence at
the actual UART slot. Proof is copied **before** that final current-time check.
No queued command is restamped after a blocked API call. UART admission120ms,
proof expiry160ms, RX200ms, queue20ms and central final authority are unchanged.

Genuine STATUS session/boot/beacon binding metadata still reaches Hand in OFF/VOICE, so mode/session retirement
resets local holds as before. Bridge rejects all non-STOP Hand input outside HAND.
Voice source cache/publisher/UDP timestamps are not altered.

Challenge metadata is NOT a central motor-state/fault broadcast. Its marker is0;
only genuine session/Bridge boot/beacon are projected into the retained Hand
context shim. Actual STATUS, fault latches and UART proof validation remain at
STM32. This deliberately allows fresh released-Neutral reports during a latched
central FAULT so the existing manually operated K0 recovery gate remains usable.
It cannot clear a fault or authorize a command; central still denies motion in
FAULT and requires fresh normal authorization after recovery.

## Bounded RF publication

Runtime selects latest-state policy once before Wi-Fi init. No TX ticket/retained
command buffer/callback waiting state is used in that policy. Hand sends current
reports at20ms, Bridge challenges at40ms; STOP/restrictive transitions may preempt
one slot. No catch-up, packet retry or application TX queue. SDK5.4.1 `esp_now.h`
documents that caller data need not remain valid after `esp_now_send` returns.
The existing configured SDK TX-buffer limit is retained, not increased.

Delayed/missing/duplicate MAC callbacks only update aggregate diagnostics. They
are not associated with newer packets and do not refresh source age or grant
authority. Legacy send APIs are rejected while this policy is selected. SDK NO_MEM
drops this publication; the next fixed slot samples current state, not a retry of
the old command. Other API failures and RX capacity/schema/integrity faults retain
fail-closed handling. RX is a fixed8-event queue, consumed at most8 per iteration;
callbacks do not take RX queue slots. No logging from callbacks.

## Source-loss bound: derivation before candidate build

Let L be the physical time of the last valid permissive source sample, C the
challenge's issue time and V the final UART freshness-check time. Cooperative
Hand code enforces C <= sample acquisition <= L. The Bridge checks elapsed(V,C)
<120ms using its own monotonic clock, for every queued Hand command. Reusing a
challenge/new sequence does not move C. No report after L can create a later C.

Let P be the physical creation time of the genuine central proof attached to this
UART packet. The proof is already in the packet **before** the V check, hence
P <= V. No later parser/callback/API completion can replace that packet's proof.
STM32 rejects admission after beacon+120 and inhibits at beacon+160 (or earlier
RX200/fault/STOP). It cannot restart from an expired/replayed source/session.

Under the explicit timing model:

- Bridge and central clocks each run at least0.99 and at most1.01 real-ms/ms.
- Allow2ms quantization/order margin at the RF and central proof thresholds.
- Central service/inhibition latency is at most20 local-ms. This is a model
  assumption, **not measured STM32 WCET**; observed service max5ms is not a proof.

Even if every STOP is lost, output inhibition is bounded by:

`ceil((120+2)/0.99 + (160+2)/0.99 + 20/0.99) = 308 real-ms after L`.

Bridge scheduling does not add an unbounded authority extension: a delayed loop
checks actual time and rejects the expired lease. A stall after V leaves an old
immutable proof. Pending UART queue20ms and49-byte wire time(<5ms at115200 within
the stated clock margin) **consume the same proof lifetime**, rather than adding
another160ms. If their delay consumes admission120ms the packet is rejected.
STATUS age before attachment similarly shortens, never lengthens, the bound.

For a delivered lease-expiry STOP, a conservative healthy-path budget additionally
uses Bridge service20ms, UART pending20ms, wire5ms and central service20ms:
`ceil((120+2+20+20+5+20+2)/0.99) = 191ms`. This is conditional on those service/
UART assumptions;308ms is the lost-STOP fallback under the central timing model.
Neither figure is measured release-to-wheel-stop latency. Mechanical stopping,
CPU hangs beyond the model, electrical cutoff and full powered safety are not
certified here. Physical VM cutoff remains required. No physical PASS is inferred.

Stale/queued REPORTs are checked at consumption and again at UART submission;
old challenge history, duplicate source sequence, old epoch, cached command or a
callback cannot extend C/P. Genuine expiry closes the release gate even if RF
delivery subsequently recovers. Only new deliberate normal authorization permits
another motion. No automatic source-session renewal or START replay.
