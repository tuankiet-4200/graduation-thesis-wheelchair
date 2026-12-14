# M9.2 corrected KEEP — hardware review và proposal,14/12/2026

**Subsequent approved implementation:** Voice session/publisher now implemented,
host-tested/Bridge-built PASS; new Bridge NOT FLASHED. The proposal-only wording
below is historical. See [current closeout](B_LITE_M9_2_VOICE_SESSION_CLOSEOUT.md)
and [new retest](B_LITE_M9_2_VOICE_SESSION_RETEST_RUNBOOK.md). Nominal460/610ms needs
service/drift allowances; conservative documented envelopes482/632 Bridge-ms.
Original failed hardware findings/evidence remain unchanged in scope.


**Bridge corrected deployment verified; nonblocking send cadence demonstrated;
sustained powered Voice FAILED/OPEN. Không chạy thêm powered trial trên contract
hiện tại.** Review này không thay production firmware/PC, deadlines, build, flash,
hardware access, commit/push. Hand functionality và mọi evidence giữ nguyên.

[Verified raw timeline](evidence/B_LITE/M9_2_VOICE/keep_hardware_review_20261214_01/verification.json),
[original inventory](evidence/B_LITE/M9_2_VOICE/keep_hardware_review_20261214_01/original_inventory.json).

## Evidence và scope

- Bridge `deploy_keep_corrected_bridge/bridge_0bvoti0g`:30 CLI calls exit0,
  MAC38:3e:51:cb:11:dc,28 readback chunks khớp toàn bộ bootloader/partition/app.
  App824432 byte SHA c3a0fd29…24bfc7. Manifest SHA22ed5de3…532c701 khớp capture.
  `completed_esp=[bridge]`, STM32_written/Hand_written=false. Không còn pending flash
  cho candidate này; chữ NOT FLASHED trong software manifest là lịch sử build-time.
- Capture `powered_keep_corrected_once/capture_1l26dqaq`:1060 snapshots,
  02:37:12.094986–02:40:11.990319 ngày14/12 giờ Bangkok.2124 file hashes/2122 CLI
  exit0, giải mã độc lập1060 dump88 words khớp snapshot JSON. Status gốc vẫn
  `CAPTURE COMPLETE; functional acceptance requires operator report`.
- STM32 powered profile2/readback35556 byte SHA63774c70…cdd3, không sai VM-OFF
  image. Console `batch_1xbkp2x1.log` boot ELF54fd8a42f đúng corrected Bridge;
  mode request1 accepted/outcome10/selected4/state0/session ad8e473b5f4fd3c5 lúc
  02:36:49.035076. Saved console có một boot fragment, không có UART_RECOVERY/
  FIRST_FAULT sau đó; đây không phải packet-level timing trace hay bằng chứng
  không hề có transport loss. Không suy reset từ những epoch revocation.
- PC files `keep_corrected_forward18_20261214_023813_cqxsbz.log` và
  `keep_corrected_forward18_20261214_023832_7XV5Kq.log`; sessions tương ứng
  b34fbfd571514730ac949f709b5ad529 và334af3ee529c431e86a3378df71533fa.
  Capture ticks tăng liên tục, chỉ một START trong cả hai attempts.

Operator báo **không motor nào quay nhìn thấy** ở cả hai lần. Giữ quan sát này;
encoder progression nhỏ không được đổi thành physical-motion acceptance.

## Trial1 — KEEP3 đã tới core; ACK không tới PC trước cancellation

| Sự kiện | Bằng chứng |
|---|---|
| OPEN RESULT | clock845723, RTT31.610ms, epoch ad8e473b5f4fd3c5 |
| Actual START | backend845755, RESULT845757/ACCEPTED, RTT56.489ms; echo OPEN845723 |
| KEEP3 | source RX845803, sequence3/refreshes1; echo START proof845757, tuổi46ms tại core; thực sự admitted |
| KEEP4 | PC send cách KEEP3 **50.124ms**, cùng START proof; không có admitted sequence4/refresh thứ hai |
| Exact STOP | **845917 = 845757+160**, duration**162ms**; RX200 deadline846003 còn86ms |
| Fault/epoch | comm_soft95→96, session c5→c6; no new hard/Monitor/FIRST_FAULT indication |
| Output active845840 | authorized1, drive1, inhibit0, STBY1, CCR113/100, PI mask3; duty142/126‰, electrical−142/+126; +30/+30RPM |
| Encoder | A signed0→−1 active→0 final (normalized forward+1 transient, final0); B0→10 active→56 final. Speed estimates0.416/4.160RPM ở active sample |
| Ending |Inhibited sample**846018**: auth/command/drive/PI/STBY/CCR/duty/integral0, controls8; IDLE846350.656 inhibited tail samples/112.899s, no restart |

