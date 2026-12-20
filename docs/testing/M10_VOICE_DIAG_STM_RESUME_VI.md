**21December outcome:** STM32 program/full readback PASS; no repeat deployment. Observation ABORTed pre-capture on safe READY1 due host IDLE-only predicate. Use [observation-only continuation](M10_VOICE_DIAG_READY_REVIEW_VI.md); original ABORT preserved.

# Tiếp tục STM32-only + observation30s sau Bridge recovery PASS

Bridge recovery `voice_diag_bridge_recover_20261221_01` đã review offline:
MAC đúng, write verification, full816624-byte readback byte/SHA match
`ca8cc976be5391a90c12cce97727f6fbe83d97516ba904e9afbfb7ebc7f6cfe7`, exit0,
APPLICATION_IDENTITY_PASS trước application-reset receipt. 8inventory entries +
inventory file được giữ nguyên. Không suy ra root cause checksum đã được giải quyết.
Original failed session12files/ABORT/exit1 vẫn nguyên; observation chưa bắt đầu.

Chỉ thêm `--resume-stm32` vào launcher đang có, không thêm deployment framework.
Nhánh này kiểm **file recovery/readback lưu trên disk**, không mở serial, reset,
nạp hoặc đọc flash Bridge. Kiểm lại manifest/helper/layout và old ABORT inventory.
Hand, Bridge bootloader/partition/NVS, firmware source/binaries và Voice ASR không đổi.

## Operator — một terminal

1. **VM rời hoàn toàn, cutoff OFF**. Hand nhả/Neutral. Đóng Voice/serial/SWD debugger;
   giữ USB Bridge và ST-Link hiện có, không thêm nguồn target/đổi wiring.
2. Chạy:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/run_voice_path_diag_once.py --resume-stm32 --session docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_path_diag_stm32_observe_20261221_01
```

Nhập sudo password nếu hỏi (capture/powersave); **Enter một lần** tại cue cho phép
nạp STM32/VM rời. Không chạy lại recovery hoặc combined deployment cũ.

3. Expected: `VERIFIED — retained Bridge full identity`, ST-Link exact unique SN
`37FF71064E57343643E71443`, VID0483/PID3748, MCU0x413/512KB, UID preflight;
STM download0x08000000 `-v -rst`, full application readback **39084 bytes** SHA
`2bc850950e31380713ab8f83dc5b67bf1ba6dbf8115967ec2db4654259749dea`.
Budget90s của stage nạp, không retry. Không có Bridge device access trong nhánh này.

4. Sau STM PASS: tự nối SoftAP/verify powersave OFF; actual idle/output-off RAM
snapshot; pcap8765/8766 và một OBS1 registration. **WAIT 30s: không bấm/nói/gõ lệnh**,
VM rời suốt lượt. No START/ARM/STOP/MODE/K0/microphone. Snapshot-request RAM word chỉ
phục vụ chụp diagnostic, không cấp motion authority. Không đổi runtime safety guard.

5. Expected `[3/3] COMPLETE`. Evidence tại session mới trên: `deployment/stm32/`,
retained Bridge reference, `observation/observation_summary.json`, observer RX,
pcap, raw CLI baseline/end, bank counters, recorder ending, exit và SHA inventory.
Nếu lỗi/Ctrl+C: giữ VM rời, không chạy lại/đổi namespace/xóa marker/tự rollback.
STM fail không observation. Nếu setup/observation fail sau STM PASS, giữ PASS đó;
không nạp lại cả hai board chỉ để có campaign sạch.

Idle observation COMPLETE **không xác nhận đã sửa intermittent ACTIVE feedback**.
Đường kiểm được: real STM TX completion → Bridge parser → observer UDP → host;
ACTIVE eligibility/session/KEEP/CONTINUING/PC guard/ASR contention/motor load vẫn
chưa được kiểm. Review counters/pcap/raw receipt sau operator execution trước bước mới.

## Preparation

4 focused exact assembled resume mocks PASS: STM→existing observer success, STM
write failure, full readback mismatch, bad retained inventory; repeat invocation
blocked before IO. Success fake asserts no Bridge deployment/device path and only
one OBS1/30s. Prior observation abort/cleanup branches unchanged, no broad rerun.
`--check --resume-stm32` PASS, file-only; original source copy và receipt trong
`M10_VOICE_PATH_DIAG/stm32_resume_preparation_20261221_01/`. No hardware execution,
firmware rebuild, commit hoặc push by Codex. Actual STM/observation verdict PENDING.
