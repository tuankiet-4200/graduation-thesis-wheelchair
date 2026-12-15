# Bridge first incident — một phiên diagnostic VM-OFF

**15/12 UPDATE: stackfix write đã PASS nhưng readback thiếu; không chạy flash
lại hoặc tiếp tục console/trace bên dưới.** Làm đúng một
[readback-only recovery](B_LITE_BRIDGE_STACKFIX_READBACK_RESUME.md) trước.
Không reset/boot app hoặc powered. Các bước deployment dưới giữ như lịch sử,
chưa phải cho phép ghi lại candidate hiện tại.

**Chờ phê duyệt deployment riêng. Hiện chỉ software/tests/build được duyệt.**
Bản stack-fix mới vẫn808832 bytes, **hash ce99b123…69dce2**. Candidate808832/2da0ad47…5057d5
trước đã crash startup và không được dùng lại. Không phân biệt hai bản chỉ bằng size.
Đây là diagnostic candidate, chưa phải bản sửa communication. **Powered HAND bị
chặn suốt phiên**, không có bước bật VM. Không Voice, cold boot/reset campaign,
rebuild hoặc rollback. Giữ Hand771360 và STM32 Option C38092.

Toàn bộ dùng **Home Wi-Fi**; không chuyển sang wheelchair-b-lite. Mở runbook và
ba terminal trước khi thao tác. Bench không tải/bánh treo/cố định; Hand nhả nút,
giữ yên Neutral. **VM ngắt vật lý** từ đầu đến cuối; USB logic giữ nguồn.

## 1. Terminal C — deploy chỉ Bridge

Đóng mọi console Bridge cũ trước khi flash. Không chạy STM32 hoặc Hand flash.
Lệnh dưới chỉ program/reset Bridge qua bootloader theo thao tác operator.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_policy_retest.py --flash-bridge-only \
  --manifest docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/bridge_trace_stackfix_20261215_01/final_manifest.json \
  --bridge-port /dev/serial/by-path/pci-0000:00:14.0-usb-0:2:1.0-port0 \
  --esp-baud 38400 --esp-timeout 300 --esp-read-chunk 32768 \
  --session docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/bridge_trace_stackfix_20261215_01/deploy_bridge
```

Bắt buộc đúng MAC **38:3e:51:cb:11:dc** và `BRIDGE MAC/FLASH/FULL READBACK PASS`.
App **808832 bytes**, SHA256
`ce99b123914aad4f6b8e1d2db81851a69dfd384523ad4add61c40f01fc69dce2`.
Helper kiểm full readback bootloader/partition/app theo manifest, không chỉ app
digest. Sai MAC/hash/transport: giữ VM ngắt, lưu evidence, dừng; không tự retry.
Không thay Hand/STM32; để Bridge settle ít nhất6s, không thêm cold boot.

## 2. Terminal B — persistent console và tự giữ incident

VM vẫn ngắt vật lý, Home Wi-Fi. Chạy trước Terminal A:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B -u tools/bridge_first_incident.py \
  --manifest docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/bridge_trace_stackfix_20261215_01/final_manifest.json \
  --port /dev/serial/by-path/pci-0000:00:14.0-usb-0:2:1.0-port0 \
  --vm-off-confirmed \
  --session docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/bridge_trace_stackfix_20261215_01/console
```

B tự chờ5s rồi gửi đúng **một** `\nmode hand\n`. Không tự nhập mode command.
Phải actual central `MODE_RESULT ... outcome=10 selected=1 state=0`; sau ACK,
B tiếp tục đọc/lưu log và chờ operator Enter. Nếu thấy `BT_READY export=0`, lỗi
ACK hoặc log fault: dừng, VM giữ ngắt. Console mới tự nhận stack overflow/panic
hoặc reset-loop nguyên vẹn và đóng ngay, ghi rõ startup failure, không chờ chỉ
báo thiếu HAND ACK. Không retry/nhập mode lần2. Nếu banner `BT_READY` có mặt phải
`export=1`; không thấy banner do mở console muộn không tự chứng minh startup PASS.
Actual HAND ACK và A identity/READY vẫn bắt buộc trước arm.

## 3. Terminal A — một capture context, không motion

