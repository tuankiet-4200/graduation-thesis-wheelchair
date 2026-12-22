# VOICE sau HAND final — review ba session, 22/12/2026

VM OFF, review file-only. Không firmware edit/build/deploy/reset/readback hoặc đổi
deadline. [Analysis](evidence/M10_HAND_FINAL/voice_post_final_review_20261222_01/analysis.json)
và [18-file raw inventory](evidence/M10_HAND_FINAL/voice_post_final_review_20261222_01/raw_inventory.json).
Mọi actualexit2, UNCERTAIN/BLOCKED, STOP và lịch sử ABORT giữ nguyên. Normal app
không có ABORT.json; không tạo file giả để thay đổi classification.

## 1. Ba lần lỗi không cùng phase

| Session | ARM | START | ACTIVE feedback |
|---|---|---|---|
| 9V9oMf | AUTHORIZED, RTT120.927ms | ACCEPTED, RTT22.296ms | 8 accepted feedback, rồi gap149.999ms vượt148ms; ≈412.84ms sau START ACK |
| PNLyMW | Request1 send19470.676565 monotonic; không reply trong150ms | **Chưa gửi START** | Không KEEP/ACTIVE; raw UI “START not confirmed” là nhãn chung sai phase |
| KhQm4F | AUTHORIZED, RTT109.123ms | `/confirm 3`, ACCEPTED, RTT24.150ms | 19 accepted feedback, rồi gap150.554ms vượt148ms; ≈858.04ms sau START ACK |

9V9oMf KEEP3..10:8 lần, cadence53.127–53.843ms; bốn first replies, RTT15.930–107.179ms.
KhQm4F KEEP3..18:16 lần, cadence52.945–54.187ms;11 first replies, RTT10.718–133.660ms.
Request trace không chứa mọi asynchronous STATUS nên không đổi các tỷ lệ trên
thành packet-loss estimate. Last good reports lần lượt3278492/4368764, đều actual
VOICE/ACTIVE2, đúng session/token/epoch. Tất cả counter reject feedback (source,
request, context, age, progression, elapsed) bằng0. Không có evidence valid feedback
đã được PC nhận rồi discard. Estimated max age210/216ms không phải receipt-gap
hoặc RTT và chưa vi phạm age300ms; trigger thực tế vẫn receipt-gap148ms.

KhQm4F: hai pending `/confirm 1` Forward và `/confirm 2` Backward được STOP cancel,
không ARM/START cho hai pending đó; chỉ `/confirm 3` tạo một START. STOP RTT hai
lần idle **143.180/79.938ms**. VM rời trong hai lần đầu và nối trước confirm3 là
operator observation, không có electrical measurement. Nhận sai “buckled.” trước
“backward.” được grammar reject, không phải nguồn lỗi ACTIVE. VM nối không tự
chạy theo operator; không fabricate timestamp cắm VM.

Sau ACTIVE failure, priority-mailbox STOP trả actualVOICE/IDLE RTT18.475ms (9V9oMf)
và29.118ms (KhQm4F). PNLyMW cleanup STOP RTT18.693ms. Cleanup cuối cả ba đều VOICE/
IDLE. Những ACK sau đó không chứng minh active feedback liên tục hoặc cause/tick
STOP vật lý. Audio Stop bắt đầu sớm, nhưng ASR Stop chỉ bắt đầu sau UNCERTAIN ở
cả hai ACTIVE failures; không claim active spoken STOP PASS. Forward inference
cũng đã xong nhiều giây trước ARM. Không có direct concurrent4thread Whisper
inference trong các gap này; không loại trừ mọi OS/network scheduling delay.
Worker exits0, first_exception/unhandled_timeout null, không ASR timeout mới.

All3 profile `disable`, runtime `Power save: off` được verify. Last epochs vẫn
VOICE trong replies, không HAND ARM refusal hoặc MODE_WAIT. Không có per-hop pcap,
Bridge diagnostic stream hoặc central RAM đồng thời nên nguyên nhân producer/
UART/Bridge retirement/UDP/host reception vẫn chưa phân định.

