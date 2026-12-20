# Partial observation: epoch retirement thật, không lặp idle capture

Review timebox20min, offline only. Evidence gốc:
`B_LITE/hardware/m10_rf5/voice_path_diag_observe_only_20261221_01/`.
Giữ nguyên root/observation ABORT và recorder classification; không sửa thànhPASS.
23payload inventory entries verified;133raw RX payload hex/JSON verified; source
hash6files match deployed diagnostic manifest. Không rebuild/flash/reset/device IO,
không sửa launcher/firmware hoặc nới epoch/communication guard trong review này.

## Epoch và timeline

Expected actual STM epoch: **160ed050bdaf17a8**. Observer q1…q125 khớp chính xác.
q126: **160ed050bdaf17a9 = old+1**, không phải mismatch ngay khi subscribe.

| Point | Host evidence | STM tick/beacon | Bridge tick |
|---|---|---:|---:|
| Fresh frozen snapshot ack2 | SWD request18:20:27.204390Z, subsequent read27.239604Z | snapshot528845, READY, epochA8 | — |
| Independent STM diag | read27.273646Z | tick528912, last STATUS begin528909, epochA8 | — |
| OBS1 send | pcap18:20:27.362678Z, host mono19220.841454 | — | subscription baseline1125150 |
| q1 | pcap27.374338Z, host mono19220.853342 | beacon528949, A8, READY | RX1125132, send1125152 |
| q125 | pcap18:20:32.297180Z, host mono19225.776176 | beacon533937, A8, READY | RX1130077, send1130078 |
| q126/trigger | raw socket host mono19225.815477 | beacon533977, **A9**, IDLE | RX1130116, send1130117 |
| ABORT | receipt18:20:32.336839Z | no final SWD sample | no final D bank |

Không trừ absolute clocks STM/Bridge/host như thể đồng bộ. Beacon vẫn tiến40ms,
epoch tăng1 và stateREADY→IDLE; không có dấu clock reset hoặc replay/staleSTATUS
trong chuỗi này. Bridge mirror chỉ lấy parsed UART STATUS thật, không tự tăng epoch.
`icr_lite.c:revoke()` tăng epoch khi retire authority; STOP có thể retire ngay cả
READY/released, không cần START/CPU reboot. Đây là **STATUS báo retirement thực**,
không phải JSON endian/format/old-snapshot decode defect.

Guard cố định epoch đầu cho cả một passive idle observation giả định quá mạnh:
idle/released source cũng có thể bị revoke đúng thiết kế. Điều đó không cho phép
accept epoch mới làm health của **ACTIVE session cũ**. Giữ q126 và ABORT như incident
đáng điều tra; không discard/relabel thành healthy. Không cần thêm lượt idle để
chứng minh điều đã có trong chuỗi này.

## Salvaged measurements

Window thực tế4.974024s từ OBS1 đến trigger;126genuine STATUS RX (125A8 +1A9), q
liên tục1…126, status_rx tăng28148→28273 (+125), RX bytes+6125 (=125×49).
Mọi STATUS cmd0/fault0, modeHAND1/Voice phaseIDLE0. Không có sampled RUNNING.

| Cadence trong partial window | Mean | Max |
|---|---:|---:|
| Central beacon progression | 40.224ms | 42ms |
| Bridge valid UART STATUS interarrival | 39.872ms | 42ms |
| Python observer receive | 39.697ms | 92.066ms |
| Pcap ingress (q1…125) | 39.700ms | 92.037ms |

Bridge observer-error/control-error0, observer prior-send OK0→125, controlOK0;
no8765control packets/KEEP/ARM/START in pcap. Loop lifetime max12ms unchanged;
RF API lifetime max3ms, RFsend_errors0 at baseline. No148ms feedback gap in partial
idle data, but this is observer8766, not ACTIVE CONTINUING/KEEP contract.

STM before:13142STATUS started/13141complete, one in-flight busy3ms, HALerrors0;
max TX5ms/main5ms/STATUS begin+done gap44ms. Not stuck TX. Baseline outputs inhibited,
PWM/STBY/PI0, starts0. No final snapshot: do not claim an end-state/continuous motor
measurement or fabricate subsequent STOP counter deltas.

## Actual restriction event and counter limits

- Bridge reset_count **331→332** establishes one new Voice-context reset while
  phaseIDLE/unbound. Periodic why11=`VPD_EXTERNAL_STOP` is the last recorded cause,
  **not necessarily the cause of this new reset**: some `vbl_reset()` callers do
  not call `vpd_cause()`. No new cause timestamp was exported. Source `safe_stop()`
  can invalidate Hand proof/reset Voice/queue BridgeSTOP, but its NEW invocation
  cannot be proved from an unchanged why11 alone.
- Baseline full B bank: reset_at1122304, cause_at1122305, detail65539=`0x10003`:
  **BT_RF_SUSPEND1/detail3** (Hand proof expiry-related path). That event was
  **2.845s BEFORE baseline**, not the new q126 event. Cannot copy its detail onto
  the new event just because periodic why also equals11.
