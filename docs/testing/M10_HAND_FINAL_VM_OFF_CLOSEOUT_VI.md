# HAND final VM-OFF — scoped hardware PASS

Review offline 22/12/2026; dữ liệu operator 21/12. Firmware không đổi.
Nguồn: `docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_final_vmoff_20261221_01/`.
[Review máy đọc được](evidence/M10_HAND_FINAL/vmoff_closeout_20261221_01/review.json),
[inventory 29 file raw](evidence/M10_HAND_FINAL/vmoff_closeout_20261221_01/raw_inventory.json).

| Phạm vi | Bằng chứng | Kết luận |
|---|---|---|
| Ban đầu safe/off | `idle_i_hccl1r`, tick969350, ICR0 | Inhibited1, authorized/STBY/CCR/PI/drive/fault0, speed0, stationary969238ms, START0 |
| Startup chưa calibration | `hand_rx_q3z85kxj` | `NVS MISSING/INVALID`, `CAL_REQUIRED`, cal0; không tự boot-calibration |
| Manual calibration | PREVIEW13645→FAILED13765; PREVIEW25705→SUCCESS28710, Hand log ms | Lần PREVIEW đầu thất bại được giữ; lần giữ tiếp theo thành công sau3005ms, `SUCCESS STORED` |
| Reference mới | CONTROL_INPUT sau success | `refP=-1.2 refR=-3.0`, cal1, Neutral, need_neutral0 |
| 4 mode switches | REQUEST/RESULT gesture1..4, attempt1 | Matching CONFIRMED outcome1/known1, actual4→1→4→1; đây là Hand result correlate từ actual STM32 ACK qua Bridge |
| NVS sau power-cycle | `hand_rx_scrau1zz`, NVS RESTORED tại Hand log745ms | Operator báo Hand-only power-cycle; refP/refR giữ nguyên suốt capture, cal1, không SUCCESS mới/boot calibration |
| Cuối safe/off | `idle_4vw0010v`, tick1618490, ICR1 | Inhibited1, authorized/STBY/CCR/PI/drive/fault0, speed0, stationary1618379ms, START0 |

Mode results tại Hand ticks32460/42349/51113/60850ms; epochs lần lượt
`e42041578699252f`, `e420415786992530`, `e420415786992533`, `e420415786992534`.
Không mode REQUEST trước calibration SUCCESS. Khi click mode về sau vẫn có các
PREVIEW/`FAILED invalid/unstable IMU; reference retained` tại32273/42185/50926/60686ms;
giữ nguyên wording, không đổi thành thành công calibration. Reference không đổi,
mode ACK vẫn thành công. Đây không phải thêm NVS commit.

Raw của cả ba cửa sổ RX bằng chính xác chuỗi hex trong timestamped JSONL. Cả ba
giữ actualexit130/`INTENTIONAL_OPERATOR_CLOSURE`, hostTX0, không auto reopen.
`hand_rx_rruf_mmm` có94451 byte, không CONTROL_INPUT đọc được, không đủ evidence
calibration/ACK; giữ là RX inconclusive, không gán functional PASS. Capture sau
power-cycle có boot fragments lặp; không suy ra số physical reset từ boot lines.

Đầu→cuối: starts0, icr_starts0, icr_stops+75, comm_soft+59, comm_resyncs+62;
comm_hard/UART/parser/overflow không tăng. Chỉ có hai endpoint snapshots nên không
thể gán từng STOP/soft/resync vào calibration, reset hay RF interruption cụ thể.
START cumulative vẫn0 nên không phải active-motion failure trong scope này.
**Không** suy ra communication reliability PASS. Các source-retirement hạn chế cũ
giữ nguyên và active mất proof vẫn phải STOP/fail-closed.

Đóng scope: manual calibration/NVS commit, restored saved Neutral sau operator
power-cycle, bốn stationary mode ACKs và endpoint off/stationary/zero START.
VM physically disconnected là operator attestation; snapshot không đo được dây VM.
Không claim STOP latency vật lý, continuous output observation, threshold13° accuracy,
powered efficacy, >30s motor/thermal endurance hoặc ground90° từ dữ liệu này.

Deployment vẫn là Hand full byte/SHA256, Bridge approved ROM MD5 +write verification
+393216 exact bytes (không full SHA256 readback), STM32 full byte/SHA256. Không
đổi/ghi lại receipt nào. VOICE feedback silence/startup/RX limitations, deferred
IWDG và physical obstacle scope (`STM32_OBSTACLE=0`) giữ nguyên.

Tiếp: [một thủ tục powered ngắn](M10_HAND_FINAL_POWERED_FUNCTIONAL_VI.md), operator
thực hiện. Chưa có powered PASS cho candidate mới trong task review này.
