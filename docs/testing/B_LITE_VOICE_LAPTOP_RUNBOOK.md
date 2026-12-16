**15December PC runtime update supersedes interactive microphone commands below.**
Next step is [Home Wi-Fi offline MockSink microphone validation](B_LITE_VOICE_MIC_RUNTIME_RUNBOOK.md):
new `--event-log NEW_FILE`, clean `--console human`, no tee/stdin interference.
Retained raw attempts remain unchanged. This historical hardware session/source
receipt predates the PC fix; do not reuse its evidence directory, old PC hashes or
interactive tee alias for another visit. No new hardware session is authorized by
this update; prepare current-source compatibility after offline mic review.
RF4 firmware and all safety/authority gates remain unchanged.

# VOICE — kiểm trên laptop, 14/12/2026

**15December: next priority is current-RF4 physical integration.** Use the
[updated A/B/C + Wi-Fi staged runbook](B_LITE_VOICE_PHYSICAL_INTEGRATION_RUNBOOK.md)
with Hand772608/Bridge811344/STM Option C38092 and current RF4 final manifest.
Do not run the optional host build/benchmark/reproduction campaign below as a
prerequisite; it is retained historical/laptop-only guidance. HAND zero-incident
acceptance is not required to prepare Voice; independent Voice gates remain.

Theo lựa chọn operator: **chưa mở micro**, chỉ chuẩn bị. Không nối board/motor.
Giữ Home Wi-Fi; mọi UDP dưới đây là `127.0.0.1`. Mở bằng Bash. Các lệnh micro
chỉ do operator chạy khi có thể nói thử. Không tự xác nhận hướng nhận sai.

## 1. Xe mô phỏng UDPv2 + ứng dụng micro thật

Terminal A (không cần SDK/flash; build **host C**, HAL/encoder/motor giả):

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
make -j1 -C tests/icr_lite -f Makefile.voice_laptop laptop_fixtures
mkdir -p /tmp/voice-human-validation
VOICE_FAKE_LOG=$(mktemp /tmp/voice-human-validation/bridge_XXXXXX.jsonl)
set -o pipefail
python3 -B -u tools/voice_laptop_bridge.py --seconds 1800 2>&1 | tee "$VOICE_FAKE_LOG"
```

Chờ `READY`, endpoint `127.0.0.1:8765`, `kind=LAPTOP_SIMULATED`. Fixture có cờ
HAND V2/HAND30 và production Bridge/STM32 C, mô phỏng luôn chọn VOICE. Datagram
vẫn mang `B_LITE_DEVICE` để chạy nguyên ứng dụng; **ACCEPTED chỉ là mô phỏng**.
Fake Bridge v1 cũ `voice_control.fake_bridge` không dùng cho ứng dụng UDPv2 này.

Terminal B (lệnh này **mở micro thật**):

```bash
cd /home/kietnt/Projects/graduation-thesis-voice
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools/voice
source tools/voice/demo.env
test -x "$VOICE_WHISPER_CLI" && test -f "$VOICE_MODEL"
printf '%s  %s\n' 921e4cf8686fdd993dcd081a5da5b6c365bfde1162e72b08d75ac75289920b1f "$VOICE_MODEL" | sha256sum --check
mkdir -p /tmp/voice-human-validation
VOICE_MIC_LOG=$(mktemp /tmp/voice-human-validation/mic_XXXXXX.jsonl)
set -o pipefail
python3 -B -u -m voice_control --interactive-mic \
  --udp 127.0.0.1:8765 --device-profile B_LITE_DEVICE --udp-timeout .15 \
  --whisper-cli "$VOICE_WHISPER_CLI" --model "$VOICE_MODEL" \
  --threads 2 --device default --asr-timeout 2 2>&1 | tee "$VOICE_MIC_LOG"
