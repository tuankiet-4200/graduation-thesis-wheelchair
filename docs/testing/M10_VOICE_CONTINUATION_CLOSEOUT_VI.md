# Powered Forward và active spoken STOP — scoped functional PASS

Session `voice_operational_continue_20261221_01` đã hoàn tất;119 raw hashes và
original inventory/file set đã kiểm. Actual launcher/app exit0, không ABORT,
UNCERTAIN/FAIL_CLOSED/ASR timeout. Recorder actual124 là intentional INT cleanup
46.86s sau start, trước120s deadline; giữ nguyên124/provenance,0 kernel drops.

Một manually confirmed Forward `/confirm 1`; actual ARM AUTHORIZED22.484ms,
START ACCEPTED17.862ms, generation1, targets Left/Right +30RPM. Central start tick
7947800, STOP tick7949688: **1888ms**. Active snapshot có authorized/STBY/drive1,
PI mask3, CCR160/91 và encoder response; delta từ sampled ACTIVE tới final tail
A−1037/B+1144 counts. Không suy ra ground travel, loaded capability hay góc quay.

ASR transcript `forward.` tạo pending, `Stop.` có audio26575.524658→26576.024658,
ASR hoàn tất26577.058788; STOP gửi26577.062514, RTT33.988ms, actual central
VOICE/IDLE/active0/empty token. Chỉ keyboard `/confirm 1` và `/quit`; không `/stop`.
`/quit` tận26589.060523, khoảng12s sau STOP. Priority STOP mailbox được owner xử lý
trước khi log TRANSCRIPT; dòng DISCARDED_STALE_AUDIO sau đó là barrier đã retire
utterance, không phủ nhận spoken STOP đã được ưu tiên xử lý.

STOP xảy ra136ms trước last beacon+160ms proof expiry và2112ms trước4s RUN_LIMIT.
Không phải LIMIT, expiry, cleanup hoặc automatic revocation. Central timestamp và
PC timestamp không được coi là synchronized. Final snapshot tick7964032,14.344s
sau STOP, inhibited/off, authorized/STBY/CCR/PI/drive0; có một ending sample, không
claim full liên tục14s settled capture. Exactly starts/icr_starts+1.

Pcap98 packets/30444bytes,47 genuine CENTRAL_STATUS; interarrival13.031–72.445ms,
mean40.185ms.35 KEEP, send gap51.757–54.182ms/mean53.428ms. PC accepted feedback48
(gồm START context), mọi rejection counter0, max accepted age68.569ms. Pcap gap là
host capture interarrival, không phải max PC owner processing gap; current logs
không lưu mọi owner acceptance timestamp. Không terminal REVOKED/FAULT/LIMIT trong
movement; STOPPED là kết thúc actual, cleanup STOP thứ hai tách biệt.

Từ powered idle: stops+3 phù hợp generic restrictive STOP trước RPC khi retire
active binding +explicit spoken STOP RPC +idle `/quit` STOP. UART producer order
không được đo bằng first-stop export, nên attribution generic path dựa source và
counter consistency, không được gọi là riêng một captured UART frame. resync+1
ở fresh Voice proof; soft+1 sau completed STOP/retired freshness (không active loss).
Hard/UART/parser/overflow không tăng sau admission. Serial-open startup có UART+50/
parser+1 trước clean readiness, được ghi riêng; không suy ra electrical root cause.

Trace: boot đã đổi, receipt arm cũ invalid; không arm/reset; không export. Không
claim diagnostic terminal-retirement correction đã chịu active fault trong lượt
không có fault. One success không chứng minh initiating RF/UART/UDP root cause đã
hết, hay statistical reliability; operational stability vẫn OPEN.

[Deterministic correlation](evidence/M10_VOICE_TERMINAL_FIX/continuation_closeout_20261221_01/review.py)
/[metrics](evidence/M10_VOICE_TERMINAL_FIX/continuation_closeout_20261221_01/correlation.json).
Giữ toàn bộ failure history. Local checkpoint theo EVIDENCE_RETENTION:678 members,
24,211,084-byte archive full temporary restore/SHA PASS, originals retained.
Clone Git cần archive riêng; không phải off-machine backup. Hand improvements HOLD
cho tới practical stability sequence được review.
