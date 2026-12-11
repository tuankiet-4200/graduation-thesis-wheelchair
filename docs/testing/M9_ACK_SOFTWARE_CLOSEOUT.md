# M9 — ACK eligibility / commit software closeout

11/12/2026. **Diagnostic D1: IMPLEMENTED / HOST TESTED / BUILT. NOT FLASHED.**
Chưa xác nhận nguyên nhân vật lý của lần ACK V5 thất bại; không có functional
correction hoặc thay đổi authorization policy trong phase này.

## A. ACK flow thực tế

```text
PE4 LOW ổn định20ms → M9 main-loop nhận pressed → gửi LEVEL true
→ App/GL từ chối nếu context/init/pending/prepared không phù hợp
→ sf_ack_input: tick + begin_batch + phát hiện rising edge
→ eligibility → ack_pending → fresh clean-cut prepare → atomic validate/publish
→ WAIT_NEUTRAL + epoch mới, xóa old neutral/source/ARM
→ neutral PROBE mới đủ điều kiện → WAIT_ARM / ARM_GATE
```

M9 delivered2 trong hardware chỉ xác nhận LEVEL true/false đến API, không chứng
minh rising edge được M2 chấp nhận. Cạnh không đủ điều kiện bị tiêu thụ, không
giữ nút để ACK tự diễn ra khi điều kiện tốt hơn.

Tại cạnh M2 cần: FAULT_LATCHED,active_faults0,epoch nonzero,transport_ok,
committed neutral có trước batch,neutral age<80ms,ack_basis_valid,basis age<80ms,
không batch_restricted. GUARD reason15 có thể còn trong latch dù active faults0;
không cần bypass GUARD. Demo health phải đã đạt session/HELLO/clean-cut và giữ
backend inhibit. STOP/session/fault/recovery có thể hủy candidate sau cạnh.

Ở prepare kiểm lại guards/freshness; trial recovery rotate epoch,không dùng
neutral/ARM cũ để chạy. Atomic budget bảo vệ tuổi basis đến commit. Retry không
gia hạn80ms; candidate hết hạn không thể tự hồi phục ở batch sau.

## B. Root cause và mức độ khoanh vùng

V5 evidence203 samples/500ms không có exact debounced edge hoặc reject reason.
First HELD sample176ms **không phải basis tại chính cạnh**. Không phân biệt được
early rejection, API refusal, candidate expiry hoặc cancellation trước publish.
Không có UART recovery/TIMEBASE/backlog mới để quy episode này cho D2/RX32/WB.

Focused source/host review chưa phát hiện basis propagation sai: live basis chỉ
cập nhật sau qualified commit; snapshot basis đầu batch và rechecks đúng policy
đã duyệt. Vì chưa đủ căn cứ sửa functional logic, D1 chỉ thêm diagnostic để lần
hardware sau phân biệt các nhánh. Không tuyên bố đã giải quyết blocker trên MCU.

## C. Vì sao staged REPORT liên tục nhưng basis176ms vẫn có thể xảy ra

| Mốc | Ý nghĩa |
|---|---|
| `reports_staged` | Wire/ingress/token/timestamp check đạt lúc nhận; ứng viên chưa cấp quyền |
| Speculative ordinary/consume | Xét trên TRIAL lúc prepare, có thể không còn token hợp lệ hoặc không đạt policy |
| Atomic commit | Kích hoạt bank mới sau cut/clock/revision/deadline checks; mới cập nhật live neutral |

`commands.neutral_at = grant.issued_at`, không phải UART arrival, Hand sample,
staged time hoặc commit time. `begin_batch()` chụp `ack_basis_at` từ live neutral
trước batch, để neutral và ACK trong cùng batch không ghép thành recovery.
Candidate stale/discard/commit retry có thể làm counter staged tăng mà live basis
chưa refresh. `reports_rejected` không đếm mọi speculative consume/policy/commit
failure, nên delta rejected0 không chứng minh tất cả staged REPORT đã commit.

Threshold là **GE_TTL_MS80**, có từ Git `b68241f`,12/11, cùng GE_SLOTS4/period20ms;
M3.3C tiếp tục bảo vệ freshness đến atomic publish. Đây là approved engineering
authorization lifetime, không được suy là80ms stopping-distance proof hoặc thời
gian phản ứng người dùng. Khi neutral liên tục được commit, basis liên tục mới;
người dùng không phải canh80ms sau một tín hiệu. Effective margin vẫn bị giảm bởi
pipeline latency tính từ issued_at. Không đổi anchor sang commit-now để che stale.

## D. Code thực tế — diagnostic opt-in

`SF_ACK_DIAGNOSTICS=1` chỉ trong M9_Comm_Physical; mặc định0 cho23 profiles cũ.
Tag mới `M9_ACK_EDGE_DIAGNOSTIC_VM_OFF_D1`, không gọi đây là V5 đã sửa chức năng.

