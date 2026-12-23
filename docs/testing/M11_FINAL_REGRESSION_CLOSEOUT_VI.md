**24/12 — DEPLOYMENT IDENTITY PASS; chức năng corrective chưa retest.**
Hand session `final_regression_hand_20261224_10` full byte/SHA256 PASS, span856064byte
bảo toàn (198chunk post-write tái sử dụng +11chunk mới, không gọi là all-live một
session). STM32cap30 `final_regression_deploy_20261223_01` full live identity PASS;
Bridge không đổi. [Acceptance hợp nhất](evidence/M11/final_regression_20261223_01/deployment_acceptance_20261224.json)
giữ exact hashes và các receipt ABORT/partial-write/rollback. Các phần NOT DEPLOYED
và lệnh nạp bên dưới là lịch sử; **không chạy lại nạp firmware**.

Giữ VM rời, Hand có nguồn/deadman thả/Neutral đã lưu; APK Listening OFF, không mode
request lúc kiểm RAM. Lệnh dùng đúng layout mới, không reset/START/ARM/K0:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_m11_final_regression.py idle \
  --stm32-session docs/testing/evidence/B_LITE/hardware/m11/final_regression_deploy_20261223_01 \
  --session docs/testing/evidence/B_LITE/hardware/m11/final_regression_hand_20261224_10