- Baseline line_error279, parser_error0, lifetime STATUS gap_max1478ms; those are
  historical since Bridge boot. gap_max did not grow during partial window; no
  D bank exports new line_error/detail/time, so no measured UART-error delta here.
- The previously captured STM snapshot tick6541→current528845 spans522304ms:
  stops+19, epoch+19, soft+10, resync+19, starts+0, hard/UART/parser/overflow+0.
  This supports repeated restrictive retirement while idle without STM reset,
  not a new hardware-fault attribution for every event. STM UARTerror1 concerns
  its RX; Bridge line_error279 concerns the opposite direction and is not a
  contradiction. The new q126 STOP/soft/resync counters and exact central revoke
  tick are unavailable.
- Local Bridge restriction versus central proof expiry order cannot be isolated
  inside the last40msSTATUS interval without finalcause or frozen trace; even the new
  reset's EXTERNAL_STOP classification is not established from periodic why11. Do not
  claim RF interference, wire/power fault, deliberate HandSTOP or CPU reset as
  uniquely proven cause.

Pcap44793B/140complete packets:8diagnostic requests (OBS1+B0…6),125STATUS and7pages.
Kernel drops0; filter received141/captured140. **q126 is saved raw in Python but
absent from pcap**, consistent with an undrained final packet on immediate INT;
specific kernel mechanism not proven. Therefore keep mismatched raw payload and
do not call the pcap complete coverage of every socket receipt. All125 shared
payloads match byte-for-byte. Recorder actual124/closed/INT-before75s provenance:
intentional interruption during abort cleanup, not budget expiry. Raw capture_ok
false remains (prior observation failure); this does not invalidate complete
individual packet records that can be independently decoded.

## Relationship to recurring ACTIVE silence

Confirmed source path: `safe_stop → vbl_reset` erases peer binding/active/token/
feedback clock context. UART recovery also makes control listener online=false,
closing8765; diagnostic8766 is independent and can keep forwarding STATUS. Thus
healthy observer traffic does not establish healthy active control reception.

Three **cached** native C/PC injections (no build/device/network) discriminate:

| Synthetic injection | PC outcome | Detection after injection |
|---|---|---:|
| central restrictive STOP, Bridge context kept | REVOKED | 44ms |
| Bridge context reset +centralSTOP, UDP available | STALE_SESSION | 41ms |
| same reset/STOP +control path unavailable | UNCERTAIN feedback silence | 137ms (148ms from last health) |

All virtual central outputs off, exactly1simulated START and no restart. This
shows **reset alone is insufficient** to assert the hardware UNCERTAIN cause.
UART recovery/control path suppression or packet delay/loss could produce the
exact symptom; current idle evidence does not establish the initiating ACTIVE
event. Fixture does not include actual ESP32 RF/UART drivers/app scheduler, so
these injections are hypotheses/contract behavior, not a hardware root-cause PASS.

No timing correction justified by these measurements. Do not increase148ms,
mask UNCERTAIN, ignore line errors or drop cross-sourceSTOP.

## Shortest justified next step, no more idle campaigns

No firmware correction is yet justified for the **initiating ACTIVE interruption**.
An actionable source review target is silent external retirement: preserve STOP
and immediate revocation, reuse existing bounded terminal-query path to return
actual central REVOKED where transport permits. Do not synthesize STOPPED/health
or make this an asserted cure for packet/UART loss. Review/replay this small change
before any implementation/build/deployment approval; none applied here.

If hardware cause must be identified first, propose **one separately approved
secured riderless elevated-wheel ACTIVE trial**, using deployed instrumentation:

1. Keep VM off for preparation. Existing Bridge `trace arm` is diagnostic only,
   independent of used observer8766. Arm once in valid HAND/released/Neutral state
   using existing USB console and unchanged modem-line handling; require BT_ARM1.
   No reset to make the arm succeed. If it fails or freezes before ACTIVE, do not
   issue movement or retry. Normal stationary console mode selection/actualVOICE
   ACK is preparation, not another mode-switch acceptance campaign.
2. Passive pcap8765 +current4-thread Voice event/TRANSPORT_END logs +STM RAM
   baseline/end. No new analyzer/wiring. Existing observer8766 is **one subscription
   per boot and spent**; do not try to reuse/rearm it or reset Bridge for this plan.
3. After separate powered approval and idle/cutoff readiness, exactly1manually
   confirmed spokenForward →spokenStop immediately after ACTIVE; existing4s motion
   cap and all guards unchanged. UNCERTAIN/unexpected behavior: physical cutoff,
   VM off, no retry/re-arm. No other direction/Hand/mic-only repetition.
4. Frozen BT record exported after STOP contains exact reason/detail, RF/source
   ages, UART state and Voice phase/bound/epoch **before reset**. Correlate that
   with central STOP/retirement and pcap; this distinguishes RF proof expiry,
   actual HandSTOP, UART line/parser recovery and downstream feedback loss.

No hardware procedure executed or new ACTIVE campaign approved by this report.
VM stays disconnected. This plan avoids the exhausted observer and identifies
the missing evidence, rather than repeating another30s idle attempt.
