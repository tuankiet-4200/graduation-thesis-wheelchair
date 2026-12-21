# Trở về vận hành VOICE bình thường — không console/SWD/campaign

## Review practical_stability_20261221_01

Worktree lúc resume: HEAD a6c3b317; index/tracked source sạch, không có partial source
edit từ turn bị ngắt. Những untracked raw/historical helpers đã có vẫn giữ tại chỗ.
90 artifact hashes của phiên abort PASS, giữ nguyên ABORT/result/inventory.
Không movement START mới, mic chưa mở, VM chưa nối.

Transaction thất bại là UDPv2 STOP request1/sessiond53ff7a5269c46eeaae6b9cae09e5696,
send 20:52:03.380361 UTC20/12 (local03:52:03 ngày21/12), monotonic28316.859179827;
deadline150ms=28317.009179827 (~20:52:03.530361UTC). Expected actual central
ACK/STOPPED/VOICE/IDLE/active0/token rỗng trong deadline.

Immediate-mode pcap672bytes/3packets giữ được:

- STOP out timestamp1797799923380502000ns.
- CLOSE out1797799923531040000ns:150.538ms sau STOP, từ existing client.close
  trong cleanup, không retry movement/STOP.
- ACK **request1/session khớp**, STOPPED/VOICE/IDLE/active0/token rỗng,
  epoch160ed050bdaf192b/report9705132 đến1797799923537774000ns:
  **RTT157.272ms, muộn7.272ms so deadline**. Socket đã timeout/đóng nên reply muộn
  không được dùng để biến ABORT thành PASS. Source assertion không phải decode/filter
  rejection; không tăng timeout để nhận ACK muộn.

After-mode→ending: START0/STOPcounter+1/STATUS+63/RESULT+1; UART/parser/soft/resync/
hard/overflow không tăng; actual central vẫnVOICE/IDLE/output-off. Không evidence
new RF expiry, fault hay context retirement active. Startup có boot/reassociation
và UARTerrors23204→23250 trước clean readiness; không đủ gán electrical/firmware cause.

Khác phiên abort cũ: đã reconnect **sau** console-open, powersaveOFF, ping16.284ms
thành công trước STOP; DHCP log Bridge cũng trước MODEACK. Không thể kết luận lần
này do IP chưa sẵn sàng. Serial-open boot có liên quan chronology, **chưa chứng minh
causal** với delay157ms; pcap không chia được UART/Bridge send/Wi-Fi/host delay.
Không có clock anchors trong phiên này, không fabricate synchronization. Không có
ACTIVE nên không coi đây là reproduction của active feedback148ms. Correction
terminal feedback của active lease cũng chưa chịu fault trong lượt này.
Chưa có bằng chứng actionable firmware regression; không sửa firmware/deadline.

## Dùng app sẵn có

`run_device_mic.sh` đã có persistent mic4threads/ASR2s, manual confirmation, STOP,
fail-closed, event log và read-only network validation. Không cần campaign launcher.
Thêm wrapper nhỏ `run_ready_device_mic.sh` chỉ:

1. Tạo unique `voice_normal_XXXXXX` và giữ log riêng.
2. Chọn một Wi-Fi interface rõ ràng, profile powersave2 +runtimeOFF; chỉ activate
   profile nếu chưa trên wheelchair-b-lite, không reconnect đang-connected vô cớ.
3. Một ping -c1/-W1, existing network_preflight actual route/SSID/powersave PASS.
4. **Một UDP STOP150ms**, verify actual VOICE/STOPPED/IDLE/active0/empty token;
   timeout/rejection/sai mode dừng trước mic. Existing restrictive CLOSE cleanup
   giữ nguyên, không ARM/START/MODE/retry.
5. Chạy nguyên `run_device_mic.sh` với cùng logdir/stdin terminal. Không giám sát
   chuỗi cố định, không automated movement retry/resume, không đổi app runtime.

