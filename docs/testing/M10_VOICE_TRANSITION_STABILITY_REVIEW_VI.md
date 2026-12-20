# VOICE powersave OFF và chuyển HAND/VOICE — review20/12

## Kết luận có bằng chứng

Đã đọc14 file gốc của7 session, giữ SHA256 trong
`evidence/M10_SYSTEM/voice_transitions_review_20261220_03/review.json`.
Cả7 network receipt đều PASS, profile`disable`, runtime`Power save: off` trênwlo1.
13 START ACCEPTED:4STOPPED,3COMPLETED,2LIMIT,4UNCERTAIN. Phiên7W9msv có8 START
được chấp nhận, đủ4intent, không UNCERTAIN. Giữ kết quả PC riêng với operator
quan sát motor; không dùng PC receipt để tự suy ra thời điểm vật lý hay PWM.

| Session | START ACCEPTED | Kết quả | Gap gây UNCERTAIN (ms) | Feedback đã accepted |
|---|---:|---|---:|---:|
| 7W9msv | 8 | 4STOP,2COMPLETED,2LIMIT | — | 43–100 mỗi movement |
| fMCkx7 | 1 | UNCERTAIN | 148.560 | 63 |
| SaOg5T | 0 | ARM REJECTED/WRONG_MODE/HAND | — | — |
| 4uZY9h | 1 | UNCERTAIN | 150.343 | 28 |
| cH9XA4 | 2 | 1COMPLETED,1UNCERTAIN | 149.827 | 43/36 |
| QmhTLR | 0 | Startup FAIL_CLOSED | — | — |
| LuReI2 | 1 | UNCERTAIN | 149.814 | 18 |

Ở cả13 movement, mọi rejection counter đều0: wrong session/source, unknown request,
context mismatch, age expired, nonadvancing report, elapsed regressed. Ở4 lỗi, PC
đã nhận18–63 feedback hợp lệ rồi không thấy protocol-valid packet mới trước guard.
Không có bằng chứng packet hợp lệ bị PC filter hoặc health clock không refresh.
KEEP vẫn phát, max khoảng54.7–55.6ms trong4 lượt lỗi; không phải owner ngừng148ms.
Chưa phân biệt central/Bridge không tạo/gửi, Wi-Fi/OS delivery delay/loss hay socket
reception. Không cópcap để định vị sâu hơn; zero rejection không chứng minh Bridge
đã phát mọi packet. Powersave OFF **không giải quyết hoàn toàn** defect.

## Vòng đời session và source review

- `Interactive.retire()` đóng client và bỏ reference. Movement tiếp theo tạo
  UDPClient UUID mới; `DeviceSession.open()` reset recent/report/health/epoch rồi
  lấy AUTHORIZED thật. START chỉ tiếp tục khi ACCEPTED thật, correct token/epoch,
  active ID và feedback mới.13 accepted session UUID và13 token đều khác nhau.
- Bridge `vbl_reset()` xóa bound session, active/token/epoch/source cache, pending
  và latest feedback. MODE chạy restrictive reset; central MODE revoke authority
  trước chọn nguồn. HMB Triple chỉ bắt đầu khi stationary/notrunning, đi qua STOP
  rồi actualMODEACK. Không thấy authority cũ được tái sử dụng sauHAND.
- Kết thúc phiên đầu và ARM/START lỗi đầu fMCkx7 dùng cùng epoch`86aad0c100acefaf`.
  Lỗi này có fresh token/session và cùng central epoch; không thấy dấu vết mode
  transition cũ gây mismatch. Sau SaOg5T có jumpaf→d9, nhưng không có MODE_RESULT
  timeline: không được đổi delta thành số lần switch hoặc gán nguyên nhân.
- PC không tự theo dõi mode khi idle; pending chỉ ởlocal cho đến confirm. Vì vậy
  SaOg5T READY không nghĩa centralVOICE. Confirm gây **ARM request1 WRONG_MODE/HAND**;
  trace không cóSTART. Đây là từ chối đúng authority, không phải mấtSTARTACK.
- BLOCKED của PC là latch local; mode toggle trênHand vẫn có thể hoạt động vàHAND
  vẫn điều khiển được. Switch trở lạiVOICE không tự bỏ latch hoặc replay pending.
  Phải explicit `/resume` sau review/readiness, rồi fresh speech +manual confirm.
- Contract không đổi: STATUS40ms, BridgeUDP latest-slot theo loop (tick1ms không
  phải WCET), BridgeUART publisher50ms, PCKEEP50ms, silence148ms, feedback age300ms,
  source300ms, central proof160ms. Các giới hạn này có ý nghĩa khác nhau. Không có
  cơ sở tăng148ms từ mẫu bị censor tại chính guard hoặc coi300ms age là silence SLA.