FIRST_FAULT.valid/origin/tick0; Monitor STARTUP1 ở active sample, reason/trip0,
backend/ICR fault0/comm_hard0. Trial162ms chưa đạt startup440ms (deadline846195),
không phải Monitor trip hay request4s limit. Không tune motor A từ lần này.
UART errors25390/parser2/overflow0 không tăng trong toàn capture. Historical
parse_reason4/parse_ms507163 không phải lỗi mới ở tick845xxx. STOP counter36→38
ở sample inhibited, cuối45; samples đã gộp restrictive cleanup nên không chứng
minh active STOP latency hay STOP frame là first cause.

Local proof guard và central expiry là hai việc khác nhau:

- PC proof upper-bound origin là **START host send**, không phải lúc nhận ACK.
  KEEP3 được gửi ở age56.646ms; KEEP4 ở106.771ms. Slot kế tiếp sớm nhất ở
  age156.771ms, vượt PC120ms guard. Guard chỉ check khi tới slot gửi, không phải
  timer bắn đúng120ms. Mỗi KEEP chưa hết RPC timeout150ms tại nominal cancellation
  (KEEP3 đã chờ khoảng100ms, KEEP4 khoảng50ms). Với default150ms của runbook,
  reason này còn ràng buộc guard check phải trước KEEP3 send+150ms: age so với
  START send nằm trong [156.771,206.646)ms; vẫn không xác định guard trước/sau
  central expiry vì không có clock alignment/cancellation timestamp.
- Log không ghi timestamp cancellation/best-effort STOP/CLOSE. Không quy đổi nominal
  slot thành timestamp actual, không đồng bộ chính xác hai clock từ SWD samples.
  PC UNCERTAIN chỉ chứng minh không có proof mới đủ tuổi **được PC nhận**; không
  chứng minh STM32 chưa nhận KEEP hay đã expire tại thời điểm đó.
- Raw STM32 độc lập chứng minh central thực sự dừng ở proof deadline845917. Các
  STOP cleanup không ngăn được expiry đó. Bỏ guard PC không làm token mới hơn:
  nếu arrival giữ50ms cadence, token845757 còn tuổi96 ở845853, nhưng tuổi146 ở
  845903 đã vượt central admission120, dù expiry160 chưa tới. Đây là arithmetic
  minh họa, không phải timestamp arrival KEEP4/5 đo được.

| Đường đi | KEEP3 | KEEP4 |
|---|---|---|
| PC send | Có | Có |
| Bridge nhận/forward UART | Có, suy ra từ admitted source tương ứng | Không có trace riêng |
| STM32 wire arrival | Có | Chưa biết; có thể không đến, đến trễ hoặc bị bỏ/reject |
| STM32 admission | Có:845803/seq3/refresh1 | Không có admission/refresh2 |
| RESULT preparation | Logic chính xác đã deployed phải tạo CONTINUING result trên admission | Không xác định |
| STM32 RESULT serialized/TX completed | Chưa biết | Chưa biết |
| Bridge RESULT correlated, UDP send | Chưa biết | Chưa biết |
| PC nhận ACK trước cancel | Không | Không |

Không gọi RESULT3 đã bị mất ở Wi-Fi hay UART: snapshot không chứa TX/pending,
Bridge queue/history/UDP receive/send counters, hoặc RESULT wire capture.
`icr_stm32.c` có result_pending một slot: normal VOICE request mới bị bỏ nếu slot
còn bận; RESULT chờ tx_busy và có thể thành REVOKED trước khi phát. Không được
đồng nhất result preparation với physical transmission/delivery.

## Trial2 — OPEN truthful lúc tạo; READY/session đã retired trước START

OPEN admitted RX**862480**, echo cached STATUS**862429** (age51ms).
AUTHORIZED RESULT**862482** được PC nhận sau130.739ms RTT. Readiness source
deadline = **862429+160=862589**, chỉ **107ms sau RESULT generation**;
RX200 deadline862680 muộn hơn. Core READY ở sample862511, sau đó IDLE/epochc7
ở862666, comm_soft96→97/resync95→96. Exact retirement tick không nằm trong snapshot;
862589 là deadline dựng lại từ saved proof, không phải backend stop_ms mới.
Source expiry phù hợp interval (862511,862666]; không có marker first-cause cho
READY revocation để loại trừ mọi soft interruption khác, ví dụ stale RX queue.
Không gọi862589 là observed actual retirement tick hay kết luận một UART lỗi mới.