## 2. Đối chiếu checkpoint trước/sau

| Application | Trước, đã có multi-movement success | Hiện đã accepted |
|---|---|---|
| Hand | 776816B, SHA `f463b1d8…75ee56` | 780592B, `56f487f3…ba7666` |
| Bridge | 816864B, `2a6da194…dec22c` | 816880B, `9885f881…88efb7` |
| STM32 | 39084B, `2bc85095…49dea` | 39316B, `98503027…5531c1` |

Source baseline `cc171ab2` (MODE_WAIT functional closeout); HAND/manual change
`3f5c927a`, continuous change `ee76e7f8`, artifacts `68f9a974`. So sánh source/build
verification của actual rollback và candidate, không chỉ current checkout.
Bridge/STM32 current source inventories khớp reviewed build; source snapshots là
global inventory nên Hand-file differences trong Bridge record không đồng nghĩa
Hand acquisition code chạy trên Bridge.

- **Hand:** manual reference/NVS, third-hold calibration, backward13° và input
  reservation chạy tại Hand. NVS namespace riêng, chỉ ghi khi explicit calibration
  finish; không ghi NVS liên tục trong VOICE. Không thêm UDP/Whisper processing.
  Ordinary deadman/restrictive STOP vẫn tồn tại; genuine Hand STOP vẫn global.
- **Bridge:** `app_b_lite.c` đổi projection của RF challenge từ alwaysIDLE sang
  actualRUNNING hoặc `HR_OUTPUT_OFF` cho Hand calibration eligibility. Đây không
  phải UART STATUS replacement và không cấp central authority. Shared click code
  cũng thay đổi trong common component; không thêm call từ VOICE packet path.
  `voice_b_lite`, UDP protocol/listener, ESP-NOW driver, VPD code **giữ nguyên hash**.
  SDK config và generated sdkconfig.h **byte-identical** với Bridge2a6da194.
- **STM32:** continuous predicate chỉ `selected==ICR_HAND && command in F/B`.
  VOICE vẫn dùng finite4s, `hand_live=false` và không gọi continuous start API.
  `no_output()` clear continuous flag; mode revocation đi qua off/motion_stop;
  budget được chọn lại theo source/session/intent khi START mới. ICR authority,
  UART/status publisher và wire codec không đổi. Shared Motion struct/core có
  thay đổi nên không dùng source review để tuyên bố target scheduling tương đương.
- **PC trước lượt review này:** transport, ASR4threads, MODE_WAIT và timing đều
  giữ nguyên trong đợt HAND update. Không tìm được source-level operational defect
  nối các thay đổi này với ba lỗi mới; cũng chưa đủ để tuyệt đối loại timing
  regression từ target hoặc thay đổi điều kiện môi trường.

Giữ nguyên contract: STM32 STATUS40ms; Bridge feedback publish tối thiểu50ms với
genuine STATUS; PC KEEP50ms (quan sát≈53ms), silence148ms; UART proof120/160/200ms,
queue20ms, source300ms, ARM500ms, client RPC150ms, VOICE motion4s. Không tăng giá trị.

W4g3kf có10 accepted, dR885P có9; ARM mean≈28.96/24.66ms, KEEP mean≈36.08/34.61ms.
Các ARM mới thành công109–121ms và idle STOP143ms cho thấy jitter đã xuất hiện
trước actuation. Đây là cohort quan sát, không statistical controlled A/B.
OaBNA3 **đã failure trên firmware cũ**: feedback gap150.024ms/accepted28/discards0,
START RTT138.828ms. Vì thế không thể coi failure chỉ bắt đầu từ HAND final hoặc
tuyên bố updates đã phá một transport hoàn toàn reliable trước đó.

## 3. Phân biệt timing và điện

