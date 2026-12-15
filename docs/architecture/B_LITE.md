**15December RF4 HAND closeout supersedes earlier pending-deployment advice.**
Hand772608/Bridge811344/STM32 Option C38092 deployment identity PASS; retain exact
firmware. Physical functionality observed; instrumented motor acceptance incomplete;
communication reliability limited. Baseline/rehearsal/passive admission failures
remain failures; no V1 rollback, HAND optimization or automatic hardware operation.
[RF4 checkpoint/restore](../testing/DEMO_HAND_RF4_CHECKPOINT.md), [HAND evidence closeout](../testing/B_LITE_HAND_RF4_WORKSTREAM_CLOSEOUT.md).
Current PC Voice runtime/microphone/VAD changes are outside this HAND checkpoint.

**15December final HAND architecture: RF4 two-stage freshness selected and implemented.**
Hand–Bridge uses issued challenge120ms/4 entries and strict post-challenge samples;
Bridge becomes RF freshness validator, forwards only new source reports with
actual STM32 STATUS proof. UART wire3/Option C38092/deadlines/output/Monitor/V2/
Voice remain unchanged. No callback-dependent TX gate, cached-command KEEP,
clock-offset inference or automatic restart. New Hand772608/f5dfbd47… and corrected
Bridge811344/d17b2971… built, NOT FLASHED;166 focused host executions PASS.
First Bridge build rejected for blocked K0 source proof in FAULT; minimal binding-
marker correction preserves central fault latches and manual fresh-input recovery,
extra Bridge build explicitly approved. Total Hand1/Bridge2/STM320 target builds.
308ms lost-STOP bound assumes timer0.99..1.01 and central service≤20ms; not measured
physical stopping or WCET. Source checks/immutable genuine proof bound queued frames.
Next separate operator Hand+Bridge deployment approval, one VM-OFF baseline then
separately gated raised-wheel rehearsal. Current deployed callback candidate still
failed baseline+7 soft expiries with no new STOP; no physical communication PASS.
No further callback micro-fix/first-incident campaign; V1 fallback preserved.
[Contract and full bound](../protocols/B_LITE_HAND_RF4.md),
[closeout](../testing/B_LITE_HAND_TWO_STAGE_CLOSEOUT.md),
[runbook](../testing/B_LITE_HAND_TWO_STAGE_RUNBOOK.md).
Prior Hand-wire3/Bridge-transparent/pending-trace instructions below are historical.

**15December diagnostic startup correction:** failed808832/2da0ad47… actual stack
was1024 bytes due Xtensa StackType_t uint8_t, not the claimed4096. Minimal fix
real4096/static buffers/scalar scratch, unchanged canary/schema/STOP/transport.
50 focused evaluations/one Bridge build PASS, NOT FLASHED; new808832/ce99b123…69dce2.
STM Option C38092/Hand771360/Voice exact. Original STOP cause unresolved, powered
blocked. [Closeout](../testing/B_LITE_BRIDGE_TRACE_STACKFIX_CLOSEOUT.md).

**15December diagnostic follow-up:** Bridge-only first-incident trace candidate
808832/2da0ad47…5057d5 host/one build PASS, NOT FLASHED. Once armed, freeze first
STOP reason/context in fixed RAM; idle logger exports after UART submission.
No communication/authority/recovery/deadline or Voice changes; STM Option C38092/
Hand771360 unchanged. Await separate manual deployment approval; one released-
Neutral VM-OFF trace only. Powered HAND remains blocked.
[Diagnostic closeout](../testing/B_LITE_BRIDGE_FIRST_INCIDENT_CLOSEOUT.md).

