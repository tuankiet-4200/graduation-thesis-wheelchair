# Một phép đo VOICE VM-OFF, ARM → STOP, tối đa 20 giây

Ngày chuẩn bị: 22/12/2026. Operator đã duyệt đúng một lượt. **Chưa chạy hardware.**
Không phải phép thử chuyển động hoặc xác nhận đã sửa feedback silence.

1. **Rút vật lý VM, cutoff OFF.** Giữ Hand thả deadman/Neutral, không thao tác
   gesture. Giữ nguồn logic hiện có; ST-Link nối như trước, không cấp thêm nguồn.
   Đóng ứng dụng Voice, serial console, debugger và các launcher cũ. Không reset.
   Central phải đang VOICE; launcher chỉ đọc trạng thái, không gửi MODE.
2. Chạy đúng một lệnh dưới đây bằng tài khoản thường. Nhập mật khẩu sudo nếu hỏi
   (chỉ capture/Wi-Fi power-save). Sau khi kiểm Wi-Fi/USB, nhấn **Enter một lần**
   để xác nhận VM rời và cho phép một ARM → STOP.
3. **Không thao tác gì** trong cửa sổ tự động tối đa 20 giây. Không nối VM sau phép
   đo. Khi DONE hoặc INCOMPLETE/ABORT xuất hiện, giữ nguyên evidence và gửi kết quả;
   không chạy lại, reset, re-arm hay mở thêm console.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/run_voice_vmoff_boundary_once.py
```

Khi admission đạt, hiển thị `VERIFIED — actual central VOICE/nonmoving/output-off`
rồi tự gửi một ARM và một STOP. Không có START, KEEP, microphone hay protocol CLOSE.
Nếu ARM timeout hoặc bị từ chối, vẫn chỉ một STOP hạn chế; không lặp giao dịch.
Readiness không đạt thì dừng trước ARM. Thay đổi epoch hợp lệ do STOP được ghi lại,
không thay đổi bất kỳ kiểm tra authority hay deadline nào.

Chuẩn bị quyền sudo/Wi-Fi nằm trước cửa sổ đo. Cửa sổ đo bao gồm capture, snapshot,
UDP observer và ARM/STOP; có alarm 20 giây. Recorder độc lập INT ở 17 giây, KILL
sau tối đa 3 giây; bình thường đóng sớm khi đủ dữ liệu. Cleanup và phân tích file
có thể hoàn thành sau cửa sổ đo, không tiếp tục thu quan sát. Exit124 không được
tự coi là PASS; lưu nguyên actual exit, PID/signal provenance, drop statistics.

## Dữ liệu và giới hạn suy luận

Session mới duy nhất:
`docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_vmoff_boundary_20261222_01/`

- `before/`, `after/`: snapshot request/ACK hiện có và VPD RAM qua SWD HOTPLUG,
  không halt/reset/flash/readback firmware. Layout lấy từ đúng ELF STM32 39316
  byte đã deploy; `g_vpd_stm32=0x2000000c`, 112 byte. Kiểm UID/ST-Link như helper cũ.
- `observer_raw.jsonl`, `bridge_B.json`, `bridge_D.json`: genuine UART STATUS,
  thời gian Bridge RX/send, counters và cause/reset. Một OBS1, không đăng ký lại.
  B/D là paged diagnostic snapshots; D0 dừng observer, không reset control state.
  Nếu OBS1 từng dùng trong boot hiện tại hoặc không có phản hồi, dừng và báo giới
  hạn; không reset để tạo lượt mới.
- `network/traffic.pcap`: toàn bộ payload UDP8765/8766 của 192.168.4.1, immediate
  mode trên interface đã kiểm, profile và runtime power-save OFF.
- `control.json`: request, response, clock anchors, ARM/STOP send/receive/RTT,
  nguyên lỗi timeout nếu có; RPC150ms giữ nguyên.
- `summary.json`, `result.json`, `inventory.json`: tiến triển STATUS TX STM32,
  UART RX Bridge, forwarding, host ingress; hash raw files và verdict thực tế.

Đối chiếu beacon/sequence và khoảng thời gian trong từng clock; không giả định
clock STM32/Bridge/PC đồng bộ. Hai cửa sổ counters không trùng chính xác nên không
lấy chênh số lượng để kết luận mất UART packet. Maxima là cumulative, phải so cả
before/after. Pcap nhận được gói không tự chứng minh socket/application chấp nhận.
`NOT LOCALIZED` là kết quả hợp lệ về giới hạn chẩn đoán, không là chứng cứ sửa lỗi.

Phép đo chỉ bao phủ STATUS chung, đường ARM/STOP và sideband UDP idle. Publisher
ACTIVE, KEEP, motor load/EMI và physical STOP **không được kiểm**. Nếu không tìm
được ranh giới hữu ích, kết thúc tại đây, báo phần chưa biết; không mở rộng thành
campaign khác hoặc điều chỉnh timeout.

Tái dùng consolidated deployment acceptance: Hand full byte/SHA256; Bridge write
verification + approved independent full-region ROM MD5 + 393216 byte exact
readback; STM32 full byte/SHA256. Không gọi Bridge là full SHA256 readback PASS.
Mọi raw PASS/FAIL/ABORT cũ và rollback giữ nguyên.

Kiểm tra chuẩn bị: suite mock đúng entry point, cấm serial/subprocess hardware;
ARM/STOP timeout, malformed response, expiry/cleanup, epoch transition, unsafe
outputs/START/fault, recorder exit124 và pcap timing. Software/mock PASS riêng;
hardware outcome chỉ có sau operator chạy lệnh.