Host replay/native xác nhận mode roundtrip có settling, fresh authorization và
reject old source không tự START. Probe test ban đầu chỉ chờ20ms sau one-wayCLOSE
(ngắn hơn STATUS40ms) gặp CENTRAL_REJECTED ởARM kế tiếp: cache chưa cóepoch mới.
Giữ log đó; không gọi đó là active-feedback root cause. Đây là transitional
not-ready/refusal, không tái hiện4 session đã AUTHORIZED và START ACCEPTED rồi chạy
0.86–2.63s. Test cuối dùng existing fixture stationary interval250ms sauCLOSE,
không thay deadline production hoặc thêm sleep vào runtime. RF5HMB radio hardware
không nằm trong cached C fixture; không thay hardware acceptance bằng host PASS.

QmhTLR là lỗi riêng: capture AudioError, VAD calibration noise_floor0.011104672,
required0.027761680 >rejection0.020;82/120 startup frames, warmup61, reacquisition1.
Không READY, không ARM/START. Không phải token, mode hayASR inference timeout.
Giữ VAD unchanged, không mở thêm microphone campaign.

## Hai correction host đã chứng minh

1. **UI báo Listening sai.** STOP ACK sauUNCERTAIN hoặc `/pause` trước đây in
   `STOP confirmed — Listening` dù owner vẫn BLOCKED/PAUSED. Nay event giữ flags
   blocked/paused/failed; console nói đúng latch, không tự clear. STOP ACK thật
   cũng hiển thị actual central HAND/VOICE/OFF vàIDLE nếu receipt có các trường đó.
   WRONG_MODE/request1 được nói rõ ARM refused/noSTART, thay generic START failure.
   Đây sửa operator feedback, không chữa active UDP silence.
2. **Recorder02 không có packet.** ABORT08:39:44.868733 do sudo noninteractive auth;
   stderr`sudo: interactive authentication is required`, actualexit1, zeroSTART,
   capture/Voice chưa mở. Helper đã `sudo -v` rồi `start_new_session=True`, mất
   terminal-session scope của sudo-rs credential (installed sudoers manual mô tả
   cache theo terminal session ID). Đã giữ cùng session và kiểm chính quyền sudo
   noninteractive shell trước run.once. PID/budget/filter/cleanup provenance giữ
   nguyên; nếu không đủ quyền vẫn BLOCKED. Chưa có actual recorder PASS mới.

## Sử dụng thực tế khi chuyển mode

Không cần restart app/Wi-Fi mỗi lần đổi mode:

1. Dừng thực tế, stationary; `/pause`, chờ STOP confirmed/PAUSED. Pending bị hủy.
2. Chọn HAND bằng gesture đã verified; giữ Voice paused khi dùng HAND.
3. Thả deadman, vềNeutral, dừng; chọnVOICE. Khi vẫnpaused, `/stop` để đọc ACK thật.
   Phải thấy `Central VOICE / IDLE`; nếu vẫnHAND, chưa `/resume`/confirm.
4. `/resume` chủ động, nói lệnh mới vàmanual confirm mới. Không dùng pending cũ.

Nếu UNCERTAIN: cắt VM, review; không mode-toggle để cố tự bỏBLOCKED. STOP confirmed
sau đó chỉ chứng minh STOP ACK, không cho phép tự restart. Worker startup failure
không được `/resume` để giả recover worker.

## Bước còn thiếu nhỏ nhất

Không sửa firmware/timeouts khi chưa xác định lỗi. Phiên capture03 đã sửa auth,
hash-pinned và mock; session02ABORT cùng inventory giữ nguyên. Một Forward→spoken
STOP có pcap/counters, không thêmdirection campaign, là dữ liệu tối thiểu còn thiếu
để phân biệt packet không tới interface, socket không nhận kịp, hay producer dừng.
Giữ VM rời trongsetup, bánh nâng/cố định/no rider/cutoff sẵn; dùng scope diagnostic
operator đã duyệt, không tự chạy hardware. Wi-Fi đãnốiSoftAP vàpowersaveOFF:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_feedback_once_20261220_03/run.sh
```

Chờ VERIFIED actualVOICE/STOPPED/IDLE và packet pair trongpcap, rồiREADY mới nốiVM
cutoffOFF→ON. MộtForward, một`/confirm ID`, thấyquay→nóiStopngay. Bất thường→cắt/rútVM
ngay, khôngretry. SauSTOP: cutoffOFF→rútVM→`/quit`→Enterclosingattestation. Cleanup
tựđộng, giữ exitcode/drop/provenance thật. Không đòi lặp8 movement smooth hoặcHAND.

## Verification

70 focused checks PASS:34cached-native C/PC (33existing +1three-roundtrip case),
25interactive owner checks,11launcher mocks (gồm recorder terminal-session case).
Native fixtures là bản lưu14/12, không build executable mới, không phải chứng minh
RF5 radio behavior trênboard. Failed development receipts giữ riêng, không rewrite.
Preparation03 file-only pins/syntax PASS, không cólive marker/pcap. Không hardware,
network/microphone/ASR execution, firmware/runtime control/deadline change, build,
flash/reset/readback/commit/push. Underlying Voice stability OPEN; Hand improvements
vẫn chờ, không suy ra nguyên nhânXSTOP hay tuyên bố powered reliability PASS.
