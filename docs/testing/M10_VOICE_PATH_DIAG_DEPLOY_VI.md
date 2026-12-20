**21December:** user approved deployment plus one30s VM-OFF observation. Use the [combined one-terminal procedure](M10_VOICE_PATH_DIAG_ONCE_VI.md); do not also run the standalone deploy command below. The earlier review/rollback instructions are retained.

# Triển khai diagnostic STM32 + Bridge — chờ duyệt riêng

**Chỉ chuẩn bị, chưa được phép thực thi deploy/rollback.** VM rời hoàn toàn.
Không Hand flash/reset, không microphone/UDP control/movement trong deployment.
Không cấp thêm nguồn ST-Link cho target. Giữ cấu hình nguồn logic hiện có, không
đấu thêm USB/external5V gây backfeed. Không cần tháo prototype để thêm analyzer.

Manifest và kết quả: [candidate review](M10_VOICE_PATH_DIAG_CANDIDATE_VI.md).
Helper reuse preflight RF5: Bridge by-path0:2, MAC `38:3e:51:cb:11:dc`; ST-Link
VID0483/PID3748, normalized unique SN `37FF71064E57343643E71443`, target0x413/512KB.
Không dựa ttyUSB numbering. Identity sai/busy/transfer lỗi: dừng, không retry.

1. **Có thể chạy offline bây giờ** — chỉ kiểm files/API, không mở device:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B tools/deploy_voice_path_diag.py plan
```

Expected `OFFLINE PASS ... NOT DEPLOYED`.

2. **Sau khi user duyệt deployment riêng**: rời VM; Hand released/Neutral; đóng
Voice, serial console và mọi SWD debugger. Bridge USB vẫn đúng0:2, ST-Link chỉ
SWD/reference/GND vào STM32 hiện có. Chạy một terminal:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_voice_path_diag.py deploy --session docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_path_diag_deploy_20261221_01
```

Gõ `DEPLOY VM OFF` một lần sau khi kiểm điều kiện vật lý. Helper có budget600s,
không automatic retry. Một ROM connection115200/8N1, MAC trước RAM stub/flash;
chỉ write Bridge app **0x10000**, built-in MD5 verification, supported esptool
whole-image readback, byte+SHA match rồi mới application reset. Không custom
chunk/reconnect loop, không ghi bootloader/partition/NVS hoặc erase toàn chip.

Chỉ sau Bridge PASS: STM32 read-only UID/device preflight, download application
**0x08000000** `-v -rst`, rồi full hotplug application readback SHA. Giữ output/CLI
receipts, result.json, readback.bin và exit.json. STM reset là phần deployment
được duyệt tương lai; helper không làm bất kỳ hardware action trong `plan`/mocks.

Expected cuối: `PASS — hai application identity; chưa kiểm chức năng.` Không
chạy observation hoặc powered test chỉ vì thấy identity PASS. Giữ VM rời.

3. **Nếu lỗi/nhầm board/Ctrl+C**: dừng; giữ toàn bộ session và ABORT/actual exit.
Không chạy lại command, không xóa marker, không tự flash lại. Bridge PASS vẫn
được lưu nếu STM thất bại. Review evidence để chọn bước nhỏ nhất.

4. **Rollback chỉ khi được duyệt riêng**, cùng physical preflight và full readback:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_voice_path_diag.py rollback --session docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_path_diag_rollback_20261221_01
```

Khôi phục hai application cũ pinned, không rebuild hoặc sửa Git history. Không
phải recovery tự động; không có lý do rollback trước khi đã deploy candidate.

Observation sau deployment được review riêng: một30s VM-OFF, Hand released,
profile/runtime powersave OFF, observer+pcap+SWD baseline/final; không START.
Phạm vi ACTIVE-only và cách kết luận nằm trong candidate review. Chưa trình bày
observation draft như một assembled hardware launcher đã mock/được phép chạy.
