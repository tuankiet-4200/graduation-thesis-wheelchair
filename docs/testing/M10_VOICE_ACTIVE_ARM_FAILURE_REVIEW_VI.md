# ACTIVE diagnostic bị chặn tại trace arm — dừng hardware tooling loop

Review giới hạn15min, hoàn tất bằng evidence/source offline. Không build/flash,
không reset/device query/rearm và không sửa launcher. Raw session
`voice_active_first_stop_20261221_01`/30inventory entries/ABORT giữ nguyên.
Mọi source/input pin của actual session khớp hiện tại.

## Timeline quyết định

| Host monotonic | Event |
|---:|---|
| 22073.809658 | STM before-setup saved, HAND/READY, inhibited/off, tick3406060 |
| 22073.810321 | Bridge console open, DTR/RTSrequestedfalse,57600→115200 |
| 22073.822052 | POWERON_RESET boot banner, +11.731ms sau open |
| 22074.114535 | Gửi đúng một `trace arm`, +304.214ms sau open |
| 22074.594384 | New boot identity `99dc09da821d4985` |
| 22074.604921 | BT_READY export1, +794.600ms sau open |
| 22074.604947 | BT_ARM result0 at290; +490.413ms sau TX |
| 22076.756869 | STM ending snapshot, tick3409039, output vẫn off |

Byte stream chứa toàn bộ boot/application init, ELF SHA prefix079e7ff40 đúng
diagnostic candidate, rồi reply live với Bridge uptime290ms. Observer trước có
Bridge uptime1130117ms. Đây là Bridge ở một **boot mới**, không còn boot/trace RAM
từ observation trước. Raw POWERON_RESET gần open +uptime rollback hỗ trợ reset
liên quan thời điểm console connection; không xác định duy nhất DTR/RTS glitch,
operator power action hoặc electrical cause. Requestedfalse không phải đo điện.

Host lấy HAND/READY **trước open**, sau đó chờ cố định300ms và gửi arm trong lúc
Bridge vẫn boot. Snapshot cũ không chứng minh Bridge đã nhận fresh Hand report
theo boot identity mới. Đây là acquisition/orchestration defect đủ giải thích
admission failure, không phải lỗi VOICE ACTIVE hoặc proof timeout khi chạy motor.

## Trace đã arm/used/captured chưa?

- `BT_READY export=1` chỉ nói logger được tạo, không phải readiness Hand proof.
- `trace_arm()` kiểm modeHAND, noqueued/awaiting, phaseIDLE, actual cachedSTATUS,
  noSTOPpending/fault, fresh valid released-Neutral Hand record cùng session; sau
  các predicate đó mới gọi `bt_arm()`. `bt_arm()` từ chối nếu used=true.
- `trace` và `trace_hand_seen` là BSS-zero mỗi boot. Trong raw từ startup chỉ có
  **một** ARM request/result0, không có successful arm hoặc command mode nào khác.
  Vì thế evidence/source hỗ trợ **arm chưa thành công do thiếu postboot context**;
  “already used” trong thông báo host là suy diễn không được chứng minh.
- Không có BT_BEGIN, BT_DATA hoặc BT_END; replay parser sẵn có thấy hashNone,
  words0/completefalse. Không có captured record hữu ích để extract từ raw hiện có.
  Không có API query used/armed/frozen trong commandset deployed, nên không bịa
  kết quả liveRAM flags hoặc exact failed predicate. Fresh Hand report/status hoặc
  pendingSTOP tại thời điểm290ms không được export; missing released proof là
  giải thích phù hợp, chưa có bitmask để khẳng định từng predicate.
- Uptime rollback guard có sẵn chỉ được kiểm **sau ARMsuccess**, nên không phải
  guard đó đã chặn lần này. Root ABORT actortrace/“No complete…” là cleanup receipt;
  lỗi đầu tiên thực nằm ở setup/blocked.jsonl: BT_ARM rejected.

## Dữ liệu hệ thống giữ được

STM tick tiến2979ms, không reset; starts/icr_starts0, authorization/STBY/CCR/PI/
drivepermit0 cả hai snapshot, outputinhibited1, nofault. UARTerrors1→50 (+49),
soft87→88/resync227→228, epoch+2; stops226 không tăng. Chỉ reset/line disturbance
ở preparation được hỗ trợ, không đo nguyên nhân electrical. STM STATUS completions
tăng84612→84686, maxTX5ms/STATUSgap44ms/main5ms: không STM TX stall trong mẫu này.

No capture/network files, noUDPclient, noMICprocess, noMODEcommand, noSTART or VM-on
cue. Có network setup và RAM snapshot request; không được gọi toàn phiên là “zeroIO”.
Actual action duy nhất qua console là diagnostic `trace arm` không movement grant.
Motor power không được yêu cầu; không đưa ra physical disconnection timestamp.

## Quyết định nhỏ nhất

**Không reset Bridge thêm.** Nó vừa ở freshboot và không có successful arm trong
boot này; reset nữa không giải quyết ordering defect. Không chạy lại launcher cũ,
không xóa marker, không tự rearm. Giữ nguyên hai firmware identity và alloutcomes.

Nếu vẫn chọn trace hardware, correction duy nhất cần review là **thứ tự kết nối**:
open console once → xử lý/nhận diện boot → actual fresh post-open Hand/Bridge READY
proof → một arm theo operator approval; giữ descriptor mở qua mode/movement.
Không dùng300ms sleep hoặc tăng timeout làm readiness, không lấy pre-open snapshot
làm proof cho post-open Bridge. Chưa áp dụng correction hoặc yêu cầu chạy lượt mới.

Theo demo-first, đề nghị **dừng vòng hardware diagnostic hiện tại**. Dùng source
và partial evidence để review offline hai điểm nhỏ: (1) inactive HAND proof không
được trở thành điều kiện duy trì VOICE, (2) restrictive external reset phải giữSTOP
và trả actual terminal outcome khi transport còn hoạt động. Existing source đã
invalidate Hand RF khi đổi mode; chưa chứng minh lỗi inactiveexpiry thực trong
ACTIVE. Shared UART recovery/realHandSTOP vẫn global; không bỏ chúng hoặc nới148ms.
Chỉ sửa khi offline reproduction chỉ ra exact defect, không gọi terminal reporting
fix là chữa lỗi UART/Wi-Fi. Đây là hướng engineering thay thế, không đề nghị thêm
campaign hoặc powered run bằng evidence chưa đủ.

Current trace method chưa đáng dùng làm prerequisite powered admission qua serial
open không ổn định. Không có cơ sở kết luận original ACTIVE root cause từ phiên
này; không triển khai firmware workaround dựa trên thông báo “already used”.