- `safety_fsm.h/.c`: global `g_sf_ack_diag`,552bytes, không tăng `safety_fsm_t`
  (vẫn2056bytes). Ghi first M2 edge/reject mask,first prepare/retry/terminal/API
  refusal,stage-vs-committed neutral counters và anchors. First snapshots frozen,
  valid-last; không ring/unbounded processing hoặc command interface.
- `M9Input/Src/m9_local_ack.c`: timestamp cạnh **debounced** K0 và count physical
  edges, vẫn main-only20ms/NEED_RELEASE; không timestamp giả cho Safety.
- `grant_link.c`: ghi API refusal pending/prepared; business return không đổi.
- `rx_commit.c`: ghi reason/gate/M2 check **ngoài atomic lock** khi retry.
- `stm32_runtime.c`, `runtime_profile.h`, `.cproject`: tag/isolated flag/guard.
- `tests/ack_diagnostic/{test_core.c,test_runtime.c,Makefile}`,
  `tests/demo_runtime/check_profile.py`, `tools/verify_m9_ack.py`: tests/build/proof.

Không sửa Runtime Foundation, main-loop, UART transport/IRQ/HAL adapter, Grant
Engine/Command Manager, Hand/Bridge hoặc PI/startup. Không sửa RX32,safe-points,
Safety4/max5ms,backlog10ms,TTL80ms hoặc fault/STOP/epoch conditions.

## E. Host reproduction và regression

**6 related suites PASS normal + ASan/UBSan:** ACK diagnostic,physical_input,
grant_link,rx_commit,control,demo_runtime. New suite:9 M2 cases +27 Runtime cases,
mỗi case diagnostic ON/OFF và normal/sanitized =144 runs. Thêm30 existing Demo/
physical/timing/RX scenarios với diagnostic ON normal/san =60 runs.

| Host case | Kết quả |
|---|---|
| Fresh committed neutral + edge |Recovery commit,WAIT_NEUTRAL,new epoch,no ARM|
| Fresh neutral staged,old live/basis176ms |Reject mask160 (NEUTRAL_STALE+BASIS_STALE); later commit không replay held ACK|
| Same-batch/active fault |Reject đúng guard|
| STOP/session change sau eligible edge |Cancel reason riêng,giữ safe|
| Pending-SysTick atomic retry rồi giải phóng sớm |Candidate commit trong freshness budget|
| Retry/prepare kéo dài quá basis80ms |Candidate không recovery,FAULT giữ nguyên|
| GL pending/prepared API refusal |Có API reason,không tạo M2 edge giả|
|20 offsets của physical press trong Grant20ms |20/20 reaches WAIT_ARM trong mỗi ON/OFF normal/san model,no auto ARM|
| Snapshot freeze |Subsequent edges không ghi đè first proof|

Các clock/IRQ/race injections là **host synthetic**, không xác định SysTick hay
closure retry là root cause MCU V5. Genuine TIMEBASE và sustained RX_BACKLOG,
STOP priority,sessions,held boot,active fault,no-auto-resume regressions vẫn PASS.
Không build lại23 historical profiles hoặc suy WCET từ host.

## F. Safety và bounded execution

Diagnostics không được đọc để quyết định ACK/Safety. Không queue ACK mới, không
gia hạn pending ACK, không đổi token/epoch,không auto ACK/ARM/resume. Các snapshot
là fixed-size copies/counters ở main; không UART logging/heap/new wait loop.
Không thêm copy/hook vào `sf_commit_validate`/`sf_commit_publish` atomic gate.

[ARM instruction proof](evidence/M9_ACK/software_20261211_01/codecheck.json):32
feature-OFF Safety text sections giống V5; hai atomic functions giống V5 kể cả
ON (unlinked instruction sections, không phải proof linked addresses/timing).
23 historical XML blocks giữ nguyên. Các source timing/RX/HAL/Grant được hash
so với V5 và không đổi. D1 adds1372 flash bytes/BSS576bytes; global diagnostic552
bytes và private tracking bookkeeping,không nhân đôi FSM.

Instrumentation có CPU/stack/bus overhead; chưa đo trên MCU, vẫn có thể tác động
timing quan sát. DWT/startup framing limitations và D2 giữ OPEN.

## G. Build và firmware identities

