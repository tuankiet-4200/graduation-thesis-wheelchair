# M9.2 Voice adapter contract — 13 December 2026

**Current14December implementation:** the approved Voice session publisher UDPv2
section at the end supersedes both earlier proof-chain contracts. Software/host/
Bridge build PASS; new candidate NOT FLASHED. Exact STM32/Hand retained.
[Current closeout and bounds](../testing/B_LITE_M9_2_VOICE_SESSION_CLOSEOUT.md).

## Approved14December KEEP correction

Only ACTIVE KEEP may pipeline on UDP. Bridge keeps four actually emitted RESULT
proofs, scoped to bound peer/PC session/connection/central epoch/active ID. It
forwards the selected original session/beacon unchanged; no STATUS restamping.
Proof age at Bridge is conservatively bounded from the originating UART send
(≤120ms), never from reply emission. STM32 checks remain authoritative/unchanged.
START remains exclusive and exact-token, never replayed. UART has one in-flight
request and one queued request (original20ms residence/120ms wait). Reply ring
capacity4; overflow/timeout revokes and queues priority STOP. STOP/mode/reset
discards pending replies, queued KEEP and all proof history. A central epoch change
discards authority-bearing replies/queued KEEP and latches terminal-only state:
issued identity may only query retained outcome after restrictive STOP, never renew.
An already-sent KEEP may wait only for a terminal RESULT; a late CONTINUING is
discarded/reset. An expired issued proof similarly forces STOP before terminal query.
Terminal RESULT clears authority before emitting its correlated terminal reply.
If context retirement races a terminal query/ACK, timeout remains uncertainty;
there is no retry or locally fabricated terminal acknowledgment.

PC uses one owner/event loop: KEEP50ms send cadence independent of ACK receipt,
maximum4 in-flight, original150ms per-request timeout. Only actually received
proof may be echoed; its conservative age bound starts at that RPC's send time
(≤120ms). ACK request/session/active/central epoch must match. Late/duplicate ACKs
never overwrite newer proof; a terminal or uncertainty latches cancellation and
requires a fresh explicitly confirmed session for any later START. No catch-up
burst, automatic retransmit/START replay or freshness extension. Arbitrary spikes
beyond available proof budget still stop safely. No wire/JSON layout change.

The single-token/single-UDP-flight wording below is historical for the original
13December adapter; unchanged UART/deadline/source-arbitration requirements apply.

Authorized software-only extension of wire3. Hand COMMAND/STOP/STATUS bytes,
version3, 46-byte layout, CRC/COBS, RF channel6 and all deadlines stay unchanged.
New types are UART-only; never relay them over ESP-NOW. Legacy wire2 is unchanged.

| Type | Source | Explicit field interpretation |
|---|---|---|
| MODE6 | BRIDGE | command=OFF0/HAND1/VOICE4; seq=USB operator request; session/beacon=current STATUS; bridge=boot ID; other fields0 |
| VOICE_REQUEST7 | VOICE | flags=OPEN0/START1/KEEP2/STOP3/CLOSE4; hand=adapter connection ID; seq=PC request; intent=active START request (START uses seq); command=1..4 only START/KEEP; session/beacon=echoed proof; bridge=boot ID; age/state0 |
| RESULT8 | STM32 | flags=REJECTED0/AUTHORIZED1/ACCEPTED2/CONTINUING3/STOPPED4/CLOSED5/COMPLETED6/LIMIT7/REVOKED8/FAULT9/MODE_SELECTED10; seq=request; intent=correlated active START; hand=adapter connection ID (0 for MODE); command=actual selected mode; state=runtime state; session/beacon=current central context; bridge=boot ID; age0 |

STM32 validates selection and stationary backend before OPEN/START or a mode
selection. A valid mode request first revokes and inhibits, even when stationary
qualification rejects selection. It never clears a fault. Default boot HAND.
Only selected-source reports update authority/liveness. HAND STOP and valid UDP
VOICE STOP inhibit regardless of selection/session/sequence. Integrity/capacity/
driver faults remain global. An unavailable nonselected RF peer cannot refresh
or revoke Voice merely through MAC transmission availability; real RF integrity
faults remain global. Hand release/Neutral/new press is unchanged.

OPEN provides explicit quiescent Voice readiness; it does not start. START must
follow consumed PC confirmation; KEEP only refreshes its existing active ID and
command, never creates/restarts Motion. STOP/CLOSE/mode/reboot/timeout retire it.
A terminal KEEP can report the retained result for that active ID across central
session retirement, but cannot renew authority. COMPLETED means backend turn
completion; LIMIT means retained4s bound; REVOKED/FAULT are distinct terminal
outcomes. ACK ACCEPTED means STM32 accepted the intent, not physical motor motion.

