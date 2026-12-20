**Next action superseded: operator approved a combined no-deployment continuation, not a separate idle campaign.**
[Current single-command runbook](M10_VOICE_OPERATIONAL_CONTINUATION_VI.md). Historical review/ABORT below retained.

# Bridge đã deployed; connectivity STOP timeout trước microphone

Review offline session `voice_operational_once_20261221_01`; giữ nguyên ABORT/FAIL.
104 artifact hashes/inventory PASS; mọi source pin khớp trước khi sửa host.
Bridge app816864 SHA `2a6da1947010bd55e36ee4881136d89b676aec4f466d0e64e8e42b7592dec22c`
**DEPLOYED / WRITE + FULL APPLICATION READBACK PASS**. Không rebuild/reflash/rollback.
Hand/STM32 không thay đổi. VM rời và zero START. Không có PC microphone process.

## Transaction và timeline

Mốc wall là UTC (giờ Việt Nam/Bangkok +7); monotonic cùng host. Không coi STM tick
và Bridge uptime là clock đã synchronize. Serial timestamp là thời điểm host đọc,
không phải bảo đảm thời điểm phát sinh event; log Bridge có uptime riêng.

| Mốc | Host monotonic s / evidence |
|---|---|
| Wi-Fi setup PASS | `setup/network.json` 19:54:48.990853, route wlo1/192.168.4.2, SoftAP38:3e:51:cb:11:dd, powersaveOFF; **trước serial-open** |
| Console mở | 24882.716747323; một descriptor57600→115200, DTR/RTSfalse/no explicit reset. Sau đó boot output/boot identity mới d6eca5f8c20cf602 |
| Fresh proof | post_open4/5, same epoch...1927, actual accepted/seq progressing; old pre-open proof không được dùng để arm |
| Arm TX / receipt | 24884.109250703 / 24884.119832117; `BT_ARM result=1 at=903`, một lần |
| VOICE MODE TX / receipt | 24884.132448427 / 24884.153446339; outcome10 selected4 state0 epoch160ed050bdaf1928 |
| Central admitted snapshot | 24884.332501208; tick6241708, VOICE/IDLE, inhibited, không quyền/output |
| Capture bắt đầu | 24884.332731550; tcpdump120s independent bound |
| **Transaction thất bại** | **UDP v2 STOP, sourceVOICE, request1, no token/active0**, gửi tới192.168.4.1:8765 lúc **19:54:50.917763 UTC**, **24884.396578067** |
| Deadline gốc | **150ms** → **24884.546578067**, wall tương ứng19:54:51.067763; error receipt19:54:51.068249 |
| Cleanup capture | INT request24884.547341049; close24884.587089493, khoảng254ms sau start, không phải hết120s |
| DHCP log sau open | host đọc24885.600832470, Bridge log uptime2873ms: cấp192.168.4.2 sau mode log uptime1425ms |
| Ending snapshot | 24886.719963926, central tick6244110; VOICE/IDLE/output-off, zero START |

Response phải echo đúng client session/request1/sourceVOICE, statusACK,
authoritySTOPPED, modeVOICE, stateIDLE, active0, token rỗng. Không nhận response
trong150ms. Stack được xác định từ source pin, không có Python traceback lưu riêng:
`base.run → Hardware.udp_stop → UDPClient.stop → DeviceSession.stop →
UDPClient._exchange → socket.recv timeout`. Đó là RPC STOP deadline; **không phải**
PC ACTIVE feedback guard148ms, ASR timeout2s hoặc trace-arm timeout.

`udp_stop` finally gọi `UDPClient.close()`: source gửi thêm **restrictive CLOSE**
(request2), không retry STOP/ARM/START. Receipt request_trace được save trước close,
vì vậy không chứa datagram CLOSE này; pcap cũng không giữ payload. Không có autoSTART.

## Snapshot và counter attribution

Tất cả retained snapshot: initialized1/profile2/faults0/icr_fault0,
output_inhibited1; authorized/STBY/CCR1/CCR2/PI_enabled_mask/drive_permit đều0,
starts/icr_starts0, generation0/start_ms0/stop_ms0.

- Trước open→post-open ready: UARTerrors23106→23154 (+48), soft154→155,
  resync399→400. Xuất hiện trong giai đoạn Bridge boot/requalification; không
  kéo dài sang cửa sổ UDP. Parser/overflow/hard không tăng. Không gán nguyên nhân
  điện hay firmware từ mỗi serial-open/boot output; repeated raw boot substrings
  không đủ chứng minh nhiều reset vật lý.
- Ready→VOICE snapshot: epoch...1927→...1928 qua MODE; soft155→156 trước UDP.
  MODE revoke giữ old Hand proof deadline: saved beacon6241522 +160 =6241682,
  đã hết tại snapshot6241708; saved RX6241557 +200 còn muộn hơn. `comm_hold=1`,
  `comm_saved_rx=1` phù hợp logic expiry sau revoke. Đây không phải new ACTIVE
  Voice loss; không có Voice lease/START. STOP vẫn được central xử lý độc lập
  selected source/proof theo source hiện hành.
