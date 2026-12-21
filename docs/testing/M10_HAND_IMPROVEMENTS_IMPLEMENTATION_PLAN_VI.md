# HAND final Phases2–5 — implementation candidate 21/12/2026

**Final mapping giữ TRIPLE CLICK. Four Click đã bị operator hủy.** VOICE functional
scope đóng, MODE_WAIT checkpoints134f4016/cc171ab2 giữ; reliability limitation còn OPEN.

Hiện trạng: **IMPLEMENTED / SOFTWARE-TESTED / BUILT; NOT DEPLOYED/HARDWARE-VERIFIED**.
Nguồn Hand Phases2–4 +minimal RF metadata:3f5c927a. STM Phase5:ee76e7f8.
[Manifest candidate](evidence/M10_HAND_FINAL/build_20261221_01/candidate_manifest.json),
[operator plan](M10_HAND_FINAL_HW_RUNBOOK_VI.md), [implementation closeout](M10_HAND_FINAL_IMPLEMENTATION_VI.md).

## Gesture và reference

- Ordinary deadman không prefix: giữ đường xử lý cũ, không thêm movement delay.
- Debounce20ms; short press60–400ms, gap60–600ms, toàn shortsequence≤2000ms.
-3short releases: toggle chỉ sau thirdrelease debounce, Neutral/link/actual ACK
  như cũ. Không Four Click, không mode request ở pressedge.
-2short releases +thirdhold3s tính từ debounced press: reserve thirdpress trước
  ordinary input; thu candidate IMU trong hold, chỉ commit sau3s. Timerhold riêng,
  không bị shortsequence2s/400ms hủy. Release401..2999ms (tính hold đủ debounce)
  cancel, không mode/cal/motion. Release STOP luôn đi trước observer.
- Prefix thứ3 bị giữ inhibit kể cả khi denied calibration, không rơi xuống ordinary
  movement. Invalid/linkloss/cancel/ACK/reset không tái dùng input/authority cũ.
- Manualcal không dùng `ready`/Neutral cũ làm điều kiện; rawvalid/fresh/stable từ
  IMU đã áp final mountV2, candidate tách active reference. Existing settle200ms,
  window1000ms/stability plus whole-hold spread/RMS/gyro-excursion checks được giữ.
  Không tự define Neutral ở boot; input xấu/unstable/interrupted thì fail, không retry.

## Bridge compatibility need đã xác lập từ source

Old `app_b_lite.c` chiếu binding.state=IDLE cả khi central RUNNING. Vì vậy không
thể dùng old IDLE làm calibration output-off proof. Sửa tối thiểu metadata: READY
(HR_OUTPUT_OFF) khi central inhibited, RUNNING khi active. FAULT tiếp tục cho genuine
released proof, không cấp motion. Frame46bytes/RF5/UART3/UDP2, CRC, source/session,
sequence/nonce/ACK, publisher/deadlines và VOICE correction không đổi.
Hand mới **không cho calibration trên old Bridge IDLE**. Pair Hand+Bridge mới cần
deploy có review; old Hand đọc frame mới vẫn tương thích. Gate này là logicaloff,
không encoder-stationary measurement. Operator phải để mô hình đứng yên/VM rời khi
calibration; không tuyên bố independent physical stationary proof từ metadata.

## NVS và angle

Record24bytes: magic,version1,mount/profile0x4d563201,pitch/rollfloat32,CRC32.
Validation length/version/profile/finite/range/integrity; ESP-IDF NVS namespace
hand_neutral, key reference +previous good record. Save chỉ manual success, backup
old validated blob trước replacement, set_blob/commit/readback, không erase/repair/
loopwrite. Missing/corrupt/incompatible record inhibit tới manualcal. Failedcal hay
persistfail giữ previous reference; interruption chỉ cho complete validated old/new
record sau boot, output vẫn inhibit tới release/Neutral/freshpress. No old pendingintent.
Sampler vẫn sole classifier owner; command/result qua static latest-value mailboxes,
NVS không nằm trong RF/STOP owner. Không HAL/UART/UDP protocol cho calibration.

Chỉ Backward entry13°, Neutral12°, F/L/R14°, dwellNeutral40/direction120ms,
diagonal rejection và max60° giữ. HysteresisBackward1°. POSE/invalid revoke/STOP,
phải Neutral/release/newpress, không autocal để “sửa” inputinvalid.

## Continuous HAND

Adapter opt-in `B2_HAND_CONTINUOUS=1`, chỉ selectedHAND +F/B +existing eligible proof.
Backend API riêng `motion_start_hand_continuous`: initial stationary/finite ARM/
request/generation validation giữ. Trong đúngrun đó, live HAND input+same generation
thay fixedduration/authorization envelope; per-step ICR120/160/200, feedback/loopgap,
Monitor/PI/encoder, mode/STOP/fault inhibition giữ. Không UINT_MAX duration, không
periodic new START. Off/STOP/fault xóa continuous flag. HAND turn vẫn90° và finite
existing envelope; VOICE4s và Voice ARM500ms giữ. Không nới timeout nguồn khác.

## Review/test/build và bước tới

Focused portable cal/NVS/angle normal+sanitizer; actual Hand loop prefix/no-ref/
oldBridge/running/mid-hold restriction; real Bridge metadata+ordinary/release/loss/
VOICE transitions; real adapter/backend35s F/B/wrap/release/loss/no-restart/fault;
retained motion1100checks×normal/san and TripleClick64groups×normal/san PASS.
Không claim hardware PASS. Historical M7 isolation hash-freeze không dùng làm proof
cho source mới; executable safety suites chạy lại, guard cũ không bị sửa để né lỗi.

Build mỗi affected board1lần: Hand780592B, Bridge816880B (metadata cần thiết),
STM39316B. Không compiler error/warning; ESP SDK existing Kconfig warning retained.
Bootloader/partition generated mới **không phải flash authorization**; app-only
candidate dùng layout cũ. STM_OBSTACLE0, no obstacle protection. Hardware watchdog/
CPU-hang vẫn deferred. Chờ review trước deployment; sau identity/fullreadback rồi
manualcal/NVSpersistence/TripleClick, sau đó bench powered riêng theo runbook. Không
thêm diagnostic campaign, không VOICE debug lại, không ground test mới trong task.
