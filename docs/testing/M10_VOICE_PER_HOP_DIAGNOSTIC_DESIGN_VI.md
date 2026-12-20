**21December update:** instrumentation/build now completed after explicit approval; see [candidate review](M10_VOICE_PATH_DIAG_CANDIDATE_VI.md). Deployment and observation remain pending separate approval. The design below is retained as the earlier proposal, not current build status.

# Một phép đo từng chặng, VM-OFF, không START — thiết kế để review

**Chưa implementation/build/flash hoặc hardware execution.** Đây là đề xuất cụ thể
cho một lần đo, không runbook được phép thực thi ngay. Giữ working artifacts và
functional closeout; bổ sung observability không có nghĩa đã sửa feedback defect.

## Vì sao cần instrumentation

Các log PC hiện không phân biệt được STM ngừng TX, UART mất dữ liệu, Bridge không
emit, sendto backpressure hay host reception. Native replay cho nhiều failure
giống nhau. Operator không có thiết bị tap và không muốn tháo dây. RAM snapshot
hiện có thiếu TX-completion history, Bridge `send_errors`/retirement causes chưa
được export; lấy một snapshot sau lỗi không giải quyết gap150ms đã hồi phục.

Do đó đề xuất một instrumentation-only candidate cho **STM32 và Bridge**, Hand và
PC recognition giữ nguyên. Không đổi protocol/control fields, task priorities,
deadlines, source age, STOP, authorization, Monitor hoặc encoder policy. Không
IWDG/obstacle activation. Cần approval trước build/deployment theo yêu cầu user.

## Dữ liệu tối thiểu và vị trí hook

STM32: thêm một global RAM riêng, không đổi layout `g_icr_stm32`/UART frame49byte.

- Counter STATUS TX begin (chỉ HAL_OK), TX-complete đúng callback, RESULT begin /
  complete, HAL TX failure; lưu kind của TX đang chạy, không fake completion.
- Last STATUS session/beacon, last begin/complete tick, max STATUS gap, max busy
  duration, max main service gap; ghi UART error từ counter sẵn có.
- Hooks quanh existing HAL_UART_Transmit_IT và TxCpltCallback. Chỉ increment/store
  fixed integers; không printf, allocation, queue, busy-wait hay thêm IRQ mask.

Bridge: RAM counters tại UART read/parser, status_report, vbl eligibility/reset,
vudp_listener reply/send, RL API entry/return và loop boundary.

- RX bytes, valid STATUS/RESULT, parser/line errors, queue depth/high-water,
  last STATUS session/beacon và max valid STATUS gap.
- Feedback eligible/emitted, phase/mode/epoch, reset reason ghi **trước** khi reset
  xóa context: Hand STOP, mode, UART recovery, source expiry, STATUS mismatch,
  queue/deadline/hard fault. Counter không được thay thế hoặc chặn STOP/reset.
- sendto attempted /OK /error, errno ngay tại failure, max submit gap, last sent
  STATUS beacon; giữ latest slot/drop behavior nguyên trạng trong diagnostic.
- Loop gap, RF call duration, RF/API failure, callback/queue diagnostics sẵn có;
  đo stack high-water trong diagnostic với overhead được review, không sửa stack
  hoặc core assignment nếu chưa có bằng chứng.

Ưu tiên counter/maxima và một số ít last-incident record, static bounded memory;
không thêm logger real-time trong UART owner. Bản build review phải báo overhead,
RAM/stack và xác nhận main control path/guards giữ nguyên; hiện chưa có các kết quả đó.

## Observer không tạo authority

Đề xuất UDP sideband **8766**, kind `OBSERVATION_ONLY`, session/beacon lấy từ actual
STATUS vừa parse; peer đăng ký chỉ bật quan sát tối đa30s. Nó không gọi vbl ARM,
START, MODE, K0 hoặc refresh source cache. Gói không được dùng `B_LITE_DEVICE` hay
`CONTINUING` để PC có thể nhầm thành health. Codec control phải reject observer.