START2 nhận **Bridge-local REJECTED/STALE_SESSION**, RTT10.943ms. Đây là guard
binding trước UART enqueue, không phải central rejection reason. Khi epoch đổi
trong READY (active0), `vbl_status` reset binding đúng code hiện tại. Source-expiry budget
và path này đủ giải thích bằng chứng; không cần giả thuyết reset board. START của
attempt này không được forward bởi path trả STALE_SESSION. Generation/starts vẫn1,
refresh1/controls8/stop_ms845917 từ trial1, toàn bộ output0. Không có motion mới.

## Contract hiện tại không đủ thực dụng với latency đã thấy

Correction đã sửa ACK blocking tại **PC sender** và cho reuse đúng issued proof
trong bounded history. Nó không chuyển freshness sang receive-time hay nới central
proof. STM32 lưu beacon input của KEEP/OPEN, không beacon mới nằm trong RESULT:

- Muốn chạy tiếp vẫn cần RESULT quay về PC, rồi proof đó quay lại STM32 trước
 120ms admission và trước expiry160ms của proof trước. ACK loss/delay vẫn là liveness
  dependency, dù send loop không block.
- Bridge chỉ có một UART awaiting và một queued KEEP20ms. Nếu RESULT3 không được
  correlate trước KEEP4 arrival+20ms, queue expiry reset/drop awaiting/replies.
  Đây là failure path có thật trong code, **không đủ telemetry để kết luận đã xảy ra**.
- Conservative Bridge age từ UART send, PC age từ RPC send là fail-closed nhưng
  có thể hẹp hơn tuổi thực. Tăng history/cap hay bỏ guard120 chỉ chuyển điểm reject,
  không giải quyết source deadline/READY lifetime. Không đề nghị tiếp tục vá cap,
  bỏ freshness, retry START hay đổi Monitor để thử một powered pulse khác.
- Host tests trước chứng minh các injected cases, không xác định đường thất lạc
  RESULT trên hardware và không đảm bảo mọi phân bố RTT130ms đi qua READY window.
  Host PASS được giữ trong scope; không đổi thành sustained hardware PASS.

## Proposal đề nghị duyệt — Voice source session qua Bridge publisher

**Chưa implemented/approved.** Đề nghị một thay đổi software-only Bridge+PC có
hợp đồng nguồn đơn giản, theo mô hình publisher trạng thái đã dùng cho Hand;
không giả Voice thành source HAND. Target giữ **exact STM32 và Hand artifacts**,
wire3/layout/radio/pins/PI/Monitor/source arbitration hiện tại.

1. **ARM một lần, không cấp motor permission.** Peer+PC UUID+Bridge boot/context+
   nonce riêng; TTL500ms, output0. Bridge cần central OPEN/AUTHORIZED thực, có thể
   publish OPEN mới với fresh UART STATUS mỗi50ms trong cửa sổ nonmoving này để
   READY không chết trong khi ARM reply quay về PC. Nonce chỉ dùng cho một START;
   PC confirmation10s vẫn tiêu thụ một lần; START chỉ gửi một lần, ACK chỉ từ
   central ACCEPTED. Không ARM/START replay khi mất ACK/context.
2. **PC heartbeat một chiều50ms**, gồm nonce/session, active intent, seq tăng và
   elapsed generation timestamp tính từ lúc PC nhận ARM nonce. Không echo central
   proof và không chờ CONTINUING RPC để heartbeat kế tiếp. Central status/terminal
   là stream health riêng; PC vẫn STOP/UNCERTAIN nếu không có advancing correlated
   feedback150ms. ACK cũ/trùng/sai epoch không thể cập nhật lại ACTIVE.
3. **PC source age cap đề xuất300ms, tính từ generation, không từ arrival.** Bridge
   lưu local time B0 khi phát nonce; PC giữ P0 khi nhận. Với elapsed=Ps−P0,
   generation lower bound là B0+elapsed (trừ drift margin bảo thủ). Deadline nguồn
   tuyệt đối = lower_bound+300ms. Packet trễ không có thêm300ms từ lúc nhận; reject
   future/regressing timestamp, duplicate/old seq, nonce/session/peer sai. Mọi
   clock-wrap/drift bound phải được định nghĩa/test trước implementation closeout;
   4s hard request cap vẫn giữ. Không dùng last_rx-only để giả end-to-end freshness.
4. **Bridge publish Voice KEEP mỗi50ms chỉ khi nguồn còn hạn** và central session
   còn đúng. Dùng STATUS proof thực còn≤120ms cho hop UART; wire sequence do Bridge
   sở hữu, active mapping gắn START đã accepted. Không cần chờ KEEP RESULT trước
   report kế tiếp. Core vẫn quyết định admission/output, giữ UART source160/RX200,
   startup440ms/4s cap; lost RESULT đơn lẻ không còn chặn renewal. Pending bounded:
   một latest source report + một restrictive/exclusive transaction; STOP luôn
   supersede. Không để queue chứa command lịch sử.
