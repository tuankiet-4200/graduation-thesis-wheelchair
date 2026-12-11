# B1 — Freshness & Hand Intent Hardware Retest Closeout

11/12/2026, Asia/Bangkok (UTC+7). **B1 FAIL / BLOCKED; functional PASS một phần.**
HARDWARE-ONLY trên `develop`, HEAD `277d4c2808ea805b6dc410d36273b3fb15e14f79`.
Không sửa firmware, rebuild, tạo candidate, stage/commit/push hoặc tích hợp Motion/B2.
VM được operator xác nhận ngắt vật lý; chỉ đánh giá logical authorization.
Operator đã nhả Hand, glove Neutral; mọi capture đã đóng. Không thao tác thêm.

## A. Firmware identities và flash verification

Nguồn duy nhất: [accepted manifest](evidence/B1_ICR/FRESHNESS_INTENT/software_20261211_01/final_manifest.json),
SHA256 `fbd0cf2e014c3cb8176435329beed3f63fdca13b9d86219e7f61f55fa82288ae`.
Full hashes của artifacts/configuration được kiểm tra trước flash và kiểm tra lại offline.

| Board | App BIN bytes | Full SHA256 | Kết quả |
|---|---:|---|---|
| Hand | 770640 | `3ff16a3d69d0b189a26249bd222a1cf819e0398cf858f62466ea90b467034278` | Flash một lần; 3 write hashes verified; boot ELF prefix `3904812a4` |
| Bridge | 757920 | `e15050e386c2af20659dbf2050f3e9aa87974c7b1f8d65f5cb9445d476409d39` | Flash một lần sau readback mismatch; 3 write hashes verified; boot ELF prefix `b1ea8ff4e` |
| STM32 | 9872 | `3350b11a94ee4c5fc87459e479d9f26ce9c00822013ac7bd141ca0120494bf0f` | ELF programming verify PASS; BIN readback 9872 bytes byte-identical |

Bridge ban đầu có app cùng kích thước nhưng SHA `c203103f9e614a28f8552c2b9f8d381ece3fdf4165e723b0b94e2d481e02e31a`,
bootloader cũng khác selected set. Vì identity không khớp nên không thể giữ nguyên Bridge.
Readback cũ được bảo toàn; không suy luận identity chỉ từ kích thước.

Selected ELF SHA256: Hand `3904812a458ace70d7226ccaa1c176230d4d1ae86015341c45a3dfd8e1530b2e`;
Bridge `b1ea8ff4ed3306b7daf7fbeed01769154b268bc7e177901893c1586cc95212d3`;
STM32 `aff0d5377829fbfff4896f6625ff50ee62098d4a0676738ce72584cc3df63d74`.
SDK configuration SHA256: Hand `473a761e023a8d5dce263f2f8ee3e06161e2157eebba8867827e2db27f534638`;
Bridge `5e6b8b410a218e56ed8477797407358020dfc73e72dd05cbc37253290a0a797c`.
STM32 ELF layout của selected image được dùng cho mọi snapshot, không dùng địa chỉ image cũ.

Manifest/preparation chứa build records từ software phase; không có build mới trong retest.
Programming/reset ban đầu nằm trong flash đã được cho phép. Các reset functional được tách riêng bên dưới.
Xem `preparation.json`, `bridge_retention_check.json`, `firmware_verification.json`,
`stm32_readback_verification.json`, `logs/flash_*.txt`, `raw/*readback.bin` trong session.

## B. Baseline và counters

Session: [session_20261211_04_freshness_intent](evidence/B1_ICR/hardware/session_20261211_04_freshness_intent/).
Physical preparation được xác nhận một lần: VM OFF, ba board cấp logic, UART/common GND/GPIO27 đúng/không đổi,
Neutral và cả hai nút nhả. Hand calibration PASS; session và periodic command path hoạt động.
Baseline 8020ms theo STM32: accepted +396, RX +23275 bytes, trung bình **20.253ms/accepted update**.
Đây là trung bình đếm, không phải phân bố jitter từng packet.
UART/parser/overflow delta đều 0; START/STOP delta 0 trong baseline.
Startup TRANSPORT2 tồn tại sau preparation, output vẫn inhibit. Preparation có UART/parser errors;
không lấy cumulative counters đó làm lỗi mới của từng functional phase.

