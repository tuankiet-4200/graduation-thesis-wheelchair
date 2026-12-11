# M9 Candidate V4 — hardware-only closeout

10/12/2026 · **FLASHED / IDENTITY VERIFIED; TEST A FAIL — TIMEBASE**.
**Test B NOT RUN.** Dừng tại blocker, không sửa source, rebuild, tạo V5 hoặc thử
ACK/reset để vượt fault. VM ngắt vật lý theo xác nhận operator; không motor.

## A. Firmware identity và flash results

Đọc hardware runbook trong [software closeout](M9_RX_BACKLOG_SOFTWARE_CLOSEOUT.md).
Operator xác nhận một lần VM ngắt, UART PA2→BridgeG16/G17→PA3, common GND,
Hand/K0 nhả và board kết nối. Sau đó xác nhận cố định Neutral cho một lần Hand
calibration; không yêu cầu thao tác nhỏ liên tục.

- STM32: ST-LINK `37FF71064E57343643E71443`, device0x413/512KiB, probe3.29V.
  Preflash readback khớp prefix image V3, chưa phải V4. **Flash V4 đúng một lần**,
  CubeProgrammer2.23.0 báo download verified; boot RAM đọc được tag
  `M9_RX32_SW_CANDIDATE_VM_OFF_V4`.
- Candidate giữ nguyên `M9_Comm_Physical`, slice32, one closing candidate,
  Demo1/M9_ACK1 và optional profilers/traces OFF. Không build trong task này.
- ELF SHA256: `f6f7283bda338bed6376d48b35d408483c4ce5e310bfea0d7d01f3e958c8eb78`.
- BIN SHA256: `6155bca3a712c010c1eca9d6247b3f0c07b0baf1094773ebb0187ac0bce31510`.
  **Readback30812 byte tại0x08000000 khớp byte-for-byte và SHA256 BIN V4**.
  Đây là vùng BIN, không tuyên bố đã readback toàn bộ512KiB.
- Hand: MAC `38:18:2B:2E:E9:D4`, app774288 byte `verify_flash` digest matched
  original M9 image; boot ELF prefix `927c1c338…`, REAL GESTURE+GPIO27 dead-man.
  Không ghi flash Hand. Sau verify có một app boot/calibration:51 samples,
  cal1/NEUTRAL,0 restarts. Nút Hand state RELEASED, presses0.
- Bridge: MAC `38:3E:51:CB:11:DC`, project/SDK/control logs và boot ELF prefix
  `3fbcb8bbc…` phù hợp artifact đã chốt. Không full-readback hoặc reflash Bridge.
  Có fault3 và SW_CPU_RESET **trong lúc STM32 đang programming**; raw giữ nguyên.
  Không có host command reset Bridge; không kết luận electrical root cause.

USB CP2102 cùng serial0001: dùng đúng by-path0:4/Hand và0:2/Bridge, đối chiếu MAC.
Initial Hand console undecodable được giữ raw, không coi là control-UART FE.

## B. RX_BACKLOG trước/sau V4

| Quan sát | V2 slice8 | V3 slice32, trước software-only | V4 slice32, phiên này |
|---|---|---|---|
| Backlog/recovery tại snapshot được ghi |45/45|0/0|**0/0**|
| HAL errors / overflow |0/0|0/0|**0/0**|
| REPORT tại snapshot |940 staged,22 rejected|0|**328 staged,1 rejected**|
| Safety interval lỗi đầu |không ghi timing fault tại snapshot|6ms ở tick9207|**6ms ở tick10709**|

Các cửa sổ khác nhau, không tính tỷ lệ lỗi hoặc so sánh duration như cùng điều
kiện. V2 episode10ms còn ring7/parser23; V4 snapshot tick40943ms:
RX21820 byte/730 packets, HELLO400, Grant TX/TC472/472; native slice max31 byte,
ring high-water25, diagnostic entry pending max22; physical/M2 backlog capture
đều chưa valid. Final native head=tail39829/generation1, occupancy0.

Hand/Bridge cùng ghi Grant472/REPORT329; UART Bridge REPORT done329, STOP done1.
Đây là real control traffic trước khi TIMEBASE chặn Grant; không chỉ RF MAC ACK.
Staged REPORT không có nghĩa đã ARM hoặc chạy motion.

**Không quan sát RX_BACKLOG trong cửa sổ này; chưa đủ kết luận đã giải quyết trên
hardware.** Fault xuất hiện khoảng10.7s từ boot, nên không có≥60s REPORT hợp lệ.
Sau TIMEBASE, HELLO tiếp tục còn Grant/REPORT counters dừng; không dùng phần thời
gian im REPORT sau fault để tính stability PASS.

## C. Safety timing và TIMEBASE

| Snapshot | Firmware tick | TIME faults / missed | maxSafety | Inhibit / armed / outputs |
|---|---:|---|---:|---|
| Boot |146ms|0/0|4ms|1/0/0|
| Test A phát hiện blocker |40943ms|16/1|**6ms**|1/0/0|

First-deadline immutable record:

