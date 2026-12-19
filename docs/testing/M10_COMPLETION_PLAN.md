**19December — configuration A confirmed; configuration B requested, compatibility review pending physical identities.**
A remains battery→3Afuse→LM2596→motor cutoff→TB VM; STM32/Bridge USB laptop.
Requested B moves motor to direct pack, reuses LM2596 for regulated STM32/Bridge
logic, keeps Hand independent. No rewiring/energization claimed. Existing HS2408V
motor6V reference plus supplier3–12V operating verified; full2S8.4V conditional on
actual4.2V/cell pack/charger. TB VM operating compatible in principle, not module
current/thermal PASS. Actual STM32/Bridge input/USB isolation still unknown; no
external+USB parallel connection or raw-pack board feed. [Migration review](../hardware/M10_POWER_MIGRATION_A_TO_B.md).
Next physical step: all-power-off component/label identification only. VM remains
disconnected; firmware/Voice/deadlines unchanged, no build/flash/reset/hardware IO.
F-01 deferred and RX diagnostic closed; essential safety/electrical readiness
and separate approval still required before ground operation.

**19December — one RX observation completed/reviewed; serial branch closed.**
Raw OBSERVATION_COMPLETE_ONLY/exit0,30.010613s; both ports closed, hostTX0.
10 recorded hashes plus reconstructed raw verified. Bridge4805bytes/0nontext;
Hand28002bytes/121nontext only in first chunk, then readable calibrated Neutral
through ending. Initial bad-prefix recurred; sustained session09 corruption did
not recur.14 settings snapshots stable115200/8N1,14 ownership snapshots ownPID only.
Root cause still UNRESOLVED; no claim reset/wire-level/exclusivity or reliability
PASS. No repeat diagnostic/extended serial work/F-01. F-01 remains DEFERRED /
INCOMPLETE / NOT VERIFIED; historical raw outcomes unchanged.
[Actual review](M10_RX_ONLY_ONCE_CLOSEOUT.md). Operator confirms three boards still USB-laptop powered;
next step is existing motor-power topology confirmation and physical assembly,
then minimum essential STOP/loss/no-restart review. No ground-power admission,
firmware/runtime change, build/flash/reset/readback or new hardware campaign.

**19December — F-01 deferred by operator; exactly one30s RX-only observation prepared.**
Use [approved one-command RX procedure](M10_RX_ONLY_ONCE_RUNBOOK_VI.md). Shared opener/firmware/VoiceV3/runtime
guards unchanged. New tiny observation helper reuses existing RX preflight/opener,
records raw RX +same-descriptor midstream settings +read-only fuser ownership.
One execution marker, no reopen/retry, no MODE/START/UDP/SWD/reset/flash and no
readiness token. Corrupt data is retained; observation completion is not control
PASS.9 focused fake-device/clock tests PASS; actual operator run remains pending.
After review do not start extended serial/F-01 work: prioritize independent physical
assembly/power, existing STOP/loss evidence and minimum missing safety, then separately
approved riderless ground readiness/demonstration. F-01 stays INCOMPLETE/NOT VERIFIED;
no powered ground approval and no waived safety guards. Raw history unchanged.

**19December — F-01 session09 serial admission ABORT; investigation timeboxed.**
35 original files preserved;0MODE/START TX, no VOICE ACK/capture/UDP. Hand09 raw
27592bytes/16996nontext,8-value alphabet, no readable calibration. Bridge becomes
readable after two initial bad chunks. Same single-descriptor57600→115200 edge
was applied/termios checked; initializer pin/final settings match successful
Held-source04. Thus the connection normalization has not resolved recurrence.
Root cause UNRESOLVED; no evidence-backed firmware/baud/timeout/guard correction.
Seven sessions/five old RX windows compared; exact raw replay +5focused tests PASS,
no full campaign repeat or new hardware execution. [Review/proposed next scope](M10_SERIAL_ADMISSION_TIMEBOX_REVIEW.md).
No new F-01 session prepared. Temporarily defer recovery verification while doing
independent power-off assembly/power planning. F-01/XSTOP/essential loss-no-restart
remain open; powered ground NOT approved. Existing accepted functions unchanged.

