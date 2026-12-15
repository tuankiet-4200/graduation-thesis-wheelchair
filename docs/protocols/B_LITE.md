**15December RF4 HAND closeout supersedes earlier pending-deployment advice.**
Hand772608/Bridge811344/STM32 Option C38092 deployment identity PASS; retain exact
firmware. Physical functionality observed; instrumented motor acceptance incomplete;
communication reliability limited. Baseline/rehearsal/passive admission failures
remain failures; no V1 rollback, HAND optimization or automatic hardware operation.
[RF4 checkpoint/restore](../testing/DEMO_HAND_RF4_CHECKPOINT.md), [HAND evidence closeout](../testing/B_LITE_HAND_RF4_WORKSTREAM_CLOSEOUT.md).
Current PC Voice runtime/microphone/VAD changes are outside this HAND checkpoint.

**15December current HAND RF link is RF4; UART remains wire3.**
[Selected two-stage HAND freshness contract](B_LITE_HAND_RF4.md) supersedes the
Hand echoed-central-beacon round-trip below. RF4 is paired Hand+Bridge only,
challenge120ms/post-sample/session/seq/CRC, Bridge RF validation and genuine central
proof per new report; no cached KEEP or callback authority. STM Option C38092,
UART guards, motion/gesture/fault gates and Voice UDPv2 unchanged. Corrected
software/host/target builds PASS, NOT FLASHED or hardware-accepted. All earlier
wire3 RF artifacts/evidence/V1 retained. New deployment needs separate approval.

**14December approved optional HAND Interactive V2 semantics:**
[paired state/intent contract](B_LITE_HAND_INTERACTIVE_V2.md). Same wire3/schema;
Hand+STM32 explicitly opt in, Bridge image/UDPv2 unchanged. Ordinary Neutral is
restrictive intent retirement with retained qualified control; safety STOP/loss/
expiry still globally revoke. Candidate software/build PASS, hardware pending.

# B-Lite wire3 — approved simplification,12/12/2026

