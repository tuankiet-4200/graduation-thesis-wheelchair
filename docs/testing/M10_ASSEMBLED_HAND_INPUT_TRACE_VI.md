**Superseded debug command20December:** input capture stopped at0.185s on parser
buffer limit; do not rerun it. Use [ordinary10s debug](M10_HAND_ORDINARY_DEBUG_VI.md),
which preserves malformed RX and reads existing STM32 UART-TX RAM without changing
runtime safety guards. Original failure remains INCOMPLETE.

# HAND chưa có proof — trace hiện có và đúng một quan sát input

20/12/2026, offline review. VM rời, không MODE/START/K0/reset/flash. Không F-01,
không lặp direction/Triple hoặc extended serial investigation. Firmware giữ nguyên.

## Block đã xác định, chưa gán root cause vật lý

[Review máy đọc được](evidence/M10_SYSTEM/assembled_hand_input_review_20261220_01/boot_review.json).
33 original-file hashes của `assembled_hand_boot_20261220_01` khớp inventory.
8 snapshot/companion đúng ACK/tick; tick33094→34980, initialized1, selectedHAND1,
icr_fault/backend_fault0. START/generation/target/STBY/CCR đều0; output inhibited.
UART bytes15957→16888 (+931), UART/parser/overflow/hard counters không tăng.

Nhưng last_hand.received_at và toàn bộ packet identities bằng0; accepted/rejected0,
accepted_rx_at/beacon/live0. `34980ms` = uptime−0, **không phải proof đã nhận rồi
hết hạn**. Trong icr_stm32.c, last_hand được ghi ngay khi decode Hand COMMAND,
trước core acceptance; không có bằng chứng STM32 đã thấy rồi từ chối một Hand
COMMAND trong boot này. Block ở đường tạo/đưa report đến central, chưa ở PWM/PI.

931=19×49 hợp với HELLO định kỳ qua UART trong1.886s; không có payload raw nên chỉ
là consistency/inference, không chứng minh loại frame hoặc UART đủ hai chiều.
Bridge→STM32 có RX; STM32 PA2 TX→BridgeGPIO16 RX vẫn chưa được chứng minh bằng
con số này. VM-ON không sửa được thiếu HAND proof.

## Trace source đúng candidate, không dùng legacy icr.c

| Mắt xích | Gate thật / evidence hiện thiếu |
|---|---|
| Hand MPU/gesture | app_icr.c đọc mailbox:available,ready/have_sample, sample age≤40ms, state hợp lệ; Neutral đã calibrated mới qualify. CONTROL_INPUT và MPU sample count cho quan sát hiện tại, không thử lại4hướng |
| GPIO27 | Active-low; thả phải raw1/dbRELEASED1. icr_lite.c yêu cầu released+validNeutral trước fresh press. Chưa có GPIO27/Hand log của boot lỗi nên không kết luận operator/calibration sai |
| Hand RF | link=rl_healthy && hr_hand_fresh, challenge received age<120ms; publish cần sample sau challenge, age≤40ms. Diagnostic why8 RF_HOLD là link false, không phải bằng chứng MPU lỗi; không có exact challenge age counter trong log thường |
| Bridge RF admission | hr_bridge_receive kiểm RF5/CRC/context/sequence,4challenge history, TTL120ms/post-sample/age; report đầu phải genuine released/validNeutral. Sau đó queue age≤20ms, modeHAND và không pending mode/Voice, fresh STM32 STATUS rồi mới UART forward |
| Central | Decoder ghi last_hand trước icr_receive; HAND/session/peer/sequence/beacon/VALID/release guards giữ nguyên. Hiện chưa tới một Hand COMMAND nào nên chưa có rejection để đổ cho final authority |

Sources: `firmware/esp32_hand/main/app_icr.c`, `firmware/common/icr/hand_rf.c`,
`firmware/common/icr/icr_lite.c`, `firmware/esp32_bridge/main/app_b_lite.c`,
`firmware/stm32_controller/ICR/Src/icr_stm32.c`. Deployed image identities tái dùng
bảy retained readback files; không query ROM, không firmware change/build.

`RF_HOLD` có thể đi kèm raw1 nhưng db0/q0: ordinary control đã revoke/reset
debounce do thiếu link. Không gọi db0 trong trường hợp này là GPIO27 đang bị giữ;
phân loại raw level riêng và ưu tiên đúng RF/context reason trước debounce.

## Một lệnh, không thao tác nút

Giữ cấu hình debug USB đã xác nhận, LM OUT+ rời logic5V; VM rời vật lý. Hand đặt
yên đúng tư thế Neutral đã dùng, deadman thả **toàn bộ** lượt. Không press/tilt,
Triple, mode hoặc K0. Đóng phiên debug đang halt/step hoặc snapshot writer khác.
Nếu Hand console đang được process khác giữ, không kill/reopen; giữ log đó để review.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/assembled_hand_input_20261220_01/run.sh
```

Một central snapshot trước, Hand-only RX15s, một central snapshot sau; tổng worker
bound30s. Snapshot reader HOTPLUG hiện có chỉ ghi request word; không halt/reset.
Hand reader FD O_RDONLY/1152008N1, một open/close, không DTR/RTS write, baud-edge,
flush, serial TX hoặc Bridge-console open. Tái dùng parsers/raw-live MPU và nguồn
identity đã verified. Kernel/USB first-open transitions vẫn không thể bảo đảm
không có xung bằng software; không hứa unchanged physical boot từ requested flags.

Raw bytes/settings/host timestamps/MPU và button rows, paired SWD/CLI receipts được
lưu. Initial boot text giữ riêng, có thể buffered; boot text sau Hand telemetry
hoặc nontext sau5s dừng, không reopen. Không lấy observation thành readiness PASS.
Nếu proof xuất hiện sau quan sát chỉ ghi recovery observed; không tự gán nguyên
nhân cũ đã được giải quyết, nhất là khi có boot text/continuity chưa chắc.

| Dòng kết quả | Điều kiện đầu cần xử lý |
|---|---|
| NO_FRESH_PROGRESSING_HAND_IMU_LOGS | Chưa có live MPU evidence: phân biệt sensor/log acquisition bằng raw; không tự đổi baud hoặc mở serial campaign khác |
| HAND_CALIBRATION_OR_INPUT_NOT_READY | Xem cal/reason/need_neutral/sample progression cụ thể; chưa sửa timing/firmware |
| DEADMAN_NOT_RELEASED | GPIO27 telemetry không thấy thả: kiểm nút/dây khi mất nguồn, không yêu cầu movement |
| HAND_NOT_NEUTRAL | Current pose chưa Neutral; không press hoặc đổi threshold |
| HAND_RADIO_OR_CHALLENGE_NOT_FRESH | Input Neutral tốt nhưng link false; còn radio-health/challenge/STM32→Bridge path. Không coi UART RX931 là reverse path PASS |
| HAND_RELEASED_NEUTRAL_QUALIFIED | So central_after: nếu chưa Hand receipt thì thiếu report transport/admission; nếu có fresh accepted proof thì current released path đã có evidence, chưa direction/START acceptance |

Gửi result.json và evidence path. Lỗi/timeout/Ctrl+C giữ actual status, không chạy
lại tự động. Nếu admission state đã đổi trước RX, tool giữ snapshot và dừng trước
mở Hand. Không tăng timeout hoặc firmware patch khi chưa có nguyên nhân cụ thể.

Software-only preparation:5 focused checks PASS, gồm assembled healthy/RF_HOLD/
calibration/button cases và exact read-only receiver15s bằng fake FD/virtual clock.
Actual hardware run pending; không có powered hoặc functional PASS mới.