**19December — fresh F-01 session09 ready; initial VM-only wait120s.**
Session08 initial attestation expiry is user-reported;15 original preparation files
unchanged, no run.once/preflight/USB/serial/UDP receipts or saved ABORT/timeout trace.
Source ordering plus focused actual-run clock replay confirms expiry precedes all
hardware/NetworkManager/cleanup calls. Do not synthesize historical receipts.
Only initial VM OFF timeout is120s, guarded to pre-execution context. Other manual
prompts35s, PC pending10s/text20s, phase240s/capture300s and all runtime protections
unchanged.14 focused host tests PASS; prior full mock campaign reused, not repeated.
Fresh f01_recovery_vmoff_20261219_09 is unexecuted; same deployed images/VoiceV3.
[Current command](M10_INDEPENDENT_VM_OFF_OPERATOR_RUNBOOK.md). No firmware/build/flash/reset/readback/hardware IO/push.

# M10 — roadmap cuối: ưu tiên mô hình chạy thực tế

18December2026. Quyết định phạm vi mới của operator **thay thế** các yêu cầu mở rộng
ở roadmap cũ. Đây là mô hình luận văn không người ngồi; không tuyên bố chứng nhận
xe lăn hoặc độ tin cậy an toàn sản phẩm. Không tự thực hiện hardware/VM-ON.
[Bản roadmap trước quyết định mới, giữ nguyên](evidence/M10_SYSTEM/f01_streamlined_20261218_01/roadmap_before_reprioritization.md).

## Gói offline sẵn có để về nhà dùng ngay

F-01 hardware verification hoãn theo quyết định19December; các session lịch sử giữ
nguyên, không mở campaign tiếp sau diagnostic RX. Không có firmware/runtime change mới.
[Coverage thiết yếu](M10_MINIMUM_SYSTEM_COVERAGE.md),
[XSTOP offline/procedure0START](M10_XSTOP_OFFLINE_FINDINGS.md),
[checklist điện/cơ](../hardware/M10_PHYSICAL_INTEGRATION_CHECKLIST_VI.md),
[ground proposal8movement +measurement sheets](M10_GROUND_DEMO_PREPARATION_VI.md),
[obstacle deferred readiness](M10_OBSTACLE_DEFERRED_READINESS.md),
[technical reference cho LaTeX](../thesis/M10_TECHNICAL_REFERENCE.md).
4XSTOP pure-host checks PASS; fresh native obstacle-owner5cases/3976checks PASS,
không target build. Không có defect buộc đổi deployed source. Chỉ logic-supply/
assembly/current losses/ground measurements còn phải kiểm thật, không tự điền số đo.
Các proposal mới không cấp approval hardware; phase1F-01 vẫn là bước đầu khi về nhà.

## Đã có, không lặp lại bench để làm đẹp verdict

- HAND RF4 và VOICE Forward/Backward/Left/Right, deadman/active spoken STOP đã có
  functional closeout trong phạm vi unloaded-wheel. Giữ raw PASS/FAIL/ABORT riêng.
- Stationary Triple Click hai chiều và Held-source04 đã đóng phạm vi chức năng.
- M10.1 tooling, F-01/Triple Click software, các timeout/authority/STOP protections
  đang có vẫn được giữ. Không đổi VAD/Whisper/PI/transport để tối ưu chung.
- Deployed Hand diagnostic5b6f6d88/f463b1d8…475ee56; BridgeRF5a66b6413…488c;
  STM32F-01d839cf56…627a/STM32_OBSTACLE=0; PC Voice indoorV3 giữ nguyên.

