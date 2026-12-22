# Non-HT thử nghiệm: ARM bị chặn bởi Bridge binding sau restart

Review offline22/12/2026. Giữ nguyên `voice_vmoff_no_ht_20261222_01/` và ABORT
ở cả root/measurement. Không có hardware command, reset/retry, rebuild/flash,
deadline hoặc runtime correction trong review này. VM tiếp tục rời.

[Analysis](evidence/M10_HAND_FINAL/voice_no_ht_abort_review_20261222_01/analysis.json),
[raw packet timeline](evidence/M10_HAND_FINAL/voice_no_ht_abort_review_20261222_01/packet_timeline.json),
[ARM reply lấy lại từ pcap](evidence/M10_HAND_FINAL/voice_no_ht_abort_review_20261222_01/recovered_ARM_reply.json).
49entries của root inventory và31entries nested measurement rehash/size PASS,
không có file gốc thêm/mất. Tổng50file vật lý gồm root inventory, không cộng hai
inventory thành80file riêng vì measurement đã nằm trong root inventory.

## 1. Điểm dừng thực tế

ARMrequest1, session `93da728c2be64ef0a9a6d0b7348d353c`:

- Pcap send **2026-12-21 19:29:49.578776 UTC**, reply **19:29:49.598201**:
  kernel RTT19,425ms; app RTT19,818ms, trong RPC150ms. Đây là known refusal,
  **không timeout, không ACTIVE feedback silence**.
- Actual reply: `REJECT / REJECTED / CENTRAL_REJECTED / VOICE / IDLE`, active0,
  tokenempty, epoch `e4204157869925a3`, central report11267377.
- `control.json ARM=null` do `_exchange` raise ngay khi REJECT; nguyên payload
  vẫn có trong pcap. Không sửa file cũ để điền lại ARM. Recovered reply lưu riêng.
- Sau đó đúng một UDP STOPrequest2: send19:29:49.598708, ACK19:29:49.738080,
  kernel139,372ms/app139,679ms; actual STOPPED/VOICE/IDLE, active0/tokenempty,
  same epoch/report11267396. Không START/KEEP/MODE/CLOSE qua UDP.
- Snapshot cuối starts/icr_starts vẫn17, authorized/STBY/CCR/PI/drive0,
  output_inhibited1, faults/icr_fault0. Không microphone/motor power/step4 HAND.

## 2. Predicate chặn ARM và mức độ chứng cứ

Central VOICE được chứng minh thật: companion selected4 trước/sau restart,
VPD mode4 trước/sau capture và cả6observer mode4. **Không quy lỗi Triple Click.**
Nhưng selected mode và fresh Bridge authority binding là hai điều kiện khác nhau.

Trong [icr_lite.c](../../firmware/common/icr/icr_lite.c), VOICE OPEN/ARM cần:

```c
(!r->bridge || p->bridge == r->bridge)
```

Tái dựng bằng raw đã lưu và các write-site của deployed source:

1. Lượt baseline trước đó ARM AUTHORIZED ở tick7940542, token prefix
   `2e8a39ec43492535`. Source tạo token bằng Bridge ID +connection ID; ARM được
   central chấp nhận cập nhật `r.bridge` thành identity này. Initial companion
   của lượt mới vẫn có last-Hand packet bridge `2e8a39ec43492535`.
2. Bridge-only restart sinh boot ID mới **`c8631ce59b1f76ab`**, thấy trong
   post_restart companion last-Hand packet. Đây là boot identity, không phải MAC
   của board; MAC vật lý không đổi. app khởi tạo bridge/voice từ cùng boot ID.
3. Central accepted counter **93441**, runtime sequence **59**, last accepted
   RX tick7940542 vẫn nguyên; epoch **`e4204157869925a3`** không đổi từ baseline
   ending qua initial/post_restart/before/after. Không có accepted HAND/VOICE
   request hoặc MODE rebind hợp lệ sau restart được thể hiện trong chuỗi này.
4. Các write-site r.bridge chỉ gồm accepted source hoặc actual MODE. Actual MODE
   hợp lệ luôn revoke/increment epoch; không có epoch change. Packet HAND mới có
   received_at11233928 nhưng không accepted khi selectedVOICE, nên last packet
   mới **không** có nghĩa central binding đã đổi.
5. QUERY reconciliation dùng restrictive STOP để đọc actual mode; STOP có thể
   trả VOICE/IDLE và cập nhật mode cache của Bridge, nhưng **không rebind r.bridge**.
   Vì vậy BOOT identity mới vẫn khác bound identity cũ ở guard trên khi ARM đến.

Đây là nguyên nhân có căn cứ từ protocol/source và retained state chain: launcher
đã coi actual VOICE/output-off sau Bridge restart là đủ ARM-readiness, chưa phân
biệt mode-state với current Bridge binding. Operator đã làm đúng bước mode; không
phải lỗi pronunciation, microphone, sai click hoặc chứng cứ HT gây ARM reject.
Guard là protection hợp lệ, không được bỏ hoặc nới để cho test PASS.

**Giới hạn:** wire chỉ có generic `CENTRAL_REJECTED`, không có per-predicate subcode.
Không có direct runtime r.bridge dump hoặc raw UART OPEN packet trong dataset.
Identity mismatch ở trên được tái dựng từ các write-site/counter/epoch invariants,
không giả là một field/subcode đã đo trực tiếp. Các state snapshots không phải
continuous instruction trace; không tự tuyên bố đã quan sát mọi predicate cùng tick.

