**SUPERSEDED / actual session ABORT before microphone/VM, preserved. Do not rerun the fixed campaign.**
[Current normal-operation procedure and review](M10_VOICE_NORMAL_OPERATION_VI.md).

# Một lượt thực dụng VOICE → HAND → VOICE, bánh nâng

Dùng firmware đang deployed: Bridge816864/2a6da194…dec22c, STMdiagnostic39084/
2bc85095…49dea, Handdiagnosticf463b1d8…475ee56; normal Voice mic4threads/ASR2s.
Không build, flash, reset, full readback, trace arm hay chạy idle campaign riêng.
Một launcher/một mic process,6 planned VOICE START và1 HAND Forward START.
Đây là chuẩn bị đã mock, **chưa có hardware result mới**.

## Một lệnh

Trước lệnh: VM rời/cutoff OFF; hai bánh nâng, kê chắc, không người; cutoff trong tầm
tay. Giữ USB/nguồn logic và ST-Link như cấu hình đã dùng, không thêm nguồn STM32.
Hand đứng yên Neutral/thả deadman; đóng app Voice/console/capture khác.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/run_voice_practical_once.py
```

Launcher tự kiểm retained firmware/source pins, post-console readiness, SoftAP/IP,
profile/runtime powersave OFF, fresh actual VOICE ACK, capture immediate và idle
STOP request/ACK; sau đó mở normal persistent microphone một lần. Enter ban đầu,
sudo nếu hỏi. **READY chưa cho phép nối VM:** đợi câu hỏi riêng cho phép nối VM,
Enter đồng ý, sau cue tiếp mới cutoff OFF → nối VM → ON, kiểm bánh đứng yên → Enter.
Chờ `PASS — POWERED IDLE`. Không nói hướng trước cue.

## Thao tác theo ACTION, không tính giờ hoặc gõ khi giữ glove

| Thứ tự | Thao tác | Phải thấy trước bước tiếp |
|---|---|---|
| 1 | Nói **Forward**, đúng pending thì `/confirm ID` một lần; bánh quay: nói **Stop ngay** | Actual STOPPED/VOICE/IDLE và output-off/stationary |
| 2 | **Go back**, confirm đúng ID một lần; bánh quay: **Stop ngay** | STOPPED +settled gate |
| 3 | **Turn left**, confirm một lần; chờ, không nói Stop nếu hoạt động bình thường | Actual central **COMPLETED**, rồi settled |
| 4 | **Turn right**, confirm một lần; chờ | Actual central **COMPLETED**, rồi settled |
| 5 | Gõ **`/pause`**, chờ PAUSED/STOP; Hand Neutral/thả, **Triple Click** sang HAND | Launcher xác nhận actual central HAND ACK/mode/epoch mới, released proof, output-off/stationary. Chưa giữ deadman trước ACTION HAND |
| 6 | Tại **ACTION HAND**: đúng một Forward bằng giữ deadman/nghiêng Forward; khi thấy bánh quay, **thả deadman ngay**, về Neutral | Launcher tự kiểm1newSTART, fresh released proof/Hand-origin STOP/output-off. Không gõ khi giữ Hand |
| 7 | Sau VERIFIED HAND release STOP: Neutral/thả, **Triple Click** sang VOICE | Actual central VOICE ACK/mode/epoch mới và stationary/off; rồi gõ **`/resume`** một lần |
| 8 | Sau LISTENING/cue mới: **Forward**, manual confirm, **Stop ngay** khi quay | STOPPED +settled |
| 9 | **Go back**, manual confirm, **Stop ngay** khi quay | STOPPED +settled; PASS chuỗi |
| 10 | Cutoff OFF/**rút VM**, rồi **`/quit`**; Enter tại closing VM attestation | Cleanup/exit/evidence path |

ID pending do app sinh; dùng ID hiện trên màn hình, thường1..6. Mỗi movement phải
có speech mới và confirmation tay mới, không auto-confirm/restart. Bốn spoken STOP
phải gắn audio vào ACTIVE của đúng movement; keyboard fallback/expiry không tính
PASS spoken STOP. COMPLETED turn là odometry trên bánh nâng, không claim90° ground
angle accuracy. Physical direction/stop observations cần operator báo sau lượt.

Mỗi bước có cue riêng. Settled gates dùng actual output-off/stationary>=200ms qua
hai sample, hoàn tất trong7s; không đợi cứng7s. Mode-switch windows60s, HAND action35s
và release proof7s có giới hạn. Không tự retry click/mode/START khi gate đã ABORT.

## ABORT và giới hạn

**UNCERTAIN, BLOCKED, chuyển động/hướng sai hoặc feedback bất thường: cắt/rút VM
ngay**, không chờ phần mềm. `/stop` luôn gửi restrictive STOP và dừng chuỗi; `/quit`
sớm hoặc Ctrl+C giữ partial outcome/ABORT. Không `/resume` sau lỗi, không confirm
lại/ra hướng khác, không chạy lại cùng session. Lỗi nhận đúng hướng, START, terminal,
modeACK, worker/capture hoặc telemetry phải dừng trước bước tiếp. Một app bị BLOCKED
không được coi là phục hồi chỉ vì sau đó STOP confirmed.

Passive capture bounded600s/64MiB/20000packets cho cả lượt; đây là **logistics**,
không tăng feedback148ms/UDP150ms, source/authority freshness, VOICE4s/HAND30s caps,
ASR2s hay motion/fault protections. Giữ cùng mic process, không reset/re-arm trace.
Recorder lưu actual exit/provenance; timeout thật không được đổi thành success.

## Evidence và điều kiện kết luận

Session: `docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_practical_stability_20261221_01/`.
`pc/voice_events.jsonl`, `network/traffic.pcap`, `stm/*` CLI/snapshot/proof,
serial raw/parsed và `sequence.jsonl`, manual inputs, approval/disconnection receipts,
actual app/recorder exit, result/ABORT/inventory. Raw timestamps không đồng nghĩa
các clock đã synchronize; không fabricate VM edges hoặc trace record.

Mode RESULT Bridge log được phát sau `hmb_result` kiểm actual central source/seq/
bridge/intent/flags; launcher còn kiểm actual STM mode/new epoch/off và source
readiness. Chưa đọc Hand serial ACK trong lượt này; không claim riêng Hand display ACK.
HAND START có thể được snapshot sau release vì ngắn; nếu không có ACTIVE sample,
physical direction là operator observation, không giả sampled target/STOP latency.

Nếu chuỗi thực tế/evidence review đạt6VOICE+1HAND, bốn active spoken STOP, hai turns
COMPLETED, actual modes/epoch/source retirement, không abnormal feedback/no-restart:
đề xuất đóng **operational VOICE blocker cho practical elevated-wheel demo** trên
cấu hình này. Không claim statistical reliability, worst-case physical STOP, loaded/
ground turning accuracy, CPU-hang protection hoặc obstacle protection. Giữ mọi lịch
sử FAIL/ABORT, startup/XSTOP/communication limitations. Chỉ sau review mới chuyển
sang approved HAND improvements Phases2–5; không tự implement trong lượt này.