PNLyMW chưa phát START nên motor quay không thể là điều kiện bắt buộc của lỗi
ARM đó. KhQm4F có RTT143ms khi VM còn rời theo operator. Điều này hỗ trợ một vấn
đề latency/response delivery tồn tại cả non-actuating, không chứng minh một hop.
Hai ACTIVE failures xảy ra lúc motor quay theo operator nên power/ground/EMI vẫn
là hypothesis cho ACTIVE, nhưng chưa có voltage/current/reset/UART evidence đồng
thời. Bridge token prefix và central report progression không cho thấy reboot;
không coi đó là phép đo rail sạch hoặc chứng minh không electrical transient.
Không tự rewiring, rollback, đổi source safety hay tăng timeout theo giả thuyết.

## 4. Correction thực sự đã làm: diagnostic label PC

`Interactive.key()` trước đây dùng “START not confirmed” cho mọi failed confirmation,
bao gồm ARM chưa reply. Đã đổi **chỉ reporting**: khi trace đầy đủ có pending ARM
và chưa có START, console/CONFIRM_RESULT/TRANSPORT_END ghi ARM not confirmed,
START not sent. Authority của ARM vẫn có thể uncertain; vẫn BLOCKED, STOP cleanup,
context retirement và no replay, không thành MODE_WAIT hoặc tự retry.

15 focused PC tests PASS, thêm retained PNL ARM fixture và replay hai latest
149.999/150.554ms gaps vào real DeviceSession với fake socket: unchanged guard vẫn
fail closed/BLOCKED. Existing ambiguous START timeout và prior OaBNA3 vẫn BLOCKED.
12 retained native receipts (26 executions normal/sanitizer lúc implementation)
được rehash đúng thay vì rebuild/rerun broad suite. **Đây không phải correction
của practical VOICE feedback instability.** Không có firmware correction được
chứng minh để tự build/deploy ở bước này.

## 5. Bước xác minh ngắn nhất còn có giá trị

Không lặp normal powered Forward để thu cùng lỗi. Đề xuất **một phép đo VM-OFF
tối đa20s**, dùng instrumentation đã deployed và cần operator phê duyệt/thực hiện:

1. Giữ VM rút, Hand thả/Neutral; không mở serial/reset/mic hoặc đổi mode để debug.
   Chỉ tiếp nếu actual central VOICE idle; giữ nguyên Wi-Fi/powersave checks.
2. Passive capture UDP8765+8766; một OBS1 subscription nếu còn khả dụng, không
   arm/re-arm/reset để ép dùng. Ghi current epochs, không đòi một epoch đứng yên
   xuyên qua STOP. Hai current STM32 diagnostic RAM snapshots trước/sau, không
   flash readback; dùng đúng candidate39316 addresses.
3. Đúng **một explicit ARM→STOP**, không START. Nếu ARM timeout: không retry ARM;
   giữ trace và restrictive STOP/cleanup. Không motor/Whisper variable trong phép đo.
4. Ghép STATUS beacon/counter, STM32 attempted/started/completed/BUSY, Bridge
   status_rx/gaps/send errors/context causes và pcap kernel timing. Phân biệt
   production/UART backlog với Bridge forwarding hoặc UDP/host delivery. Các max
   counter tích lũy từ boot không tự gán cho cửa sổ mới; dùng deltas/live rows.

Chưa tạo/thi hành một launcher mới cho proposal này. Nếu OBS1 đã consumed, không
reset hoặc bắt đầu campaign khác; report giới hạn và giữ packet trace còn có thể
thu. VM-OFF PASS chỉ kiểm đường generic STATUS/ARM, **không** exercise ACTIVE-only
publisher/KEEP/Motor effects và không close ACTIVE reliability. Chỉ sau boundary
localization mới chọn smallest correction hoặc một targeted ACTIVE measurement
riêng được approve, không lặp powered normal tests để kiếm PASS.

Giữ functional closeouts cũ, rollback archive, accepted deployment method Bridge
(ROM MD5+write+partial bytes, không full SHA readback), raw failures và IWDG/
obstacle0/physical ground/thermal limitations. Practical VOICE reliability còn mở.
