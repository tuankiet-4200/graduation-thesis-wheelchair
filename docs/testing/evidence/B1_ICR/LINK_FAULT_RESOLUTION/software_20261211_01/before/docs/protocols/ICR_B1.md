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
publishes every20ms; disabled states also carry live Hand samples. STM32 accepts
only exact current tuple, increasing sequence and beacon age <=120ms, sample
age <=40ms. Thus sample age at admission is conservatively <=160ms: sampling
precedes publication by <=40ms and publication follows generation of the echoed
beacon. This does not rely on synchronized clocks or reception time to legalize
queued data. Deadline is min(last accepted receive+200ms, echoed beacon+160ms).
At expiry, the source sample is at most200ms old under this contract.
Duplicate, out-of-order, invalid, old-session and stale packets never renew it.
Sequence UINT32_MAX is terminal: Hand requests STOP/session renewal; no wrap.

Bridge forwards original sequence/intent/beacon/sample-age, no fabricated state.
Local RF event residence <=20ms, UART RX byte residence <=20ms, pending movement
residence <=20ms. One pending command, sticky STOP slot and latest STATUS slot;
all FIFO callbacks bounded (8 events); transport loss latches fault. In-flight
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
movement ends the intent. Invalid/stale gesture and release request STOP.

FAULT: timeout/transport loss safe-off, renew session, preserve reason. K0/PE4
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