```

PASS chỉ xác nhận current idle/output-off/stationary/zero START. Nếu FAULT/gate fail,
giữ evidence, không tự K0/reset. Sau review tiếp tục short3 hai chiều ngoài Neutral;
HAND powered cần approval riêng. Không lặp calibration/NVS power-cycle chỉ để có
verdict sạch. Giữ hạn chế VOICE reliability và current/thermal đã ghi.

**Cập nhật sau khi nhận log Android:** [Đã phân loại34oversized/28accepted và chuẩn bị APK1.5](M11_ANDROID_BOUNDED_SPEECH_VI.md). Phần C bên dưới giữ mốc review trước khi có log; Hand/STM32 candidates và manifest của tài liệu này không đổi.

# M11 — correction HAND/Triple, Android powered còn chờ log

23/12/2026 · **SOFTWARE VERIFIED / BUILT / NOT DEPLOYED**.
Baseline thực đã accepted: Hand session11, STM32 Mode Release cap30, Bridge Mode
Release, APK1.4; K0 recovery02 PASS. Không coi candidate mới là đã deployed.
Mọi nguyên bản capture/PASS/FAIL/ABORT, manifest và rollback được giữ nguyên;
inventory raw mới tại `evidence/M11/final_regression_20261223_01/raw_inventory.json`.

## A. Triple Click VOICE→HAND: failure boundary đã chứng minh

Đã đọc toàn bộ69980byte raw/679lines của `triple_voice_hand_rx_8lp53o4n`, đối chiếu
raw hex/line timestamps; không chỉ đọc đoạn cuối. Startup có NVS RESTORED, không
corrupt RX chunks trong receipt. Một REQUEST đầu không có ACK; gesture sau có
`query=1`/outcome5 actualHAND, đây là reconciliation chứ không toggle thất bại.

Gesture2: CLICK COMPLETE tại app tick13987ms, REQUEST query0; Hand nhận correlated
RESULT actualVOICE/outcome1 epoch`4e2e3b2320d28e0a` tại log14563ms. Sau đó có **7 lần**
calibration PREVIEW→FAILED GYRO→CLICK ELIGIBILITY_LOST trong press3. Ví dụ:

| Log/app timestamp | Sự kiện |
|---|---|
| `I(20986)`, click20513 | Release2; press123ms, count2 |
| `I(21056)`, click20583 | Press3 debounced, gap70ms |
| `I(21073)` | Calibration PREVIEW |
| `W(21074)` | Calibration FAILED GYRO |
| `I(21075)`, click20602 | Click rejected sau39ms press3, không COMPLETE/REQUEST |

Tại các lần log28703/32373/45613/50193/52454 cũng cùng pattern; nhiều lần mask
`e=3ff` vẫn hủy gesture vì `cal_cancelled` được đưa vào eligibility của short click.
Đây là **lỗi coupling giữa preview calibration và mode click**, không phải central
từ chối hay APK chỉ hiển thị sai. Preview ổn định gyro≤5dps; mode/raw validity vẫn
cho phép gyro norm≤120dps và accel norm0.8..1.2g, không nên dùng tiêu chuẩn calibration
để phủ định mode click khi raw-valid còn đúng. Không thay bất kỳ ngưỡng nào.

Cuối log56655 là sự kiện khác: `RAW_IMU_INVALID`, mask36f (bits0/1/2/3/5/6/8/9 có;
ready bit4 và state-range bit7 thiếu), state0, RFage18ms/sampleage2ms, hold1,
debounce0/0/0, active0/0. Đây không phải press hoàn thành: p124ms là thời điểm bị
hủy. Mask không có bit raw_valid; log calibration chứng minh predicate đó false,
nhưng sample raw đúng thời điểm này không được logger500ms lưu. Các MPU lines lân
cận và NEUTRAL sau đó không đủ xác định norm/gyro/I2C tại sample lỗi. Giữ nguyên
raw-invalid rejection; không suy sensor hỏng hoặc phủ định event bằng sample sau.
Các GAP_SHORT/PRESS_SHORT/RELEASE_BOUNCE trong capture vẫn là rejection hợp lệ.

Correction `firmware/esp32_hand/main/app_icr.c`: mode short-click chỉ dùng physical/
mode-safe hiện hữu; cal_safe và failed generation vẫn độc lập chặn mọi calibration
commit/NVS. Giữ reservation từ first edge, no-motion prefix,20ms debounce, cooldown,
60–400ms/60–600ms/2s timings, mode prefix, actual ACK, replay policy. Thêm edge-only
PREVIEW_REJECTED, SUBMIT accepted/epoch và raw/mode flags khi rejection; không log
mỗi vòng. Long hold thất bại không thể rơi thành toggle hoặc tự apply reference.

## B. HAND movement: regression source đã tái hiện qua actual loops

`icr_lite.c` nhánh V2 restrictive transition trước Mode Release so `flags==ICR_PRESS`
(4). Bridge mới piggyback input witness: frame motion có flags4 trở thành28
(`PRESS4|INPUT_VALID8|INPUT_HELD16`). Central không vào restrictive-pause; rơi xuống
`!VALID`→revoke vì đang có intent. Epoch/hand-control mất trước directional START.

Reproducer central phát chuỗi released9→fresh press Neutral31→restriction28→direction7;
baseline thất bại tại restriction. Reproducer **actual Bridge main loop + actual
central core** phát đúng metadata từ RF, baseline không tạo được START; candidate
tạo đúng1START rồi release off. Hand main-loop ordinary tests vẫn qua fresh Neutral/
press,4directions/transitions/deadman release/loss và sustained>30s trong host model.

Correction chỉ `firmware/common/icr/icr_lite.c`: so ba bit motion VALID/ENABLE/PRESS;
mode-input metadata không làm mất semantics PRESS-only, vẫn yêu cầu current intent
và established hand_control. Wrong intent vẫn revoke, không biến input witness
thành Neutral hoặc cấp authority. Voice paths/deadlines không sửa.

**Giới hạn kết luận hardware:** chưa có snapshot sau lần HAND powered mới để chứng
minh chính frame28 gây lần không quay của operator. Đây là defect nguồn xác định và
host tái hiện được, cần current fault capture trước reset và thử candidate sau review.
Nghi vấn flags9 tại UART recovery đã loại khỏi correction: actual Bridge chỉ gắn
witness khi recovery không active, nên chưa có bằng chứng phải sửa/nạp Bridge.

## C. Android powered: chưa có log APK1.4 mới

Operator xác nhận năm lệnh từng chạy và khoảng4/5lượt lỗi, thường Left/Right; giữ là
quan sát, không gán ASR/transport/Monitor. Worktree hiện chỉ có log Android cũ
`android_asr_ACoM2F`, không có session tương ứng thử powered mới. Grammar hiện đã
nhận `left/right/turn left/turn right`. JNI có measured thread2/4/6, greedy1,
audio_ctx256, stale generation và2s job guard; không sửa ASR từ symptom này.

Recovery speech chỉ dành local ASR và fresh actual off proof; genuine fault/UNCERTAIN
vẫn protected. Cần transcript/ASR_BEGIN-END/native metrics/TX-RX/STOP origin từ **log
đã có trên phone**, không yêu cầu thử powered lại để tái hiện. Không có APK mới.

VM rời, chưa reset: lấy current central RAM (đúng accepted deployed ELF, không nhầm
candidate layout; helper độc lập với dirty source pin):

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/read_m11_deployed_current.py
```