Tại cùng Bridge loop/UDP owner, mirror actual idle STATUS qua một latest diagnostic
slot40ms; dùng static output buffer, tối đa một observer packet/loop, không retry,
không restamp beacon. Giữ đường control8765 và UART/RF frame nguyên bytes. Payload
periodic nhỏ; full counter snapshot đọc lúc đầu/cuối bằng USB/SWD hiện có. STM RAM
read không halt/reset và không đọc peripheral DR hoặc ghi memory để clear fault.

Observer có packet sequence riêng, Bridge send-result counters và original central
beacon. Ghép bằng session/beacon/sequence, không trừ absolute clock giữa các board.
sendto OK chỉ chứng minh local enqueue, không phải radio delivery.

## Một lần đo30s, điều kiện và load

- VM rời suốt quá trình; Hand deadman released/Neutral, nguồn logic như hiện tại.
  Không microphone, không động tác directions, không mode change trong phép đo.
- Chỉ bắt đầu sau actual VOICE/IDLE và output-off; source identities của diagnostic
  candidate phải được operator deploy/verify trong scope được duyệt trước đó.
- PC ghi pcap cả8765/8766 và observer records. Powersave profile/runtime OFF.
- 10s đầu idle observation;10s tiếp theo gửi **tối đa200 STOP requests** theo slot
  50ms (mỗi request mới, không retransmit);10s cuối chỉ quan sát. STOP-only tạo
  RESULT20Hz tương tự UART response load của publisher, không cấp authority.
- Không catch-up burst; nếu một probe deadline lỗi hoặc observer gap tái hiện,
  ngừng phát probe, giữ thêm tối đa1s passive tail và lấy counters. Không retry.
  START/authorization/output delta phải0, không expected Monitor fault/F-01.
- Counter snapshots + bounded packet capture được thu và cleanup tự động bằng
  helper recorder đã sửa, không dựng thêm nhiều terminal/gate/campaign framework.

## Cách kết luận từng chặng

| Bằng chứng đồng thời | Boundary được hỗ trợ | Correction tiếp theo |
|---|---|---|
| Main còn chạy, STATUS begin/complete không tiến, busy duration tăng | STM producer/TX owner/ISR | Sửa đúng HAL/callback/owner; không giả TX-complete |
| STM TX-complete tiến, Bridge RX/STATUS thiếu | UART delivery/driver/parser | Phân loại RX bytes/error; sửa acquisition nếu được chứng minh |
| Bridge valid STATUS tiến, eligible/emission dừng | Bridge suppression/scheduling | Dùng phase/reset reason/loop gap để sửa đúng nhánh |
| Emission attempt tiến, send error/errno tăng | Bridge socket/driver enqueue | Sửa bounded latest-observation handling, giữ timestamp gốc |
| Send OK/sequence tiến, host pcap thiếu/gap | Sau local enqueue →host interface | Không đổ cho STM; điều tra đúng Wi-Fi/host boundary |
| Pcap đủ, reader/PC không nhận kịp | Host socket/processing | Sửa đúng reception/scheduling, không synthesize health |

Edge counts được ghép bằng beacon, không kết luận mất frame chỉ từ total lệch1 ở
đầu/cuối capture. Thí nghiệm idle không chứng minh ACTIVE-only FSM hoặc motor EMI
đã được kiểm; nếu không tái hiện, ghi limitation và review trước mọi bước khác,
không tự thêm powered runs. Không đề nghị lặp bốn hướng hoặc microphone test.

## Timing correction sau đo

Chưa chọn timeout mới. Nếu đo cho thấy150ms budget không phù hợp với valid delivery,
correction phải nêu ngân sách từng hop, reject age/token/epoch vẫn giữ, và bound
feedback-loss +lost STOP mới. Giữ source-loss460ms nominal (300+160), hoặc chứng minh
lại nếu thay source contract. Cached native tests hiện kiểm610ms và allowance20ms
cho feedback loss theo guard cũ; chúng không xác minh một timeout mới chưa có.
Không được gọi tăng timeout là fix khi forwarder đang drop/reset hoặc TX bị kẹt.
