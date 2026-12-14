# M9.2 — KEEP bị chặn bởi ACK và contract token hiện tại

**14/12/2026:** operator đã duyệt riêng và correction Bridge+PC đã implemented,
host-tested/Bridge-built PASS. New Bridge NOT FLASHED. Xem
[software closeout/manifest](B_LITE_M9_2_VOICE_KEEP_CORRECTION_CLOSEOUT.md) và
[một retest có điều kiện](B_LITE_M9_2_VOICE_KEEP_RETEST_RUNBOOK.md).
Phần review13December và proposal dưới đây giữ làm lịch sử, không phải current
implementation status; không sửa evidence gốc để khớp candidate mới.

13/12/2026, review offline. **Xác nhận source-beacon expiry sau 203 ms; xác nhận
PC synchronous RPC làm mất cadence. Không thể triển khai periodic KEEP độc lập
ACK chỉ ở PC với contract Bridge hiện tại.** Chưa triển khai correction; cần duyệt
riêng phần Bridge tối thiểu bên dưới trước khi sửa firmware. Không retry hardware
trên contract hiện tại để tìm lại cùng kết quả.

Không thay firmware, code production PC, deadlines, Motor Monitor, PI/gain hay
protocol wire/schema. Không build target, flash, truy cập board, commit/push.
Chỉ thêm regression host và tài liệu. Scoped VM-OFF PASS vẫn được giữ nguyên;
powered Voice toàn phần và MOTOR-STARTUP-01 vẫn OPEN.

[Verification](evidence/B_LITE/M9_2_VOICE/keep_contract_20261213_01/verification.json),
[inventory](evidence/B_LITE/M9_2_VOICE/keep_contract_20261213_01/original_inventory.json),
[test log](evidence/B_LITE/M9_2_VOICE/keep_contract_20261213_01/regression.log),
[retest có điều kiện](B_LITE_M9_2_VOICE_KEEP_RETEST_RUNBOOK.md).

## Capture và kết quả motor

PC `hardware/m9_2_voice/pc/forward_fresh_stop_18_20261213_224124_j9xcaj.log`,
session `f6b9be8a905c4db49b3f3b28dbf2ccb6`, khớp capture
`hardware/m9_2_voice/powered_ps_off_once/capture_kza5vl_7`:
1.066 snapshots từ 22:40:24.829641 đến 22:43:24.715810 giờ Bangkok.
Lệnh bắt đầu ghi log lúc 22:41:24.273940, OPEN sau xác nhận lúc 22:41:29.166674.
Không lấy giờ launch làm giờ motor START.

Capture giữ nguyên status `CAPTURE COMPLETE; functional acceptance requires
operator report`. Đã kiểm tra 2.136 file hash, 2.134 CLI calls exit0; giải mã độc
lập toàn bộ1.066 dump CLI/88 words khớp saved snapshot JSON. Readback
35.556 byte SHA `63774c7000fbd1647ccc30438ce0e9b09f74ca044db13538947bc91cf7c1cdd3`
khớp powered image đã triển khai; mọi sample là profile2. Không flash lại STM32.

| Bằng chứng STM32 | Kết quả |
|---|---|
| START / STOP backend | `2039514 → 2039717`, thời gian commanded **203 ms**; RESULT START clock2039516 là thời điểm khác |
| Active tick2039534 | authorized1, output_inhibited0, drive_permit1, STBY1, CCR1/2=100/100, PI mask3; duty126/126‰, electrical A−126/B+126 |
| Active tick2039699 | cùng generation/request2, starts2, refreshes4; CCR136/68, duty170/85‰, electrical A−170/B+85; targets phải/trái +30/+30RPM |
| Encoder A (phải) | signed raw−60 trước START, −60 ở cả hai active sample, cuối−59; không có progression FORWARD, delta chuẩn hóa cuối−1 count |
| Encoder B (trái) | raw68 trước START,124 ở active sample sau,135 cuối; **+67 count**; speed estimate trái16,714RPM ở tick2039699, phải0 |
| Sau dừng | tick2039862: auth/command/drive/PI/STBY/CCR/duty/integral0; Motion STOPPING6, IDLE ở2040210 |
| Tail | 680 sample inhibited trong116,297s, starts giữ2, không có START lại; sample cuối2156159 |

Operator xác nhận **B có quay nhìn thấy; A không quay nhìn thấy**, Wi-Fi power save
đã off. Chỉ nhận kết quả vật lý giới hạn đó. A startup chậm trong Hand trước đây
là issue riêng chưa giải quyết, không gọi là bình thường và không tune motor trước
khi communication ổn định. 203 ms chưa tới Monitor startup440ms, nên không có
Monitor trip không chứng minh startup A đạt yêu cầu.