| Cửa sổ | STM32 elapsed ms | Accepted delta | UART/parser/overflow delta | START delta |
|---|---:|---:|---|---:|
| baseline | 8020 | 396 | 0/0/0 | 0 |
| recovery_press + directions | 181725 | 8977 | 0/0/0 | 3 |
| stop_invalid | 119710 | 5898 | 0/0/0 | 2 |
| Hand loss/reconnect | 242208 | 11107 | 0/0/0 | 2 |
| reconnect recovery/fresh action | 139001 | 6873 | 0/0/0 | 1 |
| wrong-target reset (actually Hand) | 195199 | 9553 | 0/0/0 | 1 |
| confirmed Bridge reset #1 | 207502 | 10213 | 49/0/0 | 0 |
| confirmed Bridge reset #2 | 242106 | 11913 | 64/2/0 | 0 |
| final intent blocker | 228045 | 11268 | 0/0/0 | 0 |

Không có native RF MAC/callback/ticket counters đầy đủ qua console đang chạy; không báo RF errors=0.

## C. Recovery/session và các fault quan sát được

Năm **successful** K0 recoveries được counter xác nhận. Những K0 attempts khi chưa có fresh valid disabled
Neutral không làm counter tăng và không được tính là recovery thành công. K0 không tự START.
Bảng dùng STM32 ticks và full session IDs; các STOP/timeout giữa các hàng cũng có thể đổi session.

| Recovery | Tick đầu thấy recovery | Counter | Session sau recovery | Kết quả |
|---|---:|---|---:|---|
| startup TRANSPORT | 165940 | 0→1 | 9298872288284720917 | READY, START0 |
| early LINK_TIMEOUT | 346970 | 1→2 | 9298872288284720920 | BOOT_SAFE rồi READY; fresh press tạo intent |
| Hand loss, recovery khi held | 1246197 | 2→3 | 9298872288284721017 | READY, START7 giữ nguyên; cần release/new press |
| sau Hand Neutral reboot | 1905861 | 3→4 | 9298872288284721044 | READY; chưa đạt START mới |
| sau Bridge TRANSPORT | 2250561 | 4→5 | 9298872288284721056 | READY, START9 giữ nguyên |

Có early unexpected LINK_TIMEOUT1 tại tick192829, trước khi hoàn tất ca Neutral press.
Snapshot trước READY tại192506; snapshot fault đã chứa bản tin mới của session sau fault
(last_rx192815, beacon192760). Không thể dùng timestamp đã được cập nhật này để xác định deadline gây fault.
Stream vẫn tiến triển và UART/parser delta0 trong phase; chưa xác định actual source gap, beacon expiry hay
nguồn gián đoạn khác. Không coi đây là bằng chứng bug VALID0 cũ còn nguyên hoặc đã được giải thích.

Hand USB loss và Hand EN reset tạo LINK_TIMEOUT/safe-off như mô tả dưới. Bridge reset #2 đi kèm
UART/parser delta64/2 và TRANSPORT2 đầu thấy tại1933322. Các sự kiện này được giữ riêng,
không gán tất cả fault về một nguyên nhân. Không có Bridge FIRST_FAULT/FIRST_TIMEOUT mới trong log.

## D. GPIO, qualification, intent, bốn hướng và STOP

Log `btn[ok/raw/db/why/q/intent/age]`: raw0=LOW/pressed, raw1=HIGH/released;
db0=NEED_RELEASE, db1=RELEASED, db2=HELD. why5=WAIT_PRESS,6=WAIT_DIRECTION,7=ACTIVE.
Đã quan sát trực tiếp raw đổi theo nút, release/Neutral qualification `1/1/1/5/1/0`,
fresh press `1/0/2/6/0/1`, pending intent trên STM32, rồi START.
Không còn kết luận “intent luôn0” như episode cũ.

