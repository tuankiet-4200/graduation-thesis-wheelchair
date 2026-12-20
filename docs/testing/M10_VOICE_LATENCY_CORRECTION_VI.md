**Latest20December — current blocker is active feedback silence, not ASR latency.**
Microphone VM-OFF PASS reviewed; powered1yw99m actuates but is incomplete.
[Review and diagnostic-only PC logging patch](M10_VOICE_POWERED_FEEDBACK_SILENCE_REVIEW_VI.md).
Keep4threads/deadlines; no inference overlaps the active failure. Hand2–5 stay on
hold; no blind retry of the powered procedure below.

**Latest20December:** [actual microphone VM-OFF scoped PASS](M10_VOICE_MIC_HARDWARE_CLOSEOUT_VI.md)
is now reviewed. Do not repeat the four-command pending/cancel checks below.
Use [one powered Forward/STOP proposal](M10_VOICE_POWERED_FORWARD_ONCE_VI.md) after
separate powered approval. Old pending-live statements below are historical;
current powered acceptance/local checkpoint/Phases2–5 still wait for real results.

# Phase1 — PC Voice4 threads, giữ nguyên deadline

20/12/2026. **Software/retained-PCM verified candidate; chưa live microphone hoặc
powered VOICE verification mới.** Phase2–5 Hand/STM32 chờ operator powered VOICE
results và review. M11 Mobile App là OPTIONAL sau core system, không là dependency.

## Diagnosis từ năm standalone logs

31 transcript đều bị owner loại vì audio age2.020–2.252s >2s;19 transcript là
`forward.`. Cả năm microphone đạt READY; không có startup VAD rejection. ASR
1.860–1.962s, queue/wakeup delay0.067–0.338s (median0.167), owner delay median2.7ms
(max92.7ms, có xử lý STOP trước report). Endpoint200ms giữ nguyên; freshness tính
từ clip end, không tự trừ endpoint/queue hoặc đổi timestamp để làm speech mới.
Mỗi process có một idle timeout recovery, sau timeout thứ hai fail-closed. STOP
vẫn qua mailbox ưu tiên ở worker trước stale-result gate của owner.

Whisper spawn/model load xảy ra mỗi utterance; tiny.en, CPU, beams5/best-of5,
hai threads khiến budget rất sát. Source polling50ms có thể vượt mốc deadline tới
một quantum; timeout có exit0 lúc cleanup không chứng minh inference hoàn tất
trong2s. Không đổi classification timeout thành success, không cần sửa polling
hoặc deadline cho correction có số đo này.

[Diagnosis](evidence/M10_SYSTEM/voice_latency_20261220_01/diagnosis.json).

## Benchmark và correction tối thiểu

Sequential20 inferences, cùng tám production segments từ retained indoor44s PCM;
mọi segment so byte với replay VAD hiện tại. Hai cấu hình chạy xen kẽ, thêm một
Forward và short STOP repeat; không mic/UDP/device. Đây là sample nhỏ trên host
hiện tại, không reliability study hoặc bảo đảm latency dưới mọi CPU load.

| Threads | Samples | Median ASR | Range |
|---|---:|---:|---:|
|2|10|1.607s|1.307–1.710s|
|4|10|1.131s|0.905–1.457s|

Median giảm khoảng29.6%. Cả hai cấu hình nhận cùng transcript/intent trên các clip
này; latency2-thread lần này thấp hơn live logs trước, không giả định tải/thermal
hoặc host scheduling giống nhau. Measurement ceiling5s chỉ để đo runtime đầy đủ,
**runtime ASR vẫn2s**, không đưa5s vào launcher.

Report baseline đầu giữ nguyên: harness đã gán nhầm expected của hai STOP cap/tail.
Clip04 thực chứa STOP, clip05 là BLANK_AUDIO theo offline_ASR16December. Evaluation
đã sửa nhãn riêng, không đổi PCM/output hoặc chạy lại benchmark để sửa nhãn.
[Raw baseline](evidence/M10_SYSTEM/voice_latency_20261220_01/benchmark_baseline.json),
[evaluation](evidence/M10_SYSTEM/voice_latency_20261220_01/benchmark_evaluation.json).

Changes chỉ PC: Workers fallback2→4 threads và standalone launcher explicit4.
CLI vốn default4, nhưng lệnh operator cũ truyền2; không tiếp tục dùng lệnh đó.
Không đổi Whisper binary/model/decoder, VAD/DC/saturation/startup, grammar,
confirmation10s, audio freshness2s, ASR2s, health budgets, STOP/UDP/authority hoặc
fault handling. IndoorV3 checkpoint gốc vẫn trong Git/archive; đây là candidate
PC profile mới, không thay lịch sử identity của V3.

