**23December — assembled prototype/PWM candidate scope.**
Operator đã chạy HAND trên mô hình assembled/ground; configurationB dùng pin2S trực
VM motor qua fuse3A/cutoff, logicdebugUSBBridge→STM32, LM2596OUT+ rời logicrail.
ĐoDCBridge5V=4.70V,3V3=EN=3.21V; không phải waveform hoặc đo tạiVM/TB từngmotor.
Motor hiện tạiN20 **12V**; không dùng số liệu winding6V cũ để suy ra dòngstall.
[Review PWM30/40/50% và driverlimits](../testing/M11_PWM_CANDIDATE_REVIEW_VI.md).
Default/deployed20% giữ nguyên; candidate tăng trầnPI chứ không épduty, startupA20%
không đổi. Datasheet TB6612 operating1.0A ởVM≥4.5V, absolute1.2A/channel/peak3.2A single
10ms không phải budget chạy liên tục. Motor/PCB current/thermal thực tế chưa có;
người vận hành yêu cầu candidate50%, chưa phải powered50% acceptance. Khôngstall
intentional, khôngnớiMonitor/fault hoặc suyfuse3A làcurrentlimiter. VM rời lúcdebug/
install/flash; currentthermal/readiness và phê duyệt riêng trước powered mức mới.
Handphải luôn cónguồn choavailabilitySoftAP; chưa có RFhardwaredefect được chứng minh.
Các record bên dưới giữ phạm vi lịch sử, không ghi đè bằng outcome mới.

**19December — cập nhật operator: hai motor hiện tại định mức12V.**
Li-ion2S7.4V2000mAh, LM2596 đang chỉnh5V, fuse3A được xác nhận. B rewiring từng bước
được yêu cầu; bước1 mới hướng dẫn tách buck OUT+ khỏi motor cutoff khi mọi nguồn
rời và rail0V. Chưa có receipt hoàn tất hoặc VM/external logic connection. Mốc6V,
400mA/95mA và300RPM của supplier trong record cũ không mô tả winding12V hiện tại.
[Thao tác hiện tại và các điểm còn thiếu](M10_POWER_MIGRATION_A_TO_B.md).

**19December — A hiện tại được operator xác nhận; B đang review, chưa đấu.**
A: battery→fuse3A→LM2596→motor cutoff→TB6612 VM. STM32/Bridge hiện dùng USB laptop.
Yêu cầu B: battery→fuse→motor cutoff→VM trực tiếp; LM2596 chuyển sang nguồn logic,
Hand độc lập. [Compatibility và từng bước](M10_POWER_MIGRATION_A_TO_B.md).
Chưa xác nhận max pack/board input/USB isolation/current-thermal ở cấu hình mới;
VM giữ rời, không firmware change hoặc ground approval. Các record bên dưới giữ
nguyên theo thời điểm; không lấy chúng làm bằng chứng B đã triển khai.

**M9.1 checkpoint13December:** actual Hand-controlled motor motion4/4 and independent
release STOP are now observed/accepted only on the secured unloaded bench. Earlier
no-motion/pending-next-test paragraphs below are historical. Existing hardware
configuration remains unchanged; no current-limit/fuse certification or new voltage
measurement is inferred. Ground, standalone, full B2 and MOTOR-STARTUP-01 remain
OPEN/not accepted; active communication-loss testing remains PENDING/DEFERRED.
See [checkpoint scope](../testing/M9_1_HAND_BENCH_CHECKPOINT.md).

**13December2026 — latest operator configuration:** extra470uF removed; VM–GND
10kohm bleeder added; switch remains LM2596 OUT+; disconnected VM measured0V.
The bleeder is distinct from STBY pull-down, and no new local bypass inventory/
ON reading is supplied. Current valid VM-OFF tpnov5ld has five soft incidents and
no READY; the preceding VM-already-ON start is not a valid OFF-start baseline.
No VM ON cue/motion occurred in the current capture. Record actual hardware in
[configuration record](../testing/evidence/B_LITE/hardware/powered_bench/hardware_configuration_20261213_02.json);
historical capacitance/voltage statements below remain historical. No further
power/reset sequence: [offline review/one RAM observation](../testing/B_LITE_VM_OFF_READY_SOFT_INCIDENT_REVIEW.md).
Source/fuse uncertainties and powered safety gates remain open.

**13December2026 — current test sequencing:** relocated OUT+ switch checks both
failed with software session renewal/hold, fault0; no observed STM32 reset. No
electrical root cause established. Requested next trial is stable-VM idle startup,
with TB6612 VCC retained BEFORE VM (Toshiba application note). Keep all USB on;
after VM stabilizes, operator restarts Bridge EN once then STM32 RESET/NRST once,
no K0/motion. This is proposed, not performed. Existing capacitor topology reported:
cap+ shares switched buck OUT+/TB VM wire junction, cap− shares buck OUT−/TB GND.
No capacitor/driver disconnection test has been performed. Follow
[idle-only runbook](../testing/B_LITE_VM_STABLE_BOOT_IDLE_RUNBOOK.md); preserve all
prior failed evidence and protection unknowns. No current-limit certification,
powered START or B2/MOTOR-STARTUP-01 closure is claimed.