## 1. F-01 hoãn; RX observation đã đóng

Operator19December đã hoàn tất một RX-only30s, không control/UDP/SWD/reset.
[Review raw/settings/ownership hoàn tất](M10_RX_ONLY_ONCE_CLOSEOUT.md);
**không lặp diagnostic, mở extended serial investigation hoặc F-01 campaign**. Không chuẩn bị
lại các session ABORT09/08/07/06; giữ nguyên kết quả và functional scope đã đóng.
F-01 recovery vẫn INCOMPLETE/NOT VERIFIED, không suy PASS vì đã có software tests.

Tiếp tục độc lập theo thứ tự: power/mechanical assembly→rà STOP/loss evidence→
minimum essential missing safety→ground readiness/approval→HAND+VOICE demonstration.
Không đổi STOP/authority/fault/deadline protections; không cấp powered ground khi
readiness điện/cơ và essential safety chưa đủ. F-01 deferral là scope disposition,
không chứng minh K0/Monitor recovery hoặc bỏ qua một fault thực tế đang latched.

## 2. Chỉ xác minh hệ thống tối thiểu còn thiếu

Dùng [evidence matrix có sẵn](M10_SYSTEM_VERIFICATION_MATRIX.md) làm tài liệu tra cứu,
không biến toàn bộ các hàng cũ thành campaign bắt buộc. Phạm vi chuyển mode dự kiến
là **stationary HAND↔VOICE**; active mode switching và full fault matrix không nằm
trong đường hoàn thành hiện tại. Không đổi logic arbitration/runtime đang có.

| Việc thiết yếu | Bằng chứng tái dùng / giới hạn | Bước ngắn nhất, song song lắp ráp |
|---|---|---|
| STOP hiệu lực | Bench deadman và powered spoken STOP đã accepted; không chạy lại các hướng | Chỉ kiểm đường STOP còn thật sự thiếu, tách tác động central khỏi ACK |
| M10-XSTOP-ACK-01 | Direct UDP STOP dưới HAND timeout; chưa chứng minh firmware lỗi hoặc nguyên nhân vật lý. [Review](M10_HAND_UDP_STOP_REVIEW.md) | Một phép kiểm idle VM-OFF,0START/direct STOP, timestamps/payload và telemetry để giải quyết hoặc xác định rõ action/ACK. Không ARM, không tăng timeout. Phải review kết quả trước admission chạy nền |
| Mất liên lạc / reconnect | Host proofs, các baseline/fail-closed hardware cũ và Voice source-loss282ms/off-tail có scope/identity lịch sử | Tái dùng đầy đủ; chỉ bổ sung thiếu hụt thiết yếu của output inhibition và no automatic restart trên đường điều khiển đang dùng. Ưu tiên VM-OFF và không tạo matrix loss/stress/range mới |
| Fault recovery | F-01 deferred, hardware incomplete; software đã verified | Giữ limitation và latching/fresh-authorization protections; không tự mở lại campaign sau RX observation |

Không có root cause đã chứng minh thì không redesign hoặc kéo timeout. Nếu defect
thực sự cản mô hình thì sửa hẹp, review riêng. Không coi một dòng ghi “limitation”
là bằng chứng STOP đã hoạt động; M10-XSTOP-ACK-01 phải được characterize bằng dữ liệu.

## 3. Ưu tiên tích hợp điện, motor và cơ khí

[Power evidence hiện có](../hardware/POWER_PROTECTION_STATUS.md) ghi lịch sử pack7.4V
nominal/~7V measured, buck motorVM nominal5V, fuse3A gần battery+, switch LM2596 OUT+
đến VM, common GND; bleeder10kohm và VM disconnected0V đã được báo trước đây. Đây là
**lịch sử cấu hình**, không tự suy ra wiring/điện áp mới của mô hình lắp hoàn chỉnh.
Đường nguồn logic regulated phải được xác nhận theo đấu nối thực tế; không suy ra
rail logic chỉ từ record của motorVM.