- **VOICE snapshot→ending:** starts0, icr_starts0; icr_stops396→397 (+1),
  RESULTstarted/done1→2 (+1); STATUSattempt/started/done155104→155164 (+60).
  comm_soft156, resync400, UART23154, parse382, hard0, overflow0 đều **không đổi**.
  Epoch...1928 không đổi, mode4/state0/fault0. Các counter hỗ trợ central có xử lý
  một request STOP và trả thêm RESULT; không có timestamp/request-id RAM để chứng
  minh ACK lúc nào/đã tới PC. Không gọi counter này là confirmed UDP STOP.

## Earliest proven boundary và uncertainty

**Host sequencing defect xác nhận:** mạng được admit trước console-open, nhưng
Bridge boot lại sau đó. Launcher chỉ requalify RF/central, không requalify AP/DHCP/
IP path trước UDP deadline150ms. Actual MODE ACK đi UART không chứng minh UDP-ready.
Log DHCP sau đó phù hợp network reacquisition/cold neighbor path chưa hoàn tất.
Không có ARP/ICMP/DHCP packet capture hoặc host NM-state sau open để phân biệt chính
xác DHCP, ARP queue, first-packet latency hay UDP response loss.

**Capture defect xác nhận:** pcap chỉ24-byte header, zero decoded packet;
tcpdump báo **0 captured / 2 received by filter / 0 kernel dropped**. `-U` chỉ flush
packet sau khi libpcap chuyển lên userspace; không yêu cầu immediate kernel delivery.
INT sau khoảng214ms tính từ recorder start, chưa đủ để coi pcap trống là absence
of traffic. Hai packet filter có thể bao gồm STOP+CLOSE hoặc request/reply; payload
không còn nên không phân loại được. `capture_ok=true` cũ chỉ là format/closure verdict,
không chứng minh transaction coverage; giữ raw classification và exit124 nguyên vẹn.
Exit124 có provenance intentional INT trước deadline, không phải120s timeout.

Không có `BT_BEGIN/DATA/END` hay first_incident.json; không thể trích một first-stop
record không tồn tại. Ordinary idle V_STOP RPC không nhất thiết tạo generic ICR_STOP
queue mà trace exporter bắt; absence trace không chứng minh UDP không tới central.
Không có observer Bridge B/D banks trong lượt này: thiếu reset/retirement/send_error
counters, không báo chúng bằng0. Không có UART_RECOVERY/FAULT/post-arm reset log mới;
central counters sau mode cũng không hỗ trợ new UART interruption/HAND expiry.

**Latest terminal correction chưa được exercise ở scope chính:** chưa ARM/START,
không bound active intent; nhánh restrict→session0 terminal query của active lease
không chạy. Idle STOP routing vẫn là nhánh trước availability gate, tương tự bản
trước. Không evidence cho regression mới; cũng chưa chứng minh delivery/reporting
correction có hiệu quả ACTIVE. Không đồng nhất lỗi RPC150ms này với feedback148ms
của các lượt powered trước.

## Sửa host nhỏ, không sửa firmware/runtime

- `run_voice_active_first_stop.py`: chuyển network admission sau progressing
  post-open proof; nếu thấy boot thì không reuse network PASS cũ, activate lại
  profile bằng helper có sẵn (bound30s). Một ping -c1/-W1 chứng minh IP/neighbor path
  trước trace arm/UDP; không gửi mode/movement, không retry control RPC.
- `run_voice_feedback_once.py`: thêm supported tcpdump `--immediate-mode`;
  máy có tcpdump4.99.6/libpcap1.10.6 hỗ trợ. Giữ filter/120s/budget/ownership/INT.
- Timeout STOP150ms, feedback148ms, mọi control/deadman/Monitor deadline và ASR
  không thay đổi. Old pins/ABORT không được cập nhật để chạy lại session đã consumed.
- 4 retained-fixture/network/capture tests PASS; 10 adapter +4 exact combined mocks
  PASS; thêm4 verification-only +11 recorder/supervisor regression mocks PASS =33 tests. Mock rehash chỉ trong temp
  copies, không thay source pin/evidence của actual session. Một test-collection
  import ban đầu kéo nhầm suite cũ với immutable old pins; đã giới hạn import module,
  không nới real pin checking. Không chạy lại broad hardware campaign.

## Next step ngắn nhất — cần approval riêng, không chạy lúc review

Đã chuẩn bị `voice_idle_stop_verify_20261221_01`, file/API check và mock PASS.
VM rời suốt lượt, không serial open/reset, flash/readback, trace arm, mode switch,
ARM/START, microphone hay powered operation. Dùng full readback PASS đã giữ của
Bridge mới và STM32. Kết nối SoftAP/powersaveOFF và một ping; fresh RAM snapshot
phải thực sự VOICE/IDLE/output-off; sai mode thì ABORT, không tự đổi mode.
Capture immediate → một STOP150ms (+restrictive CLOSE disposal), exact STOPPED ACK
và packet correlation; fresh after-snapshot/noSTART/output-off; automatic cleanup.
Chỉ Enter ban đầu, không thao tác glove. Không retry khi timeout/ABORT.

**Chỉ chạy sau phê duyệt hardware verification riêng:**

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/verify_voice_idle_stop_once.py
```

PASS này chỉ đóng connectivity admission/packet evidence, không đóng ACTIVE feedback.
Không chạy lại combined deployment launcher, không rollback. Sau review quyết định
lượt powered đã duyệt cần tiếp tục thế nào; không tự START VM-OFF hay lặp microphone.
