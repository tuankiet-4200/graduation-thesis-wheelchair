# HAND Phases2–5 — HOLD đã được gỡ, review phụ thuộc trước implementation

21/12: VOICE functional/MODE_WAIT hardware PASS đã review. Sau local checkpoint
PC-only +evidence, chuyển sang các thay đổi HAND đã được duyệt. Tài liệu này là
**implementation preparation**, chưa sửa/build/deploy firmware. Không đổi protocol,
Bridge hoặc Voice nếu không có lỗi cụ thể. Deployment luôn cần phê duyệt riêng.

## Các ràng buộc hiện tại từ source

- Hand `app_icr.c` chạy ordinary deadman trước observer `tc_step`. Eligibility toggle
  yêu cầu link/challengefresh +calibratedready +samplefresh +Neutral. Released STOP
  được publish trước mode request/diagnostic. ACK chỉ reset authority, không motioncredit.
- `triple_click.c`: debounce20ms, press60–400ms, gap60–600ms, total2000ms,
  request sau release thứ3 đã debounce. `hand_mode.c` giữ request serial/attempt,
  correlated central result, UNKNOWN/query và anti-replay; tái sử dụng nguyên semantics.
- `mpu6050_idf.c` sampler là owner duy nhất classifier; hiện tự gọi
  `hg_begin_calibration()` khi startup. `hc_snapshot_t.ready` phụ thuộc reference
  đãcal/need_neutral; không dùng ready đó làm điều kiện bắt đầu manualcal khi thiếu
  reference. `hg_begin_calibration` hiện xóa struct/reference nên không dùng trực tiếp
  lên active reference nếu phải giữ reference cũ khi lầncal mới thất bại.
- RF5 config `sdkconfig.b_lite`: Neutral12°, entry14°, directiondwell120ms,
  Neutral40ms; không lấy default helper20°/10° làm deployed config.
- `icr_motion.c` dùng budget B2_HAND_DEMO_MS30000 và authorization+1000; backend
  `motion_controller.c` còn max_run30000/max_authorization31000, deadline equality,
  duration check. Xóa một macro không đủ cho continuous HAND.

## Xung đột gesture và cách tách tối thiểu

Dùng một bộ phân xử local button/gesture trong main loop; STOP-release luôn chạy
trước. Shortclick prefix và mode request không được sinh direction authority.
Normal held deadman không có prefix vẫn dùng input hiện tại; không chèn3s vào
normal control. Một khi prefix short-click được nhận diện phải inhibit HAND command
publication/revoke intent, không chỉ ẩn UI; không phát lại state/command giữ từ trước.

| Chuỗi | Kết quả duy nhất | Bắt buộc không xảy ra |
|---|---|---|
|1/2shortclick rồi hếtgap|Hủy prefix, thả/Neutral rồi fresh press|Không switch/cal/replay|
|2shortclick +thirdhold ≥3000ms|Candidate calibration, không mode request|Không motion trong calibration|
|Thirdshortrelease|Tiếp tục chờ click4|Không old Triple Click, không calibration|
|4short releases|Mode request sau release4 debounce|Không calibration|
|3rdhold dài nhưng <3s, bounce, missingedge|Reject/reset, fresh input|Không coi là4click hay autorun|

Fourclick vẫn có thể làm tự nhiên trong2s (vd4×150ms +3×150ms +debounce);
không tăng2000ms chỉ để chấp nhận mọi tổ hợpmaxpress/maxgap. Khi2click hợp lệ rồi
bắt đầu thirdhold, nhánh calibration riêng không được bị timeout2s hoặc reject
presslong400ms của nhánh shortclick.3s là hold liên tục; sensor stability phải được
đánh giá, không chỉ counter thời gian. Candidate có thể tích lũy trong hold nhưng
không publish/persist thành công trước3s; release sớm, inputinvalid hay unstable
không commit. Xử lý ranh giới2999/3000/3001ms và tickwrap rõ ràng.

