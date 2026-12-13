# B2 — Post-ORE RX state and bootstrap review

12/12/2026, Asia/Bangkok. Offline only, `develop`, HEAD
`427a7ea2a1d909635b9d1dff4d144895f742d790`.
**Receiver armed/error-free at the sampled instants; new valid-byte servicing and
Hand→Bridge→STM32 communication remain unverified/BLOCKED.** No speculative fix.

## Validated observation and packet-origin correction

[Independent raw/hash/layout verification](evidence/B2_ICR/ORE_RECOVERY/bootstrap_review_20261212_01/verification.json)
checks all9 reads and recorded payload hashes from `rx_state_HZejaO`, re-decodes
the200-byte ICR status/72-byte HAL handle with the corrected ELF's layout, and
checks artifact/config/source identities against the flashed STM32 and retained
Bridge build records. Candidate manifest/artifacts are unchanged.

SR0xD0 at both ends: no ORE/FE/NE/PE or RXNE; BRR0x8B,CR1/2/3=0x20AC/0/1.
UE/RE/RXNEIE/EIE enabled; HAL BUSY_RX0x22/ErrorCode0/count1, NVIC USART2 enabled,
not pending. rx_error0,tx_busy0,head=tail49. Target294ms/+814 loops, RX/error
deltas0; runtime bridge/hand/have_rx/released/accepted/rejected/seq all0.
Thus no Bridge binding or admitted source reports are observed. The callback
storm remains absent and the former persistent ORE is not set in these two reads.
This does not prove future receive interrupt service or absence of signals between
samples. Reads are non-atomic: first publication odd, second even; matching stable
context does not form an atomic event trace.

**Important correction:** latest packet `(type3,source1,bridge0,session0)` is
**ICR_STOP / logical source ICR_HAND**, not Bridge-origin STOP. Source IDs in
`firmware/common/icr/icr.h:20–21`: HAND1,BRIDGE2,STM323.
Physical UART forwarding through Bridge is expected from the wiring, but a wire
trace has not yet independently established the sender/cause of this packet.

`icr_hand_take` (`icr.c:229–234`) intentionally constructs STOP with only type and
HAND source; other fields zero-initialize. `icr_bridge_receive` (`:258–261`) accepts
that STOP before tuple/fault/status checks and forwards the packet unchanged.
STM32 accepts STOP before tuple validation (`:135`), revokes authority/session,
and does not bind an unknown bridge from its STOP metadata. This is the required
priority safe-off path, not proof of a schema bug or stale movement acceptance.
Bridge's own RF-interruption STOP instead carries source2 and its nonzero boot ID.
The observed Hand STOP cannot be used to prove that Bridge generated an RF STOP,
that rf_hold is active, or which Hand event originally requested STOP.

## Bootstrap/session behavior: what source establishes

1. **STM32 STATUS is not gated by TRANSPORT.**
   `ICR/Src/icr_stm32.c:135–142` attempts STATUS whenever TX is not busy and40ms
   elapsed, with current session, fault/state and IDs. `icr_status` includes
   bridge0 while unbound. A fault does not stop this code path. tx_busy0 and HAL
   READY in one sample are consistent with between-frame idle; they do not prove
   actual packets appear on PA2 or reach Bridge GPIO16. CR1/HAL/SR were read at
   different times, so they cannot establish a stalled TX interrupt from a transient
   TXEIE bit. The passive trace below measures the actual signal.
2. **Healthy bootstrap does not wait for Hand or matching session before HELLO.**
   Bridge app lines124–139 sends HELLO/source2/boot ID every100ms when UART TX is
   idle, bridge.fault is false and rf_hold is false. STM32 binds that ID even while
   faulted, renews session, and sends a matching STATUS. Bridge then accepts STATUS
   (`icr.c:247–251`); Hand can establish its identity and publish fresh disabled
   Neutral reports. K0 remains separately gated; this never auto-starts motion.
3. **Bridge can remain silent indefinitely under existing conditions.**
   A hard Bridge fault suppresses normal forwarding/HELLO and is not cleared by
   `icr_bridge_status` or STM32 K0/session renewal. rf_hold also suppresses HELLO
   and normal Hand reports; STOP remains allowed. Clearing rf_hold requires
   stop_submitted, RF TX no longer suspended, a fresh accepted STATUS with changed
   session and an idle UART. A never-idle UART TX or failed/unfinished Bridge app
   initialization can also prevent periodic output. No current Bridge flag/first-
   fault/init diagnostic is in this observation, so these remain alternatives.
4. **Conditional circular wait after a peer reset is possible.**
   STM32 reset initializes bridge0. While rf_hold suppresses HELLO, Bridge accepts
   only STATUS whose bridge equals its boot ID; bridge0 STATUS is ignored. Without
   HELLO, STM32 cannot bind the ID, and rf_hold cannot learn the fresh session via
   that path. This is a concrete source-level dependency cycle under those
   conditions, not a proven reconstruction of this hardware episode. Current
   bridge0 supports one prerequisite; actual rf_hold/bridge.fault remain unknown.
5. **Ordinary session renewal is distinct from full reset.**
   K0/revoke preserves the bound bridge/hand IDs; a healthy Bridge accepts the new
   session STATUS and invalidates pending/sequence context. A healthy Bridge reset
   generates a new ID and sends HELLO; STM32 can rebind/revoke without motion.
   Those normal paths have no unconditional mutual wait. A persistent hard fault,
   rf_hold/bootstrap combination or broken UART path changes the outcome.

