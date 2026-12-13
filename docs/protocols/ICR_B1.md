# ICR B1 — wire contract, 11/12/2026

Operator-approved implementation scope: independent version 2, HAND only,
output inhibited. Legacy v1 remains historical; no Grant per command.

Raw frame: exactly 46 bytes, explicit little-endian serialization (no packed
struct). UART `00 | COBS(raw) | 00` = 49 bytes maximum. ESP-NOW one raw frame.
CRC-16/IBM-3740 over bytes 0..43, CRC little-endian at44..45; existing primitive.

| Offset | Size | Field |
|---|---:|---|
|0|1|version =2|
|1|1|type HELLO=1, COMMAND_STATE=2, STOP=3, STATUS=4, LINK_FAULT=5|
|2|1|source HAND=1, BRIDGE=2, STM32=3; VOICE=4 rejected in B1|
|3|1|COMMAND flags VALID=1, ENABLE=2, PRESS_QUALIFIED=4; otherwise0|
|4|8|STM32 session token (nonzero random initial seed, increment on revocation)|
|12|8|Bridge boot identity (entropy-backed, nonzero)|
|20|8|Hand boot identity (entropy-backed, nonzero)|
|28|4|Hand sequence (strictly increasing, no wrap within session)|
|32|4|Hand intent (new Neutral press, increasing; STATUS carries fault reason)|
|36|4|STM32 STATUS send-time beacon echoed unchanged by Hand|
|40|2|source sample age at publication, max40ms|
|42|1|command STOP/Neutral=0, FORWARD=1, BACKWARD=2, LEFT=3, RIGHT=4|
|43|1|STATUS state IDLE=0, READY=1, RUNNING=2, FAULT=3; otherwise0|
|44|2|CRC|

Handshake: Bridge HELLO announces boot ID; STM32 binds it and publishes STATUS.
Hand HELLO echoes session/bridge and announces Hand ID; STM32 binds Hand and
renews session once. STATUS with matching Hand ID establishes the session. Repeat
HELLO is idempotent. Reset any board invalidates the tuple; STM32 boot seed comes
from existing hardware RNG. Missing entropy holds safe. Finite random identity
collision risk is retained, not a cryptographic anti-replay claim.

STATUS every40ms is a time beacon and diagnostic, never a command grant. Hand
publishes every20ms, including INVALID/AMBIGUOUS states. STM32 admits source
liveness only from exact current tuple, increasing sequence, valid schema/CRC,
and unchanged echoed beacon age<=120ms. VALID=1 additionally means an eligible
fresh gesture sample, age<=40ms. VALID=0 reports link/source-publisher liveness;
it cannot authorize movement, qualify release/Neutral, or clear a fault.

Source expiry remains min(last admitted receive+200ms, echoed beacon+160ms),
including admitted VALID=0 reports. Malformed/old-session/schema-invalid/duplicate/
out-of-order/stale-beacon messages cannot renew it. An arriving packet is checked
after expiry processing, so traffic cannot revive an already expired session.
Receive time alone never proves freshness: replaying a fixed old beacon eventually
fails admission/expiry even if sequence and arrival times advance.

Movement keeps the original sample-age proof: sampling precedes publication by
<=40ms and publication follows the echoed STM32 beacon. At admission its sample
age is conservatively<=160ms, and if movement persists to that beacon's160ms
expiry its sample is at most200ms old. A newer VALID=0 report revokes RUNNING
immediately and renews session; it cannot extend an older movement's authority.
A valid disabled report likewise revokes any active/pending intent as before.
Sequence UINT32_MAX is terminal: Hand requests STOP/session renewal; no wrap.

Bridge forwards original sequence/intent/beacon/sample-age, no fabricated state.
Local RF event residence <=20ms, UART RX byte residence <=20ms, pending movement
residence <=20ms. One pending command, sticky STOP slot and latest STATUS slot;
all FIFO callbacks bounded (8 events); transport integrity loss latches fault. In-flight
frame cannot be recalled; a following STOP and session revocation fence it.
Bounded delay assumptions (radio/driver scheduling) still require hardware
measurement. Age beyond beacon bound fails closed even with hidden link delay.
At50Hz UART command load <=2450B/s (21.3% of11520B/s), STATUS25Hz <=1225B/s per
opposite full-duplex direction; HELLO startup adds bounded100ms cadence.

