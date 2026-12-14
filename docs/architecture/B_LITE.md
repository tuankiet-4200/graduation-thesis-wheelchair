# B-Lite — Simplified ICR

**Approved14December raised-wheel demo candidate:** HAND configurable4..30s
(build30000ms), VOICE4/unchanged5s timestamp model; existing90deg targets retained.
Budget fixed per authorized source session/intent, never renewed by KEEP/direction
transition. Explicit demo bounded-start only HAND/Voice F/B normal expiry ends
with off/retirement/settle; real faults/failed Voice-turn timeout remain strict.
Hand after Neutral/revoke needs release/Neutral/press, no scripts/reset. Startup
assist retained. Mic workers never own UDP; confirmation/genuine ACCEPTED/priority
STOP/stale-audio/failure guards preserve transport. Bridge/Hand/common/UDPv2 untouched.
New software/STM32 candidate, not flashed/physical-tested.
[Final closeout](../testing/B_LITE_FINAL_INTERACTIVE_DEMO_CLOSEOUT.md).

**14December bounded motor candidate:** STM32 powered adapter adds one-shot startup
effort200permille for A RIGHT/VOICE FORWARD only. Ends at genuine Monitor A
confirmation OR fresh valid A speed>=target first, or any restriction/off; held
integral and immediate current-feedback PI handover, B/Hand output paths unchanged.
440ms/Monitor/output cap/4s/source guards and UDPv2 transport unchanged. No cross-
coupling/heading controller. Host-tested/one powered build, NOT FLASHED/physical
fix unproven. [Closeout](../testing/B_LITE_M9_2_STARTUP_ASSIST_CLOSEOUT.md).
Exact STM32 retention statements below describe the earlier transport checkpoint;
this separately approved new STM32 candidate has not replaced the deployed image.

**M9.2 Voice adjustment14December — current software contract:** Voice uses UDPv2
ARM/session and a bounded Bridge publisher, replacing the PC end-to-end proof
roundtrip. ARM500ms is nonmoving/single-use for explicit confirmed START, whose
ACCEPTED still comes only from STM32. PC heartbeat50ms carries nonce/active/seq and
relative generation time; Bridge source age300ms is bounded from a conservative
clock anchor, never arrival alone. Bridge publishes50ms with genuine central UART
STATUS proof only while source is valid. STM32/Hand firmware and UART120/160/200,
Monitor/output/source arbitration/4s cap are retained exactly. Bridge is now trusted
to validate PC source age; it does not impersonate HAND or forward old PC proof as
new proof. Expiry/STOP/mode/reset/revoke retires nonce/cache; no automatic START.
Logical460/610ms requires clock/service assumptions; with20ms service and1% relative
timer model, conservative envelopes are482/632 Bridge-ms, not measured motor STOP.
Clock rates/cooperative timestamps are assumptions, no certified CPU-halt bound.
New Bridge is software-tested/built, NOT FLASHED; hardware acceptance pending.
[Detailed contract](../protocols/B_LITE_VOICE.md),
[closeout/bounds](../testing/B_LITE_M9_2_VOICE_SESSION_CLOSEOUT.md).
The source/permission simplification for Hand below remains unchanged.

**M9.2 software extension13December:** exclusive HAND/OFF/VOICE and UART-only
mode/request/result are now implemented/host-tested/target-built. Hand wire3
bytes/artifact and all safety limits are retained; new Bridge/STM32 hardware
acceptance is pending. [Current contract/closeout](../testing/B_LITE_M9_2_VOICE_CLOSEOUT.md).
The first-candidate HAND-only statements below describe the retained M9.1 baseline.


Approved strategic pivot12/12/2026. Stop the old bootstrap diagnostic, Logic Analyzer
and controlled-reset investigation. Preserve every earlier result, source checkpoint,
candidate and failure. This is a software implementation followed by operator-led
hardware acceptance; physical UART/RF defects are not claimed fixed.

Hand(IMU/classifier/GPIO27) → current-state20ms publisher → ESP-NOW ownership core
→ latest-report Bridge → existing UART/COBS/CRC → STM32 central authority → existing
B2 Motion/Monitor/PI/encoder/TB6612 backend. STM32 STATUS40ms returns only clock,
reboot context and diagnostics, not a distributed motor grant.

No Hand HELLO/binding echo stage, no Bridge peer-session/RF-hold gate. Gateway sends
HELLO100ms and forwards clock even while unbound. Direct current-token source report
binds IDs centrally; only valid fresh released Neutral qualifies READY. One central
session retires stale commands on revoke/reset. Source liveness and motion permission
remain separate. FSM uses existing IDLE/READY/RUNNING/FAULT; no new recovery FSM.
Ordinary malformed input, source expiry, peer reconnect and successfully repaired
line errors revoke into IDLE/communication hold. Fresh validated source restores
availability automatically; only released VALID Neutral plus new press restores
movement eligibility. Persistent errors keep outputs inhibited without repeated
session churn or K0. Hard motor/encoder/startup/driver/integrity/capacity/schema faults
remain FAULT and never auto-clear. K0 only clears eligible hard latches; failed UART
repair is bounded to one attempt and needs explicit repair/reset. Communication
servicing continues, including FAULT. See [policy closeout](../testing/B_LITE_COMM_RECOVERY_CLOSEOUT.md).

[Wire3 semantics](../protocols/B_LITE.md) retain fields/codec/timing and isolate legacy
wire2. New `icr_lite.c` provides the small pure-C runtime under `ICR_LITE=1`; original
ICR runtime remains selectable with0. Separate Bridge entry; Hand reuses its actual
IMU/classifier/dead-man app. Existing STM32 UART ORE repair remains unchanged.
Build scripts select Lite only in isolated configs, keeping legacy/root profiles.

Motor pins/clock, RF channel, gains4/10, cap200permille,20kHz, startup440ms, encoder
mapping, odometry,4s/90deg run limits and output commit gate are unchanged. B1/M1–M8
bench evidence retains its original scope; no old runtime PASS transfers to Lite.
VM-OFF keeps physical STBY/CCR0. Operator's12December execution update permits a
conditional, contained first powered bench before the remaining active VM-OFF
cases: new Hand mounting VM-OFF validation, verified physical/source/cutoff gates
and powered-profile VM-OFF safe baseline remain mandatory. Incomplete active STOP/
loss/reset tests move to the bench, remain OPEN, and still block ground/full
acceptance. See [current powered plan](../testing/B_LITE_POWERED_BENCH_RUNBOOK.md).
This changes test order only; runtime safety is unchanged. Existing
PC Whisper/UDP Voice and M8 monitoring cores are retained; Voice/obstacle integration
comes after Hand/runtime safety acceptance, not in this first candidate.

No analyzer, extra wiring or hardware purchase. If the new candidate has no UART
bytes or cannot maintain transport, stop that hardware phase and record the physical/
transport blocker separately; do not return to an unbounded architecture campaign.
