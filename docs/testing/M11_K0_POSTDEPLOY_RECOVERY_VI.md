# Một lần K0 cho transport latch sau deployment

Capture `mode_postdeploy_fault_yjepajbe` đọc thành công3pairs, không START/reset/K0:
actual HAND, state FAULT3, ICRfault2=`ICR_TRANSPORT`; backend/Monitor0, initialized1,
stationary, STBY/CCR/PI/drive_permit/authority0, output_inhibited1. START/icr_starts0,
recoveries0. Hand accepted+36, RX+2059byte, rejected không tăng, epoch đúng; accepted
RX age18/16/8ms, beacon age60/55/52ms. UART2807/parse39 tích lũy **không tăng**, overflow0,
comm_hard1 **không tăng**. Không gán thời điểm/nguồn hard fault cho deployment từ dữ
liệu này: first downstream record toàn0 không ghi mọi lỗi ICR transport.

Core `icr_recover` cho phép K0 khi transport_ok, fault khác EXHAUSTED, released +
source_released +have_rx, RX≤40ms/beacon≤120ms. `b2_recover` kiểm trên bản copy;
CONFIG/DRIVER/SEQUENCE bị từ chối, backend faults0 trong capture. Counter recovery
chỉ tăng nếu thành công. Runtime published copy cho source_released1 hỗ trợ receipt;
quyết định cuối cùng vẫn thuộc core tại thời điểm cạnh K0 thật, không phải host.

Mode witness `input_seen=0` ở capture này không phải proof K0 bị thiếu: Bridge hiện
chỉ forward mode witness khi `!bridge.status.intent` (không có central fault), trong
khi released HAND motion/recovery reports vẫn đến. Vì vậy không suy regression
mode-release từ bit missing khi FAULT; kiểm lại sau recovery. `hand_neutral=0` là
qualification của control hold, không phải điều kiện riêng để phủ định report
released/VALID đang được core chấp nhận. Không đổi bất kỳ guard nào.

## Operator — một lệnh, một lần bấm

VM **rút vật lý**, cutoff OFF. Hand giữ nguồn, deadman thả, ở Neutral đã lưu. APK chỉ
hiện trạng thái, không Listening/mode/STOP; đóng console/debugger/PC Voice. Không
BOOT/EN/RESET, không calibration hoặc direction.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/verify_m11_k0_once.py
```

1. Enter xác nhận VM rời. Công cụ kiểm identity/UID và current RAM trước; phải vẫn
   cùng boot/epoch, transport latch, output-off/stationary, fresh released proof,
   không START/recovery hoặc UART/parser/hard-error mới so với capture đã review.
2. **Chỉ khi có ACTION**, bấm rồi thả **K0 nối PE4 trên STM32 đúng một lần**; đây
   không phải RESET/NRST và không phải deadman Hand. Giữ Hand/deadman thả suốt lượt.
   Sau khi đã thả K0, Enter.
3. Công cụ chỉ đọc HOTPLUG bằng helper hiện hữu (tối đa25s cho post-capture), tự so:
   recoveries0→1, fault/backend/Monitor0, IDLE hoặc READY, epoch mới và tick tiếp tục,
   output-off/stationary, cumulative START/icr_starts vẫn0, first-record giữ nguyên,
   UART/parser/overflow/hard counters không tăng, accepted Hand tiến và released proof
   fresh đúng epoch. IDLE/READY là trạng thái an toàn, không cấp quyền chạy.
4. Chờ `PASS — K0 recovery +1 ...`. Evidence riêng
   `evidence/B_LITE/hardware/m11/mode_k0_recovery_20261223_01/`; xem
   `recovery_review.json`, `result.json`, `before_k0.json`, `operator_k0.json` và raw CLI.
   Mode witness bổ sung ghi rõ non-atomic; chưa cấp phép powered từ kết quả này.

Nếu bị chặn trước ACTION: **chưa bấm K0**. Nếu không clear, fault trở lại, proof
không đạt hoặc bất kỳ ABORT: giữ VM rời, gửi evidence; **không bấm K0 lần hai/reset**
và không chạy lại cùng session. Tool không gửi K0, MODE, ARM, START, STOP, reset hay
flash; không tự retry hoặc tự tiếp tục chuyển mode. Giữ mọi capture/ABORT trước.

Chuẩn bị:4focused test methods PASS, gồm retained raw-fixture predicate checks và
mock đúng luồng operator/reader. Chưa thực hiện K0 thật bởi Codex; đây không phải
closeout hardware F-01 hoặc powered acceptance.
