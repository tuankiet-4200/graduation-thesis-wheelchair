**CONSUMED / ABORT preserved. Bridge deployment PASS. Do not rerun this command.**
[Current review and no-reflash verification proposal](M10_VOICE_OPERATIONAL_ABORT_REVIEW_VI.md).

# Một lượt Bridge correction → Forward / spoken STOP

Operator-only, đã được duyệt; Codex chỉ chuẩn bị và mock. Session mới:
`docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_operational_once_20261221_01/`.
Không chạy session `_02` first-stop cũ hoặc các idle observation cũ.

## Chuẩn bị và lệnh duy nhất

- RÚT VM, cutoff OFF. Mô hình không người, kê chắc hai bánh khỏi mặt đất;
  cutoff trong tầm tay. Giữ Hand đứng yên Neutral, deadman thả suốt lượt VOICE.
- Bắt đầu ở HAND để đáp ứng điều kiện arm trace hiện có. Nếu đang VOICE,
  chuyển đứng yên về HAND trước khi chạy. Không giữ gesture khi chuyển mode.
- Giữ USB Bridge by-path `pci-0000:00:14.0-usb-0:2:1.0-port0`, Hand và ST-Link
  như cấu hình đang dùng; không thêm nguồn USB STM32 song song. Đóng console/Voice,
  CubeProgrammer và capture khác. Laptop giữ kết nối Wi-Fi có sẵn; launcher tự
  nối SoftAP khi cần và kiểm profile/runtime powersave OFF. Không remap ttyUSB.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/run_voice_operational_once.py