**Voice14December:** PC UDPv2 ARM/bounded source session and Bridge publisher is
now the current Voice path. Hand/wire3/STM32 firmware remain unchanged; trust and
PC freshness policy are explicitly different from the original proof chain.
See [Voice session contract](B_LITE_VOICE.md#approved14december-voice-session-publisher-udp-v2)
and [software closeout](../testing/B_LITE_M9_2_VOICE_SESSION_CLOSEOUT.md).
Earlier HAND-only/Voice-not-integrated statements below are historical.

**M9.2 software extension13December:** exclusive HAND/OFF/VOICE and UART-only
mode/request/result are now implemented/host-tested/target-built. Hand wire3
bytes/artifact and all safety limits are retained; new Bridge/STM32 hardware
acceptance is pending. [Current contract/closeout](B_LITE_VOICE.md).
The first-candidate HAND-only statements below describe the retained M9.1 baseline.


Same46-byte little-endian layout, CRC16 over0..43 and UART49-byte COBS envelope
as [ICR wire2](ICR_B1.md). Byte0 is **3** for B-Lite,2 for retained legacy ICR.
Different versions fail validation; do not mix firmware. No changed GPIO,1152008N1,
RF channel6, sample40ms/queue20ms/partial10ms, beacon admission120ms/expiry160ms,
receive200ms, source20ms or STATUS40ms limits.

STM32 owns the one64-bit random boot/session token. It changes on safety revocation,
peer reboot and successful K0, not on HELLO or first identity binding. Hand includes
its boot ID and monotonically increasing sequence within that token. Bridge stamps
its own boot ID when forwarding; it never changes Hand's beacon/sample age/intent.
STM32 rejects old token, stale beacon, duplicate/out-of-order sequence and unsupported
source. On a changed established peer ID, revoke/renew first and require a new
current-token report. Cached old-peer commands cannot rebind/restart. Finite random
ID collision risk is retained; this is not cryptographic anti-replay protection.

Hand publishes COMMAND every20ms, including INVALID/released/Neutral, with zero
token/beacon before receiving a clock. Such initial frames show communication but
cannot prove freshness or authorize movement. It never waits for matching Hand-ID
echo or STM32 motor permission/FAULT clear to publish. Valid STATUS with nonzero
token and gateway boot ID supplies clock/reboot context. Bridge forwards STATUS
independent of binding or local motor permission; it attaches its boot ID for RF.
All admission deadlines are checked centrally using the unchanged echoed beacon,
not receive time alone. INVALID can prove publisher liveness but cannot qualify
release, clear a fault or keep movement authorized.

Flags: VALID1, ENABLE2, PRESS/NOT_RELEASED4. With ENABLE, PRESS represents a locally
qualified new Dead-man intent. Without ENABLE it reports held or not-yet-debounced
release. STM32 qualifies READY only from fresh VALID/Neutral with flag4 clear.
It retains that qualification through press debounce/first-direction ambiguity;
the latest source_released bit separately gates K0. Boot/epoch/interruption invalidates
Hand's button qualification; physical release/Neutral/new press is mandatory.
INVALID before the first direction may retain a pending intent only while Hand
explicitly retains it. INVALID in RUNNING, release or Neutral after movement revokes.

Bridge is a one-entry latest-report gateway. Reject expired callback/queue entries;
discard pending input on STATUS token change or transport interruption. STOP is
sticky and cannot be overwritten by movement; fresh subsequent packets still need
STM32 token/freshness/sequence validation. No application rf_hold waits on peer
session. HELLO100ms and STATUS forwarding remain serviceable while unbound, with
UART HELLO continuing under local RF faults/suspension. Native RF ticket ownership,
50ms callback deadline, missing-callback lock and integrity faults are unchanged;
a truly unavailable radio cannot be made available by the gateway.

Recoverable COBS/length/CRC/partial errors discard the frame and revoke once per
unresolved incident. Original freshness deadlines remain unchanged: they bound
motion eligibility, including through session renewal, rather than requiring a
K0 latch for ordinary source loss. Repeated garbage or silence keeps authority
inhibited; it cannot churn tokens or manufacture fresh proof. A fresh current-token,
increasing-sequence, age/beacon-valid report restores communication automatically.
Released VALID Neutral then a new press is still required for motion; held ENABLE
cannot restart. An already-retired unused session is not retired again at expiry.

STM32 known PE/NE/FE/ORE errors are recoverable only after successful IRQ-masked
abort → SR/DR discard → queue/parser discard → checked receive re-arm. One failed
abort/re-arm hard-latches TRANSPORT and stops automatic repair retries; explicit
driver repair/reset is required. Receive initialization/re-arm failures, unknown/
DMA errors and ring overflow remain hard. A servicing gap or queued byte older
than20ms discards stale/partial input and safely revokes; no stale data is admitted.
Capacity, valid-CRC schema/version, internal integrity, unrecoverable driver and
LINK_FAULT remain hard. Bridge unclassified UART/queue/driver faults remain hard;
no speculative peripheral recovery was added there. Gateway soft errors emit safe STOP; its hard faults send
LINK_FAULT, block source commands and remain latched while diagnostic HELLO continues.
No existing hard fault auto-clears or downgrades. K0 needs fresh released VALID Neutral plus repaired transport
and existing stationary/backend prerequisites; then renews context, never STARTs.
Motor/encoder/PI/Monitor/startup440ms faults retain their existing hard recovery gates.
`comm_soft` counts recoverable incident entries, not every malformed byte; repeated
errors before fresh proof do not increment it again. `comm_resyncs` counts fresh
source restoration after a context hold (including STOP/K0); `comm_hard` counts new
TRANSPORT latch entries, now including non-parser paths. UART/parser counters retain
all observed errors; `parse_reason/ms` is latest parser history, not first-fault origin.

STOP remains independent of tuple/sequence and may have zero metadata. A STOP while
already stopped/unqualified is idempotent for token renewal; it still counts and
inhibits. A live/pending/qualified authority is revoked. Revoke preserves existing
deadline proof through the new token; STATUS/HELLO are never source-freshness proof.
Selected-source mode is exclusive; this first B-Lite candidate accepts HAND only.
Voice packets cannot authorize movement; existing PC/UDP code remains for later work.
