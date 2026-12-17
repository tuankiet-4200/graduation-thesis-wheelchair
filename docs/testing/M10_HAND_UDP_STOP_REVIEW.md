# HAND admission UDP STOP timeout — offline review and scope correction

18December2026. Original `hardware/m10_rf5/hand_to_voice_20261218_01/`165 files,
ABORT and actual exits preserved. No firmware modification/build/flash/readback/
reset/hardware execution. No physical Triple occurred in this failed session.

## What actually failed

Actual central HAND ACK outcome10/selected1/state0 was received; calibrated Neutral,
Wi-Fi connection, profile powersave disable and runtime Power save off passed.
The PC parsed Stop and attempted a direct UDP STOP request1 at
2026-12-17T20:17:07.741210Z. Request trace contains **STOP only: no ARM/OPEN/START**.
Receive/RTT/authority fields are null. Client returned `UNCERTAIN: timed out`, actual
exit2; supervisor ABORT at20:17:07.905560Z is `Connectivity STOP not confirmed`.
This is an unconfirmed request/ACK transaction, not a returned WRONG_MODE rejection.

39 raw snapshot/companion pairs and120 CLI receipts hash/decode/ACK verified; raw
Hand/Bridge streams reconstruct exactly. Initial HAND is the only mode ACK; no
hand_mode REQUEST, no completed Triple gate, no START/generation/output/fault. Last
complete pair precedes UDP send by42.377ms. Paired deltas starts/icr_starts/generation0,
icr_stops+4,comm_soft+2,comm_resyncs+4,hard/UART/parser/overflow0. Those earlier
increments cannot be caused by the later UDP request.

Two additional CLI operations remained after the39 complete pairs: snapshot request
and raw snapshot read `cli_00119.txt`, completed after ABORT. Its ACK750 matches the
request, tick17164337; no companion was captured. It shows another STOP/soft/resync
increment and output still off, but no unique UDP request identity or STOP-origin
proof. Retain it as unpaired evidence, not an admitted paired sample or proof the
UDP STOP succeeded/failed centrally. Raw capture FAIL/INTERRUPTED KeyboardInterrupt,
console exit1 and capture exit-2 remain actual shutdown evidence.

## Source and host verification

Unchanged `DeviceSession.stop()` sends STOP directly and requires STOPPED/IDLE/
active0/empty token; it does not call ARM/open or require reply mode VOICE.
`vbl_receive()` handles STOP before the OPEN/ARM WRONG_MODE check and before session
binding. Central `voice_receive()` treats STOP restrictively regardless of selected
source. Thus the hypothesis that this client requires a Voice session in HAND is
not supported. Four focused host tests PASS, including actual trace inspection,
in-memory real PC client acceptance of STOPPED in HAND and VOICE without open,
timeout remains UNCERTAIN/no retry and RF-only scope blocks unrelated actions.

There is no packet capture, Bridge UDP transaction receipt or correlated central
STOP RESULT in this attempt. Request trace is not wire-capture proof. Packet loss,
latency, Bridge/UART transaction cancellation/forwarding or PC response reception
cannot be uniquely assigned. One previous STOP PASS in VOICE does not prove a
HAND-specific firmware defect. Do not patch firmware or increase timeouts on this
basis. Existing broad mocks assumed a successful fake STOP and did not establish
hardware cross-source reliability; that limitation is explicit.

## Scope decision and open system item

**Host preparation defect:** making this independent RF5 button-mode/zero-START
check depend on Wi-Fi and PC UDP confirmation was unnecessary. Remove C1/network/
PC processes from this scope, rather than fake a STOP PASS or ignore its timeout.
No runtime STOP implementation is removed: physical dead-man release, Bridge mode
coordinator restrictive STOP and central authority/deadlines stay unchanged.

**M10-XSTOP-ACK-01 — OPEN hardware evidence gap:** PC UDP STOP confirmation while
HAND is selected. Carry it into dedicated communication/arbitration fault review;
not accepted, not erased by a successful button-mode test. No corrective firmware
work or new diagnostics are approved/executed here because root cause is unresolved.
Retain the known communication reliability limitations and require their own scope
before broader powered/system acceptance. Do not couple this investigation back to
repeated powered directions or the remaining VM-OFF Triple check.

The new run is RF/serial/SWD only, with unchanged single-open initialization/fresh
actual HAND ACK, independent7s output-off/stationary paired admission, continuous
zero-START/fault/freshness guards and ONE physical HAND-to-VOICE Triple. It keeps
the corrected bounded7s post-ACK proof. It does not create a UDP success marker or
send Wi-Fi/UDP/Voice commands; it leaves the network unchanged on closure.

Complete assembled launcher mocked PASS with nmcli/iw deliberately failing if
called and any Voice/UDP child creation forbidden. It opened each console once,
matched ACKs1→4, used one physical gesture,0START, saved normal endings and blocked
repeat before hardware. No deployment, microphone or native/firmware build campaign.
[One-command runbook](M10_HAND_TO_VOICE_RF_ONLY_RUNBOOK.md).
