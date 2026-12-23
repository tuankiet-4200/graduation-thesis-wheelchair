# K0 continuation02 — epoch thay đổi không đồng nghĩa STM32 boot lại

Đối chiếu `mode_postdeploy_fault_yjepajbe` cuối capture với `mode_k0_recovery_20261223_01/before_k0.json`:

| Chỉ số | Capture trước | Trước ACTION mới | Delta |
|---|---:|---:|---:|
| STM32 tick/uptime ms | 7782925 | 8283436 | +500511 |
| Epoch (hex) | 4e501dff6795a427 | 4e501dff6795a436 | +15 |
| ICR STOP | 39 | 54 | +15 |
| Sample ID | 777352 | 827204 | +49852 |
| UART RX bytes | 5741982 | 7078996 | +1337014 |
| Recoveries | 0 | 0 | 0 |
| START/ICR START | 0/0 | 0/0 | 0/0 |
| UART/parse/overflow | 2807/39/0 | 2807/39/0 | 0/0/0 |
| comm_hard | 1 | 1 | 0 |

Hand runtime ID `5e2d18fc43570c3a` và Bridge runtime ID `64d0ec1d1deb4abb` giữ nguyên.
MCU UID được kiểm trước RAM; cùng đúng STM32. Snapshot không có một immutable
central boot-ID riêng: `runtime.session` khởi tạo từ seed nhưng tăng sau revoke,
**không được gọi nó là boot ID bất biến**. Tick/sample/counter liên tục, epoch+15
đúng STOP+15 và binding giữ nguyên hỗ trợ **cùng boot, epoch được retire**, không
có bằng chứng STM32 reset. Chưa xác định producer của mọi STOP; last recorded STOP
source2=Bridge, at8280200, trước snapshot3236ms.

Source `icr_stop_local` tăng stops; nếu released còn true thì `revoke` tăng epoch,
kể cả đang FAULT. Genuine released HAND reports tiếp tục lập released trong FAULT.
Do đó chuỗi STOP/released có thể đổi epoch mà không reset MCU hoặc recovery.
Guard host cũ so exact epoch với capture lịch sử đã chủ động chặn trước ACTION;
không phải firmware MODE/K0 rejection. Giữ helper cũ và ABORT nguyên trạng, không
đổi lịch sử thành PASS. Không có `operator_k0.json`; receipts chỉ UID read, snapshot
request RAM write và snapshot/companion reads, không reset/K0/flash.

## Trạng thái mới đã review

Vẫn HAND/FAULT3, ICR_TRANSPORT2, backend/Monitor0; chưa IDLE. Output-inhibited1;
STBY/CCR/PI/permit/authority/targets/speed0; feedback valid và stationary. Released
Hand proof đúng current epoch, flags1, RX1ms/beacon23ms, seq157 khớp accepted runtime.
Phù hợp một manual recovery có gate hiện hữu; nguồn/thời điểm hard latch ban đầu
vẫn chưa biết. Không có bằng chứng cần rebuild/reflash/reset.

## Một lệnh continuation02

VM **rút vật lý**, cutoff OFF. Hand có nguồn, deadman thả và giữ Neutral đã lưu;
APK chỉ xem trạng thái. Đóng PC Voice/console/debugger, không Listening/mode/STOP,
BOOT/EN/RESET hoặc calibration.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/continue_m11_k0_once.py
```

1. Enter cho phép current HOTPLUG RAM/UID check. **Chưa bấm K0.** Source/baseline/
   ABORT và original helpers đã hash-pin; không ghi đè session01.
2. Nếu current IDLE/READY/fault0/output-off/proof khỏe, tool in
   `ALREADY_IDLE_NO_K0_NEEDED` trong review và cue **KHÔNG bấm K0**; không recovery.
3. Nếu vẫn đúng transport latch, current peer IDs phải bằng baseline và accepted
   proof đúng current epoch/seq/beacon, RX≤40ms/beacon≤120ms. Tick/sample/RX phải
   tiến, error/START/recovery/first-cause counters không đổi. Epoch được phép giữ
   nguyên hoặc tăng đúng STOP delta; epoch không giải thích được, reset/regression,
   peer change/stale proof đều chặn. Không thay hoặc bỏ check central identity.
4. **Chỉ khi ACTION**, bấm/thả K0 nối PE4 trên STM32 đúng **một lần**, rồi Enter.
   Không bấm RESET/NRST hoặc deadman. Core kiểm lại điều kiện thật tại cạnh K0.
5. Existing RAM reader kiểm recovery+1/fault0/IDLE hoặc READY/epoch retired/output-off/
   START0/no new errors/fresh released current-peer proof. Không tự START/mode/reset.
   Evidence `.../m11/mode_k0_recovery_20261223_02/`; xem `recovery_review.json`.

Bất kỳ ABORT: giữ VM rời, gửi evidence; không K0 thêm, không chạy lại, không reset.
Không cấp powered approval từ kết quả này.3focused test methods PASS: replay hai
snapshot thật, epoch/STOP regression và fail paths, mock exact launcher cả nhánh
one-K0 và already-IDLE/no-K0. Không hardware execution bởi Codex.