B còn mở/chờ Enter; Hand nhả nút/Neutral, VM vẫn ngắt, Home Wi-Fi:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/hand_v2_capture.py --capture --phase powered --startup-vm-off-confirmed \
  --manifest docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/bridge_trace_stackfix_20261215_01/final_manifest.json \
  --stlink 37FF71064E57343643E71443 --seconds 180 --interval 0.25 --quiet \
  --session docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/bridge_trace_stackfix_20261215_01/context_once
```

`--phase powered` xác định đúng deployed STM32 image; **VM vẫn ngắt vật lý**.
A làm live full STM32 identity read và lưu88+45 words qua snapshot request;
không reset/halt/motion authorization. Không nghiêng hướng hoặc nhấn dead-man.

Khi A đã identity PASS và hiển thị **READY**, giữ tay nhả/Neutral rồi chuyển sang
B và **nhấn Enter một lần**. Không có hạn phản ứng dưới giây. B gửi newline-prelude
`trace arm` một lần; phải `BT_ARM result=1`. Arm chỉ được chấp nhận khi Bridge
quan sát HAND/READY và released-Neutral context phù hợp, không grant authority.
Arm bị từ chối: giữ evidence, dừng; không reset/rearm thử vận may.

Sau ARM, **không cần theo dõi liên tục hoặc canh thời điểm incident**:

- Bridge tự đóng băng sự kiện đầu tiên, giữ nguyên qua các sự kiện sau.
- Sau khi STOP/LINK_FAULT được nộp UART, logger xuất một record114 words qua15
  chunks, có BEGIN/END và checksum. B tự kiểm đủ dữ liệu, lưu `first_incident.json`
  và `console.log`, rồi kết thúc. `tx_ok` chỉ chứng minh driver submission.
- Nếu không có record đầy đủ trong120s sau arm, B tự kết thúc với status chưa đủ
  evidence. Không lặp diagnostic/powered trial. A180s để bao phủ setup+window;
  cứ để A tự kết thúc sau B, không cần Ctrl+C đúng lúc.

Cả khi incident xảy ra, **VM luôn ngắt**, không thử gesture để kiểm tiếp. Capture
complete/Ctrl+C không phải STOP. Nếu phải ngắt vì bất thường, giữ status raw FAIL/
INTERRUPTED và ghi operator interruption riêng, không sửa file gốc.

## 4. Terminal C — chỉ đọc evidence và kết thúc

Sau A/B kết thúc, đọc summary offline:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B - <<'PY'
from pathlib import Path
import json,hashlib
root=Path('docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/bridge_trace_stackfix_20261215_01/console')
items=list(root.glob('incident_*/result.json'))
assert len(items)==1,'Preserve all; report exact incident folder, do not auto-select another run'
p=items[0];r=json.loads(p.read_text());print(r['status']);print('Evidence:',p.parent)
for name,a in r['files'].items():
    f=p.parent/name;assert f.stat().st_size==a['bytes'] and hashlib.sha256(f.read_bytes()).hexdigest()==a['sha256']
f=p.parent/'first_incident.json'
if f.exists():
    d=json.loads(f.read_text())
    for k in ('reason','detail','armed_at','event_at','tx_at','tx_type','tx_source','tx_ok',
              'status_session_hi','status_session_lo','status_beacon','status_state',
              'hand_session_hi','hand_session_lo','hand_beacon','hand_flags','hand_age',
              'rf_suspensions','rf_send_errors','rf_timeouts','cb_latency','rf_event_age'):
        print(k,d[k])
else:print('No complete trace. No reason attribution or powered admission.')
PY
```

Gửi folder deployment, console `incident_*`, context `capture_*`, cùng xác nhận
VM ngắt và Hand released/Neutral. Không cần thêm serial Hand/logic analyzer hoặc
cold boot. Giữ nguyên candidate và tất cả raw artifacts.

Reason1=RF suspension/send-error;2=UART byte parser;3=UART idle partial expiry;
4=RF decode;5=UART line event;6=Hand STOP;7=Voice dispatcher STOP;8=hard Bridge
fault. `detail` âm được lưu dạnguint32: ví dụ4294967293 là CRC(-3). Full field
schema và reason mapping nằm trong manifest. Bridge arrival/callback ticks và
STM32 beacon thuộc các clock khác nhau; không trừ chéo để suy network latency.

Sau một first-incident record, ưu tiên một correction có căn cứ hoặc khuyến nghị
fallback rõ ràng. Không tự bước sang powered, flash mới, tuning deadline hoặc
mở campaign diagnostic tiếp. V1 rollback vẫn chỉ là artifact, chưa được triển khai.