Assessment: a disabled receive/re-arm path is less supported by the new state;
Bridge output suppression/bootstrap state is now a stronger hypothesis. Missing
physical UART signal and unverified future receive service are still not excluded.
Do not modify HELLO, STOP, hard fault or session rules from this observation alone.

## Controlled Bridge reset assessment

A single controlled Bridge reset would be a technically meaningful bounded
recovery intervention now: unlike the earlier operator-reported reset attempt, STM32 is now
observed armed and no longer stuck in persistent ORE. A Bridge reset cannot clear
an uncleared STM32 ORE, so that old negative result did not isolate Bridge behavior.
No earlier Bridge boot-ID trace independently confirmed that attempt.
A new healthy Bridge boot would clear its RAM fault/hold/context and retry HELLO.
It could also re-latch or fail bootstrap again; success would not uniquely identify
the old hold/fault or original physical cause.

**No reset is selected as the next action.** It would erase the very Bridge
fault/hold/context needed to interpret the current silence. Existing console logs
contain only one-shot boot/first-fault reports, not a periodic rf_hold status;
opening a USB serial monitor is not treated as state-preserving. Capture the UART
signals passively first. This task requests no reset or second baseline.

## Exactly one next operator action: one10s passive UART capture

Use the existing USB Logic Analyzer recorded OWNED/IN USE in
[the hardware inventory](../hardware/CURRENT_HARDWARE_BOM.md). Its actual model,
four-channel capability,3.3V input compatibility and current availability are not
assumed. PulseView and sigrok-cli are installed, but no device scan/open was run
by Codex. Use the correct driver for the actual analyzer; do not assume fx2lafw.
No USB-UART adapter or new hardware purchase is requested.

With VM physically disconnected and Hand released/Neutral, retain all UART wires
and logic power. Attach **four passive high-impedance signal probes plus common
logic GND** at accessible tap points (GND first), without disconnecting the link:

| Channel label | Tap point | Purpose |
|---|---|---|
| D0 `BR_TX` | Bridge GPIO17, board-side TX end | Does Bridge actually transmit? |
| D1 `STM_RX` | STM32 PA3, board-side RX end | Does the same forward waveform reach STM32? |
| D2 `STM_TX` | STM32 PA2, board-side TX end | Does STM32 emit STATUS/session while faulted? |
| D3 `BR_RX` | Bridge GPIO16, board-side RX end | Does that STATUS reach Bridge? |

Only confirmed3.3V-compatible analyzer inputs; never connect VCC/TX/RTS/DTR, VM,
motor outputs or a5V source. If the existing analyzer cannot provide these inputs
or safe passive tap access, stop and report that limitation; do not substitute a
reset, rewiring, extra register dump, baseline or purchase.

In PulseView select the actual analyzer, enable D0–D3 with the above labels, set
**2MHz and20million samples =10s**, no trigger, then **Run exactly once**. Keep
Hand released/Neutral; no K0, gesture, reset, flash or console opening. Save the
raw capture as `.sr` under a new
`docs/testing/evidence/B2_ICR/hardware/ore_recovery_retest/uart_passive_<session>/`.
Keep native metadata/channel labels; return the `.sr` and actual analyzer model,
then stop. Decode115200/8N1,LSB-first,non-inverted if using UI decoders, but raw
capture is required and manual frame interpretation is not an operator prerequisite.
This is one bounded observation of the current state, not a reopened diagnostic
campaign. No continuous terminal watching or reaction to RUNNING is required.

| Capture result | Decision criterion |
|---|---|
| Valid advancing STM32 STATUS at D2 and D3, but D0/D1 silent |Bridge TX silence is observed despite a reverse physical path carrying STATUS. Focus on Bridge fault/hold/bootstrap/app/TX state; this does not identify which state.|
| D0 sends data, corresponding waveform absent/different at D1 |Forward connection/tap/logic-level problem is supported. Do not attribute it to session handling or reset it away.|
| D2 sends STATUS, absent/different at D3 |Reverse physical signal path is not delivering the same data to Bridge; software status-generation alone is insufficient.|
| Repeated valid CRC/schema HELLO/source2/nonzero boot ID arrives at D1, yet subsequent advancing D2 STATUS stays bridge0 across multiple40ms periods |Strong evidence to inspect STM32 pin/input/receive-service/admission. Such HELLO should bind even in TRANSPORT; ordinary tuple rejection is not the expected explanation. Wire decoding alone does not prove STM32 electrical sampling.|
| D1 has only Hand STOP/source1 or old-context reports; D2/D3 remain bridge0; no Bridge HELLO |Bootstrap has no observed binding HELLO. Supports suppressed/waiting Bridge behavior, but does not prove rf_hold or justify changing STOP validation.|
| Matching waveforms both ways, STATUS binds a nonzero Bridge/Hand and current-tuple reports progress |Observed wire/bootstrap communication has returned. No automatic fault clear, motion authorization or full B2 acceptance; retain TRANSPORT and return evidence.|
| No usable waveform/invalid framing, or ambiguous probes/metadata |Insufficient to name a software defect. Preserve the one capture; no retry/reset loop.|

## Preservation

Updated PROJECT_STATUS and the ORE hardware closeout. Firmware/configuration,
target artifacts/manifests and all previous evidence remain byte-identical.
Only offline decoding/source review and documents were performed; no firmware
change/build/flash, board access, device scan, reset/K0, VM or commit/push.
ORE correction observations retain their limited PASS; Hand path/B2 baseline,
mandatory functional safety gates and powered validation remain BLOCKED.
MOTOR-STARTUP-01 remains OPEN; no B3.
