# Triple Click VOICE→HAND — một log Hand ngắn trước khi sửa

K0 recovery02 đã kiểm lại bằng retained RAM: recovery+1, fault0, state READY1,
START/icr_starts0, outputs0, released proof18/48ms; mode-input witness có mặt. Giữ
nguyên capture và các ABORT cũ. Operator báo Android outside-Neutral hai chiều,
physical HAND→VOICE và held refusal PASS; physical VOICE→HAND không hoạt động.
Đây là quan sát functional VM-OFF, chưa có raw gesture trace của lần reverse fail.

## Source đã xác định, chưa gán nguyên nhân

- `app_icr.c:mode_safe` kiểm link, raw IMU/sample/reference hợp lệ, freshness40ms,
  `!hand.moved`, context output-off; **không kiểm command0 hay pose Neutral**.
  `tc_manual_step` dùng mode_safe làm mode-prefix eligibility ở cả hai chiều.
- Hand cache `actual_mode` chỉ đổi qua correlated HR_MODE_RESULT, không tự đồng bộ
  từ thao tác Android. Nhưng Hand gửi TOGGLE; **Bridge lấy actual central mode từ
  STOP result để chọn đích**, không dùng cache Hand để quyết định HAND hay VOICE.
  Epoch-bound cache VOICE lại được dùng riêng cho recalibration admission.
- Sau physical confirmed HAND→VOICE, recalibration có thể được admit từ raw press1,
  reserve HAND; press3 bắt đầu PREVIEW, long hold≥3s mới commit/NVS. Nhánh này có thể
  tương tác với short3 qua calibration cancellation/IMU validity. Chưa có trace để
  chứng minh đây là nguyên nhân. Không sửa hoặc nới cal guard trước log.
- Debounce20ms, press60–400ms, gap60–600ms, sequence≤2000ms; commit sau release3
  debounced. Có released cooldown600ms giữa hai gesture; thả1s khi tái hiện.
- `UNKNOWN` khiến gesture thủ công tiếp theo **query-only** để reconcile, không
  toggle lại. Xem `query=1`/outcome5 trước khi gọi đó là mode toggle bị lỗi.
- `CLICK REJECT e=...` vẫn chứa các bit diagnostic cũ gồm command0/Neutral; mask này
  không phải toàn bộ actual mode_safe/cal-safe predicates, không kết luận riêng từ
  một bit ngoài Neutral. Đọc kèm CLICK timings và manual_cal logs.

## Một lệnh Hand RX-only60s

VM rút vật lý, cutoff OFF; cả3board có nguồn. APK Listening OFF/chỉ xem mode;
PC Voice đóng. Đóng mọi Hand console khác; không mở Bridge console/debugger.
Không reset, calibration/third-hold3s, K0 hoặc movement.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/listen_m11_hand_once.py
```

Enter xác nhận VM rời. Tái dùng single descriptor57600→115200,8N1, DTR/RTS false,
HUPCL off, không flush/reopen/TX. Giữ raw startup/partial/nontext thay vì strict
admission campaign. Port opening vẫn có thể gây electrical transient trên board;
boot/NVS records được giữ và không được ngầm coi cache trước mở port còn nguyên.

Trong60s:

1. Nếu thấy boot/NVS RESTORED, chờ `cal=1`. App phải actual IDLE/no FAULT; nếu không,
   dừng thao tác, giữ log, không K0/reset trong lượt này.
2. Để tái hiện đúng cache VOICE/recalibration, dùng APK chọn HAND nếu cần. Đặt Hand
   cố định tại cùng góc ngoài Neutral, làm **một short Triple HAND→VOICE**; cần app
   actual VOICE và Hand `RESULT ... outcome=1 ... actual=4`. Đây là setup cho lỗi
   chiều về, không chạy lại campaign acceptance hướng đã đóng.
3. Thả deadman ít nhất1s. Cùng góc cố định, thực hiện **một short Triple VOICE→HAND**
   trong2s; mỗi press ngắn, không giữ press3. Chờ3s xem RESULT và app.
4. Không gesture retry sau failure/UNKNOWN. Để tool tự đóng hoặc Ctrl+C sau thao tác.
   Ghi app mode thực sau thử là HAND hay VOICE. Không cần gõ khi đang thao tác Hand.

Raw/timestamps/settings/USB preflight và toàn bộ lines ở
`evidence/B_LITE/hardware/m11/triple_voice_hand_rx_*/`. Terminal chỉ in calibration,
CLICK/REQUEST/RESULT/UNKNOWN và CONTROL_INPUT mỗi5s. hostUART-TX0, không SWD/UDP hay
Bridge console. RX hoàn tất không tự là functional PASS.

## Đọc boundary từ log

| Log | Kết luận được phép |
|---|---|
| CLICK REJECT / thiếu COMPLETE | Chưa đủ gesture; đối chiếu timings, eligibility, calibration/cooldown |
| COMPLETE nhưng không REQUEST | Mode-prefix/request assembly cần xem; COMPLETE diagnostic không tự chứng minh request được tạo |
| REQUEST `query=1` | Reconcile UNKNOWN, không phải yêu cầu toggle |
| REQUEST `query=0`, không RESULT/UNKNOWN | Request intent đã tạo; **chưa đủ** phân biệt chưa RF-submit, mất RF/result hoặc central không trả lời |
| RESULT outcome2 | Correlated refusal/status được Bridge trả về; chưa có exact central numeric refusal reason trong Hand log |
| RESULT outcome1 actual1 | Correlated HAND confirmation qua Bridge đã tới Hand; nếu app vẫn VOICE, xem Android status sync |
| RESULT outcome5 | Query status, không tự gọi là MODE success |

Hand `REQUEST` log nằm ở điểm `hm_hand_gesture`, trước `rl_send_latest`; không gọi
nó là RF TX receipt. Không thể chứng minh toàn bộ UART path chỉ bằng một Hand log.
Nếu trace cho thấy boundary chưa đủ, tận dụng log này để chọn đúng bước tối thiểu,
không tự mở thêm campaign hoặc sửa firmware theo suy đoán.

2focused RX mock tests PASS (partial/raw evidence và error/close/no-reopen). Không
target build, source firmware edit, flash, reset, hardware execution hoặc push bởi Codex.