Không serial-open, SWD/debugger, trace arm, OBS1, reset, flash/readback hoặc passive
capture trong wrapper. Bỏ pcap ở lượt thường này để giảm tương tác/quyền cleanup;
TRANSPORT_END +request/feedback diagnostics giữ được bằng app. 2 focused tests/
6mock cases PASS (actual inlineSTOP validation và exact shell→existing mic path),
bash syntax PASS. Chỉ fake commands/UDP/mic; Codex không thao tác hardware.

## Một lệnh operator

Trước lệnh: **VM rời/cutoff OFF**, kê chắc bánh nâng, không người, cutoff trong tầm
tay. Đóng app/console cũ; không mở debugger. Giữ Hand Neutral/thả. Nếu đang HAND,
Triple Click **đứng yên với VM rời** để sang VOICE trước lệnh; wrapper không tự chọn
mode. Actual STOP ACK của central mới là admission, không chỉ Hand display.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
bash tools/voice/scripts/run_ready_device_mic.sh
```

Nhập sudo nếu hỏi. Chờ **VERIFIED actual Central VOICE/STOPPED/IDLE** và microphone
**READY**. Chỉ khi cả hai PASS, operator tự cho phép nối VM: cutoffOFF→nốiVM→ON,
kiểm bánh đứng yên. Không gõ confirmation ở lúc đang làm nguồn. Không có script
attestation hay automated fixed campaign; operator giữ quyết định cấp/cắt VM.

Thử ngắn theo thứ tự, chỉ tiếp khi lệnh trước bình thường/bánh dừng:

1. Forward → đúng pending thì `/confirm ID` → nói Stop ngay khi bánh quay.
2. Go back → manual confirm → Stop ngay khi quay.
3. Turn left → manual confirm → đợi actual central COMPLETED và bánh dừng.
4. Turn right → manual confirm → COMPLETED/bánh dừng.
5. Nếu tất cả tốt, lặp Forward/Stop rồi Go back/Stop, mỗi lần speech/confirm mới.
6. Kết thúc cutoffOFF/rútVM, `/quit`. Không mode switch trong lượt này; làm riêng
   sau khi continuous VOICE được xác nhận thực dụng.

UNCERTAIN, unexpected BLOCKED, hướng/chuyển động/feedback bất thường: **cắt/rút VM
ngay**, `/stop` hoặc `/quit`; không tự `/resume`, không confirm lại, không tự rerun.
Nếu readiness STOP timeout, VM phải vẫn rời và mic không mở; giữ log để review,
không chấp nhận ACK muộn hay dùng successful session cũ để bỏ admission.

Normal app có thể cho phép idle ASR recovery theo implementation hiện tại; operator
vẫn dừng lượt khi unexpected BLOCKED/worker failure. Không can thiệp runtime behavior.

## Evidence và quyết định sau lượt

Logdir hiển thị ngay khi chạy. Giữ `network_setup.log`, `readiness_network.json`,
`readiness_stop.json` (actual response/error/request_trace), `network_preflight.json`,
`voice_events.jsonl` (ASR/pending/manual confirm/START/STOP/TERMINAL/UNCERTAIN/
TRANSPORT_END+feedback counters/worker diagnostics), `exit.json`. Manual keyboard
input không được wrapper proxy-log; không suy ra mọi phím từ absence file. App
retains STOP reason/transport và utterance timing; cần operator ghi nhận thao tác.
Không pcap/central RAM trong lượt normal: không claim per-hop cause hoặc precise
central motor timing từ PC logs. Nếu lỗi lại, giữ logdir và operator observations,
review trước mọi retry/firmware change.

Giữ scoped hardware PASS trước (1888ms/STOP33.99ms/statusmaxgap72.45ms), local commits
49a12ef8/a5df6edc/a6c3b317 và verified archives. Operational stability vẫnOPEN,
HAND improvements HOLD. Chưa có new hardware result, không push/commit trong task này.
