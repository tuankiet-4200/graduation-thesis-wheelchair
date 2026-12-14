# M9.2 powered Voice —205ms source-expiry review

**Superseded next action:** power-save-off retry was completed and still expired
after203ms. New RPC trace proves ACK blocking; production Bridge token/pending
contract prevents a safe PC-only pipeline. Do not repeat the retry below. Read
[latest review/minimum correction](B_LITE_M9_2_VOICE_KEEP_CONTRACT_REVIEW.md) and
[gated retest](B_LITE_M9_2_VOICE_KEEP_RETEST_RUNBOOK.md). Preserve this review and
its original observations as historical evidence.

13 December2026, offline review. **Direct stopping cause confirmed: the echoed
STM32 beacon reached its160ms deadline.** A specific PC scheduling, radio, Bridge
UART or STM32 servicing defect is **not uniquely demonstrated** by these logs.
Profile2 did enable STBY/PWM/PI and both encoder counters progressed. Preserve
operator observation: no visible motor rotation. This is not a powered Voice PASS.

No firmware/helper-source change, target build, flash/reset, board connection,
VM-OFF retest, safety-limit change, protocol redesign, commit or push. Laptop
NetworkManager configuration was read only, not modified or reconnected.
[Verification/metrics](evidence/B_LITE/M9_2_VOICE/powered_revoke_review_20261213_01/verification.json),
[original inventory](evidence/B_LITE/M9_2_VOICE/powered_revoke_review_20261213_01/original_inventory.json),
[operator observation](evidence/B_LITE/M9_2_VOICE/powered_revoke_review_20261213_01/operator_observation.json),
[latency-budget arithmetic](evidence/B_LITE/M9_2_VOICE/powered_revoke_review_20261213_01/latency_budget.json).

## Matched evidence and actual execution

PC `forward_fresh_stop_18_20261213_222023.log` starts at15:20:23.508170 UTC
(22:20:23.508170 Asia/Bangkok). That is program launch **before confirmation**, not
START time. Session `b259593344654d098321320b064742cd`; requests2/3/4/5 return
ACCEPTED→CONTINUING→CONTINUING→REVOKED/AUTHORITY_REVOKED, final active0/token empty.
There is no intended end-of-18-KEEP STOP before this revocation. Cleanup is later.

Matching latest capture is `powered_first_voice/capture_zv89xxx2`,239 snapshots,
15:20:11.292946–15:20:51.395405 UTC. Full image readback matches the already-built
35556-byte powered BIN SHA
`63774c7000fbd1647ccc30438ce0e9b09f74ca044db13538947bc91cf7c1cdd3`.
`powered_deploy_stm32/flash_icedn9s7` is FLASH/VERIFY/READBACK PASS for that same
image. Both captures and deployment hash/log manifests verify; original
FAIL/INTERRUPTED statuses are retained without inventing their interruption cause.
All6175 raw originals /24,372,085 bytes are inventoried; prior4833 originals unchanged.

| Question | Verified result |
|---|---|
| Actual START / STOP | backend `start_ms=764738`, `stop_ms=764943`: **205ms commanded run**. These are STM32 ticks, not measured mechanical rotation or STOP latency |
| Profile | Every snapshot profile2, snapshotv3/88 words; exact powered readback. Not a VM-OFF-image mistake |
| Output enabled | Active snapshot tick764810 (host15:20:28.531954 UTC): authorized1, drive_permit1, output_inhibited0, STBY1, CCR1/2=100/101, PI mask3/enables2, duty125/127‰, electrical−125/+127 |
| Targets/backend | FORWARD2, intent2, generation/request/start1, +30/+30RPM. Two accepted KEEP renewals, final sequence4,10 control updates; no second START |
| Encoder progression | A raw0→4294967286→4294967234, signed0→−10→−62; B0→9→67. Approved normalization gives forward right+10/+62 and left+9/+67 counts. Final signedA−60/B68; no visible wheel motion is claimed from these counts |
| Speed estimates | At764810:4.120/3.708RPM; first inhibited sample764972:12.857/14.142RPM; later estimates0. These are estimator samples, not external motion measurements |
| Ending | At764972 authorization/command/intent/drive/PI/duty/integral/STBY/CCR0; first Motion IDLE765467.136 inhibited tail samples span22.947s, starts remains1 |

