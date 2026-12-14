# M9.2 — một powered retest sau correction KEEP

**Superseded by UDPv2 session architecture.** Do not execute the old pulse/setup
below with new PC production. [Current session retest](B_LITE_M9_2_VOICE_SESSION_RETEST_RUNBOOK.md)
requires separate deployment/hardware approval; new Bridge not flashed.


**EXECUTED / SUSPENDED14December:** corrected Bridge đã deployed/readback PASS;
hai powered attempts không đạt sustained authority. Không chạy lại pulse/capture
dưới đây. [Offline hardware review và proposal cần duyệt](B_LITE_M9_2_VOICE_KEEP_HARDWARE_REVIEW.md).
Giữ instructions dưới làm lịch sử; chưa có quyền triển khai contract mới.

14/12/2026. **Software-only approval không bao gồm hardware/flash.** Chỉ chạy
procedure này sau khi operator được duyệt triển khai Bridge candidate trong
`evidence/B_LITE/M9_2_VOICE/keep_correction_20261214_01/final_manifest.json`, hoàn tất
MAC/flash/full readback VM-OFF và baseline cần thiết bằng workflow hiện có. Không
flash/build lại STM32 hoặc Hand; không chạy lại batch VM-OFF đã PASS. Bridge cũ
không tương thích pipeline mới; phải deploy đúng cả Bridge và code PC mới.
[Software closeout](B_LITE_M9_2_VOICE_KEEP_CORRECTION_CLOSEOUT.md).

Giữ fixture secured/unloaded/wheels off ground, nguồn/fuse/decoupling/cutoff theo
powered bench gates. Motor A startup vẫn OPEN; không tune/đẩy duty/bypass Monitor.

## Trước khi đổi Wi-Fi: chuẩn bị đủ ba terminal

**B — console, mở trước và giữ suốt phiên.** Dùng đúng block Terminal B ở
[mục1 runbook cũ](B_LITE_M9_2_VOICE_NEXT_SESSION_RUNBOOK.md#1-chuẩn-bị-trên-home-wi-fi-ba-terminal),
chỉ block console đó, không dùng setup/function PC cũ. Nó dùng USB115200,
`/dev/serial/by-path/pci-0000:00:14.0-usb-0:2:1.0-port0` và lưu log riêng. Chờ
readiness và ít nhất5s sau open; gõ `mode voice`, đợi central
`MODE_RESULT ... outcome=10 selected=4 state=0`. Không mở serial lần hai.

**C — PC, setup function dưới đây trên Wi-Fi nhà.** Setup chỉ định nghĩa function,
chưa gửi UDP. Không dùng wrapper `_exchange`/thread KEEP cũ.

```bash
cd /home/kietnt/Projects/graduation-thesis-voice
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH=tools/voice
export M92_LOG_ROOT=/home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/B_LITE/hardware/m9_2_voice/pc
mkdir -p "$M92_LOG_ROOT"
pulse_stop() (
  set -o pipefail
  if [ "$#" -ne 2 ] || [ "$1" != forward ] || [ "$2" != 18 ]; then
    printf '%s\n' 'Chỉ chạy một ca: pulse_stop forward 18'
    return 2
  fi
  local m92_trial_log
  m92_trial_log="$(mktemp "$M92_LOG_ROOT/keep_corrected_forward18_$(TZ=Asia/Bangkok date +%Y%m%d_%H%M%S)_XXXXXX.log")" || return
  printf 'PC log: %s\n' "$m92_trial_log"
  python3 -B -u -m voice_control --text forward --udp 192.168.4.1:8765 \
    --device-profile B_LITE_DEVICE --udp-timeout .15 --pulse-keeps 18 \
    2>&1 | tee "$m92_trial_log"
)
```

**A — powered capture, mở trước khi đổi Wi-Fi, VM vẫn ngắt.** Chỉ dùng helper
snapshot hiện có với manifest mới; không gửi motion/flash/reset từ Terminal A.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_hardware.py --capture --phase powered --startup-vm-off-confirmed \
  --manifest docs/testing/evidence/B_LITE/M9_2_VOICE/keep_correction_20261214_01/final_manifest.json \
  --stlink 37FF71064E57343643E71443 --seconds 180 --interval 0.10 \
  --session docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_keep_corrected_once
```

## Một trial, một lần đổi Wi-Fi

1. A đã có≥5s baseline profile2, fault0, initialized/feedback hợp lệ,
   authorized/command/intent/drive/PI/STBY/CCR0. B accepted VOICE/IDLE, C đã setup.
   Đổi laptop sang `wheelchair-b-lite` một lần; giữ power saving off và B/A mở.
2. Bật VM, chờ≥3s và hai sample mới vẫn idle/output0/fault0. Twitch, hard fault,
   session/USB bất thường → cắt VM, dừng; không reset/K0/retry.
3. C chạy **`pulse_stop forward 18`**, nhập đúng `/confirm <id>` trong10s.
   Chỉ một START, KEEP gửi mỗi50ms độc lập ACK. Sau **18 lần gửi** (~0,9s), PC hủy
   pending KEEP và gửi priority STOP ngay; không chờ ACK18 rồi mới STOP. Đây là
   khác biệt có chủ đích so với function synchronous cũ. `request_trace` lưu RAM,
   in cùng JSON sau trial, không print từng KEEP. `/stop`, `/cancel`, EOF/Ctrl+C
   vẫn yêu cầu STOP; không tự START/retry.
4. Thành công dự kiến: ACCEPTED, CONTINUING (có thể ACK reorder), cuối STOPPED/
   IDLE, active0/token rỗng; A inhibit/IDLE, starts chỉ tăng1. Ghi quan sát A/B riêng.
   Reject/revoke/uncertainty/Monitor trip/cutoff cần thiết → giữ raw và dừng, không
   chạy lại. A startup không đạt → để FIRST_FAULT nguyên, không tune trong phiên.
5. Sau ending an toàn giữ A thu tail rồi kết thúc; Ctrl+C thì giữ status gốc và ghi
   operator interruption riêng. Đóng B sau trial, lưu PC log/capture. Về Wi-Fi nhà
   để review offline. Không thêm ca loss/reject/Hand hoặc diagnostics trong phiên.

Software PASS không chứng minh physical motion/STOP, startup A, microphone,
active cross-source STOP, full B2/ground. Spikes vượt proof budget vẫn phải dừng;
reorder request trên uplink có thể gây fail-safe reject, không retry để che lỗi.
