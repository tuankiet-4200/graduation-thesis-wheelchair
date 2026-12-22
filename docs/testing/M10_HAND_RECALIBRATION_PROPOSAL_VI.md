> **22 December update:** Workflow approved; [implemented Hand-only software candidate](M10_HAND_RECALIBRATION_CORRECTION_VI.md) supersedes the proposal-only next action below. Historical characterization retained; no target build/deploy yet.

# Thay Neutral đã lưu — phân tích và correction đề xuất

22/12/2026. **PROPOSAL / HOST CHARACTERIZATION; chưa sửa firmware, chưa build target,
chưa deploy. HAND improvements chưa đóng; chưa làm obstacle.**

## Kết luận từ source và chứng cứ

`tc_manual_step()` dùng `safe` (physical/raw), **không dùng old-Neutral** làm điều
kiện nhận click calibration. `mode_prefix` mới cần Neutral cho Triple Click mode.
`hc_capture().ready` có phụ thuộc `calibrated/need_neutral`, nhưng manual `physical`
ở `app_icr.c` không đòi `ready`; nó cần RF fresh/link, mailbox/sample/raw_valid,
sample age và `!hand.moved`. Vì vậy không có căn cứ bỏ guard Neutral chung.

Đường thực tế hiện tại:

1. Hai click đầu chạy `icr_hand_input()` như deadman bình thường.
2. Chỉ khi đã có hai qualified releases, `control_hold` mới reserve press3.
3. `physical` false khi `hand.moved`; click state machine hủy với ELIGIBILITY_LOST.
   Không có fresh raw/RF/mailbox cũng hủy. Sau PREPARE, candidate có thể FAILED vì
   invalid/unstable/stale/deadline; `cal_safe` còn cần HR_OUTPUT_OFF.
4. `HR_OUTPUT_OFF` chỉ là Bridge projection non-RUNNING; **không tự chứng minh bánh
   đứng yên**, không mang selected mode, và non-RUNNING có thể gồm FAULT.
5. Candidate dùng absolute mapped gravity vector; không lấy chênh góc với old
   reference để quyết định reference mới. `hm_ref_apply()` sau success vẫn đặt
   INVALID/need_neutral, không cấp movement authority.

**Reproduce bằng actual Hand main-loop + RF/central core, peripherals giả:**

- `manual_recal_outside`: pose direction ổn định trước click1, rồi2short+hold3s;
  PREVIEW1/COMMIT1, START0, mode request0. Đây chứng minh old-Neutral không phải
  blocker tất định. Calibration mailbox trong test này là stub; không gọi đây là
  physical NVS hoặc full MPU task acceptance.
- `manual_recal_prefix_motion`: press1 tại old Neutral, nghiêng từ tick145 khi vẫn
  giữ; **central START đầu tại tick162**, sau đó calibration không PREVIEW/COMMIT.
  `hand.moved` trở thành false-eligibility ở manual path do ordinary movement thật.
  Release vẫn STOP ngay. Đây là **characterization rủi ro prefix hiện hữu**, không
  phải desired calibration safety PASS và không phải khẳng định operator đã làm vậy.
- Tests manual core cho cả prefix bắt đầu ngoài Neutral đã tới COMMIT;3short ngoài
  Neutral không đổi mode. Math candidate tại pitch20/roll−30 không phụ thuộc old ref.

Lần recalibration mới operator mô tả **không có raw Hand/button/IMU log đi kèm**.
Normal VOICE log không chứa các predicate này. Do đó chưa xác định predicate chính
xác của lần hardware đó. Log VM-OFF cũ `hand_rx_q3z85kxj` có PREVIEW→FAILED
invalid/unstable nhiều lần và một SUCCESS STORED; chỉ chứng minh nhánh failure
candidate đã xảy ra trước đây, không suy nó là nguyên nhân lần mới.

## Correction tối thiểu đề xuất — duyệt workflow trước implementation

**Replacement khi đã có valid reference chỉ trong VOICE được central xác nhận,
đang output-off/stationary, PC Voice đã thoát và VM rút cho calibration.**
Không reserve mọi normal HAND press để chờ đoán calibration: như vậy sẽ làm chậm/
đổi ordinary deadman. Không chỉ bỏ `!hand.moved` hay old-Neutral guard.

1. Operator thả/Neutral theo reference cũ, bánh dừng, cutoffOFF/rútVM; thoát PC
   Voice để không còn nguồn movement độc lập. Stationary chọn VOICE bằng Triple
   Click bình thường nếu cần. Cần actual correlated central-confirmed mode result,
   không dùng cache `actual_mode` đơn lẻ hoặc RF OUTPUT_OFF như movement permission.
2. Hand lưu calibration eligibility gắn **Bridge ID + central epoch** từ confirmed
   VOICE MODE result, cùng fresh matching RF challenge/output-off. MODE success
   hiện có phải qua stationary/fault gate của central. Eligibility bị hủy khi epoch/
   Bridge đổi, mode unknown/pending/refused, RF/sample stale, RUNNING hoặc invalid IMU.
   Không dùng HM_REFUSED/UNKNOWN như permission. Không thêm timeout hoặc đổi protocol.
3. Sau admission, đặt Hand tại góc muốn làm Neutral mới, chờ IMU ổn định; góc đó
   không cần nằm trong old-Neutral. Hai click ngắn rồi press3 giữ≥3s. **Reserve local
   HAND control từ raw edge đầu tiên**, trước ordinary deadman, đến khi gesture
   kết thúc/cancel, release và fresh Neutral qualification. Không chỉ từ press3.
   Đường STOP/release vẫn có ưu tiên; không publish ENABLE/directional movement.