The active host sample occurs about5s after program launch because confirmation
preceded START. Wall-clock sample publication is not synchronized tightly enough
to assign an exact UTC to start_ms764738. The firmware start/stop ticks above are
the exact recorded backend times. A205ms attempt can end before visibly sustained
motion; counts show brief feedback progression, while the user's visual report is
retained independently. Neither a reliable startup nor a motor mechanical fault
is established by this attempt.

## Exact revocation chain

PC response tokens contain central RESULT clocks:

| Reply | Central clock |
|---|---:|
| request2 ACCEPTED |764740|
| request3 CONTINUING |764783|
| request4 CONTINUING |764834|

Request4 echoes request3's proof **764783**. Its admitted receive time is764834.
Therefore the original motion bounds are:

- beacon deadline:764783+160 = **764943**, exactly recorded stop_ms;
- receive deadline:764834+200 =765034, still91ms later at stop;
- startup Monitor bound:764738+440 =765178, still235ms later;
-4s request limit is not reached.

At the first inhibited sample comm_soft80→81, central session advances by1,
sequence stays4 and STOP counter stays83. Later cleanup increments STOP to84.
This is source-freshness revocation, not the planned STOP and not Motor Monitor.
FIRST_FAULT.valid0, backend/ICR/hard fault0, Monitor reason/trip0; Monitor was only
STARTUP1, not RUNNING. UART errors80/parser1/overflow0 and comm_hard0 stay unchanged
through the matched capture. Do not classify historical nonzero counters as new
UART faults, disable startup monitoring, or raise duty/gain to work around this.

## What can and cannot be attributed

**PC:** `next_keep_at=max(last_send+period,now)` is already send-based50ms. Offline
checks confirm no extra RTT is added and an overdue next send is immediate. The
RPC is still synchronous: the next KEEP cannot be issued until the prior reply
returns. After RESULT4 clock764834, current authority expires at764943: only
**109ms remain for that reply to reach PC and the next validated KEEP to reach
STM32**. PC response timeout is150ms, so a reply may be transport-valid to PC yet
too late to sustain motion. A hypothetical110ms response delay is sufficient;
that arithmetic example is not a measurement of the actual delay.

**Bridge/UART:** three correlated admissions and request5's actual terminal RESULT
prove a working path. A local stale-token rejection would be REJECTED; lost result/
queue timeout normally yields uncertainty, not this matched REVOKED. UART/RF hard
faults are not recorded in matching console `batch_96qv1plz.log`; no new STM32 UART,
parser or capacity error is observed. This does not measure socket/kernel queue,
radio or every UART residence interval, and does not prove a forwarding defect.

**STM32:** timely rejection at the exact source deadline explains the shutdown
normally. No fault/Monitor/PI trip evidence suggests premature motor inhibition.
Snapshotv3 lacks a per-incident servicing-gap timestamp; SWD samples cannot prove
all intervening loop latencies. Do not infer either a service defect or a strict
per-hop latency guarantee from aggregate counters alone.

**Missing data:** original PC log has no send/receive times per request; no matched
Bridge UDP-arrival/UART-send timestamps exist. Thus the extra delay before renewal
cannot be allocated uniquely to host scheduling, UDP/radio delivery, reply latency
or a dropped/unadmitted packet. “PC KEEP scheduler bug” is not a proven root cause.

## Smallest actionable correction candidate

Read-only inspection finds:

- profile `wheelchair-b-lite`: `802-11-wireless.powersave=default`;
- effective NetworkManager `[connection] wifi.powersave=3` from
  `/etc/NetworkManager/conf.d/default-wifi-powersave-on.conf`;
- installed nm-settings-nmcli documentation defines3=enable,2=disable,0=default.

The laptop profile therefore inherits enabled power saving. This is a concrete
configuration to correct for the short freshness budget, **not proof that a power-
save sleep caused this particular trial**. It was inspected after the trial; no
runtime packet/sleep trace was saved. Bridge's own `WIFI_PS_NONE` is not a command
to disable power saving on the laptop client.

No demonstrated firmware defect currently justifies rebuilding/reflashing. Keep
KEEP50ms and150ms PC response timeout for the first controlled comparison; do not
change several variables or loosen120/160/200ms guards. Disable power saving only
for this PC connection, and collect per-RPC timestamps during **one** bounded
existing trial. If a real scheduling defect is then exposed, the correction stays
at the PC transport/sender seam supported by those timestamps; no speculative
motor/protocol redesign now.

## Shortest next step: PC only, no firmware change

