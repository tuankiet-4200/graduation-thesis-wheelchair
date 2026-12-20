**21December execution update:** this session ABORTed in Bridge write; do not rerun the combined command. See [separate recovery review](M10_VOICE_DIAG_BRIDGE_RECOVERY_VI.md). STM32 and observation have not run. Original instructions below are historical for the failed attempt.

# Một lượt deployment + observation VM-OFF — operator đã duyệt

Scope user duyệt21December: chỉ nạp hai application diagnostic đã review, sau full
readback PASS chạy đúng một observation30s. Codex chỉ chuẩn bị và mock; chưa truy
cập phần cứng. Firmware/manifest/binaries/rollback archive từ build trước giữ nguyên.

## Một terminal, một lệnh

1. **Rời dây VM hoàn toàn**, cutoff OFF suốt deployment và observation. Giữ Hand
   nhả deadman/Neutral; không bấm/nói lệnh. Đóng PC Voice, serial consoles và SWD
   debugger. Giữ USB Bridge đúng by-path0:2, SWD/ST-Link hiện có; không đổi dây hay
   thêm nguồn target. Hand không bị reset/nạp lại.
2. Chạy dưới user thường, không chạy cả launcher bằng sudo:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/run_voice_path_diag_once.py --session docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_path_diag_once_20261221_01
```

Nhập mật khẩu sudo nếu hỏi (capture/powersave), rồi gõ **`DEPLOY VM OFF`** đúng
một lần ở prompt xác nhận. Không thao tác Hand trong phần còn lại.

3. Expected: Bridge MAC `38:3e:51:cb:11:dc` trước flash; application0x10000
   MD5/full-byte/SHA readback PASS rồi reset app. Bootloader, partition, NVS không
   ghi lại. ST-Link unique SN `37FF71064E57343643E71443`, target0x413/512KB;
   STM app0x08000000 program/verify/reset/full readback PASS. Không deploy Hand.
   Application SHA: Bridge `ca8cc976be5391a90c12cce97727f6fbe83d97516ba904e9afbfb7ebc7f6cfe7`,
   STM `2bc850950e31380713ab8f83dc5b67bf1ba6dbf8115967ec2db4654259749dea`.
4. Launcher tự nối `wheelchair-b-lite`, đặt/kiểm profile và runtime powersave OFF,
   đọc actual idle/output-off bằng SWD, bắt pcap8765+8766, rồi subscribe diagnostic
   observer đúng một lần. Cue **`WAIT 30s`**: giữ nguyên, không gõ thêm. Không có
   MODE, START, ARM, STOP, K0, microphone hoặc UDP control client.
5. Expected cuối `[3/3] COMPLETE`, giữ VM rời và gửi evidence để review. Đây là
   **hoàn tất observation idle**, không phải xác nhận defect ACTIVE đã được sửa.
   Wi-Fi vẫn ở SoftAP; có thể trở về Home bằng UI sau khi launcher kết thúc.

**ABORT/error/Ctrl+C:** giữ VM rời; không chạy lại, đổi tên session, xóa marker hay
tự rollback. Giữ cả root/deployment/observation evidence. Deployment fail không
chạy observation. Nếu recorder PID handshake lỗi, capture độc lập tự hết tối đa75s;
không báo cleanup PASS khi không có provenance. Full rollback artifacts và helper
đã chuẩn bị, nhưng không tự thực thi rollback sau lỗi.

## Phạm vi thật của observation

- Không phải campaign mode/Voice admission: STM có thể mặc định HAND sau reboot.
  Chỉ đọc mode/state hiện có; không tuyên bố đã nhận VOICE ACK trong lượt này.
- SWD chỉ dùng HOTPLUG RAM reads và diagnostic snapshot-request word hiện có,
  **không halt/reset/flash readback lần nữa**. Snapshot layout/address và source
  helper được hash-pin; profile hiện tại2/B2_ALLOW_VM1 vẫn giữ nguyên. VM rời là
  điều kiện vật lý. Chỉ snapshot trước/sau, không SWD polling trong cửa sổ30s.
- USB Bridge/Hand console không mở, tránh serial-startup/reopen dependencies.
- Observer chỉ chấp nhận STATUS thật, epoch match actual STM, beacon tiến, tuổi
  Bridge<120ms; packet có kind OBSERVATION_ONLY, không thể làm mới PC authority.
- Observer receive window cố định30s theo host monotonic từ OBS1 send. Bridge tự
  giới hạn subscription30s từ lúc nhận. Setup, paged bank dumps và cleanup nằm ngoài
  cửa sổ. Không phát STOP-load; đây là khác biệt có chủ đích với đề xuất cũ.
- Pcap75s là independent recorder cleanup bound, **không đổi control deadline**.
  Cleanup theo helper M10.1 có PID-owned INT/actual exit/provenance; exit124 không
  tự động là thành công. Observation mất STATUS1s thì dừng; đây là guard chẩn đoán
  idle, không thay PC ACTIVE148ms guard. Gaps>=148ms được ghi như timing anomalies.
- Baseline/end zero new START, inhibited outputs, stable epoch, no central hard/
  UART/parser errors, actual STM TX completions và Bridge valid STATUS progress.
  Không suy ra continuous physical output measurement từ hai snapshot.

Evidence chính dưới `voice_path_diag_once_20261221_01/`:

- `deployment/`: identity, full application readbacks, actual CLI/esptool outputs.
- `observation/observer_rx.jsonl`, `traffic.pcap`, `packet_inventory.json`: nguyên
  payload, host monotonic và pcap timestamps; traffic8765 ngoài dự kiến làm ABORT.
- `before/`, `after/`: raw CLI/snapshots; `bridge_B.json`, `bridge_D.json`: counters.
- `observation_summary.json`, `recorder_end.json`, `result.json`, `ABORT.json` nếu
  lỗi; root `exit.json` và SHA inventory. Không sửa historical verdict.

## Cách closeout sau operator execution

Đối chiếu session/beacon và before/end counters; không trừ absolute tick của hai
MCU như thể đồng bộ. TX-complete chỉ chứng minh STM UART hardware callback; parser
Bridge chứng minh nhận frame; sendto OK chỉ local enqueue; pcap chứng minh tới host
interface; observer_rx chứng minh tới Python reader. Dùng pcap/socket sequence để
phân biệt downstream loss với host processing. Maxima từ boot cần so baseline.

ACTIVE-only vẫn chưa verified: `vbl_status` eligibility/session/nonce retirement,
KEEP publication và proof refresh, `vbl_reply CONTINUING`, PC active feedback clock,
ASR contention, motor EMI/load, PI/Monitor/turn completion. Nếu idle PASS, không nói
đã chữa lỗi intermittent. Nếu thấy boundary lỗi, đề xuất đúng một correction nhỏ;
nếu không, báo giới hạn ACTIVE-only và chọn bước review engineering tiếp theo,
không tự lặp direction/mic/powered campaigns hoặc nới deadline.

## Offline preparation receipt

`docs/testing/evidence/M10_VOICE_PATH_DIAG/operator_preparation_20261221_01/`.
9 exact assembled launcher mock cases PASS; file-only `--check` PASS. Không chạy
hardware command trong preparation, không rebuild firmware. Rollback/source/archive
hash checks giữ nguyên. Mocks không phải actual hardware observation.
