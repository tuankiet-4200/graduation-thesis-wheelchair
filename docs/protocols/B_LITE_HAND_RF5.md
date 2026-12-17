# B-Lite RF5 Triple Click control extension

17December2026 · SOFTWARE-VERIFIED / PENDING HARDWARE VERIFICATION.
The explicit checkpoint/build approval does not approve deployment. RF4 artifacts
remain the deployed identity. This records the implemented schema, not a new wire
change. See [software closeout](../testing/M10_TRIPLE_CLICK_SOFTWARE_CLOSEOUT.md).

Paired Hand/Bridge opt in with `ICR_TRIPLE_CLICK=ON` and HAND V2. Default OFF retains
RF4 schema. Opt-in uses **RF5**, same46-byte framing/CRC and existing peer/MAC gate.
RF4↔RF5 mixed deployment is incompatible and must not be attempted.

| Field | MODE_REQUEST type4 | MODE_RESULT type5 |
|---|---|---|
| session/bridge/hand | Current genuine challenge epoch/Bridge boot/Hand boot | Actual result epoch when available, same Bridge/Hand boot |
| challenge | Genuine unexpired history entry | Echoed control challenge, not new motion proof |
| seq | Monotonic per-Hand-boot gesture ID; never MAX/wrap | Echoed gesture ID |
| intent | Attempt number, initially1 | Echoed attempt |
| command |0 TOGGLE,1 QUERY | Actual selected mode0/1/4; unknown outcome does not assert it |
| flags | SAMPLE + VALID, with no pressed/enable movement bits |1 CONFIRMED,2 REFUSED,3 UNKNOWN,4 reserved PENDING,5 STATUS |
| after/age | Strict post-challenge acquisition, existing120ms TTL/40ms age | Both zero |

`hand_mode.{h,c}` owns Hand correlation/freshness, not the RF motion lease.
`hand_mode_bridge.{h,c}` consumes IDs **before** side effects; duplicate returns the
cached outcome, older ID/attempt/retired Hand boot is rejected. Four retired boots
are retained without recycling; overflow exhausts control rather than reopening
old IDs. Bridge restart cancels in-flight work; after earlier mode work a new manual
query is required. Ordinary Hand boot recovery before any mode work is unchanged.

Bridge requires fresh fault-free/off STATUS and an idle/unbound Voice RPC owner.
It uses one internal **existing Voice STOP RPC** to obtain actual central selected
mode; it never guesses from the RF binding IDLE marker or Bridge's initial HAND
cache. It then waits for genuine current STATUS in that new STOP epoch and queues
one absolute existing MODE(HAND↔VOICE). OFF/FAULT/active/unavailable/competing state
fails closed. STM32 performs existing physical off/stationary/fault admission;
nonstationary MODE remains restrictive but refused. No new STM32 opcode or Triple
Click STM32 edit. F-01 recovery-only entry is never used by this gesture.

The same UART owner and existing40ms RF downlink slot send the result. There is
no second callback owner/publisher or fabricated UDP peer/session. Internal STOP
responses never become replies to a zero/fictional UDP peer. While mode work is
pending, UDP movement is refused with MODE_PENDING; UDP STOP remains priority.
Hand STOP, UART/Bridge fault, console mode conflict, new epoch/fault during the
transaction, lost owned RPC or unchanged existing reply/queue deadline cancels it.
A delayed actual MODE may have happened despite lost ACK: UNKNOWN stays UNKNOWN
until explicit fresh query. ACK never counts as Hand acquisition or Voice ARM.
