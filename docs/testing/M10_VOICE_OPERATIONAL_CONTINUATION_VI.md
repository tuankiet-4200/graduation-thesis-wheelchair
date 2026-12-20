# Continuation duy nhất: firmware đã deployed → STOP → mic → Forward/spoken STOP

Đã được operator duyệt; Codex chỉ prepare/check/mock, chưa chạy hardware.
Session mới: `docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_operational_continue_20261221_01/`.
Không chạy lại deployment launcher hoặc idle-only launcher đã chuẩn bị trước đó.

## Một lệnh

VM rời/cutoff OFF. Mô hình không người, hai bánh nâng và cố định; cutoff trong tầm
với. Hand để Neutral/deadman thả; không cần tự đổi HAND/VOICE trước khi chạy.
Giữ USB Bridge/Hand và ST-Link như hiện tại, không thêm nguồn STM32. Đóng mọi app
Voice/console/capture khác. Không tháo dây. Launcher chấp nhận bắt đầu HAND hoặc VOICE.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/run_voice_operational_continue.py
```

1. **VM VẪN RỜI:** Enter xác nhận điều kiện ban đầu. Nhập sudo nếu hỏi.
   Chờ post-open central/output-off +UART/STATUS progression; HAND nếu selected
   cần released/Neutral proof thật; VOICE không dùng old HAND proof để cấp quyền.
2. **CHỜ:** sau console-open mới kiểm/nối SoftAP, profile/runtime powersaveOFF,
   một ping xác nhận đường IP. Chỉ một lệnh `mode voice`, ACK phải khớp actual
   central epoch mới trong RAM; mở immediate-mode UDP8765 capture rồi một STOP150ms.
   Phải có actual VOICE/STOPPED/IDLE/active0/token rỗng và full STOP request/ACK
   tương ứng trong pcap. Sai bất kỳ check nào: ABORT trước mic/VM, không retry.
3. **Mic READY CHƯA cho phép nối VM.** Tại câu hỏi
   `VM VẪN RỜI ... Enter để CHO PHÉP bước nối VM`: kiểm lại bánh nâng, cố định,
   không người/cutoff; Enter nếu đồng ý. Sau đó mới có cue nối VM.
   **Cutoff OFF → nối VM → ON**, bánh phải đứng yên, Enter xác nhận hoàn tất.
   Launcher kiểm powered-idle và mic/capture health; chờ `PASS — POWERED IDLE`.
4. **BÂY GIỜ:** nói **Forward**. Đúng FORWARD pending thì nhập `/confirm 1`
   (hoặc ID thực tế trên màn hình) **một lần**. Thấy bánh quay: nói **Stop ngay**.
   Không đợi LIMIT, không thêm movement/confirmation.
5. `STOP confirmed` và thấy hai bánh dừng khi VM còn ON → cutoff OFF/rút VM,
   nhập `/quit`, rồi Enter xác nhận VM đã rút tại cue cuối. Cleanup tự thực hiện;
   giữ nguyên actual process/recorder exits và mọi raw evidence.

Bất kỳ UNCERTAIN/ABORT, reset/corruption, hướng sai hoặc bánh không dừng:
**CẮT/RÚT VM NGAY**; không chờ phần mềm. `/stop` hoặc Ctrl+C khi cần dừng app;
không confirm/resume/retry, không chạy lại session. Ở gate nguồn, `/stop` gửi
restrictive STOP và abort; EOF/timeout/invalid input không cấp quyền. Typo không
actuating được sửa trong deadline cũ. Không gõ `/confirm` tại gate nguồn.
Capture120s và operator gates120s giữ nguyên; không cần tự tính thời gian.

## Trace: khả năng thực tế, không blind arm/reset

Firmware deployed chỉ hỗ trợ `trace arm`, không có read-only `trace status` hay
export-again query. Không thể đọc RAM trace ESP32 qua ST-Link đang nối STM32.
Do đó continuation **không gửi bất kỳ trace arm**, không gọi ROM, reset hoặc re-arm:

- Thu đầy đủ serial và immutable export hiện có; nếu có thì checksum verify/lưu,
  đánh dấu record đã nhận trước admission, không gọi nó là cause của movement mới.
- So boot identity với receipt arm thành công của session trước. Cùng boot chứng
  minh đã arm một lần, **không chứng minh hiện vẫn armed/chưa frozen**.
- Nếu boot đổi sau serial-open, receipt cũ không còn chứng minh trạng thái boot mới.
  Nếu không có boot/state đủ rõ, ghi `STATE_NOT_EXPOSED`, không giả ARMED PASS.
- Trace có sẵn có thể tiếp tục xuất khi sự kiện xảy ra; luôn preserve, không ghi đè.
  Trace mới sau admission vẫn được kiểm reason/reset/corruption như helper cũ.

Thiếu trace mới là **giới hạn chẩn đoán riêng**, không thay runtime safety hoặc
được dùng để tuyên bố root cause đã rõ. Các gate nguồn/output-off/ACK/epoch,
manual START, PC feedback, STOP, communication deadlines và fault protections
vẫn bắt buộc. Functional result vẫn `OFFLINE REVIEW REQUIRED`; không tự đóng
VOICE milestone hoặc coi một Forward thành stable4directions.

## Identity, pinning và evidence

Bridge816864 SHA256 `2a6da1947010bd55e36ee4881136d89b676aec4f466d0e64e8e42b7592dec22c`
được xác minh bằng **retained full-readback file** ở deployment PASS cũ; không đọc
lại flash. STM32diagnostic39084/Handdiagnostic/Voice4threads-ASR2s giữ nguyên.
File/API check source/artifact/archive +104 original hashes; pins mới riêng.
SWD chỉ đọc RAM và ghi snapshot request word hiện có; không halt/reset/flash.

`console/bridge.bin`, RX/TX jsonl, `trace_state.json`, `trace_coverage.json`, optional
`first_incident.json`; `stm/*` raw CLI/snapshots; `network/traffic.pcap`, STOP trace,
recorder and clock anchors; `pc/voice_events.jsonl`; explicit `VM_connection_approval.json`,
manual keyboard input, ending output-off/count proof, result/ABORT/exit/inventory.
Hai counter START central phải đúng +1 sau accepted command; ending inhibited/off.
Giữ classification intentional recorder exit riêng với timeout/unknown termination.
Lỗi setup không được phép mở mic; lỗi trong khi chờ gate nguồn cũng chặn START.

## Offline verification

10 focused continuation tests PASS:16 assembled fake flows (success, warm retained
trace, prior captured trace, existing VOICE, missing export, six readiness failures,
three power/mic failures, RF/reset abnormalities); thêm prompt EOF/timeout/typo/STOP
checks trong10 methods. 10 existing adapter/manual-confirm/guard regressions PASS.
No serial/socket/SWD/process hardware access; programming function forbidden by mock.
Mock clock/capture handle ban đầu và speech quá sớm trong gate được sửa ở test
fixtures; actual guards giữ nguyên, premature pending vẫn bị chặn.

Bước sau: operator gửi result/raw session để correlate speech STOP vs keyboard/
cleanup, central outcomes, feedback gaps và physical observation. Chưa có hardware
outcome mới. Không push, không Hand improvements hoặc stability campaign tự động.
