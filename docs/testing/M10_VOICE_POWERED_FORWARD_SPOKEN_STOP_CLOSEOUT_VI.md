# Closeout voice_feedback_once_20261220_03

## Kết luận theo phạm vi

**FUNCTIONAL PASS: một powered Forward có manual confirmation và spoken STOP khi ACTIVE.**
Có đúng một START ACCEPTED, sau đó actual STOPPED / VOICE / IDLE; không UNCERTAIN,
LIMIT, FAULT hoặc ASR timeout. Operator xác nhận hai bánh quay khi Forward và dừng
khi Stop. Giữ quan sát vật lý riêng: chưa đo độc lập thời điểm motor dừng, PWM,
encoder, quãng đường hoặc góc. Không mở rộng thành reliability hoặc ground-motion
measurement PASS.

Raw session giữ nguyên: result vẫn `OBSERVATION_COMPLETE; OFFLINE REVIEW REQUIRED`,
app exit0, không ABORT, final VM-disconnected attestation=true. Không tạo thời điểm
rút VM: `physical_VM_edge_time=null` giữ nguyên. Đây là derived review, không sửa
result.json hoặc các verdict lịch sử để tạo PASS.

## Identity và tính đầy đủ

Kiểm 20 entry trong original inventory, 36 source/artifact pins và 2 external
model/CLI pins: tất cả khớp. Pcap 33085 bytes, 106 packet, đủ record, kernel drops0.
SHA256 pcap:
`0d61276637bc443b05edde295a0867da4309985408413bd93ad51655e4612805`.
Voice log SHA, decoded packets và các assertion được giữ trong
`evidence/M10_SYSTEM/voice_feedback_once_closeout_20261220_03/`.
Đây là kiểm file và retained deployment identities, không phải readback mới.

Hai network admission receipt xác nhận đúng SoftAP và profile/runtime powersave OFF.
52 CENTRAL_STATUS khớp session/token/epoch/active2, report tiến. Counter accepted53
khớp START ACK +52 STATUS. Tất cả rejection counter0. Không thêm START hoặc restart.

## Số đo

| Số đo | Kết quả |
|---|---:|
| CENTRAL_STATUS tới interface PC | 52 packet /51 interval |
| Interarrival min /mean /median | 28.669 /40.119 /40.181 ms |
| Interarrival p95 /max | 46.263 /54.854 ms |
| Max feedback ingress gap, tính cả START ACK | 54.854 ms |
| Central report increment min /mean /max | 40 /40.412 /44 ms |
| KEEP trên interface PC | 38 packet /37 interval |
| KEEP interval min /mean /max | 50.272 /53.861 /55.508 ms |
| KEEP owner send-trace min /mean /max | 50.283 /53.858 /55.403 ms |
| ARM RTT: pcap /PC trace | 25.574 /26.021 ms |
| START RTT: pcap /PC trace | 30.919 /31.214 ms |
| STOP RTT: pcap /PC trace | 28.984 /29.312 ms |
| START send →STOP send trên pcap | 2095.627 ms |
| START ACK →STOP send trên pcap | 2064.708 ms |
| Last ACTIVE STATUS ingress →STOP send | 9.542 ms |

54.854 ms là khoảng **packet ingress**, không phải thời gian chính xác từng lần
PC admit hoặc WCET. Report dùng lại request-ID chỉ có first-response timestamp
trong trace; không được coi interval của subset đó là toàn bộ feedback clock.
Counter53 khớp đủ START ACK +52 STATUS. PC last-H→last-check=0.106 ms chỉ là đoạn
cuối, không phải max gap. Max accepted age upper theo clock model=55.341 ms,
không phải phép đo one-way latency độc lập.

Không giả định clock STM32/Bridge/PC đồng bộ. START/STOP RESULT publication report
là5570895/5573014, delta2119 central-ms. Source đóng dấu beacon tại publication;
không gọi delta này là exact physical motion duration hoặc exact backend tick.
Không có current SWD proof-age trace để đo expiry margin. Packet quan sát vẫn
ACTIVE tới trước STOP; không có bằng chứng expiry/LIMIT/FAULT trước đó.

## Spoken STOP trong ACTIVE, khác cleanup

| Event, PC monotonic | Giây |
|---|---:|
| START send /ACK | 7871.492555970 /7871.523769883 |
| Stop audio bắt đầu /kết thúc | 7871.646876039 /7872.286876039 |
| ASR Stop hoàn tất | 7873.585448359 |
| STOP send /ACK | 7873.588123925 /7873.617435722 |
| Cleanup STOP send | 7898.742294781 |