## Focused verification

- Exact launcher mock dùng executable giả, không microphone/socket; kiểm4 threads,
  original deadlines và profile; giữ human console + JSON evidence riêng.
- Replay31 historical transcripts vẫn reject stale, zero ARM/START: không biến
  các failure cũ thành PASS bằng cách nới gate.
- Real VAD replay + actual ASR worker4/default2s + actual owner, fake capture
  heartbeat/transport/manual confirmations: Forward/Go back/Left/Right pending,
  chỉ fake START sau key confirmation; ba actual retained STOP gồm short STOP và
  capped STOP qua priority mailbox. Backlog0.30s được chèn mô phỏng; owner audio
  age1.210–1.612s, không timeout hoặc fail-closed trong lượt đó. Capture worker
  không được start, không arecord/UDP/device. Harness ghi worker_diagnostics=null
  vì close() không return; không suy từ null thành worker exit0 hoặc thêm receipt
  giả. Worker failure/kill/reap protections được kiểm riêng trong regression suite.
- 205 distinct Python tests có PASS evidence: lượt đầu184 direct PASS + một PASS
  in summary trên dòng riêng;21 errors do socket sandbox và default host-server
  path cũ (20 methods). Chỉ rerun hai nhóm liên quan với explicit environment và
  loopback permission:23 PASS, ba overlap. Giữ nguyên first-run FAIL log. Cached
  C host server đã có sẵn, không compiler/build mới hoặc RF5 binary verification.

[Real-ASR/mock-owner receipt](evidence/M10_SYSTEM/voice_latency_20261220_01/offline_pipeline.json),
[regression reconciliation](evidence/M10_SYSTEM/voice_latency_20261220_01/regression_summary.json).

## Operator — functional test ngắn

Giữ firmware Hand diagnostic/RF5 Bridge/STM32 F-01 OBSTACLE0 hiện có. Không reset,
flash, mode console campaign, F-01 hoặc calibration lại. Bắt đầu VM rời, xe đứng
yên, Hand Neutral/deadman thả. Nếu cần, dùng stationary Triple đang verified để
chọn VOICE trước khi mở app; nối laptop tới wheelchair-b-lite như trước.

Đọc ACK actual central bằng STOP không di chuyển:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
PYTHONPATH="$PWD/tools/voice" /home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u -m voice_control --text Stop --udp 192.168.4.1:8765 --device-profile B_LITE_DEVICE --udp-timeout 0.15
```

Chỉ tiếp tục với actual ACK/STOPPED/VOICE/IDLE, active0/empty token; không coi local
READY là mode ACK, không tăng timeout khi chưa ACK.

**Một lệnh microphone:**

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash tools/voice/scripts/run_device_mic.sh
```

1. **WAIT:** giữ yên/không nói lúc startup; chờ VOICE READY/Listening.
2. **VM vẫn rời:** nói Forward; phải hiện FORWARD và pending `/confirm N`. Nói Stop
   để hủy, yêu cầu STOP confirmed. Không confirm khi VM rời để tránh Monitor fault.
3. **Chỉ sau approval powered riêng:** kê bánh chắc, không người ngồi, cutoff với
   được; Hand thả/Neutral, không pending. Nối VM khi cutoff OFF, bật ON và kiểm
   powered idle không twitch. Nếu bất thường cắt/rút VM ngay.
4. **Đúng một Forward:** nói câu mới, kiểm đúng pending, tự nhập `/confirm N` một
   lần theo ID hiện tại. Chỉ actual STM32 ACCEPTED/ACTIVE mới là START; không auto
   confirm. Khi hai bánh quay, nói Stop ngay, không đợi LIMIT4s. Giữ `/stop` và
   physical cutoff làm fallback độc lập; microphone vẫn nghe khi ACTIVE.
5. STOP confirmed và bánh dừng →cutoff OFF/rút VM→`/quit`. Gửi directory log và
   observation: hai bánh có quay đúng không, STOP do speech/keyboard/LIMIT/fault?
   Nếu timeout/worker unhealthy/UNCERTAIN hoặc không dừng: cắt/rút VM, kết thúc,
   không auto retry/re-arm. Operator event logs không tự đo PWM/physical latency.

Không ground trial mới hoặc Hand firmware modification từ tài liệu này. Sau
review actual powered VOICE result mới chuyển sang coordinated Phases2–5.