**13December2026 — operator-completed topology update:** VM cutoff now on
LM2596 OUT+→driver VM, previously battery+→IN+. Existing3A fuse remains near
battery positive; common GND/local capacitors unchanged. Operator reports new
voltage checks meet requirements, without supplying new numeric readings or
discharge time. Existing readings below are historical. Three logic boards use
USB from the laptop. Communication benefit awaits one no-motion VM OFF→ON check;
no physical reset/current-limit/fuse-coordination or powered PASS inferred.
[Current one-capture procedure](../testing/B_LITE_VM_OUTPUT_SWITCH_CHECK_RUNBOOK.md).
Prior source/fuse conditional operator acceptance/unknowns remain unchanged.

**13December2026 — operator conditional first-trial decision:** operator confirms
VM5V/0V, VCC3.3V, encoder3.2V, STBY idle0V, fixture/cutoff/decoupling/GND checks;
Hand4/4 and powered-profile VM-OFF baseline PASS. Operator explicitly accepts the
existing battery/LM2596/3A fuse configuration for one bounded unloaded first FORWARD
trial, without temporary replacement. Record review flags mean operator-accepted
risk, NOT a current-limit/fuse-coordination hardware PASS. Fuse type/DC rating/
time curve and actual output-current limit remain UNKNOWN. Nominal3A is not a
measured current cap. Existing runtime safeguards and physical cutoff/fixture
remain mandatory. No full B2/ground/protection certification or MOTOR-STARTUP-01
closure. [Scoped decision](../testing/B_LITE_POWERED_PROTECTION_REVIEW.md).

# Power protection — operator timeline updated 2026-12-12

**12 December2026 — current operator update:** fuse3A installed; motor supply
switch reachable with the other hand while holding Hand; frame stand permits both
wheels to rotate freely. Source is a7.4V nominal pack/about7V measured through a
buck providing nominal5V motor VM. Current-limiting capability is asserted, but
actual device/setpoint/response is not yet recorded. Fuse type/time curve/DC
interrupt rating/location and wiring/branch coordination remain unverified.
This new3A report does not retroactively validate the earlier incorrect3A labels.

Operator approves a **conditional initial wheels-off-ground powered bench before
completion of active VM-OFF cases**, replacing the impractical solo manual-encoder
arrangement. Actual powered motion is not yet admitted: final new Hand mounting
VM-OFF validation, source/cutoff/fixture/decoupling/STBY checks and powered-profile
VM-OFF safe baseline must pass first. Keep VM5V; direct-pack feed is outside this
review. Missing active STOP/loss/reset tests move to the controlled bench and stay
OPEN, with all ground/full-system gates intact. See the current
[powered bench runbook](../testing/B_LITE_POWERED_BENCH_RUNBOOK.md).
Earlier gate wording below is historical where the execution order differs.

**Timeline, superseding the pre-Stage-B readiness statement:**

- Before Stage B, operator clarified that no external fuse had ever been installed:
  M6–M7.3 and M7.4 Stage A were performed without an external fuse. The historical
  3A-installed statement was incorrect and remains explicitly corrected.
- Operator now confirms **fuse installation before M7.4 Stage B**, whose unloaded
  results are audited in the [M7.4 closeout](../testing/M7_4_MOTION_MONITOR_CLOSEOUT.md).
  Installation is operator-reported; rating/type/location/coordination and dynamic
  protection response were not supplied or independently verified.
- Do not retroactively add a fuse to earlier tests. A/B design/readiness reports
  retain their original pre-installation status. Functional classifications and
  original raw logs/manifests remain unchanged.

This is a documentation correction, not a change to functional trial outcomes.
Original acquisition bytes/manifests/operator logs remain unchanged, including any
historically reported configuration. Do not treat those old labels as current
physical verification. M6.3C's source-protection procedural deviation is retained.

The battery supplier advertises overcharge, overdischarge and short-circuit
protection. The pack is not described as completely unprotected. Discharge
overcurrent threshold/response, maximum continuous current and protection adequacy
for the complete battery→LM2596→driver→motor path remain unverified. Module current
rating, dynamic rail sag/current and thermal/coordination margins are not established
by the prior7V/1kΩ measurements or unloaded functional trials.

**Current gate:** M8 initial sensor/logic development and VM-OFF preparation is permitted with motor VM physically disconnected.
Powered unloaded verification needs Stage A evidence review, an explicitly reviewed
source-protection arrangement and fresh operator readiness confirmation. An installed fuse
alone is not a certification of the path. Verify the installed fuse/source arrangement
and resolve MOTOR-STARTUP-01 before loaded/ground or full powered system integration;
none is authorized by the M7.4 closeout. Accessible independent physical power removal remains required.