Calibration không đòi pose mới trùng Neutral cũ; cần raw valid/fresh/stationary IMU,
không bypass ACCEL/gyro/POSE safeguards. Chỉ vào calibration khi nonmoving và không
có motion authority sống; dùng published central challenge/state hiện có để chặn
cal khi active/unknown, không chế mode protocol mới. Gesture trong Neutral cũ có
thể latch calibration prefix rồi cho đổi sang pose mới. Nếu không có reference,
chỉ calibration path hoạt động, mọi ordinary control giữ inhibited. Không được
coi các click đầu ở một directional pose là đảm bảo không actuation: main-loop test
phải kiểm cả prefix recognition và deadman; entry contract phải chặn trường hợp
này, trước khi cấp phép firmware deployment.

## Commit/test tách được theo phụ thuộc

1. **Manualcal core +gesture arbitration:** sửa common/input observer, Hand app,
   sampler và local mailbox request/result. Giữ sampler là soleowner, không gọi
   trực tiếp classifier từ taskRF. Candidate/reference cũ tách rõ, failcal không
   overwrite; sau success/failure vẫn release+freshNeutral+press, không restart.
   Test sequence arbitration tại actual Hand main-loop host fixture, không chỉ
   isolated button test; release STOP, RFexpiry/invalid IMU, normal deadman, missingref.
2. **NVS persistence:** blob riêng có version, length, finite/range, mounting/profile
   identity và integrity; dùng ESP-IDF NVS atomic commit. Load không làm reference
   thay đổi theo tư thế boot. Init NVS hiện ở espnow_link, không tự erase. Missing/
   corrupt/incompatible/IOerror thì inhibit; failed newcal không overwrite blob tốt.
   Một save cho mỗi success, không write trong polling. NVS operation chỉ khi off;
   không block đường STOP/RF owner. Mock read/write/commitfail/powerloss/truncatedblob,
   runtime lẫn persisted fallback đều cần fresh rearm. Test persistence không đòi
   power-cycle board trong task offline.
3. **Fourclick finalized +threshold:** toggle release4, modeACK/replay giữ nguyên.
   `hg_config_t` thêm Backward entry riêng13° khi mapped direction là BACKWARD;
   Neutral12, F/L/R14, max60, dwell40/120 không đổi. Test12/13/14 boundary, diagonal,
   hysteresis trên12°, noise/tickwrap và INVALID/POSE cần releaseNeutralfreshpress.
4. **HAND continuous F/B:** adapter và backend thêm explicit source-scoped continuous
   operation, không kéo duration lênUINT_MAX hay bỏ deadline toàn hệ. Chỉ HAND F/B
   qua liveauthority/proof/deadman hợp lệ mỗi bước; thay duration/fixed backend grant
   envelope tương ứng, generation vẫn duy nhất. Không gia hạn từ packet stale,
   không re-START để giả continuous. HAND turn90° vẫn finite/completed, VOICE4s và
   ARM500ms nguyên. Per-step proof/STOP/fault/encoder/PI/Monitor giữ nguyên.
   Host test >30s và uint32wrap, mấtproof/deadman/invalid/STOP/modechange/fault phải
   off và không restart khi reconnect. Không sửa timeout/cap của nguồn khác.

Các bước1/3 chung arbitration phải review cùng nhau trước release để không có bản
trung gian vừa calibration vừa oldTriple. Có thể commit riêng core/NVS/threshold/
continuous để test và rollback, rồi build một coordinated candidate cho board thực
sự bị ảnh hưởng sau source review; không mặc định build/reflash Bridge.

## Phần hoàn thành tiếp theo

Implement/test offline theo thứ tự trên; chỉ targeted host suites existing gesture,
Triple/Fourclick, Hand app RF fixture, HAND interactive/motion/Monitor, Voice source
exclusion. Review candidate trước build/deploy; hardware ngắn chỉ phần thay đổi và
regression thiết yếu, không chạy lại historical campaigns. Bảo toàn deployed Hand
f463b1d8…, Bridge2a6da194…, STMdiagnostic2bc85095… và mọi rollback/archive. Voice
reliability limitation không giữ HOLD vô hạn, nhưng các fail-closed safeguards vẫn
có hiệu lực. F-01 hardware/IWDG/obstacle physical còn limitations/deferred như roadmap.