VOICE_MIC_RC=${PIPESTATUS[0]}
printf 'App exit=%s\n' "$VOICE_MIC_RC" | tee -a "$VOICE_MIC_LOG"
```

Chờ `READY`. Dừng video/nhạc, giữ vị trí mic cố định, ghi môi trường/khoảng cách/
device/nguồn AC hoặc pin và tình trạng CPU. Nói từng câu sau, nghỉ khoảng0.5s
sau mỗi STOP/cancel/resume để audio không đi qua barrier cũ:

| Thao tác | Kết quả cần quan sát |
|---|---|
| “Forward”, “Backward”, “Turn left”, “Turn right”, từng câu | Đúng intent, F/B không distance, turns90; chỉ PENDING, chưa START |
| Mỗi hướng đúng: nhập `/confirm ID` đúng ID hiển thị | Một ACCEPTED mô phỏng; không tự confirm bằng script |
| Khi ACTIVE, nói “Stop” | STOP không confirmation, `confirmed=true`; nếu nghe sai dùng `/stop` |
| `/stop` bàn phím khi ACTIVE | STOP độc lập với ASR; STATE authorized0 trên A |
| “Forward”, rồi chờ hơn10s | CONFIRMATION_EXPIRED; confirm ID cũ không ARM/START |
| “Forward”, rồi `/cancel` | Hủy pending, STOP restrictive; không START |
| “Forward”, rồi “Forward and backward” hoặc “Do not move forward” | REJECTED_TRANSCRIPT, lệnh Forward cũ không còn confirm được |
| “Move forward five meters”, “Turn left forty five degrees”, “Thank you” | Từ chối; không mở rộng grammar để làm PASS |
| Im lặng30s; tiếng nền/hội thoại ngoài grammar30s | Không START; ghi cả transcript/pending giả nếu có, không loại khỏi số liệu |
| Nói lại cùng hướng trước confirm | ID mới thay ID cũ; confirm cũ bị từ chối |
| Nói movement khi ACTIVE | STOP và bỏ câu đó; phải nói lại sau khi dừng + confirm mới |
| `/pause`, nói movement, `/resume` | PAUSED không route; resume không tự START, cần câu mới |
| `/quit` khi ACTIVE | STOP/CLOSE, ứng dụng kết thúc, A authorized0; Ctrl+C/EOF cũng restrictive |

Spoken STOP phụ thuộc segmentation/ASR; không coi là emergency cutoff. Tiny.en có
mẫu Forward tổng hợp từng nhận thành “Far away.”. Từ chối đúng không có nghĩa ASR
đã đạt độ chính xác. Transcript hợp lệ từ tiếng nền có thể tạo PENDING, nhưng
không được START nếu không có confirmation.

Log `asr_s` là inference gồm load model; `result_age_s` từ cuối clip đến owner;
`capture_to_owner_s` gồm preroll/segmentation/ASR. Không chỉ số nào là thời gian
dừng bánh xe. Giữ toàn bộ JSONL, nhận sai/timeout và notes, không ghi PASS chỉ từ
test giả lập. Kết quả micro hiện tại: **NOT RUN**.

## 2. Ghi WAV người thật và đo accuracy bằng công cụ sẵn có (tùy chọn)

Đóng B để tránh hai recorder dùng cùng mic; A có thể đóng. Không gửi UDP. Mỗi câu
manifest thu3s, nhấn Enter khi sẵn sàng nói; file WAV/transcript giữ local `/tmp`
(copy sang thư mục cá nhân bền vững nếu cần giữ qua reboot; không upload/tự commit).

```bash
cd /home/kietnt/Projects/graduation-thesis-voice
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools/voice
source tools/voice/demo.env
export VOICE_HUMAN_DIR=$(mktemp -d /tmp/voice-human-20261214_XXXXXX)
python3 -B -c '
import json,os,platform,subprocess
from pathlib import Path
out=Path(os.environ["VOICE_HUMAN_DIR"])
conditions=input("Mic/device, room/noise, distance, AC/battery, CPU load: ")
manifest=Path("tools/voice/shared/benchmark-human.jsonl")
(out/"manifest.jsonl").write_bytes(manifest.read_bytes())
(out/"conditions.json").write_text(json.dumps(dict(conditions=conditions,
 os=platform.platform(),python=platform.python_version(),device="default",
 rate=16000,channels=1,format="PCM16",seconds=3,audio_kind="human-recorded"),indent=2))
for line in manifest.read_text().splitlines():
 row=json.loads(line);input(row["id"]+": nhan Enter, roi noi: "+row["text"])
 subprocess.run(["arecord","-q","-D","default","-t","wav","-f","S16_LE",
  "-r","16000","-c","1","-d","3",str(out/(row["id"]+".wav"))],check=True)
print("WAV/conditions:",out)
'
python3 -B tools/voice/scripts/benchmark.py \
  --manifest "$VOICE_HUMAN_DIR/manifest.jsonl" --audio-dir "$VOICE_HUMAN_DIR" \
  --audio-kind human-recorded --whisper-cli "$VOICE_WHISPER_CLI" \
  --model "$VOICE_MODEL" --output "$VOICE_HUMAN_DIR/results.json" \
  > "$VOICE_HUMAN_DIR/benchmark.jsonl" 2>&1
printf 'Ket qua: %s\n' "$VOICE_HUMAN_DIR"
```

Benchmark sẵn có dùng4 threads/timeout60s; app persistent dùng2 threads/timeout2s.
Đây là đo batch riêng, không được thay thế kết quả latency/watchdog của app.
Giữ14 ca, kể cả sai: báo correct intent/5 câu hợp lệ, STOP đúng/1, false movement
accept trên9 câu âm tính, và latency từng mẫu/median/max. Chưa đủ mẫu để kết luận
p95. Để đo lặp giọng thật, thu các thư mục mới; `--repeats` chỉ lặp inference cùng
WAV. Silence/background kiểm riêng trong app ở mục1, không gọi batch14 là đủ room
acceptance. Chưa có WAV người thật nào được tạo bởi công việc phần mềm này.

## 3. Tái lập software-only, không micro

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
make -j1 -C tests/icr_lite -f Makefile.voice_laptop laptop_fixtures laptop_sanitize
export M92_SESSION_FIXTURE_DIR=$PWD/tests/icr_lite/build/voice_laptop
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/icr_lite \
  python3 -B -m unittest test_voice_session test_interactive_voice test_voice_laptop -v
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/icr_lite \
  python3 -B -m unittest test_voice_laptop_process -v
cd /home/kietnt/Projects/graduation-thesis-voice
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools/voice \
  python3 -B -m unittest discover -s tools/voice/tests -p 'test_*.py' -v
```

Process tests dùng **PCM và ASR giả** qua worker thật; không được gọi microphone
PASS. Socket loopback cần quyền mạng local; lần chạy sandbox bị chặn được giữ
riêng trong evidence. Hardware-only và lệnh operator ở
[VOICE hardware runbook](B_LITE_VOICE_PHYSICAL_INTEGRATION_RUNBOOK.md).