Fresh calibrated ambiguity/DWELL trước hướng đầu có thể giữ pending intent. Ví dụ Hand log
12:36:34.472–34.971 UTC vẫn raw0/db2/why6/intent1, sau đó FORWARD/ACTIVE lúc12:36:35.171 UTC.
Đây là sequence cùng clock console; không trừ nó với STM32 ticks để suy ra latency.

| Hướng | Command | Snapshot RUNNING/auth1 | Tick đầu xác minh trực tiếp | START cumulative |
|---|---:|---|---:|---:|
| FORWARD (roll âm) | 1 | `stop_invalid_181` | 669284 | 4 |
| BACKWARD (roll dương) | 2 | `recovery_press_452` | 460089 | 2 |
| TURN_LEFT (pitch âm) | 3 | `recovery_press_529` | 485102 | 3 |
| TURN_RIGHT (pitch dương) | 4 | `stop_invalid_277` | 700560 | 5 |

Mapping cả bốn hướng PASS logical, từ các press cycles độc lập. First FORWARD attempt chỉ thấy START/STOP
counter giữa hai snapshots nên không dùng nó thay bằng chứng RUNNING command1; thử thất bại được giữ nguyên.
Tổng cuối START9. Output vẫn inhibit cả khi authorized1.

Physical release-to-STOP được quan sát trong các independent direction cycles. Return-to-Neutral khi held
cũng hạ command/auth về0, thu hồi intent; nghiêng lại khi vẫn giữ không tự resume.
Trong group `stop_invalid`, RIGHT thực tế về classifier Neutral; group này riêng lẻ **không đủ chứng minh**
classifier AMBIGUOUS khi RUNNING, dù operator báo hoàn tất thao tác diagonal.
Bằng chứng trực tiếp INVALID khi RUNNING nằm ở `hand_loss_held_boot_225→226`, trước lúc rút USB:
Hand916084 FORWARD/ACTIVE/raw0/intent1 →916284 INVALID/DWELL/need_neutral1/raw0/intent0;
STM32 RUNNING/auth1/START6/STOP10 → command0/auth0/START6/STOP11, session đổi, fault0.
Các fresh INVALID reports tiếp tục được nhận trong BOOT_SAFE với fault0, không duy trì motion authority.
Xem `functional_extract.json`; không gán invalid đó là communication loss.

## E. Timeout, reconnect, held-at-boot và reset safety

Hand USB mất khỏi host lúc12:42:01.093771 UTC, xuất hiện lại12:42:18.384282 UTC: **17.290511s**.
Operator giữ nút qua mất nguồn/reconnect, đưa Neutral sau khi rút. Đây là USB observation times,
không phải timestamp chính xác ngắt nguồn hoặc đo stopping vật lý.

Trước loss: snapshot379 tick999460, RUNNING FORWARD/auth1/START7, accepted45635.
Sau loss: snapshot380 tick999795, LINK_TIMEOUT1, command0/auth0/intent0, accepted45636;
last admitted receive999473, beacon999400. Theo contract chưa đổi:
beacon deadline999560 (=+160ms) sớm hơn receive deadline999673 (=+200ms).
Evidence phù hợp genuine source silence; accepted đứng yên trong cửa sổ mất Hand.
Tick latch chính xác không được bắt: hai snapshots bao quanh transition cách335ms.
Không dùng335ms làm STOP latency hoặc nói đã đo chính xác deadline execution.

STOP counter/session churn tăng mạnh trong cửa sổ source absence (phase STOP delta86, phần lớn khi mất Hand).
Điều này được ghi nhận; chưa xác định cause/ticket của từng STOP từ console hiện có.
Sau reconnect reception trở lại nhưng fault vẫn latch; held/Neutral và K0 không tự START.
Sau release/Neutral/new press: intent1, START8/FORWARD, release STOP — logical no-auto-resume PASS.
Raw/debounced trace sau reconnect có khoảng không đọc được, nên held-at-boot dựa operator report + STM32
flags/intent/START, không phải continuous GPIO trace.