UDP JSON request schema V5.1 is reused with kind=B_LITE_DEVICE replies. Bridge
binds PC session+peer and requires increasing request IDs. Only one UART request
may be outstanding; STOP supersedes it. Replies that imply authority or STOPPED
come only from a matching RESULT, never UDP receipt or STATUS inference. Lost
UART/UDP ACK is uncertain: no retry/replay. Pending residence≤20ms; response
wait≤120ms; both failures revoke through restrictive STOP, no fabricated ACK.

32-hex token is central session64 + central beacon32 + reply request32. Bridge
matches the exact token it issued and forwards that original session/beacon on
START/KEEP. It never replaces the proof with newer cached STATUS. Only a newly
received validated PC request creates one source frame; no periodic cached
COMMAND publisher. Admission120ms, expiry160ms, receive200ms, sample40ms,
queue20ms remain. PC device KEEP50ms (mock remains100ms) is scheduled from send time without RTT
addition or catch-up bursts. Two100ms intervals exceed the160ms deadline when
echoing the prior reply proof;50ms leaves a bounded transport budget. Late packets fail closed; fake500ms lease is unused.

Networking uses the existing rl_init Wi-Fi owner in AP+STA mode, with a fixed
channel6 SoftAP `wheelchair-b-lite` (192.168.4.1/24, UDP8765). The STA interface
remains the existing ESP-NOW identity; it never associates/roams. This avoids
external AP channel mismatch and requires no Hand change. Initial isolated bench
AP is open, like the existing unencrypted ESP-NOW transport; it provides no
sender authentication. Mode selection is only USB console `mode hand|off|voice`.
No speech/UDP mode selection. Credentials are not committed.

Forward/backward remain capped4s, turns reuse existing90-degree Motion target;
no auto-START loop. Active spoken STOP listening, physical90-degree accuracy and
continuous operation beyond4s are not accepted by this software integration.

## Approved14December Voice session publisher (UDP v2)

Replaces the PC end-to-end proof chain, not wire3/Hand/STM32 guards. V1 device
motion fails closed (V1 STOP remains restrictive). MOCK_ONLY V1 is unchanged.
Requests use `v:2`, `ARM` instead of OPEN; START/KEEP add integer `elapsed`0..5000
milliseconds from PC receipt of ARM nonce. Token is now Bridge boot64+connection64
nonce, single-use for START, then only active-session identity. Peer/UUID/active/
strict request sequence remain bound. ARM reply requires actual central AUTHORIZED;
START reply requires actual central ACCEPTED. ARM TTL500ms starts before emission;
periodic nonmoving OPEN keeps READY alive only in that window. No automatic START.

Bridge generation lower bound = ARM_issue_B + floor(PC_elapsed/1.01) -2ms. Requires
cooperative monotonic clock rate ratio <=1.01 over the <=5s relative epoch; this is
an explicit clock-model assumption, not a measured oscillator specification.
Reject future/regressing/out-of-window elapsed and any old nonce/sequence. Bridge
uint32 tick rollover uses bounded modular differences; PC uses relative monotonic
elapsed, never wraps a timestamp/counter to renew authority. Source deadline is
lower_bound+300ms, not receive_time+300ms. Expiry invalidates before UART take.

One latest source cache, one exclusive transaction and one latest feedback slot;
no per-KEEP awaiting queue. Publisher50ms uses genuine STATUS session/beacon for
wire3 OPEN/KEEP; wire sequence/active IDs belong to Bridge, with explicit PC mapping.
Every publication rechecks source validity. Central UART admission120/expiry160/
RX200, Motion/Monitor/output gates and4s request bound are unchanged. STOP/expiry/
mode/reset/central revocation clears cache/nonce before restrictive STOP. One
terminal-only query may read actual retained outcome, never renew. Lost result
cannot restart a canceled intent. Central hard faults never auto-clear.

V2 replies keep the V1 base fields plus `epoch`(16hex), `elapsed`(Bridge ms since
nonce issue), `report`(actual central RESULT/STATUS tick). CONTINUING/CENTRAL_STATUS
means observed running in the accepted context, not a per-heartbeat ACK. Only new
advancing central reports generate health feedback; age uses observation time,
never delayed emission time. PC rejects old context/report or expired feedback;
feedback age upper bound uses ARM RPC send + floor(Bridge_elapsed/1.01)-2ms,
max300ms. PC stops generation after148ms feedback silence (conservative guard for
nominal150ms under <=1% relative clock drift); no catch-up burst or motion replay.

460ms =300 source+160 UART is a logical nominal bound from last genuine PC source
generation;610ms additionally includes nominal150 feedback-silence budget from
last valid receipt if STOP is lost. STM32 safety execution latency and oscillator
rate assumptions must be included in the verification receipt. No claim of
measured physical stopping latency or guarantee for CPU halt/clock outside model.
At nominal equal rates with20ms STM32 service allowance, envelopes480/630ms;
converting the UART160+service20 under1% relative timer ratio gives181.8 Bridge-ms,
so conservative ceilings482/632 Bridge-ms. No absolute clock accuracy measured.
The terminal query deliberately uses session0, invalid for renewal even at clock
rollover; it only reads retained outcome after a restrictive stop/retirement.