4. Chỉ candidate riêng được lấy samples. Giữ validity, stationary IMU/spread/RMS/
   gyro và deadline hiện có; thành công mới ghi NVS, đọc xác minh rồi apply new ref.
   Cancel/failed/early release không đổi active old ref hay ghi candidate thất bại.
   Giữ backup/CRC/profile checks hiện có. Host fake-NVS tests không chứng minh mọi
   tình huống power-loss của flash; không tuyên bố transaction guarantees chưa đo.
5. Sau success/cancel: thả nút hoàn toàn; không nhận held press thành rearm. Sau khi
   trở lại HAND cần new Neutral theo ref hiện hành và fresh press mới chạy. Không
   auto mode-switch hoặc auto restart khi calibration xong.

**First-ever calibration/missing NVS:** giữ đường khởi tạo an toàn hiện có, khi
chưa có calibrated reference thì HAND không có valid directional input. Phải có
field `reference_valid/calibrated` riêng trong local snapshot để phân biệt với
`ready=false/need_neutral` sau restore; không suy “chưa có ref” chỉ từ INVALID.
Không bắt thiết bị chưa calibrated phải Triple Click mode bằng old Neutral chưa có.

Ba click ngắn vẫn là mode switching khi ở calibrated Neutral; ngoài old Neutral,
ba click ngắn không đổi mode và không commit calibration. Press3 dài đã vào manual
reservation thì không được đồng thời sinh MODE request. HAND ordinary single press,
fresh release/Neutral/repress, immediate release STOP và các deadlines giữ nguyên.

**Modules dự kiến:** Hand `app_icr.c` (admission/latch/priority ordering), local
`hc_snapshot_t`/capture (reference-valid distinction), `triple_click.c` nếu cần giữ
reservation tới release. Tận dụng `hm_hand_result`/RF epoch hiện có; không thêm wire
field, không đổi Bridge/STM/PC Voice. `mpu6050_idf.c` chỉ sửa nếu cần explicit
commit/cancel rearm handshake. NVS format hiện có không tự ý thay.

Event ngắn, chỉ transition: admission reason, PREVIEW, SUCCESS STORED, cancel/fail
reason. Nếu denied phải chỉ rõ MODE/epoch/RF/raw/sample/active predicate; không per-
poll flood. IMU stability failure nên phân biệt raw, gyro, spread, RMS, stale/deadline
thay vì một câu chung. Đây là diagnostic phục vụ calibration, không thêm campaign.

## Regression trước khi duyệt build/deploy

Hiện chỉ **characterization** source đang deployed; chưa triển khai correction.
Đã chạy native tests bằng gcc host, không ESP-IDF/STM build:

- Manual timing, first-click-outside-old-Neutral, third short vs third long.
- Candidate stable new pose, early finish/invalid/gyro failure giữ old active ref.
- Fake NVS write failures/fallback, successful replacement và restore new15/5 với
  INVALID/need_neutral. Thêm chuỗi old20/−30→candidate−10/25: finish sớm giữ old active
  lẫn stored ref; full stable candidate chỉ thay sau save/apply; simulated reboot
  restore đúng new−10/25 và vẫn need_neutral. Actual hardware replacement/power-cycle
  còn pending.
- Actual main-loop ngoài old Neutral; existing no-ref, RUNNING và active-late denial.
- Actual Triple Click HAND→VOICE/VOICE→HAND và immediate first-HIGH release STOP.
- Prefix-motion case đặc biệt ghi nhận **START1 không mong muốn cho ý định cal**.

Sau duyệt workflow, acceptance tests cho correction phải chạy cùng actual main loop:
fresh confirmed VOICE admission từ trước click1, tilt/filter transition trong
prefix, zero ENABLE/direction/START suốt gesture; stale/wrong epoch/mode/RF/IMU
cancel không fall-through sang movement; no mode request trong long-hold; failed
candidate giữ ref; success→stored→reboot restore; held through completion không
rearm; release/new Neutral/fresh press; ordinary HAND và3short hai chiều không đổi.
Không được đổi test kỳ vọng prefix START1 thành safety PASS nếu chưa có gate mới.
[Host receipt:8 executions và log đầy đủ](evidence/M10_HAND_FINAL/voice_YMRL6R_recalibration_review_20261222_01/host_test_receipt.json).

Sau software review mới đề nghị **Hand-only** build/deploy riêng. Hardware validation
chỉ một lượt VM-OFF: replacement ngoài old Neutral→SUCCESS STORED→authorized Hand
power-cycle ở pose khác→new ref restored. Không powered trial để chẩn đoán calibration.

## VOICE compatibility đã đạt, HAND còn mở

`voice_normal_YMRL6R`:7actual accepted START,2STOPPED,2COMPLETED,3RUN_LIMIT;
2HAND ARM refusals/noSTART,2fresh MODE_WAIT recoveries;507accepted feedback, rejection
counters0, max estimated accepted feedback age115.197ms; shutdown exit0. Physical
smooth operation là operator observation; không có motor telemetry/pcap trong lượt này.
Hai active STOP được tương quan với ASR Stop clips trước STOP send, không phải /quit.
[Derived review + raw hashes](evidence/M10_HAND_FINAL/voice_YMRL6R_recalibration_review_20261222_01/voice_review.json).
Không gọi intermittent feedback silence/batching/startup limitation đã giải quyết.
HAND improvements và milestone integration vẫn mở vì recalibration; chưa obstacle,
chưa checkpoint acceptance mới, không push.