Lượt mang tên `bridge_reset` thực tế operator reset **Hand nối MPU6050**; đã hỏi và lưu correction.
Hand boot ID đổi, Bridge ID không đổi, safe-off/timeout/no-auto-start quan sát được từ RUNNING.
Sau đó Hand liên tục VALID0 mặc dù reception còn chạy; chưa biết nguyên nhân acquisition/calibration cụ thể.
Một Hand reboot tại Neutral/nhả phục hồi fresh VALID1/release eligibility. Không quy lỗi operator hoặc GPIO.

Hai lần reset đúng Bridge có boot-ID transitions:
`9b8ee0e1eddeb2e3 → f53501ae9ad9480a → 9629679917493d67`.
Đều safe-off, không tự START. Tuy nhiên **cả hai chưa có verified RUNNING trước reset**;
không đánh dấu active Bridge-reset safety PASS. STM32 reset-from-RUNNING **NOT RUN** vì blocker bên dưới.
Initial STM32 programming reset không thay thế functional reset test.

## F. Blocker cụ thể và giới hạn root cause

Sau successful recovery thứ5, release/Neutral qualification và press đều hoạt động.
Ở lần này pending intent bị thu hồi trước khi operator nghiêng:

| Evidence | Trước | Sau |
|---|---|---|
| Hand uptime ms | 131991 | 132499 |
| Classifier | NEUTRAL/OK, calibrated | NEUTRAL/OK, calibrated |
| raw/db/why/q/intent | 0/2/6/0/1 | 0/0/3/0/0 |
| STM32 snapshot | `armed_for_resets_206` | `armed_for_resets_207` |
| STM32 tick | 2270906 | 2271226 |
| Session | 9298872288284721056 | 9298872288284721057 |
| STOP / START | 122 / 9 | 123 / 9 |
| Fault / command / auth | 0 / 0 / 0 | 0 / 0 / 0 |

Sau đó Hand134229 AMBIGUOUS/border,134729 DWELL,134929 FORWARD/OK nhưng intent vẫn0/NEED_RELEASE.
Không START ở lượt cuối vì pending intent đã mất trước first direction; chưa biết **vì sao** nó mất.
Command reception tiếp tục: accepted107349→107360 giữa hai target snapshots; phase +11268,
UART/parser/overflow delta0. Không phải bằng chứng actual total communication loss tại blocker.
508ms là khoảng giữa hai Hand log samples, không phải exact cancellation latency.

Đã xác nhận STOP được xử lý và session đổi; latest_packet ở snapshot sau đã bị Bridge HELLO ghi đè.
Không xác định sender/trigger STOP từ evidence này. Hai rawLOW observations không loại được bounce/release
ngắn, acquisition freshness/hard invalid, RF interruption hoặc session/STOP event ở giữa hai samples.
**Chưa chọn root cause, chưa triển khai correction.** Đây là availability blocker đủ để dừng test còn thiếu.

Bridge console không có FIRST_FAULT hoặc FIRST_TIMEOUT trong cả3 boot segments.
Một Hand log why8/RF_HOLD được bắt; sau đó traffic tiếp tục, không chứng minh permanent TX lock.
Không có native ticket/message type/deadline/completion trace để phân loại late callback với missing callback,
hoặc gắn RF_HOLD đó với STOP cuối. Không tuyên bố RF callback recovery đã được xác minh đầy đủ.
Không tăng timeout50/160/200ms và không quay lại RF diagnostic trong task này.

## G. Observation limitations và trạng thái cuối

5158 live HOTPLUG snapshots đều quan sát output inhibit, STBY latch/input LOW, TIM4 clock OFF.
Đọc status/runtime khi MCU vẫn chạy, không halt/reset/write trong observation. Runtime hai lần đọc bằng nhau
1136 snapshots; **không có equal-even publication pair**. Vì vậy field correlations không phải atomic event trace.
Console gesture cadence500ms/transition cũng có thể bỏ mất cause giữa samples. Không đo tight logical STOP
latency; chỉ có bracket trên STM32 clock khi phù hợp. Không suy ra physical motor stopping latency/safety.