Valid STOP from allowlisted ingress is processed before session/sequence checks.
No latest-value overwrite of pending STOP. It clears movement, rotates session,
clears release qualification and old intent. Periodic old intent cannot resume.
Released fresh Neutral in the new session followed by a new physically qualified
Neutral press is required. Neutral before first direction waits; Neutral after
movement ends the intent. A qualified Neutral press may also wait through fresh,
calibrated AMBIGUOUS (dwell/border) while never moved and still held. Such reports
carry VALID=0 and no ENABLE/PRESS: no motion authority exists to resume. The same
pending intent token can request its first direction only on a new eligible fresh
sample. Invalid sensor/calibration/mapping, stale acquisition, release, session
change, fault or RF interruption revoke even that pending intent. After a first
direction was requested, any INVALID/AMBIGUOUS requests STOP/revocation; returning
to valid gesture while held cannot resume. Ordinary idle ambiguity removes
Neutral/release qualification but fresh invalid reports keep the link alive;
it does not itself latch a communication fault requiring K0.

ICR RF fault policy (11/12/2026): a timely individual MAC failure is counted;
only subsequent newly sampled command states are published, never a retransmitted
cached movement. MAC success is not application receipt or STM32 execution.
The50ms callback detector remains enabled. A missing/late callback or send API
error suspends the one TX slot without releasing its ticket, owner, buffer or
callback-waiting state; RX/STOP can still be serviced. No new send is allowed until
the original matching queued completion is validated. A late completion retires
that original slot, not a newer one. The suspension counter remains observable
even if detection and recovery occur within one owner loop.

Bridge TX suspension discards pending movement, submits sticky STOP over UART,
and rejects further Hand movement/HELLO until that STOP has been submitted,
local UART TX has completed, a fresh STM32 STATUS shows a different session, and
RF TX is no longer suspended. Hand suspension revokes intent and button
qualification, requests STOP before its next publication unless a new session
already revoked it, and never rearms from held input. If Hand TX cannot send STOP,
STM32's unchanged beacon/source watchdog stops authorization. Recovery still
requires released Neutral followed by a new Hand press. STOP is always admitted
through the Bridge hold. No timer/callback acknowledgement renews source freshness.

A permanently absent callback leaves TX suspended until a separately authorized
board restart. API errors use this conservative rule too; SDK5.4.1 provides no
callback-quiescence guarantee used here for in-place restart. No automatic
unregister/deinit/reinit or ticket reuse is attempted. Unexpected/duplicate
callbacks, wrong owner/ticket/peer, FIFO loss, malformed allowlisted lengths/Bridge RF schema and
ticket exhaustion remain hard transport faults. Native ESP-NOW callbacks have
MAC/status, no transaction ID: attribution relies on one outstanding send and the
SDK's normal one-completion-per-send lifecycle. An arbitrary SDK duplicate after
another send starts cannot be distinguished from that send's callback; no claim
of such fault tolerance is made.

FAULT: actual source timeout/transport integrity loss safe-off, renew session, preserve reason. K0/PE4
requires released boot qualification and20ms press debounce; clear only after
transport repaired and fresh disabled Neutral in current session. Recovery clears
fault but also renews session; it never starts movement. B1 has no VOICE selection;
mode API revokes on every actual change, unsupported source stays IDLE.

Single owner consumes packets and runs safety. ISRs only timestamp/queue bytes;
critical sections copy one entry or latch errors. UART processing64 bytes per
loop, safety between bytes/frames and before logical sink publication. STM32
transport errors abort/rearm RX in main, fault remains latched. No global RX-clean
barrier, Atomic Closure or Work Budget. PWM never started; PD2 driven LOW.
B1 does not exercise M7/M8 adapters or synthesize obstacle CLEAR.

## Approved B2 STM32 isolated-frame policy C (software candidate)

Wire v2 and all10/20/40/120/160/200ms limits are unchanged. The approved implementation
is documented in [policy closeout](../testing/B2_ICR_COMM_POLICY_SOFTWARE_CLOSEOUT.md).
STM32 classifies bounded COBS/length/CRC/partial-frame rejection separately from
capacity/internal/valid-CRC schema failures. One recoverable frame causes immediate
output inhibit, intent revocation and one session renewal; no frame contents are
admitted. Source resynchronization is separate from motion requalification.
The pre-error last_rx/beacon deadlines remain enforced across STOP/HELLO/session
changes until new valid source proof. With no prior proof, resync is bounded by200ms.
A second error before resync and all hard classes still latch; old faults never
clear/downgrade. Fresh current-session reports (including INVALID) can resync link,
never restart motion. Release/VALID Neutral/new press remains mandatory. RF and
Bridge's hard-error policy are unchanged; historical B1 binaries/evidence retain
their original behavior. Candidate is not hardware-verified by this document.