```text
valid=1, fault_bits=16 (RT_TIME_DEADLINE)
last_safety_tick_ms=10703, now_ms=10709, safety_interval_ms=6
period_ms=4, deadline_ms=5
poll_delta_ms=3, poll_delta_cycles=38267
safety_delta_cycles=91116, debug_attached=0
```

Controller đã fail-closed: active faults48 = TIMEBASE16 + GUARD32, epoch0,
motion_permit0, motor_enabled0 và hai setpoint0. Published state FAULT_LATCHED
với historical reason GUARD15; reason giữ lịch sử không phủ nhận active TIMEBASE.
K0 presses/releases/delivered0; không gọi ACK.

Không có SWD live-watch liên tục: boot read khoảng0.15s rồi read tiếp khoảng40.94s;
first fault10709ms nằm giữa chúng. `debug_attached=0` là field firmware tại fault,
không phải chứng minh mọi ảnh hưởng observer đều được loại trừ. Không có phase
trace/WCET đủ để gán trễ đầu cho parser, UART, ISR hoặc một hàm cụ thể.
`max_poll_cycles` M9 đo GL-entry→sau-UT prefix, không phải toàn main-loop.
Clock fields16MHz/SysTick15999/RNG48MHz là readback firmware, không đo waveform.

**Test A FAIL do timing**, không nới giới hạn5ms. Tick10709 là thời điểm firmware
ghi fault; snapshot40943 là thời điểm đọc thấy nó, không phải response latency.

## D. ACK / ARM / RUN

**NOT RUN:** Test A không đạt nên không local ACK, không ARM_GATE/ARM edge hoặc
RUN. Không lặp reset/ACK để cố vượt qua fault. Boot inhibit/unarmed và fault
inhibit được quan sát trong hai RAM snapshots, không phải motor-driver safety test.

## E. Gesture và STOP

Calibration và neutral real classifier/control REPORT được quan sát. Bốn hướng,
nhấn giữ enable, physical release-to-STOP và controlled link-loss/reconnect đều
**NOT RUN / NOT VERIFIED** vì chưa qua Test A.

Hand logger ghi watchdog1/STOP1 sau khi Grant ngừng; Bridge/STM32 đều thấy STOP1.
Đây là automatic loss-of-Grant STOP evidence, **không** là physical release test
hoặc phép đo STOP latency. Không suy ARM/resume/recovery acceptance từ nó.

## F. Remaining blockers

**M9 timing acceptance OPEN:** V4 tái hiện Safety6ms/TIMEBASE, đã từng xuất hiện
ở V3. RX_BACKLOG nominal acceptance vẫn chưa hoàn tất vì thiếu cửa sổ REPORT≥60s.
Root cause cụ thể của Safety miss chưa xác nhận; không quy cho Work Budget
(không linked), D2, UART electrical errors hoặc slice32 chỉ từ các counters này.
D2 vẫn OPEN, nhưng phiên V4 này không có recovery/BUSY evidence. Bridge startup
fault3 giữ riêng, không dùng nó để giải thích chắc chắn fault10709ms sau đó.
MOTOR-STARTUP-01 OPEN; duty200‰/startup440ms/Kp4/Ki10 và Motion/M8 scope giữ nguyên.

## G. Evidence và preservation

[Session README](evidence/M9_V4_HARDWARE/session_20261210_01/README.md),
[summary](evidence/M9_V4_HARDWARE/session_20261210_01/summary.json),
[manifest](evidence/M9_V4_HARDWARE/session_20261210_01/manifest.json).

Lưu actual CLI commands/exit codes, boot/fault raw RAM + decoded JSON, full V4
BIN readback, esptool digest verification, ELF-derived symbols/layouts, raw serial
và per-line host UTC/monotonic timestamps, operator confirmations và reproduction
helpers. Không có raw on-wire packet capture; live RAM không atomic. Console
prefixes/partial bytes và Bridge programming-period restart đều được giữ.

**204 source inputs,2026 protected artifact/config/metadata files và V4 artifacts
vẫn khớp hash.** Original hardware2210-file evidence và V2/V3/software archive
manifests đều PASS. Không ghi đè lịch sử. Các serial captures đã đóng; không còn
observer hoặc host input task của phiên. Không kiểm tra lại board sau closeout.

## H. Git status

Branch `feature/demo-runtime`, HEAD `9cb448cf9207a9c22be73265051849882dacc8c2`.
Working tree M9/RX software trước đó được giữ nguyên; lượt này chỉ thêm evidence
và cập nhật tài liệu/status. Không sửa firmware/tests/profile, không build/V5.
Index trống; không stage/commit/push. Snapshot Git status trước/sau nằm trong session.

## I. Đúng một bước tiếp theo

**Review một task software-only riêng để khoanh vùng first-deadline V4 tại
10709ms trước hardware retest tiếp theo**, dùng raw/timing evidence này, giữ
cadence4/max5ms và demo runtime không WB. Chưa thực hiện task đó ở đây.

Hardware verification này đã dừng tại Test A FAIL.