Một **cached native HOST fixture** đã rehash theo archive manifest và chạy offline,
không compile mới, không board/sockets. Source của authority/Voice adapter khớp
current candidate. Kết quả: Bridge fixture đổi33→34; STOP vẫn trả VOICE nhưng ARM
REJECTED/CENTRAL_REJECTED; một actual MODE trong phép so sánh host bind identity
mới thì ARM AUTHORIZED. Toàn bộ characterization zeroSTART/output.
[Receipt](evidence/M10_HAND_FINAL/voice_no_ht_abort_review_20261222_01/cached_binding_result.json).
Đây là source characterization, không phải một hardware retry/reset hoặc phép
thử target mới. Không gửi MODE/reset thực tế trong review này.

## 3. Host đã hoàn nguyên gì?

**Temporary override restored PASS:** cùng service owner `:1.11` và network object,
restore target0, readback disable_ht0, fresh reassociation complete, actual exit0.
Wireless profile trước/sau byte-identical, profile powersave vẫn `disable`.

Runtime trước lượt là **Power save: on** (khi host còn nối FPT Telecom). Trong
measurement nó thực sự OFF, đã có preflight PASS và non-HT kernel proof hai lần.
Cleanup cố ý đặt lại **ON**, get-check xác nhận ON, đúng original receipt.
Không được báo runtime hiện vẫn OFF hoặc chạy VOICE dựa trên preflight cũ.
Không có post-restore SignalPoll nên chỉ xác nhận override/default đã restored,
không gọi on-air HT renegotiation sau cleanup là đã instrumented PASS. Không có
receipt chuyển lại Home Wi-Fi; association cleanup vẫn dùng network object SoftAP.

## 4. Salvage timing, không suy hiệu quả từ capture ngắn

Recorder giữ actual exit124, owned-PID intentionalINT trước deadline, pcap complete,
zero kernel drops. Root/measurement ABORT vẫn đúng vì ARM bị từ chối.
Observation elapsed **0,703s**; chỉ6live STATUS q1..q6, host span221,613ms. Trong
39packets có đủ ARM/STOP và14page replies B/D; observer6sent/6received, không reorder.

| Pair | Host gap(ms) | Bridge gap(ms) | UART RX gap(ms) |
|---|---:|---:|---:|
| q1→q2 |34,531|38|40|
| q2→q3 |40,852|40|39|
| q3→q4 |**144,994**|40|41|
| q4→q5 |0,482|39|39|
| q5→q6 |0,754|40|40|

q3 timestamp19:29:49.593551 →q4 19:29:49.738545 UTC: differential delay tăng
**104,994ms** so Bridge clock interval. q4..q6 tạo trải79ms ở Bridge nhưng đến host
trong1,236ms. Đây vẫn là batching/delay trên đoạn Bridge software→host ingress
**khi kernel đã xác nhận non-HT**, dù các gói không có timestamp hoàn toàn giống
nhau như một số cụm baseline. Không dùng “same timestamp count0” để nói hết batching.

Descriptive max144,994ms, median34,531ms, order-statisticP95(5intervals)40,852ms,
gaps≥148ms0. **Không đủ để so cải thiện** với full baseline295packets/~12s:
max215,349/P95143,604ms/10gaps≥148. Ngay baseline nếu cũng chỉ lấy6packet đầu thì
max chỉ95,294ms; lựa chọn cửa sổ làm thay đổi kết quả mạnh. Không tính rate/minute
hoặc kết luận hiệu quả mitigation từ0,222s này. ARM rejected19ms cũng không tương
đương ARM AUTHORIZED36ms của baseline về xử lý central.

STM STATUSdone+13/RESULT+2/HALerror+0; Bridge STATUSrx+5/RESULTrx+2, no new line/
parse/UDP error. Counter windows không đồng bộ, không lấy13−5 thành8UART losses.
Loop max11ms, STATUSrx max42ms, RF callmax2ms; RF callbacks+5/send_errors+0.
Context resets+3 là rejected-result cleanup +UDP STOP +STOP-result cleanup,
không MCU reboot hoặc ACTIVE revocation mới.

## 5. Setup UART và scope còn thiếu

Trong restart/setup interval: STM uart_errors+48, parse_errors+1,
parse_reason2=`ICR_PARSE_LENGTH` tại tick11225749. Không có exact EN edge/rawUART
để gán từng lỗi; giữ như actual setup observation, không xóa hay gọi UART sạch
toàn bộ. Counter này đã tăng trước capture, không tăng thêm trong capture;
fault0 vẫn giữ. Không có căn cứ coi chúng là nguyên nhân thay cho binding guard.

Step4 chưa chạy nên **HAND released-proof functional check chưa hoàn tất**. Năm
RF callback và absence of send error không thay thế proof đó. Không có ACTIVE,
KEEP/powered/ASR result trong lượt này.

## Quyết định

Giữ ABORT/INCOMPLETE, ghi riêng non-HT association PASS và host-restoration PASS;
latency mitigation comparison **INCONCLUSIVE**, batching vẫn quan sát được.
Không thêm hardware run, reset/retry, build/flash, timeout hoặc authority patch.
Một chỉnh sửa launcher về sau phải phân biệt mode-readiness với fresh binding qua
ordinary operator-authorized arbitration; không tự bỏ guard hoặc tự ARM retry.
Không chuẩn bị/thực hiện continuation trong task review này. Giữ VM OFF và review
kết quả này trước bất kỳ quyết định powered hoặc sửa firmware nào.
