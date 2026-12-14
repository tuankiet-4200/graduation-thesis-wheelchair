# Raised-wheel demo duration — proposal only,14December2026

**Subsequently APPROVED/IMPLEMENTED:** HAND30 per authorized intent, VOICE4;
scoped normal duration expiry/settle with real fault priority. No Voice window/
clock/transport extension. See [final closeout](B_LITE_FINAL_INTERACTIVE_DEMO_CLOSEOUT.md)
and [operator runbook](B_LITE_FINAL_INTERACTIVE_DEMO_RUNBOOK.md). Text below is the
preserved pre-approval review, not the current implementation status.

No duration change implemented. Current validated software candidate remains4s;
startup-assist BIN35820/c5613f36…ddf2cca and manifest are retained byte-identical.
Interactive microphone is independent work and will first use this4s contract.

## Minimal selectable change, needs separate approval

Use a **build-time demo-only setting4..30s, default4**, never unlimited. Only HAND
continuous commands and VOICE FORWARD/BACKWARD may select it. VOICE turns keep
90degrees and existing4s bound. One immutable duration per accepted generation;
no renewal/restart at expiry. Release/Neutral/STOP/communication/fault protections
always preempt. Wheels raised/unloaded only; no claim of ground/standalone safety.

Dependencies that must change together if approved:

| Component | Current | Minimal proposed adjustment |
|---|---|---|
| STM32 Motion config validation/default max_run | ≤4000ms | demo-configured max≤30000; non-demo default4000 |
| STM32 adapter request | always4000 | selected source/intent duration; turns4000 |
| STM32 authorization envelope | now+5000, max5000 | fixed envelope duration+1000≤31000, never refreshed |
| Bridge Voice JSON decoder/session window | elapsed≤5000 | ≥31000 for longer Voice only; ARM TTL500 unchanged |
| Bridge publisher source timestamp validator | elapsed≤5000/epoch≤5500 | same bounded epoch enlargement, no arrival-age renewal |
| PC DeviceSession | elapsed≤5000 | same epoch ceiling, unchanged HB50/source300/feedback148 guard |
| Clock model/tests | cooperative pairwise ratio≤1.01 over≤5s | must review over extended epoch; see limitation below |

UART120/160/200, Bridge50ms publisher, PC50ms heartbeat, source age300ms, startup440ms,
Monitor thresholds,20percent cap, source exclusion and confirmation stay unchanged.
Stationary200ms/settle deadline remain independent; no extending STOP settle time.
All intervals≤31000 remain below32-bit modular half-range.30s implies about600
KEEP publications, far below32-bit sequence/counter capacity. No session rollover
is allowed to mint new authority. PC trace256 remains bounded and can drop diagnostic
entries after capacity; source freshness must never depend on trace retention.

## Important compatibility limit

Current source lower bound is `Bridge_ARM_time+floor(PC_elapsed/1.01)-2ms`.
At adverse allowed relative clock rate~0.9901, conservative anchor lag grows near
600ms over30s, exceeding source-age300ms even on an otherwise healthy link. Raising
the epoch ceiling alone stays fail-closed but **does not guarantee a30s Voice demo**.
The original1percent clock envelope was scoped to5s; it cannot silently become a
30s availability claim. Measured clock assumptions, a separately reviewed tighter
rate envelope or clock-estimation adjustment would be needed to claim reliable30s.
No fabricated timestamp, arrival-based refresh or automatic source-session renewal.

## Additional demonstrated duration-expiry limitation

Actual production STM32 host-platform integration shows4s timeout first returns
Voice LIMIT, then `Motion` enters FAULT with reason `MOTION_REASON_TIMEOUT` once
settled: its terminal classification currently accepts only STOPPED/COMPLETED as
nonfault endings. B2 propagates this into ICR_MOTION. Thus a fresh confirmed intent
after hitting the cap is rejected until legitimate explicit recovery; an app
cannot promise endless independent commands after cap expiry without acknowledging
that firmware policy. This is not a UDPv2 transport defect.

For a no-reset demo with exact current candidate: deliberately STOP before4s;
release Hand/Neutral or keyboard/spoken STOP for Voice, wait stationary, then a new
fresh gesture or spoken command+confirmation. After LIMIT/fault, app blocks; no
automatic restart or fault clear. Do not use a hidden reset/K0 loop.

Separately approvable minimal expiry-policy change, if desired: classify only
normal duration TIMEOUT as a terminal bounded completion after output-off and
existing stationary dwell, retain actual LIMIT and retire authority/nonce, then
require a new release/Neutral/press or new speech+confirmation. No held-source
auto restart, no relaxation of Motor Monitor/encoder/driver/settle faults. This
requires focused expiry/recovery tests and one new STM32 build; old35820-byte
startup candidate stays exact rollback. It has not been implemented.

Minimal choices:

1. **Recommended deadline path: keep4s today**, no firmware/Bridge/PC transport
   changes. Persistent app enables repeated fresh spoken intents with confirmation,
   no application restart. HAND re-presses after expiry per existing rules.
2. **HAND-only configured≤30s**, Voice stays4s/90degrees: STM32-only software
   change/tests/new target build; exact rollback retained. No Bridge/Hand ESP change.
3. **HAND+VOICE F/B≤30s**: additionally requires the stated Bridge/PC window and
   extended clock-contract validation; not a one-line cap change, needs separate
   approval including strictly necessary Bridge change/build/deployment. Full30s
   availability cannot be promised from current timing evidence.

STOP/dead-man/source loss/Motor Monitor/output cap remain essential in every option.
Proposed future tests are duration boundaries/uint32 wrap/no auto restart,
source/intent dispatch, immutable authorization, valid turn completion, PC+Bridge
epoch and clock endpoints. No extra hardware trial or firmware build in this review.