Prepare this section and the existing runbook locally **before leaving home
Wi-Fi**. VM OFF, same secured unloaded fixture/source/cutoff and existing powered
baseline gates. Current exact profile2 is already deployed: **do not flash again**;
Hand/Bridge unchanged. Do not rerun accepted VM-OFF loss/arbitration/STOP cases.

1. On home Wi-Fi, set only the stored wheelchair profile (operator command, not
   run by Codex). This does not itself connect/disconnect:

   ```bash
   nmcli connection modify id wheelchair-b-lite 802-11-wireless.powersave 2
   nmcli -g connection.id,802-11-wireless.powersave connection show id wheelchair-b-lite
   ```

   Expect `wheelchair-b-lite` / `disable`. If permission/configuration fails, stop;
   do not silently continue with an unverified setting or modify home/global Wi-Fi.

2. Prepare all three terminals using the
   [existing runbook](B_LITE_M9_2_VOICE_NEXT_SESSION_RUNBOOK.md):
   **B** persistent USB console (keep if already open; otherwise open once VM OFF,
   wait≥5s/readiness, `mode voice`, require central outcome10/selected4/state0);
   **C** reload only its PC setup/functions, now recording per-RPC monotonic send/
   receive/RTT and central clock in memory, printed after the trial. Same Session
   confirmation/UDP API/50ms cadence, no extra sender or retries. Do not run old
   VM-OFF batch/capture blocks or the old powered-deployment command.

3. **A**, one new powered capture, VM physically OFF initially:

   ```bash
   cd /home/kietnt/Projects/graduation-thesis-wheelchair
   python3 -B tools/b2_hardware.py --capture --phase powered --startup-vm-off-confirmed \
     --manifest docs/testing/evidence/B_LITE/M9_2_VOICE/software_20261213_02/final_manifest.json \
     --stlink 37FF71064E57343643E71443 --seconds 180 --interval 0.10 \
     --session docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_ps_off_once
   ```

   Verify≥5s idle profile2/feedback valid/fault0 and authority/drive/PI/duty/STBY/
   CCR0. Capture includes necessary identity verification; no separate reflash.

4. With A/B/C prepared, connect to wheelchair-b-lite once (applies profile override):

   ```bash
   nmcli connection up id wheelchair-b-lite
   M92_WIFI_IF=$(nmcli -g GENERAL.DEVICES connection show id wheelchair-b-lite)
   iw dev "$M92_WIFI_IF" get power_save
   ```

   Expect `Power save: off`; preserve the output with the report. No scan/ping/
   repeated reconnect campaign. If it is not off, keep VM OFF and stop for review.
   Then follow the existing VM ON idle gate: switch only VM ON, settle≥3s, require
   two fresh idle/output0/fault0 samples, free hand on cutoff. Abnormality: cut VM,
   stop; no reset/K0/retry loop.

5. **C:** exactly `pulse_stop forward 18` with a new explicit confirmation.
   It aims for18 successful KEEP ACKs then STOP (~0.9s nominal), never a repeated
   START. Observe actual wheels; cut immediately for abnormality or a stalled
   case. After confirmed STOP and wheels stopped, cut VM, retain inhibited tail
   and A/B logs, return home Wi-Fi once for offline review. A case that revokes
   or faults remains incomplete; do not repeat it automatically. Keep current
   logs and the newly printed `request_trace`, including any failed exchange.

The per-RPC log can distinguish late host sends, long round trips and the central
proof timeline without another firmware image. It still is not an over-air or
UART logic-analyzer trace. Do not promise success from the power-save hypothesis;
one comparison is the bounded next step, not another open-ended campaign.

## Prior attempts and retained limits

`capture_gmlgqbs8` (422 samples) contains no START, matching the earlier expired-
confirmation attempt; preserve it.15:15:00 UNCERTAIN PC attempt lies outside both
saved powered capture intervals and cannot be assigned this205ms cause. The
matching console shows a PC association later than its mode selection; its
post-mode join/leave records are not automatically the cause of the later trial.
All interruptions, unsuccessful logs and readbacks remain unchanged.

VM-OFF acceptance remains closed within its scope. No powered physical motion,
physical STOP latency, active cross-source STOP, microphone/active spoken STOP,
full B2/ground/standalone or MOTOR-STARTUP-01 PASS is claimed. The current task's
useful result is a confirmed expiry mechanism, proved MCU drive enable, and a
single PC-side correction candidate with missing timing data made explicit.