**15December Option C hardware update:**38092 exact readback PASS; baseline FAIL,
powered blocked. Scoped service/RX/residence maxima4/3/3ms retained; no RX redesign
or deadline change. soft/resync/STOP/session+8; cached expiries follow Bridge STOP,
but trigger/retirement phase not uniquely saved.22 focused characterization
evaluations, no functional production edit/build. Preserve Option C/Hand/Bridge/
Voice; next proposed bounded STOP-provenance diagnostic, not implemented.
[Hardware review](../testing/B_LITE_HAND_OPTION_C_FRESHNESS_HARDWARE_REVIEW.md).
Older NOT FLASHED/progression notes below historical.

**15December approved Option C implemented; host/one STM32 build PASS, NOT FLASHED.**
Fixed64-byte RX, original timestamped partial carry; full effects at completed
packets/revocation/errors/control boundaries, lightweight time/error guard each
byte. Unauthorized off-state still reads actual CCR/STBY and live software/PI
state; no cache grants authority. Source/CRC/rearm/deadlines/output apply/Monitor/
PI/Hand/Bridge/Voice unchanged.76 focused executions; host counts200→6 full
restrictions/410→22 PI-stop over same98-byte two-step workload, not MCU WCET.
Candidate38092/1bfef681…e5e647 awaits separate manual deployment approval;
deployed37980 remains rejected powered. [Closeout](../testing/B_LITE_HAND_RX_RUNTIME_CLOSEOUT.md).
The older proposal and frame-completion notes below are historical.

**15December hardware regression / pending architecture proposal:**37980 deployed
and verified, functional baseline FAIL (soft+737/resync+736). RX max21ms exceeds
the unchanged20ms whole-loop allowance before remaining work. Recommend C:
fixed64-byte RX, lightweight per-byte guards, full motor restriction at safety/
packet/control boundaries. **This is proposed, not implemented or validated as a
new architecture.** All timing/proof/source/rearm/Monitor semantics, wire layout,
Hand/Bridge/Voice retained. See [scope/evidence](../testing/B_LITE_HAND_RX_RUNTIME_REGRESSION_REVIEW.md).
Current37980 is not approved powered; prior software-only claim below historical.

**15December bounded STM32 RX scheduling correction candidate:** nominal64-byte
slice may finish its already-partial49-byte frame before feedback, at most49
extra/113 total, only while elapsed RX<20ms. Original byte timestamps/residence,
CRC/schema/proof/source/STOP/Monitor gates unchanged. Reproduced fragmentation
mechanism corrected in host tests; physical stability not yet verified. Hand,
Bridge and UDPv2 retained. New companion45 words/version0xB2D20002; snapshot88 and
wire unchanged. [Closeout](../testing/B_LITE_HAND_RX_FRAME_CLOSEOUT.md).

**14December responsiveness follow-up:** old V2 is live-identity verified and
operator-observed held four-direction control; cold-boot availability remains
unresolved. New unflashed paired candidate uses coherent14/12deg thresholds,
Neutral40ms/direction120ms; ordinary rejected transitions retain qualified control
but consume motion intent until genuine new Neutral/direction. Safety events still
revoke globally. No Bridge/Voice/deadline/Monitor/PI changes. Companion diagnostics
are observational only. [Closeout](../testing/B_LITE_HAND_V2_RESPONSIVENESS_CLOSEOUT.md).

**14December approved HAND Interactive V2 candidate:** continuous qualified
control hold and individual motion intents are distinct. Ordinary valid Neutral
stops/retires motion without session rotation; new fresh intent waits measured
stationary200ms. Safety events/expiry remain global revocation and deliberate
release+Neutral+press. No fixed500ms Neutral dwell or command queue.90deg completion
cannot repeat held; Voice4/UDPv2/proof/Monitor/PI/PWM unchanged. Paired explicit
Hand+STM32 opt-in build, Bridge image retained; software PASS, NOT FLASHED.
[State/wire/timing contract](../protocols/B_LITE_HAND_INTERACTIVE_V2.md),
[closeout](../testing/B_LITE_HAND_INTERACTIVE_V2_CLOSEOUT.md).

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