Xuất session Android sẵn có qua ADB, không tạo movement/mic session mới:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
m11_logs=$(mktemp -d "$PWD/docs/testing/evidence/B_LITE/hardware/m11/android_final_review_XXXXXX") && \
.m11-deps/android-sdk/platform-tools/adb -d pull /sdcard/Android/data/org.thesis.voice/files/sessions "$m11_logs/" && \
printf 'Evidence: %s\n' "$m11_logs"
```

## Software verification và build

Ba failure reproducer baseline giữ nguyên, exit−6 actual: preview-GYRO collision,
central metadata restriction, actual Bridge motion/no START. Candidate **80native
executions normal+ASan/UBSan PASS**, gồm mode held/stale/fault/authority/epoch/replay,
both directions outside-Neutral, raw-invalid rejection, calibration interruption,
reference-retention, rearm và actual M11 control/Voice paths. **2manual/NVS native
executions PASS**. **6deployment/mock test methods PASS** gồm UID/readback failure,
before-flash fault preservation, no Bridge IO, Hand full bytes/NVS, post-write
read-only resume/no second write, candidate-layout idle gate. Không target IO.

Hand ESP-IDF5.4.1 và STM32 cap30/40/50 build PASS, jobs1. STM32 no warning; Hand chỉ
known BT Kconfig visible-if warning, không C compiler warning. Hand app_main frame
768byte như baseline, effective sdkconfig/partition SHA không đổi; app784128/1MiB,
còn25% partition. STM32 app40196byte, data124/BSS11592byte; không target stack HWM/
WCET/thermal claim. Generated bootloader rebuild có hash khác, **không được deploy**;
chỉ app, so preservation span trước/sau để giữ installed bootloader/NVS/partition.

Manifest: [deployment_manifest.json](evidence/M11/final_regression_20261223_01/deployment_manifest.json).
Chỉ hai file firmware khác candidate deployed; Bridge/app/UI/ASR/deadlines/PI/
target30RPM/startup assist/calibration code/NVS schema giữ nguyên.

| Candidate | Bytes | SHA256 |
|---|---:|---|
| Hand | 784128 | `df235263be185433faa99c855f2792eef259de373293fb480999791ec9e7d1c9` |
| STM32 cap30 | 40196 | `98f1ba93072f155f41c660fbf1ad4ad3137214407a9e8f998969b3fed56b0527` |
| STM32 cap40 | 40196 | `dfa838fafc1dabda2db08aa15f03fcc8b181522e0234173c1d150bb16d4d4224` |
| STM32 cap50 | 40196 | `30b146d63dea9ae2523ad9abe9b7ab50702888b0f135c9f998429ac7df772dac` |

## Nạp sau review — chỉ STM32cap30 rồi Hand

VM rút/cutoff OFF; giữ Hand/Bridge/STM32 logic powered. Đóng Android/PC/console/
debugger, không thêm target supply. Lệnh bên dưới là chuẩn bị operator-only;
Codex chưa nạp/reset hardware. Chưa dùng cap40/50 hoặc powered admission.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_m11_final_regression.py stm32 \
  --session docs/testing/evidence/B_LITE/hardware/m11/final_regression_deploy_20261223_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_m11_final_regression.py hand \
  --stm32-session docs/testing/evidence/B_LITE/hardware/m11/final_regression_deploy_20261223_01 \
  --session docs/testing/evidence/B_LITE/hardware/m11/final_regression_hand_20261223_01
```