Stop audio bắt đầu123.106 ms **sau START ACK**, trong ACTIVE, text `Stop.`,
complete=true. ASR completion→STOP send=2.676 ms. Source `asr_worker` parse STOP
và phát priority mailbox **trước** enqueue transcript; owner ưu tiên mailbox nên
STOP ACK xuất hiện trước dòng TRANSCRIPT trong log. `DISCARDED_STALE_AUDIO` ngay
sau đó là transcript đã được mailbox xử lý, bị post-STOP context barrier chặn;
age_expired=false. Đây không phải Stop chưa được nhận. Không có worker failure
hoặc timeout cạnh tranh để giải thích STOP.

Bằng chứng này hỗ trợ spoken origin, cùng quan sát hai bánh dừng của operator.
Không có audit riêng từng keypress nên không tuyên bố loại trừ tuyệt đối một phím
đồng thời. Cleanup STOP thuộc session mới, request1, muộn25.125 s **sau STOP ACK
đầu**; không phải nguyên nhân dừng lượt Forward. Cả hai STOP có actual VOICE / IDLE ACK.

Từ đầu Stop audio đến STOP ACK=1.971 s; từ cuối audio đến STOP send=1.301 s.
Vì vậy không gọi spoken STOP là tức thời hoặc nhầm RTT mạng29 ms với tổng speech
latency. Đây là một utterance, không dùng để suy ra thống kê reliability hay mở
thêm VAD/Whisper tuning.

## Cleanup và các REJECT

Recorder actual exit **124** giữ nguyên. Owned PID nhận INT cleanup thành công
lúc7898.874 s, đóng sau50.154 s trong budget120 s. Tính lại bằng corrected M10.1
classifier vẫn là `INTENTIONAL_INTERRUPTION`, capture_ok=true, closed=true,
kernel drops0. Đây là launcher automatic cleanup đã được operator ủy quyền,
không phải operator tự bấm Ctrl+C, cũng không phải budget timeout. Không đổi exit0.

Ba UDP REJECT / STALE_SESSION đều trả cho CLOSE sau STOP của ba session:
connectivity, movement, exit. STOP đã retire binding; best-effort CLOSE không mở
lại hoặc tạo authority. Chúng nằm ngoài ACTIVE renewal, không phải feedback
silence hoặc actionable motion defect. Không sửa protocol chỉ để xóa các REJECT này.

## So sánh và quyết định demo-first

- Bảy log trước chưa xác minh powersave:10 accepted /7 UNCERTAIN, guard gap
  148.532–152.262 ms.
- Bảy log powersave OFF:13 accepted /4 UNCERTAIN, guard gap148.560–150.343 ms,
  rejection0; riêng7W9msv có8 accepted gồm cả4 intent, không UNCERTAIN.
- Lượt này:1 accepted /0 UNCERTAIN, pcap max ingress gap54.854 ms, rejection0.

Đường source/Bridge/UDP/PC acceptance hoạt động đúng trong lượt này, phù hợp
nominal STATUS40 ms và KEEP50 ms. Failed sessions không có pcap nên chưa so sánh
được delivery boundary khi lỗi. Không kết luận powersave, mode switching,
STALE_SESSION cleanup hoặc ASR threads là root cause hay root cause đã được sửa.

**Không có actionable controller defect mới. Không yêu cầu lặp powered direction,
mic-only hoặc diagnostic campaign để lấy verdict sạch.** Giữ guard148 ms,
max-age, confirmation, STOP, fault/motor guards và no automatic restart. Limitation
reliability VOICE vẫn OPEN; không có cơ sở tăng timeout hoặc sửa firmware.
Duy trì stationary switching: STOP→`/pause`→HAND; stationary VOICE→`/stop` đọc
actual VOICE/IDLE→`/resume` và lệnh mới.

Đề xuất chốt Phase1 theo **functional demonstration scope có documented limitation**,
làm selective local Voice/closeout checkpoint trước, rồi tiếp tục phần mềm Hand
Phases2–5 đã duyệt: manual Neutral+NVS, four-click, Backward13°, continuous HAND F/B.
Không chờ intermittent VOICE root cause vô thời hạn. Không gọi reliability PASS,
không hủy historical ABORT hoặc gộp Voice với thay đổi Hand. Build/deployment Hand
sau này theo review/approval của scope đó. Review này chưa sửa Hand; không hardware,
build/flash/reset/readback/commit/push bởi Codex.
