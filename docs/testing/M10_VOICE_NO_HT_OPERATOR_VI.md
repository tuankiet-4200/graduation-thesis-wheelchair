# Một lượt host-only non-HT, VM rời — đã duyệt operator thực hiện

22/12/2026. Không thay firmware, build/flash/readback, reset Hand/STM32, mở serial,
microphone, START hoặc đổi control deadlines. Một Bridge-only EN được user duyệt
để có slot OBS1 mới. **Codex chỉ chuẩn bị/mock, chưa thực hiện hardware.**

## Một command

Giữ nguyên nguồn USB logic và ST-Link đang dùng; ST-Link không cấp thêm nguồn.
**Rút vật lý VM, cutoff OFF; Hand thả/Neutral trên bàn.** Đóng Voice, serial console
và debugger. Không reset trước khi chạy command — tool cần snapshot ban đầu.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/run_voice_no_ht_once.py
```

1. Nhập sudo nếu hỏi. Tại `[1/4]`, **Enter** xác nhận VM rời và cho phép đúng
   một Bridge restart, override host tạm, một ARM→STOP và cleanup. Tool lưu
   wireless profile/runtime powersave gốc, đọc snapshot hiện tại trước restart.
2. Tại `[2/4]`, **nhấn/nhả EN trên ESP32 Bridge đúng một lần**. Không rút USB
   Bridge (STM32 đang lấy5V từ đó), không chạm EN/USB Hand hoặc STM32. Đợi5s;
   giữ IMU Neutral, Triple Click ngắn một lần rồi thả để đồng bộ mode sau boot;
   Enter khi xong. Do firmware hiện có, click đầu sau Bridge boot có thể là QUERY
   reconciliation thay vì toggle. Tool đọc actual central selection; nếu đang
   HAND, sẽ hiện riêng `ACTION — ... chọn VOICE`: Triple Click một lần để sang
   VOICE, thả/Neutral rồi Enter. Không nhấn/giữ lần ba3s để tránh calibration.
3. Tool tự nối SoftAP nếu cần **trước** override, không sửa NetworkManager profile.
   Apply disable_ht=1 bằng supplicant D-Bus rồi một reassociation; chỉ tiếp tục
   khi override readback1 và kernel SignalPoll báo chính xác **`20 MHz (no HT)`**,
   channel6/2437MHz. `20 MHz` đơn thuần hoặc bitrate thấp không được chấp nhận.
   Profile powersave disabled và actual runtime OFF đều phải PASS.
4. Khi `[3/4]` và prompt ARM→STOP xuất hiện, **Enter** cho đúng một ARM rồi STOP.
   Không thao tác Hand trong cửa sổ tự động tối đa20s (bình thường khoảng12s).
   Fresh actual central AUTHORIZED/VOICE/IDLE và STOPPED/VOICE/IDLE phải ACK;
   không có START/KEEP/MODE/CLOSE do công cụ gửi qua UDP8765.
5. Khi `[4/4] ACTION` xuất hiện **sau capture**, Triple Click một lần sang HAND,
   rồi thả deadman/giữ Neutral, không tilt. **Không cần gõ**: tool tự đợi tối đa25s
   actual HAND selection và hai frozen samples có fresh released proof/counter/seq
   tiến, đúng epoch, output-off và zero START. Đây là kiểm tra released RF/UART/
   central communication, không phải test powered HAND hay reliability tổng quát.
6. Tool hoàn nguyên host HT sau cả PASS và FAIL, trả runtime powersave về giá trị
   gốc, xác minh wireless profile không đổi. Kết thúc giữ VM rời, central ở HAND;
   gửi đường dẫn evidence/kết quả để review. **Không nối VM, chạy lại hoặc reset thêm.**

Bridge restart làm association cũ mất hiệu lực, nên phải restart **trước** apply;
không apply rồi tự reapply nếu NetworkManager thay object. Tool không tự reset
board, tự gửi MODE, retry giao dịch hoặc re-arm observer. Các click của operator
ngoài capture là admission/communication check, không lặp direction campaign.

## Kết quả và comparison

Evidence mới duy nhất:
`docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_vmoff_no_ht_20261222_01/`

- `override.json`: prior setting, service/network object identity, apply/restore.
  Original unset và effective0 tương đương; không SaveConfig hay NM profile write.
- `link_*.json`, `network_check_*.json`, commands.jsonl: actual non-HT kernel width,
  signal/channel, route/SSID và powersave; giữ receipts từng lần, không overwrite.
- `measurement/`: nguyên helper `run_voice_vmoff_boundary_once.py`, capture
  immediate-mode UDP8765/8766, frozen STM32/VPD before/after và Bridge B/D banks.
  Helper network adapter chỉ kiểm tra, **không gọi nmcli connection modify**.
- `comparison.json`: max/P95/median interarrival, gaps≥148ms và tần suất/phút,
  near-zero pair fraction/cụm cùng timestamp, packet delivery và Bridge/UART gaps.
  Baseline215.349ms max,143.604ms P95,10gaps≥148ms,53cụm/295packets giữ nguyên.
- `hand_*/sample.json`, result.json: actual selectedHAND, flagsVALID/released,
  matching epoch, RX age<200ms/proof age<160ms, accepted và seq tiến, zero START.
  Tick STM32 tiến xuyên restart; Hand boot identity chỉ được đối chiếu như một
  live anchor nếu baseline thật sự có fresh HAND proof. ID cache cũ khi VOICE
  không được dùng để kết luận reset. Không mở Hand serial hoặc suy RF health chỉ
  từ callback count.
- RF callbacks phải tiến, không tăng RF submission errors hoặc Bridge UART line/
  parse errors trong cửa sổ; pcap complete/zero drops/contiguous q khớp Bridge
  observer counters. Giữ nguyên cumulative UART history, không loại trừ mọi UART
  failure hay các ACTIVE-only paths chưa chạy.

`meaningful_improvement_candidate` chỉ là gợi ý từ giảm max/P95, tần suất gap và
near-zero fraction ở cửa sổ ít nhất10s. Không phải safety gate mới hoặc tự cấp phép
powered. Dù tốt lên, phải review evidence trước powered VOICE; không tuyên bố
root cause hoặc intermittent ACTIVE silence đã sửa hoàn toàn.

## Nếu lỗi

Giữ VM rời/cutoff OFF. Tool lưu ABORT/actual exits, freeze observer khi cần và
hoàn nguyên host trong cleanup. Không tự chạy lại phase. Nếu `NOT_CONFIRMED` khi
restore: không gọi đó là host đã restored; giữ receipt, không sử dụng VOICE và gửi
error để xử lý cleanup đúng object. Không đổi profile hoặc reset model để che lỗi.
Recorder actual124 chỉ được phân loại theo owned-PID/signal/deadline provenance,
không mặc định PASS. Không ghi hash giả cho capture chưa finalize.

Kiểm tra chuẩn bị được lưu riêng trong
`evidence/M10_HAND_FINAL/voice_no_ht_operator_preparation_20261222_01/`.
Helper host trước review được giữ lại với đúng SHA256 trong `prior_host_no_ht.py`.
Mọi raw success/failure cũ và rollback artifacts giữ nguyên. Chưa chạy hardware.
