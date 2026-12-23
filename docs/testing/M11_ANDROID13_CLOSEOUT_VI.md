# M11 Android1.3 — kết quả phần mềm và evidence điện thoại

Đọc ADB **chỉ lấy log** theo yêu cầu: `android_followup_20261223_01`,15 files,
1603585byte. Không install/chạy app, không lệnh motor hoặc truy cập board bởi Codex.
Inventory SHA và review trong `evidence/M11/final_android_pwm_20261223_01/`.
Bridge M11 restore/full818288byte PASS được rehash offline; STM32/Hand vẫn firmware
cũ. Hand phải luôn có nguồn, kể cả lúc dùng USB phone; không điều tra Wi-Fi tiếp.

## Kết luận từ Android1.2 thật

- Ba spoken Stop có actual ACK/STOPPED/IDLE, active0/token rỗng; RTT32/36/34ms,
  gồm một Stop khi HAND được chọn. Không gọi đây là active spoken STOP acceptance.
- 46 software MODE requests:2 actual VOICE→HAND ACK,44 refusals. Trước44refusals,
  QUERY trả HAND/IDLE/off/noauthority/nofault nhưng `hand_released=false`. Central
  đòi proof released-Hand còn fresh; không bỏ guard để làm nút “pass”. Cần thả
  deadman và đưa Hand về Neutral đã lưu, UI mới hiển thị rõ điều kiện còn thiếu.
- Forward: ASR349ms, ARM/START accepted, feedbackmaxgap88ms (<148ms), sau464ms host/
  463ms central report có actual FAULT/CENTRAL_FAULT, epoch đổi. Operator xác nhận
  VM **đang ON**. Không quy lỗi cho VM OFF hoặc ACTIVE feedback silence. Protocol
  Android không có first_monitor_reason/encoder fault mask; gần440ms không đủ
  chứng minh Monitor startup fault. Tool STM32 mới lưu RAM first-fault trước flash.
- Phone localprobe chọn4threads331ms;7jobs gồm5 inference thành công (3Stop,1Forward,
  1blank bị grammar từ chối),2 local2s expiry. Không rawPCM phone để chốt nguyên nhân
  hai expiry; giữ deadline và explicit ASR recovery, không tuyên bố đã hết timeout.

## Sửa Android-only

1. Nút mode chờ QUERY đang bay rồi gửi **một** MODE khi proof hợp lệ; query timeout
   hủy yêu cầu, không retry. HAND proof thiếu được báo rõ; central vẫn quyết định ACK.
2. STOPPED/COMPLETED/LIMIT trước đây xóa statusAt, tick đánh dấu disconnected và UI
   dừng mic trước query tiếp theo. Nay giữ capture/listening, bỏ command/token cũ,
   yêu cầu QUERY gửi **sau terminal** chứng minh off/stationary/noauthority trước ARM
   mới. Không replay, không giữ lệnh chờ. RPC150/feedback148/KEEP50/statusfresh1s giữ nguyên.
3. Terminal revoke/fault thật được phép đổi epoch trên response đã khớp nonce/request,
   active0/token rỗng/IDLE; chỉ retire authority. Active feedback vẫn kiểm context
   nghiêm ngặt. Actual FAULT được ghi riêng và latch, không bị đổi thành lỗi parse.
4. STOP ưu tiên hủy route QUERY cũ để response BUSY muộn không phá transactionSTOP.
   Nút STOP đỏ dừng motion nhưng giữ listening bình thường; lỗi/FAULT/UNCERTAIN,
   background và mất kết nối vẫn dừng audio, invalidate speech, không tự restart.
5. Local ASR_ERROR vẫn chỉ Recover speech sau worker-drain +newoffproof. Không dùng
   recovery này xóa central fault, ambiguousSTART hoặc communication latch.

50 JUnit executions/28 unique cases PASS; JNI ASR path giữ correction1.2, không thêm
optimization hay deadline. APK1.3/versionCode13 cùng signing certificate; SHA/size
trong `android_candidate.json`. PC automatic execution không đổi, không đưa Confirm
trở lại. Bridge không có defect mới được chứng minh nên không sửa/build/flash.

Hardware Android1.3 chưa chạy. Cần normal-app kiểm mode với Hand released proof,
Start Listening một lần, normal terminal vẫn nghe, fresh speech mới thực thi, và
FAULT/UNCERTAIN vẫn dừng. VM-OFF chỉ nói Stop; nói hướng sẽ tự ARM/START nên dành cho
phần powered được duyệt riêng. Xem runbook M11_FINAL_ANDROID_PWM_RUNBOOK_VI.md.
