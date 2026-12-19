**Latest20/12 — SESSION EXECUTED, ABORT/INCOMPLETE before Forward cue.**
[Review](M10_ASSEMBLED_HAND_IDLE_ABORT_REVIEW_VI.md): Bridge-source STOP with no
START/output. VM lead connected, cutoff still OFF per operator. Do not rerun or
reuse markers; no new powered attempt prepared pending producer/cause review.
The preparation procedure below is retained as history, not execution approval.

# Một lượt bánh nâng: HAND Forward → nhả deadman

20/12/2026. **Đã chuẩn bị/mock; chưa chạy hardware. Chờ review số đo nguồn trước
khi nối VM và thực hiện lượt có nguồn motor.** Chỉ một START, không hướng khác,
không ground, không chẩn đoán loss/UDP trong lượt này.

HAND input đã [phục hồi](M10_HAND_INPUT_RECOVERY_CLOSEOUT_VI.md). Tái dùng bench
[deadman STOP](B_LITE_DEADMAN_STOP_HARDWARE_CLOSEOUT.md),
[M9.1](M9_1_HAND_BENCH_CHECKPOINT.md), [Held-source04](M10_HELD_SOURCE_HARDWARE_CLOSEOUT.md).
Nguồn motor trực tiếp pin và cơ cấu vừa lắp là ngữ cảnh mới cần một quan sát ngắn;
không yêu cầu lặp bốn hướng. RF5 active loss/reconnect và M10-XSTOP-ACK-01 còn giới
hạn riêng trước ground; USB recovery vừa qua không đóng các scope đó.

## Kiểm điện gộp trước khi nối VM

Operator đã xác nhận: pin Li-ion2S→fuse3A→cutoff→VM; motor12V; bánh kê chắc/không
người ngồi; cutoff trong tầm tay. Bridge USB cấp STM32 qua5V/GND, không STM32 USB
riêng; Hand USB riêng. LM2596 OUT+ rời hoàn toàn rail logic, power bank rời. Giữ
cấu hình này; ST-Link không cấp thêm target power, không thay GPIO/encoder.

Giữ **đầu VM tại driver rời**, deadman thả và Hand Neutral. Đo cùng GND tại TB6612:

| Số đo cần gửi để review | Tiêu chí |
|---|---|
| VCC logic TB6612 | Khoảng 3.3 V theo wiring hiện tại; nếu 5 V thì dừng để review mức logic |
| STBY khi đứng yên | Gần 0 V; không dùng software bit thay phép đo chân thực |
| Đầu dây cấp VM còn rời | Đúng cực, điện áp pin thực; tối đa 8.4 V với pack Li-ion2S chuẩn4.2V/cell. Bật cutoff chỉ lúc đo dây rời, rồi trả OFF |

Không đo dòng bằng cách chập hai đầu nguồn qua thang ampere. Không đòi dây VM rời
phải bằng 0 V khi OFF: dây hở có thể floating. Nếu chưa rõ cutoff cắt đúng dây
dương, kiểm continuity khi mọi nguồn rời; không suy từ điện áp floating.

TB6612 có VCC operating2.7–5.5V, VM2.5–13.5V và VIH min0.7VCC: GPIO3.3V không
được bảo đảm HIGH với VCC5V. Giới hạn peak3.2A là xung đơn10ms, không dòng chạy
liên tục; fuse3A không là current limiter bảo vệ từng cầu.
[Toshiba datasheet](https://toshiba.semicon-storage.com/info/datasheet_en_20141001.pdf?did=10660).
Chưa có stall/current/thermal verification cho winding12V thực; không tái dùng
400mA của supplier6V cũ, không suy một lượt không tải thành loaded/ground readiness.

## Sau khi nguồn đã được review — một terminal

Không mở serial console, không reset/calibrate lại Hand; không chạy helper khác
chiếm SWD. Giữ ST-Link debug nối đúng reference/GND, không cấp thêm nguồn target.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/assembled_hand_forward_release_20261220_01/run.sh
```

1. **WAIT:** VM rời/cutoff OFF, thả deadman, để Hand Neutral. Helper kiểm actual
   HAND, fresh released proof, output-off và stationary; không serial MODE command.
2. **VERIFIED:** khi cue cho phép và nguồn đã được duyệt, nối VM với cutoff OFF,
   bật cutoff ON. Bánh không được twitch; nhấn Enter khi powered idle ổn định.
3. **ACTION:** chỉ khi cue hiện, giữ Hand Neutral, nhấn giữ deadman rồi nghiêng
   Forward. **Nhả ngay khi thấy cả hai bánh quay đúng hướng tiến**, giữ tư thế
   nghiêng để tách release STOP khỏi Neutral STOP. Không gõ khi đang giữ Hand;
   không đợi LIMIT, không bấm lần hai. Nếu chưa quay/huớng sai/bất thường, nhả và
   cắt VM ngay; Monitor có thể fault nếu không có encoder feedback, không K0/try lại.
4. **VERIFIED STOP:** helper kiểm Hand STOP/output-off và tail ít nhất2s với
   stationary200ms. Quan sát hai bánh dừng khi VM còn ON. STBY LOW là Hi-Z nên có
   thể có quán tính; không khẳng định phanh cơ tức thời hoặc đo latency từ SWD.
5. **ACTION:** cutoff OFF, rút VM. Khi đã rời VM, Enter xác nhận chỉ nếu cả hai
   bánh đã quay đúng và dừng sau nhả; nhập FAIL nếu không. Chờ evidence path rồi
   gửi lại để review trước hướng khác/VOICE/ground.

**ABORT:** nhả deadman, cắt cutoff và rút VM ngay nếu bất thường hoặc helper abort.
Ctrl+C chỉ kết thúc observer, không phải physical cutoff. Không tự re-arm, K0,
reset hoặc chạy lại; giữ result/raw để tìm blocker đầu tiên.

Helper dùng snapshot HOTPLUG hiện có, chỉ ghi request word diagnostic trong RAM,
không phát START/STOP/mode/UDP hoặc mở serial. Guards giữ current source freshness,
faults, counter deltas, one-START, generation, active targets +30/+30RPM, PWM cap và
no restart. ICR-accepted/backend-pending frame không bị nhầm là sai target. Đợi
thao tác30s và cửa sổ quan sát active3s chỉ là giới hạn lượt thử/cue cắt nguồn,
không đổi HAND30s, Monitor440ms hoặc deadline firmware. Host không thay cutoff.

Evidence mới: `evidence/B_LITE/hardware/m10_rf5/assembled_hand_forward_release_20261220_01/`.
Sáu checks offline/mock PASS, gồm exact assembled flow, input sớm/sai, lỗi UART
mới, repeated START, target18RPM sai và frame chuyển tiếp. Seven retained deployment
references kiểm offline; chưa có readback/hardware mới. Xem
[mock receipt](evidence/M10_SYSTEM/assembled_hand_forward_preparation_20261220_01/mock.json).
Exit0 chỉ là observation hoàn tất; verdict motor/STOP cần offline correlation và
operator physical report. Không bịa timestamp nhả nút/ngắt VM từ receipt Enter.