5. **Expiry/STOP/mode/reset/central revoke** hủy nonce/cache/authority trước, gửi
   restrictive STOP. Hết300ms thì publisher im lặng dù cache còn command. Delayed
   KEEP/ACK không tạo lại START; chỉ session và confirmation mới được mở intent mới.
   HAND/OFF rejection và Hand STOP toàn cục giữ. Hard fault không auto-clear.

Đây là **đổi trust/freshness contract có chủ đích**: thay quy tắc mỗi PC request
mới mới tạo một source frame bằng publisher có hạn; không được coi là tiếp tục
forward packet cũ rồi giả proof mới. Chỉ triển khai sau phê duyệt thay đổi này,
không được gọi là sửa scheduler
thuần túy hay “giữ nguyên end-to-end160ms”: Bridge được tin để kiểm tra tuổi nguồn
PC và publish trong hạn đó, như source adapter. STM32 vẫn nắm quyền motor và
watchdog hop UART. Logical upper bound khi PC ngừng phát/PC→Bridge loss là **300+160
=460ms từ lần source generation hợp lệ cuối**, cộng service bound hiện có; nếu chỉ
feedback xuống PC mất, PC có thể phát thêm tối đa150ms trước cancellation nên
conditional model từ **last valid advancing feedback receipt** tới inhibit có thể
**610ms nếu STOP cũng bị mất**; không phải bound từ thời điểm RF/network thực sự
hỏng. Feedback cũ/buffered phải bị loại theo context/age, không chỉ seq lớn hơn.
Đây không phải physical STOP latency đo được. Các số300/500 và trust change cần
operator duyệt rõ; tuyệt đối không nới global Hand/STM32 deadlines để đạt chúng.

Dùng nguồn timestamp/nonce thay vì cached proof là thay đổi UDP Voice-specific;
phải phân biệt version/capability, reject old client fail-closed. Không reuse
Handshake đang live qua reset. Nếu không thiết lập được source-age/drift bound
thì không admit START. Không chấp nhận gateway phát KEEP vô hạn từ last command.

**Finite delivery plan nếu được duyệt:** implement Bridge+PC; host test với actual
STM32 platform/UART owner (không chỉ immediate core), source timestamp age/drift,
RTT130/113ms, mất/reorder UDP/RESULT, pending UART, source loss/STOP/nonce retirement/
no restart. Giữ central160ms khi UART thực sự hỏng; publisher không được che fault.
Nếu exact retained STM32 không đáp ứng contract trong host test thì báo necessity
và xin duyệt riêng, không âm thầm sửa/rebuild STM32. Chỉ sau software gates: một
Bridge build, manifest mới, operator deployment sau quyền riêng; một gate VM-OFF
thiết yếu cho contract mới rồi một captured powered FORWARD~0.9s. Không lặp batch
VM-OFF cũ hay các powered diagnostic trials. Nếu host gates fail: dừng trước build/
hardware, báo blocker. Motor A vẫn tách riêng; communication PASS không đảm bảo
hai motor sẽ quay hay startup A đã bình thường.

**Nếu không duyệt bound/trust change:** fallback demo dùng PC→Bridge USB serial
với contract160ms hiện tại, một owner cho console/control. Cần software transport
thay đổi/host validation riêng. USB không được coi là đã chứng minh sửa lost RESULT
UART; không đề nghị thử liên tiếp cả hai hướng trên hardware.

## Next action

Dừng powered retry hiện tại. Đề nghị duyệt **software-only Bridge+PC publisher**
với PC source300ms/ARM500ms và logical source-loss bound460ms (conditional610ms
sau last valid feedback receipt nếu STOP lost),
STM32/Hand/Monitor giữ nguyên; chưa hardware/flash. Không code production hay
safety deadline nào được đổi trong review này.

## Concurrent evidence append

Console B đang ghi bên ngoài Codex đã nối thêm340 byte sau inventory đầu review:
Wi-Fi inactive-timer/STA leave lúc SDK438839ms, filemtime19:43:58 UTC (02:43:58
Bangkok), sau capture kết thúc02:40:12 và hai trials02:38. Prefix5.295 byte cũ giữ
nguyên hash. Không cắt file hay quy sự kiện muộn này thành nguyên nhân trial ACK
loss. Initial và review-end inventories đều được giữ; captures/statuses không đổi.