## Nguyên nhân STOP và giới hạn quy trách nhiệm

Saved `comm_beacon_ms=2039557`, `comm_rx_ms=2039614`:

- Proof deadline **2039557+160=2039717**, đúng `stop_ms`.
- RX deadline2039614+200=2039814; lúc STOP mới103ms từ RX, còn97ms.
- Monitor startup2039514+440=2039954; còn237ms. Không tới request limit4s.
- `comm_soft81→82`, central session đổi; sequence vẫn4. FIRST_FAULT.valid0,
  ICR/backend fault0, comm_hard0, Monitor reason/trip0 ở mọi sample. UART80,
  parser1, overflow0 không tăng. Resync80→81 xuất hiện lúc mở lại context, không
  phải bằng chứng một UART fault mới gây STOP.

STOP counter133 trước trial,134 ở sample inhibited đầu,153 cuối capture. Sample
đã gộp các restrictive STOP/cleanup; không dùng counter đó để chứng minh một
active STOP độc lập hay đo latency. Không có planned STOPPED reply trước REVOKED.
Deadline trùng chính xác cùng comm_soft/session transition xác nhận source expiry.

| RPC | RTT ms | Clock RESULT | Khoảng send từ request trước ms |
|---|---:|---:|---:|
| OPEN1 |111,953|2039415|—|
| START2 |30,633|2039516|—|
| KEEP3 |38,602|2039557|50,166|
| KEEP4 |113,045|2039615|50,083|
| KEEP5 |23,591|REVOKED|113,138|

KEEP5 trễ **63,138ms** so với slot50ms, được gửi chỉ **0,093ms** sau khi ACK4
về. Đây là bằng chứng ACK blocking giới hạn cadence PC, dù scheduler đã tính
theo send-time. Request4 echo proof của RESULT3 (2039557); clock2039615 mới
trong ACK4 chưa được echo về STM32. Tại RESULT4 chỉ còn102ms trước expiry.
Không gộp thời gian hai máy thành timestamp one-way chính xác.

Nguồn vật lý của113ms RTT chưa được tách thành Wi-Fi/radio/OS, Bridge UART hay
STM32 service. Power save off không loại trừ mọi nguồn latency khác. Không có
bằng chứng riêng về lỗi UART forwarding/STM32 service để sửa các phần đó.

## Vì sao không sửa PC bằng thread gửi KEEP

Code production đã đối chiếu và chạy trực tiếp trong host test:

1. Bridge `voice_b_lite.c:vbl_receive`: non-STOP bị `BUSY` khi `queued`,
   `awaiting` hoặc `ready_reply`. **Không cho nhiều KEEP outstanding tại adapter.**
2. `vbl_reply` thay token ngay khi phát reply, trước khi PC nhận được. Token
   là central session64 + RESULT beacon32 + request32. KEEP kế tiếp phải khớp
   **đúng token mới nhất**; token PC còn giữ trong khi ACK đang bay bị
   `STALE_TOKEN`, kể cả Bridge đã rảnh.
3. Cùng peer/session, request tăng và active ID đúng vẫn chưa đủ. Không được đoán
   token/clock tương lai hay bỏ qua peer/session/generation. START không được replay.
4. STM32 chỉ nhận beacon thực sự echo, kiểm tra tuổi≤120ms và source expiry160ms;
   RX bound200ms độc lập. Dùng lại một proof không kéo dài deadline của proof đó.
   Native test bypass riêng token gate để kiểm tra core: KEEP tại2039665 với
   beacon2039557 có thể còn hợp lệ; tại2039715 tuổi158ms bị reject, rồi expiry717.

PC `UDPClient` có contract single-caller/event-loop, `_exchange` chờ matched reply.
Chạy `keep()` đồng thời sẽ tranh socket, request, token, state; `BUSY`/`STALE_TOKEN`
đưa client về rejection/STOP. Tăng tốc loop nhưng vẫn chờ ACK không loại bỏ RTT
dependency; không chứng minh đáp ứng được budget. Gửi fire-and-forget, giả proof
mới hoặc Bridge tự restamp command từ STATUS đều không phải correction tương thích.

**Quyết định:** không thêm PC-only asynchronous API tạo cảm giác đã sửa được lỗi.
Giữ production hiện tại, ghi rõ blocker; không thay safety deadline để che latency.

## Thay đổi tương thích tối thiểu cần duyệt riêng

Đề xuất **một correction Bridge adapter + PC transport**, không đổi STM32/Hand,
UART wire3, JSON schema, pin/gain/output gate, Monitor hay deadline:

- OPEN và START vẫn exclusive, có fresh confirmation một lần. Chỉ KEEP đang
  ACTIVE được pipeline. Mỗi KEEP vẫn là một request PC mới, seq tăng, cùng peer,
  UUID/Bridge connection/central epoch/active ID/command.
- Bridge giữ bounded history của token **đã thực sự phát từ RESULT**, gắn với
  đúng context/active trên; cho KEEP tham chiếu proof còn hợp lệ trong history
  thay vì chỉ token cuối cùng. Không lấy beacon mới từ STATUS để sửa KEEP cũ.
  STM32 vẫn kiểm tra proof120ms, source160ms/RX200ms và thứ tự request như cũ.
- Bỏ busy-gate toàn transaction chỉ cho KEEP bằng bounded request/reply slots.
  Giữ UART xử lý tuần tự; tối đa một request chờ RESULT và một queued request,
  queue residence20ms/result timeout120ms vẫn giữ. Hết slot/age/timeout → revoke/
  restrictive STOP, không xếp command backlog hay phát bù. UDP ACK chậm trên mạng
  không giữ slot UART sau khi reply đã phát. Proposal PC in-flight/token history
  cap4 phù hợp KEEP50ms/timeout150ms; phải xác nhận bằng test trước implementation
  closeout, không tăng cap/deadline để vượt safety bound.
- PC dùng một nonblocking event loop sở hữu socket/state: KEEP send50ms độc lập
  ACK, dùng proof mới nhất **đã nhận và còn hợp lệ**, không rollback theo reply
  cũ/trùng; correlation đầy đủ peer/session/request. Conservative proof-age bound
  tính từ host send của RPC đã sinh token, không giả clock đồng bộ. Không có proof
  còn đủ tuổi, outstanding timeout hay context uncertainty → ngừng KEEP/STOP.
- STOP phải hủy pending KEEP/proof ngay tại PC và Bridge, supersede UART queue,
  ưu tiên restrictive frame; ACK muộn không khôi phục ACTIVE. Terminal REVOKED/
  FAULT/LIMIT/COMPLETED, mode/session change, lost ACK/malformed result cũng latch
  dừng; chỉ fresh confirmation/context mới cho START kế tiếp. Không auto OPEN/START.

Đây là **proposal, chưa viết/built/flashed hay chứng minh giải quyết latency**.
Token history đơn lẻ hoặc queue đơn lẻ đều không đủ. Không hứa vượt mọi spike113ms:
nếu không có proof round-trip còn hợp lệ thì fail-safe STOP vẫn bắt buộc.
Test correction phải mô hình hóa spike113ms ở đường đi/đường về, ACK reorder/loss,
proof near120/160ms, UART queue/timeouts và STOP cancellation. Chỉ nhận software
PASS khi trường hợp isolated spike còn đủ freshness chạy qua được, còn vượt budget
thì dừng đúng. Nếu không đạt, báo blocker trước mọi firmware deployment.

Operator yêu cầu “No firmware changes ... separately approved”; vì vậy correction
Bridge trên cần phê duyệt riêng. Approval tiếp theo nên chỉ là **software-only
Bridge+PC correction và host validation/build**; không bao gồm flash/hardware.

## Regression và retention

`make -C tests/icr_lite keep_contract keep_contract_sanitize keep_client` PASS:

- 8 case /222 checks C trên production Bridge codec/adapter + STM32 core, cả
  normal và ASan/UBSan: BUSY, token rotation, duplicate request, exact expiry,
  late/duplicate RESULT, pending STOP supersession, timeout, stale-proof bound.
- 6 test dùng production PC Session/UDPClient/UDPSink với fake clock/socket,
  injected measured RTT113,045ms: token được dùng từ reply đã nhận, ACK trễ/trùng/
  sai session, revoke latch, timeout/STOP/no START replay, malformed token/active,
  explicit confirmation và hết hạn confirmation. Không có network/board access.
- Lần sanitize đầu gặp LeakSanitizer không chạy dưới ptrace; log lỗi được giữ.
  Cùng binary và make target chạy lại với `detect_leaks=0` theo cấu hình repo,
  ASan/UBSan PASS. Không gọi lỗi môi trường đó là lỗi firmware.

21 file source production trong manifest triển khai giữ nguyên hash. 8.313 raw
file/32.228.331 byte không đổi trong task này, mọi capture/interrupted status giữ
nguyên. So với inventory review trước:6.174 file y nguyên; console
`batch_96qv1plz.log` đã có thêm1.108 byte trước task, prefix5.775 byte vẫn khớp
hash cũ. Không cắt hay ghi đè console để ép hash toàn file trở lại.

M9.2 powered acceptance chưa đóng; không suy ra physical STOP, cross-source
active STOP, microphone, full B2/ground hay startup A acceptance từ kết quả này.
