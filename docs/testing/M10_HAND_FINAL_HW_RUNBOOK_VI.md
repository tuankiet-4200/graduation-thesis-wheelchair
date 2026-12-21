# HAND final — combined operator plan, CHƯA ĐƯỢC THỰC THI

Candidate built/software PASS, **chưa deployed/hardware PASS**. Deployment/reset và
powered bench phải có phê duyệt riêng; task này không thao tác hardware. Dùng mô hình/
USB/ST-Link/cutoff hiện có, không rewiring/analyzer mới, không campaign cũ.

## A — VM rời suốt deploy và setup

1. Review `evidence/M10_HAND_FINAL/build_20261221_01/candidate_manifest.json`.
   Cần cả Hand mới và Bridge metadata mới để calibration; STM mới cho continuous.
   Dùng existing deployment helpers, identity MAC/by-path/SN trước write, baud38400
   cho ESP, app-only0x10000; full application readback/SHA bắt buộc. STM app0x08000000
   verify/fullreadback. Giữ bootloader/partition/NVS, không erase toàn chip.
   Không chạy helper cũ hard-pin artifact RF5 khác; pins candidate phải được chốt
   khi operator duyệt deployment. Không tự flash trong thủ tục quan sát.
2. Quan sát Hand serial bằng công cụ hiện có,115200/8N1. Board đã được xác minh
   identity; không mở/reset Bridge chỉ để nghe Hand. Nếu NVS thiếu, kỳ vọng
   `MISSING/INVALID; movement inhibited`. Không cố motion để test missingref.
3. Đặt mô hình đứng yên, Hand ở pose Neutral mong muốn và sensor ổn định.2click
   ngắn, nhấn lần3 giữ **ít nhất3s sau debounce**, chờ `SUCCESS STORED`. `PREVIEW`
   ở thirdpress chưa phải thành công. Thả nút, để Neutral, chỉ press mới sau đó
   được phép motion. Không bắt pose mới trùng Neutral cũ. `FAILED` thì giữ VM rời,
   dừng và review, không auto retry. Thirdshortrelease hủy preview và có thể toggle;
   đây không phải một calibration success.
4. Sau approved Hand-only power-cycle (USB rút5s/cắm lại, Hand thả), kỳ vọng
   `NVS RESTORED`, reference cũ được giữ dù startup pose khác. Đưa về Neutral đãcal
   trước fresh press. Không auto-cal theo pose boot. Không erase NVS chỉ để tạo ca
   missingreference nếu đã có record tốt; ca missing chỉ quan sát lần đầu khi có.
5. Mô hình vẫn đứng yên/VMrời:3shortclick để HAND↔VOICE, xem actual central và Hand/
   Bridge correlated ACK qua công cụ hiện có. Không dùng3rdhold để switch. Kiểm một
   calibration gesture không phát mode request. Không START trong bước setup này.

## B — chỉ sau review A và phê duyệt powered

Mô hình cố định, bánh nâng, không người, fuse/cutoff có sẵn/tầm tay, điện/wiring đúng
cấu hình đã làm. Hand thả/Neutral, chọnHAND, fresh idle output-off proof trước VM ON.
Bật VM, bánh phải đứng yên; bất thường thì cắt/rút VM, dừng, không retry/re-arm.

1. HAND F/B/Left/Right theo press/hold hiện có; dừng bằng deadmanrelease. Kiểm Backward
   dễ vào hơn ở13° và vềNeutral12°, hai turn actualCOMPLETED/đứngyên, không đo ground90°.
2. Một lượt sustained F hoặc B **35s**, operator giữ validgesture/deadman, cutoff sẵn.
   Đây là phép kiểm manual, không auto hold/reSTART. Telemetry generation/START count
   phải giữ đúng một run qua30s; thảdeadman phải off ngay. Không cần tự tính tick;
   dùng clock/status công cụ hiện có. Nếu Monitor/loss/fault xuất hiện thì dừngreview,
   không giữ tiếp để “đủ35s”. Không bỏ Monitor/no-motion guard.
3. StationaryTripleClick đổi VOICE, actualVOICE ACK; normal app một speech+manualconfirm
   vàspokenSTOP là compatibilitycheck tối thiểu, không mở lại stabilitycampaign.
   Cắt/rútVM rồi `/quit`. Chỉ review kết quả thực mới ghi hardwarePASS.

Khi tới lượt VOICE được duyệt, app thường một command (không serialBridge/SWD):

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && bash tools/voice/scripts/run_ready_device_mic.sh
```

Không tự gọi lệnh này để cấp nguồn/thửhardware trong task offline. VM rời lúc
readiness, actualVOICE/STOPPED/IDLE và micREADY trước motorpower, mọi movement
`/confirm ID` mới; UNCERTAIN/BLOCKED/bất thường:cutoff/rútVM, `/stop` hoặc `/quit`,
không `/resume`/retry. VOICE feedback silence limitation chưa hết, guards giữ nguyên.

## Rollback nếu được duyệt riêng

Không tự rollback khi có lỗi. Artifact cũ đã hash-check và archive: Hand776816/
f463b1d8…, Bridge816864/2a6da194…, STM39084/2bc85095…. Nạp app cũ cùngoffset, identity/
writeverify/fullreadback như deployment; không đụng boot/partition/NVS. Old Hand
quay về autocal boot behavior cũ, old STM30s cap; recordNVS mới không bị erase.
Manifest/rollback inventory và archive có đủ paths/SHA; không dùng rejected Hand build.

Giới hạn: chưa physicalNVS interruption/encoderstationary/thermal/continuousbench
acceptance; IWDG/CPUhang/obstacle physical deferred. Không có rider/ground trial được
cấp phép bằng tài liệu này. Không push.