STM32 kiểm SN/UID, lưu current first-fault/snapshot **trước flash**; fault/output/
stationary bất thường sẽ chặn, không dùng flash để xóa fault chưa review. Sau write
verify/full byte/SHA PASS mới đến Hand. Hand giữ manual BOOT/EN đã thành công:
**chờ ACTION**→giữ BOOT Hand→nhấn/thả EN→đợi1s→thả BOOT→Enter; lặp đúng cue khi
planned reconnect16chunk/handoff. Kiểm magic/MAC115200→19200, đọc span đủ, chỉ ghi
sector application khác, ROM digest từng sector, full byte/SHA và neighbors. Không
erase-all/NVS, không SDK parser suppression. Chỉ reset Hand application sau PASS.

Nếu read transport ngắt, giữ session/receipts. Tool có `--resume-from` cho PRE cache
và POST verification-only sau khi đầy đủ sector-write proofs; không ghi lại sector
do readback fail. Không tự chạy retry hoặc rollback. Không dùng cache candidate cũ
vào generation này. Không reflash Bridge/APK hoặc truy cập Bridge port.

Rollback giữ image Mode Release đã accepted (`Hand1d1458ab…`, STM32cap30
`3e9563f0…`) và toàn bộ manifests/receipts. Rollback không tự chạy; khi cần phải
review riêng, chỉ affected app và bảo toàn NVS. Known limitations vẫn giữ.

## Kiểm VM-OFF ngắn, rồi powered sau approval riêng

Sau hai identity PASS, giữ VM rời, deadman thả/Hand Neutral, mở APK Listening OFF.
Kiểm current output bằng đúng layout candidate mới:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_m11_final_regression.py idle \
  --stm32-session docs/testing/evidence/B_LITE/hardware/m11/final_regression_deploy_20261223_01 \
  --session docs/testing/evidence/B_LITE/hardware/m11/final_regression_hand_20261223_01
```

1. Actual HAND/IDLE hoặc READY/no-fault/output-off/START0. FAULT→giữ evidence,
   không tự K0/reset để vượt gate.
2. Hand cố định ngoài Neutral: Android đổi hai chiều, một short3 HAND→VOICE,
   thả≥1s, một short3 VOICE→HAND; xem actual central/app ACK, không chỉ UI highlight.
   Short3 không được ghi NVS; preview failure không được hủy short3 còn raw-valid.
3. Khi stationary actual VOICE và PC Voice đóng, một calibration intentional ở
   orientation operator chọn:2short +third hold≥3s. Cần SUCCESS STORED, rồi release/
   new Neutral/fresh press. Không giữ3s trong phép thử short3. NVS schema/algorithm
   giữ nguyên; power-cycle persistence đã có evidence trước, không bắt buộc lặp
   chỉ để đổi campaign verdict. Không tạo START ở VM OFF.
4. Chạy lại idle cùng command: zero START/output-off/no-fault, không serial Bridge.
   Lưu app logs và Hand logs nếu operator đã mở; không campaign mới.

Sau scoped VM-OFF PASS/review và **approval powered riêng**: bánh nâng chắc, không
người, cutoff độc lập trong tầm tay. Actual HAND→released/new Neutral→fresh press,
Forward ngắn rồi release STOP trước; nếu tốt mới B/L/R. Kiểm target±30RPM và actual
rotation; không tăng PWM để bù authority lỗi. Dừng ngay fault/unexpected movement/
comm loss. Continuous>30s chỉ nếu fixture/motor/driver phù hợp; current/thermal chưa
verified. Không dùng bench rotation để khẳng định ground90°.

VOICE dùng APK1.4 bình thường, giữ automatic execution/continuous listening, chỉ
Start Listening sau actual stationary VOICE/STOP readiness. Một F→spoken STOP rồi
B/L/R nếu không abnormal; không cần lặp test chỉ để tái hiện. PC có thể dùng normal
`bash tools/voice/scripts/run_ready_device_mic.sh`, không acceptance launcher. Bất kỳ
ASR_ERROR/FAULT/UNCERTAIN/BLOCKED bất thường: cut/rút VM, giữ logs, không auto recovery/
replay/START. Phân loại lỗi Android từ log đã yêu cầu ở trên trước điều chỉnh nó.

Mục tiêu50% giữ trong roadmap, nhưng chỉ xét sau chức năng30% đạt và có dòng/nhiệt
motor/driver phù hợp. Chưa deploy40/50, chưa chốt M11 hoặc bắt đầu M12 sensors.