Hand console sau USB reconnect có1627326 raw bytes nhưng0 decoded lines; giữ nguyên raw, không diễn giải
thành diagnostic values. Khi operator đã nhả/Neutral, host console được reinitialize đúng một lần
(DTR/RTS false, baud9600→115200 để khôi phục CP210x). Port-open đi kèm **observed Hand boot mới**;
đây là observer intervention, không tính là intentional reset-safety PASS. Restored log đúng selected ELF,
calibration PASS (một window restart), raw/button diagnostics đọc lại được.
Cả4 captures đã có ended_utc/hash; initial Hand SerialException trùng intentional USB removal.

Final tick2434971: READY/fault0, command0/auth0/intent0, accepted115456, START9, STOP123,
recoveries5, UART2697/parser5/overflow0 cumulative. Session9298872288284721057,
Hand15237620614492355415, Bridge10820293486952660327. VM tiếp tục ngắt vật lý.
Operator xác nhận nhả Hand/Neutral, không thao tác thêm; captures đóng lúc20:05:39 UTC+7.

## H. Evidence, Git và acceptance

[Machine verification](evidence/B1_ICR/hardware/session_20261211_04_freshness_intent/verification.json),
[blocker trace](evidence/B1_ICR/hardware/session_20261211_04_freshness_intent/blocker_extract.json),
[functional trace](evidence/B1_ICR/hardware/session_20261211_04_freshness_intent/functional_extract.json),
[operator events](evidence/B1_ICR/hardware/session_20261211_04_freshness_intent/operator_events.json).
Raw console/snapshot logs, phase summaries, flash/readback and preparation đều nằm trong cùng session.
`reproduction/analyze_closeout.py` và `reproduction/check_closeout.py` chỉ đọc evidence offline;
`closeout_inventory.json`, `preservation_after.json`, `closeout_check.txt` ghi kết quả integrity.
`watch_reset.py` chỉ được chuẩn bị và **chưa chạy**. Không có hardware capture mới lúc closeout.

11468 historical evidence/archive files và accepted artifact/config hashes được bảo toàn.
88 source/checkpoint files được so với preflight;87 giữ nguyên, chỉ PROJECT_STATUS được cập nhật closeout
và bản cũ đã lưu byte-identical. Dirty B1/M9 workspace có sẵn được giữ nguyên; index empty,
branch/HEAD không đổi. `git_status_before.txt` / `git_status_after.txt` ghi trạng thái thực tế;
không nhầm toàn bộ diff có sẵn là thay đổi của hardware task. Task chỉ thêm session/evidence helpers,
closeout này và cập nhật PROJECT_STATUS. Không sửa firmware, không rebuild; host firmware suites không chạy lại.
Offline checks là kiểm tra evidence, không thay thế hardware acceptance.

| Acceptance | Verdict |
|---|---|
| Exact artifacts/flash/readback, calibration/session, raw/deb/qualification/intent | PASS quan sát |
| Bốn hướng độc lập/START, release STOP, return Neutral STOP | PASS logical |
| Fresh ambiguity trước direction; INVALID khi RUNNING revoke | PASS trong captured sequences |
| Genuine source silence safe-off; reconnect/held boot no auto-resume; fresh-action restart | PASS logical, GPIO trace gap đã nêu |
| Hand reset safe-off; K0 recovery không auto-start | PASS quan sát, invalid-after-moving-reset limitation |
| Bridge reset từ RUNNING | PARTIAL; precondition chưa đạt |
| STM32 reset từ RUNNING | NOT RUN |
| Detailed RF late/missing callback recovery | NOT FULLY VERIFIED; không có permanent lock được chứng minh |
| Repeatable pending intent giữ tới first direction | FAIL/BLOCKED ở lượt cuối; cause chưa xác định |
| B1 tổng thể | **FAIL/BLOCKED — chưa chuyển B2** |

## I. Đúng một bước tiếp theo

**Review closeout này và trace thu hồi pending intent trước khi quyết định công việc tiếp theo.**
Dừng tại đây; không correction hoặc thử hardware thêm trong task này.