Checklist thực dụng trước khi đề nghị chạy nền: battery/branch distribution và
polarity; main motor cutoff/fuse dễ thao tác; rail logic/VM đúng và không sụt gây
reset khi motor tải; TB6612FNG/STBY default-off, common GND, motor/encoder đúng dây;
khung/bánh/caster/chốt giữ chắc, dây không vướng bánh, mô hình không người ngồi.
Tái dùng ảnh/số đo đã phù hợp; chỉ hỏi/số đo thêm đúng điểm chưa biết hoặc đã thay đổi.
Fuse type/current-limit response chưa đo không được gắn nhãn protection-certified.
Chưa có powered ground approval; xử lý readiness thực tế trước khi đề nghị.

## 4. Mô hình chạy nền, không người ngồi

Sau khi review các thiếu hụt hệ thống thiết yếu và readiness, giữ F-01 hardware
recovery deferred/unverified đúng scope operator chọn, chuẩn bị thủ tục
ngắn rồi xin approval riêng. Khu vực sàn trống, tốc độ/giới hạn motion đang có,
cutoff độc lập trong tầm tay. Không tái bench directions nếu không có thay đổi/lỗi.

1. HAND Forward/Backward/Left/Right và STOP trên mô hình lắp hoàn chỉnh.
2. VOICE các hướng và STOP, giữ manual confirmation, không auto restart.
3. Stationary Triple Click hai chiều trên mô hình, một demo thực tế dùng cả hai mode.
4. Đo ngoài góc quay90°; ghi góc thực/sai số, không gọi encoder odometry là đo độc lập.
5. Thu số liệu luận văn hữu ích với thao tác/thiết bị đo tối thiểu; chỉ công bố giá trị
   thực đo trong điều kiện đã nêu. Không cần nghiên cứu độ tin cậy thống kê.

Giữ quyết định đề tài: nhận giọng English; Forward/Backward liên tục trong cap hiện
có; Left/Right90° theo odometry; hai encoder bánh truyền động, không bánh đo độc lập.
Ghi khác biệt với giao nhiệm vụ gốc trung thực, không gọi là verification tương đương.

## 5. Obstacle sau khi mô hình cơ bản chạy được

Giữ M10.3 SOFTWARE-VERIFIED / PENDING PHYSICAL SENSOR VERIFICATION. Dành vị trí/gá,
dây và giao diện điện đã review cho hai VL53L0X trước/sau. Khi có module mới làm
acquisition, chất lượng/calibration, directional restriction, obstacle STOP/recovery
và build/deployment riêng nếu được duyệt. Hiện STM32_OBSTACLE=0; **không có obstacle
protection đang hoạt động**. Thiếu cảm biến không chặn lắp ráp cơ bản.

## 6. Hoàn tất và giới hạn công bố

Gom closeouts, raw result identities, số đo ngoài, ảnh/video mô hình và luận văn;
checkpoint/release local có chọn lọc, archive raw lớn đã verify, không xóa lịch sử
và không push nếu chưa được yêu cầu.

**IWDG/WWDG, independent CPU-hang protection/verification được HOÃN khỏi scope luận
văn hiện tại.** Không có autonomous CPU-hang hardware PASS; communication/loop
watchdogs không bao phủ CPU ngừng chạy. Ghi rõ giới hạn, không mở task watchdog mới.
Physical obstacle bảo vệ chưa có; ground accuracy, stopping under floor load và
power/mechanics vẫn cần bằng chứng thực tế. Không tuyên bố production safety.

Giữ F-01 deferred; sau kiểm hệ thống thiết yếu, dừng mở rộng software verification để tập
trung lắp ráp/chạy nền theo các bước trên. Optimizations, fault-injection toàn diện,
active switching matrix, stress/range/reliability study không phải điều kiện mới.
