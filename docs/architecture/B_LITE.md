# B-Lite — Simplified ICR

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
