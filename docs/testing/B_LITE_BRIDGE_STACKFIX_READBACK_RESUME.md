# Bridge stackfix — một lần resume readback, không reflash

**Chưa FULL IDENTITY PASS; powered bị chặn. VM ngắt vật lý suốt quy trình.**
Không write/erase/build/reset, không Hand/STM32 access. Dùng Home Wi-Fi, không
cần wheelchair-b-lite. Giữ Hand released/Neutral. Chỉ Terminal C dùng serial;
đóng B/monitor/debugger/Arduino/esptool khác. Không chạy lại lệnh flash trong
runbook trước.

## Kết quả offline

- `flash_bridge_g_1ant4d`: chỉ một `read_mac`, exit2; không có `write_flash`.
- `flash_bridge_853i38fg/bridge_1.txt`: write exit0, đúng MAC
  **38:3e:51:cb:11:dc**, đủ cả3 `Wrote…`/`Hash of data verified.` với đúng
  địa chỉ/size/artifact và write_flash arguments của manifest.
- Bootloader25984 bytes tại0x1000 khớp toàn bộ;22 app chunks32768 bytes khớp
  từng byte, tổng720896 bytes/704KiB. File app prefix cũng đúng bằng concat22
  chunks, không dùng một prefix không có provenance để thay readback.
- App còn87936 bytes `[0xC0000,0xD5780)`; partition3072 bytes
  `[0x8000,0x8C00)` chưa được đọc. Failed bridge_25 read không được tận dụng
  bất kỳ partial payload nào. bridge_24 hoàn tất đến0xC0000 exclusive.
- Mô hình đúng esptool4.13.0 `_update_image_flash_params`, dio/2MB/40m, bao gồm
  SHA appended bootloader: **không byte artifact nào thực tế thay đổi**. Dòng
  `SHA digest in image updated` không có nghĩa bootloader phải khác file gốc.
  App ở0x10000 không bị helper này sửa header.

Helper cũ chỉ có `--resume-hand-readback`; không hỗ trợ Bridge resume và chạy lại
`--flash-bridge-only` sẽ ghi lại firmware. Tool mới chỉ cho recovery identity;
không đổi firmware, helper flash cũ hoặc manifest đã freeze.

## 1. Terminal C — kiểm offline, không thiết bị

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B \
  tools/bridge_readback_resume.py --verify-local \
  --manifest docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/bridge_trace_stackfix_20261215_01/final_manifest.json \
  --readback-from docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/bridge_trace_stackfix_20261215_01/deploy_bridge/flash_bridge_853i38fg
```

Phải thấy `write_status` PASS,23 `reused_chunks` (bootloader+22app), hai khoảng
`missing` như trên và23 requests mới, tổng91008 bytes. Không lỗi hash/MAC/log.
Chín test offline/fake-reader đã PASS; không phải hardware recovery PASS.

## 2. Một recovery read-only — Terminal C, VM vẫn ngắt

**Giữ nguyên nguồn/USB Bridge từ lần đọc lỗi nếu còn nguyên. Không rút/cắm USB,
nhấn BOOT/EN hoặc reset để thử.** Chọn giữ38400 baud vì đây là baud stub trước;
không đổi baud chip, không upload lại stub. Tool dùng esptool4.13.0 trong venv
đã có, chỉ một port connection, `connect(no_reset, attempts=1)` (esptool có tối
đa5 sync probes nội bộ), live MAC rồi23 reads≤4096 bytes trong cùng kết nối.
Đây là cách giảm reconnect/reset/baud transitions và giảm payload mỗi request;
không chứng minh nguồn gây serial noise đã được xác định hoặc đã sửa.

**Nếu Bridge đã reset/mất nguồn/rút USB**, stub có thể không còn. Tool vẫn chỉ
thử no-reset một lần rồi dừng nếu không thấy stub; **không có fallback reset,
stub upload hoặc reflash**. Giữ trạng thái INCOMPLETE để quyết định riêng bước
tiếp, không dùng lại flash command.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B \
  tools/bridge_readback_resume.py --readback-only --vm-off-confirmed \
  --manifest docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/bridge_trace_stackfix_20261215_01/final_manifest.json \
  --readback-from docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/bridge_trace_stackfix_20261215_01/deploy_bridge/flash_bridge_853i38fg \
  --session docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/bridge_trace_stackfix_20261215_01/readback_recovery_once
```

Không lặp lệnh. Tool giới hạn toàn worker180s, không retry failed read; dừng
ngay nếu MAC sai/transport/byte mismatch. DTR/RTS được đặt false trước open;
không gọi reset/hard_reset/soft_reset. Không liên hệ Hand hoặc STM32.

Tool tự copy lại những chunk đã kiểm sang output `readback_bridge_*` mới; giữ
nguyên cả hai folder FAIL. Nó đọc **chỉ** partition còn thiếu và app tail còn
thiếu, rồi ghép/so toàn3 vùng với expected bytes+SHA256. Stub protocol MD5 được
esptool kiểm ở từng read. Kết quả PASS chỉ được ghi khi live MAC đúng và cả3
vùng hoàn tất. Chỉ có historical prefix + current missing reads, **không phải
một full all-live readback mới**; không được có write xen giữa hai giai đoạn.

## 3. Đọc kết quả offline và dừng

Sau tool kết thúc, vẫn VM OFF:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B - <<'PY'
from pathlib import Path
import hashlib,json
root=Path('docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/bridge_trace_stackfix_20261215_01/readback_recovery_once')
paths=list(root.glob('readback_bridge_*/result.json'))
assert len(paths)==1,'Expected ONE controlled attempt; preserve all evidence'
p=paths[0];result=json.loads(p.read_text());print(result['status']);print('Evidence:',p.parent)
for address,part in result['full_readbacks'].items():
    f=p.parent/part['file'];assert f.stat().st_size==part['bytes'] and hashlib.sha256(f.read_bytes()).hexdigest()==part['sha256']
    print(address,part['bytes'],part['sha256'])
if result['status']=='BRIDGE MAC / PRIOR WRITE / COMPLETE BYTE IDENTITY PASS':
    assert result['live_mac_verified'] and set(result['full_readbacks'])=={'0x1000','0x8000','0x10000'}
    assert result['full_readbacks']['0x10000']['sha256']=='ce99b123914aad4f6b8e1d2db81851a69dfd384523ad4add61c40f01fc69dce2'
    print('Identity only. Startup/first-incident and powered acceptance NOT granted.')
else:print('INCOMPLETE: stop, no reset/reflash/retry.')
PY
```

Gửi `readback_bridge_*` mới để review. PASS resume sẽ liên kết prior write với
complete identity; **không sửa `result.json` FAIL gốc**. Nếu timeout/error/Ctrl+C,
giữ toàn bộ plan/state/log/chunks/status; không tự chọn salvage đoạn lỗi.

Port chỉ được đóng, stub được để nguyên; **không tự boot application/reset sau
readback**. Vì vậy chưa chạy console `mode hand`/trace runbook khi còn trong stub.
Startup/first-incident cần bước operator tiếp theo được xác nhận riêng sau review.
Không powered HAND/Voice. Không commit/push hay rebuild; V1/old Bridge/Hand/STM32
và mọi evidence được bảo toàn.