One selective M9_Comm_Physical build, CubeIDE2.2.0/ARM GCC14.3.rel1/HAL1.8.5,
39 C compile commands, **0 errors/0 warnings**. Text/data/bss32352/16/10200 bytes.
Flags: Demo1/localACK1/RX32/checkpoints1/**SF_ACK_DIAGNOSTICS1**, `-Os`;
UART_PROFILE/UART_DIAGNOSTIC_MODE/PREFAULT_TRACE/RX_BACKLOG_TRACE0. No WB engine.
Target `STM32F407xx`,DEBUG/USE_HAL_DRIVER,Cortex-M4/Thumb,fpv4-sp-d16/hard-float;
full compile commands lưu ở evidence. Existing MCU/pin/clock/IRQ setup giữ nguyên.

Directory `firmware/stm32_controller/build/m9_ack/software_ack_diag_d1/`, stem
`STM32_GPIO_Register_M9_Comm_Physical`:

| File | Bytes | SHA256 |
|---|---:|---|
| ELF |1381612|`9d5f011c3db74e34ed1aed569d43d83a889a032f79d4639bc8d2e4906250bbd7`|
| BIN |32368|`a3b807106ecc80873383c4e9fa405b696b3d287d391dbb4545adcf28a40da161`|
| map |398409|`6d39b0c20fb32563164fe050cdc70e0a47a353eb5b8ad8272c672e398651f3f2`|

**NOT FLASHED.** V5 ELF/BIN/map và toàn bộ historical artifacts không ghi đè.

## H. Evidence và Git

[Evidence README](evidence/M9_ACK/software_20261211_01/README.md),
[verification](evidence/M9_ACK/software_20261211_01/verification.json),
[before/after](evidence/M9_ACK/software_20261211_01/before_after.json).
209 source/test/tool inputs snapshot/hash,compile flags/symbols/layouts,
raw tests/build,host vectors,baseline copies,ARM proof và old archive verification
lưu riêng. **2032 protected artifacts/config hashes,23 historical profiles PASS**;
original/V2–V5/UART/functional/retest archives nguyên trạng.

Branch `feature/demo-runtime`,HEAD `9cb448cf9207a9c22be73265051849882dacc8c2`,index
trống.9 existing inputs đổi từ V5 +4 new input files; giữ các implementation
changes có trước,không nhận chúng là thay đổi mới. Không stage/commit/push.
Không board/serial/ST-LINK/reset/flash hoặc operator physical request trong task.

## I. Hardware retest plan riêng — chưa thực hiện

Sau review/authorization riêng: VM physically disconnected,backend inhibited;
giữ đúng Hand/Bridge images. Flash/readback **đúng D1 ELF/BIN mục G**, không dùng
lại V5 BIN hoặc V5 addresses. D1 `g_sf_ack_diag` hiện tại0x20001fc0,size552;
derive lại từ ELF/nm/GDB trước khi đọc. `g_m9_rx_diag` vẫn dùng V5 timing schema.

Mở console một lần,ổn định calibration/Neutral/released buttons/link,baseline
delta UART counters. Không bắt canh80ms hoặc đổi guard để cho phép ACK. Kiểm
`g_sf_ack_diag.version==1`,first snapshots.valid0 trước cạnh đầu tiên. Một nhấn–
thả K0 duy nhất; lưu debounced physical_press_ms,M2 edge.at_ms và cả5 snapshots,
counters,app/phase/epoch,UART/RX/timing. Đọc frozen snapshot khi valid1 và kiểm
lại valid; live counters không atomic. Không halt/reset để lấy log hoặc ghi RAM.

Decode theo edge/candidate context (reason numeric namespaces khác nhau):

- `physical_presses1`, `edge.valid0`, `api_reject.valid1`: API không giao M2;
  reason7/8 tương ứng pending/prepared.
- `edge.reason!=0`, `candidates0`: immediate eligibility rejection. reason là
  bitmask SFA_* trong header; terminal.event5 đóng attempt với cùng mask,
  **không gọi đó là candidate đã được nhận rồi cancel**.
- `edge.reason0`, `candidates1`: xem prepare.detail0(selected),prepare.reason,
  retry.reason(RC_*),detail0(UT gate)/detail1(SF check),retry_reason_counts.
- terminal.event4: recovery committed; phải thấy WAIT_NEUTRAL/new epoch/unarmed.
  event5 sau eligible edge: reason STOP1/FAULT2/SESSION3/RESET4/DISCARD5/
  NO_RECOVERY_PUBLISH6/RESTRICTED_TRANSITION9;detail0 là reject-mask tại cancel.

Nếu edge hợp lệ nhưng recovery không commit,thu snapshot rồi dừng. Nếu reject
vìstale,đối chiếu stage/commit neutral anchors và cut/gate history; không nhấn
lặp để vượt guard. Chỉ sau recovery đúng mới một neutral cycle mới→ARM_GATE;
task này không thực hiện bất kỳ hardware step nào. Không powered integration.

## J. Đúng một bước tiếp theo

Hardware diagnostic D1 riêng,VM-OFF,một cạnh K0 với frozen eligibility/lifecycle
snapshots để xác định nhánh thật của blocker. Dừng software phase tại đây;
MOTOR-STARTUP-01,D2,startup framing,DWT và ACK hardware blocker vẫn OPEN.