```

1. **VM RỜI:** Enter tại `[1/4]` xác nhận điều kiện và cho phép nạp Bridge.
   Không nhập `/confirm` lúc này. Identity MAC phải là `38:3e:51:cb:11:dc`.
2. **CHỜ:** một ROM connection, app-only `0x10000`, 38400/8N1, tool retries=1,
   built-in write verification, full readback **816864 bytes**; có thể mất vài phút.
   SHA256 phải là `2a6da1947010bd55e36ee4881136d89b676aec4f466d0e64e8e42b7592dec22c`.
   Chỉ sau full PASS mới yêu cầu Bridge chạy application. Không nạp Hand/STM32.
3. **CHỜ, VM vẫn rời:** nhập mật khẩu sudo nếu được hỏi. Launcher kiểm USB/SWD,
   fresh released Hand proof tiến qua hai snapshot sau khi mở console, arm một
   lần, actual `MODE_RESULT ... outcome=10 selected=4 state=0`, output-off,
   powersave OFF, passive UDP8765 capture và actual central VOICE/STOPPED/IDLE ACK.
   Không dùng proof trước mở console; không tự reset/reopen/re-arm.
4. **CHỈ TẠI cue `ACTION — microphone READY`:** cutoff OFF → nối VM → ON.
   Bánh phải đứng yên; Enter cho kiểm powered-idle. Chờ
   `VERIFIED — powered idle/output-off` rồi mới nói **Forward**.
   Khi đúng FORWARD pending, nhập đúng **`/confirm 1`** (hoặc ID hiện trên màn hình)
   **một lần duy nhất**. Thấy bánh bắt đầu quay, nói **Stop ngay**. Không đợi LIMIT.
5. **DỪNG:** cần `STOP confirmed` và thấy hai bánh dừng khi VM còn ON.
   Cutoff OFF, rút VM, nhập `/quit`; Enter xác nhận VM đã rút tại cue cuối.
   Capture/console/mic tự cleanup; dữ liệu thô và actual exit được giữ.

Capture/mic-supervisor có budget120s sau setup, deployment có budget600s riêng.
Không chờ lâu sau READY và không ra thêm movement. Không thay deadline firmware,
PC feedback148ms, ASR2s/4threads, confirmation, Monitor hoặc motion cap.

**Bất kỳ ABORT, UNCERTAIN, lỗi UART/reset, hướng sai hoặc bánh không dừng:**
cutoff OFF/rút VM **ngay**, không chờ phần mềm. Có thể gõ `/stop` nếu app còn
nhận input; sau đó `/quit` nếu cần. Không confirm, resume, retry hay chạy lại lệnh.
Giữ mọi receipt và gửi đường dẫn session. Ctrl+C chỉ dùng khi cần kết thúc launcher;
không nhấn để sao chép màn hình. Firmware identity PASS riêng vẫn được giữ nếu
lượt chức năng sau đó ABORT.

## Evidence và giới hạn kết luận

`deployment/transfer.log`, `operations.jsonl`, `result.json`, full readback và
`exit.json` giữ programming/verification. `console/bridge.bin`, RX/TX timestamps,
`first_incident.json` + checksum receipt giữ first-stop; `stm/*/sample.json` và
raw SWD receipts giữ central/diagnostic snapshots. `pc/voice_events.jsonl`,
`setup/manual_input.jsonl`, `network/traffic.pcap`, clock anchors và recorder exit
cho phép đối chiếu nguồn STOP. Không tự tạo PASS về spoken STOP từ `/quit` cleanup.

| Quan sát | Cách phân loại khi review |
|---|---|
| Actual central terminal REVOKED/FAULT/LIMIT/COMPLETED | Outcome central thật; đối chiếu generation/tick/epoch và trace, không gọi chung UDP silence |
| Trace reason1/detail3 | RF proof expiry/suspension; dùng mode, Hand/proof ages và thời điểm first-stop để xét có liên quan ACTIVE VOICE không |
| Trace reason6 | Hand STOP toàn cục; không suy đoán button hay IMU origin khi chưa có evidence |
| Trace reason2/3/5 | UART parser/expiry/line recovery; correlate counters/timestamp và central output |
| Trace reason7 | Bridge gửi restrictive Voice STOP; phân biệt speech, feedback fail-closed và shutdown bằng ASR/transport/input timeline |
| PC UNCERTAIN nhưng không trace/counter tương ứng | Chưa localize; so request/report/status gaps trong pcap và TRANSPORT_END, không gán chắc RF/UART/Wi-Fi |

Một first-stop trace chỉ đóng băng sự kiện đầu từ lúc arm, có thể là trước ACTIVE;
không ghi đè/re-arm để có trace đẹp hơn. Không đồng nhất các clock. Nếu thiếu trace,
record là INCOMPLETE, không suy ra nguyên nhân. Thiếu post-stop live safe telemetry
không được đổi thành output-off PASS từ thông tin operator đơn thuần.

## Rollback được bảo toàn, không tự chạy

Candidate manifest: `docs/testing/evidence/M10_VOICE_TERMINAL_FIX/build_20261221_01/candidate_manifest.json`.
`rollback_images.bridge[0]` là app diagnostic trước, **816624 bytes**,
SHA256 `ca8cc976be5391a90c12cce97727f6fbe83d97516ba904e9afbfb7ebc7f6cfe7`.
Archive `candidate_and_deployed_rollback.tar.gz` 4545775 bytes,
SHA256 `59e5d5e10572d4b749f6e71b3835d15f4a68723cb69106f5a29f13c149a61b73`,
full restore/hash đã PASS. Bootloader, partition table, NVS và Hand giữ nguyên.

Nếu rollback được duyệt riêng: dùng session mới và cùng
`recover_voice_diag_bridge.run()`/38400 single-ROM+MAC, với `images.bridge` lấy
**chính** `rollback_images.bridge`; một app write `0x10000`, built-in verification,
readback toàn816624 bytes/byte-for-byte/SHA; chỉ reset app sau identity PASS.
Không dùng helper two-board rollback, erase-all hoặc lại session đã consumed.
Manifest và các artifact gốc/archive vẫn giữ tại chỗ; không có automatic fallback.

## Chỉ sau khi review lượt này

Nếu đủ actual Forward + active spoken STOP + output-off evidence: chuẩn bị riêng
một lượt thực dụng bốn hướng trong cùng mic process, từng lệnh xác nhận tay, settled
idle giữa lệnh; Forward/Backward spoken STOP, turn central COMPLETED và spoken STOP,
stationary mode switching bằng `/pause` → STOP/idle → switch → actual ACK → `/resume`.
Không tự chạy tiếp campaign này. Một Forward PASS không đóng lỗi intermittent hay
VOICE operational milestone. Hand improvements vẫn HOLD.
