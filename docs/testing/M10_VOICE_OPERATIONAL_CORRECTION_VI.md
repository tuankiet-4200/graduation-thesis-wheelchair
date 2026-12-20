**DEPLOYED/full readback PASS; first trial stopped at idle UDP connectivity, before ACTIVE.**
[Current evidence review](M10_VOICE_OPERATIONAL_ABORT_REVIEW_VI.md).

**Operator deployment approved; one-command preparation/mock complete, not deployed by Codex.**
[Current runbook](M10_VOICE_OPERATIONAL_ONCE_RUNBOOK_VI.md). Historical NOT DEPLOYED build status below remains accurate until operator identity receipts exist.

# VOICE operational blocker — correction nhỏ có căn cứ, chưa hardware-verified

VOICE là chức năng bắt buộc. Giữ OPEN operational milestone và HOLD Hand Phases2–5;
không dùng các phiên thành công rời rạc để đóng ổn định. Tiếp tục trên develop
worktree/HEAD `ed3eb76ce13439e409159f44ce7ca308776bbfbb` cộng working changes được
hash-inventory trước task. Không reset/reflash/hardware execution/commit/push.

## Kết luận source/evidence

| Nhánh | Kết luận hiện có |
|---|---|
| Inactive HAND expiry | Chưa chứng minh là nguyên nhân ACTIVE. Mode transition invalidate HandRF; report thường bị lọc ngoàiHAND, nên source_valid không tự refresh trongVOICE. Actual app host check xác nhận invalidated inactive proof không expire/retire VOICE. Không thêm speculative mode filter để bỏSTOP |
| Hand STOP | HR_STOP thật vẫn đi toàn cục qua safe_stop; có thể do release/input/link safety củaHand. Không được blanket-ignore khiVOICE; không đủ evidence phân loại button/IMU origin trong caACTIVE |
| Bridge reset | **Defect xác nhận**: safe_stop gọi vbl_reset xóa binding/token/feedback/request route mà không dùng terminal-query path có sẵn. Central STOP có thể đúng nhưng PC chỉ nhận silence/STALE_SESSION |
| UART recovery | **Defect xác nhận trong reporting/lifecycle**: online=false khi recovery chưa proof đóng UDP socket và gọi reset lần nữa. Shared UART fault phải revoke/STOP nhưng không cần xóa đường trả actual terminal hoặc từ chối tiếp nhận STOP |
| STATUS TX | STM40ms; production gated bởi TXbusy/RESULTpriority, callbackclearbusy. Mẫu gần nhất completions tiến/max5ms và STATUSgap44ms. Không evidence stuck STM TX trong idle; ACTIVE-only timing/RESULT load chưa được physical đo |
| UDP send | vbl_reply consume slot trước sendto; EAGAIN/error tăng counter nhưng không retry. Có thể mấtreport/terminal; chưa có actualACTIVE send-error evidence, nên không sửa caching/retry mò |
| PC | Guard148ms/age300ms giữ; failed runs có validfeedback rồi gap, discard counters0. Không bằng chứng ASR4threads hoặc wrongsession filtering là nguyên nhân; không đổiPC runtime/ASR/deadline |

Giữ source authority, cross-sourceSTOP, MODE revoke, fault latch/K0, noautomatic
restart, Monitor/PI/encoders. UART physical/ESP-NOW/network cause chưa localize.
Các counter idle/reset+1 chỉ hỗ trợ event đã xảy ra; why có thể là cause cũ.

## Correction đã implement

Chỉ **3 firmware files Bridge** thay so với deployed diagnostic source:
`app_b_lite.c`, `voice_b_lite.c`, `voice_b_lite.h`.

1. `vbl_restrict()` revoke y như reset ngay: xóa active/token/source lease/binding,
   global STOP vẫn queue như cũ. Riêng active intent giữ **một terminal query**
   session0 tới central, dùng path `retire()` đang có. session0 chỉ đọc retained
   outcome, không thể KEEP-renew hoặc cấp quyền. Repeated STOP/recovery không xóa
   query/actualterminal đang chờ.
2. `central_available` tách central grant readiness khỏi UDP socket existence.
   UART recovery mềm vẫn STOP/discard/proof; chặn mớiARM/START/MODE khi unavailable,
   giữ socket cho restrictiveSTOP và actual terminal reply. Recovery proof mới
   chỉ mở lại admission, không tạobinding/ARM/START. Hardfault vẫn đóng socket.
3. Queue20ms/RESULT120ms, source300ms, publisher50ms, proof120/160/200ms,4s motion
   cap, PC148ms, token/epoch/protocols giữ nguyên. Không fakeSTOPPED/health, không
   thêm logger/task, retry hoặc timeout. UART silence/packetloss thực vẫn failclosed.

Đây sửa **mất báo cáo terminal**, không khẳng định đã loại bỏ nguyên nhân revoke
hoặc hết unexpectedBLOCKED. Nếu UART/radio thật đang lỗi, model vẫn dừng đúng;
chỉ khi nhận actual outcome mới có thể phân biệt REVOKED với mấtfeedback.
Không đổi mode-switch/globalSTOP semantics để lấy trạng thái “đẹp”.

## Regression và reproduction

`docs/testing/evidence/M10_VOICE_TERMINAL_FIX/software_20261221_01/`:

- Old deployed reset action tái hiện FAIL ở terminal-retention assertion; log giữ.
- **6 native cases normal +6 ASan/UBSan PASS**: actual central REVOKED, UARTunavailable
  rejects newARM, repeated restriction, STOPpriority, completeUARTloss/no fakeACK,
  uint32wrap. Actual STM UART/motion/PI/core +Bridge FSM, fake IO, không devices.
- **1 actual Bridge app-hook test normal +sanitizer PASS**: inactiveHand invalidation,
  realHandSTOP/globalSTOP, repeatedUART restriction, actual terminal-ready survives
  subsequent safety event. Protocol/schema/authority không thay.
- **34 C/PC regressions PASS ở hai cấu hình** (68executions: base và actualRF5/
  HandV2/HAND30s), `.so` mới compile namespace riêng; không gọi cached
  native execution là newlybuilt. Existing cached/historical binaries không xóa.
- **10 assembled diagnostic adapter tests PASS** +**3 proof-condition tests PASS**
  (bao gồm stale/missing/held/wrongpeer/wrongepoch/repeatedinput/EOF/wrap). Không
  realnetwork/mic/hardware trong tests. Host harness include error lần đầu được
  giữ trong native_target_build.log; final build/tests PASS.

## Serial/trace preparation correction

Lỗi cuối là arm ở304ms trướcBT_READY795ms khi mở console trùng freshboot.
Không reset/rearm tự động. Adapter cũ được chỉnh tối thiểu:

open cùng descriptor → chờ **hai actual companion released-Hand proofs post-open**
cùng epoch/Bridge peer, accepted/seq tiến, ACKmatch, freshRX<200ms/beacon<160ms,
sourceage≤40ms, HandVALID/command0/released, outputoff/faultfree → arm đúng một lần
→modeVOICEactualACK →giữ descriptor đến export. Nếu boot identity có trong log,
Hand packet phải match newBridgeboot. Dùng RAM companion có sẵn, không firmware
diagnostic mới. Bound30s, không tăng fixedsleep. Post-arm reset vẫn fatal.

MODE cố ý revokeepoch nên poweredidle baseline lấy sauACK; không so epoch ngang
MODE. Microphone4threads không đổi; manual confirm vẫn một dòng từoperator qua
parent input owner sau poweredgate. Nếu first event trướcACTIVE, giữrecord và dừng
không cốSTART. Raw startup/ABORT cũ giữ nguyên, không sửa thànhPASS.

## Build và rollback

Chỉ **một Bridge build PASS**, giữ diagnosticVPD ON/RF5/UARTwire3/UDPv2/SDKconfig
giống deployed candidate; config_delta `{}`. No C compiler warning; existing
ESP-IDF BT Kconfig visible-if warning giữ nguyên.

| Application | Bytes | SHA256 |
|---|---:|---|
| New Bridge, **NOT DEPLOYED** | 816864 | `2a6da1947010bd55e36ee4881136d89b676aec4f466d0e64e8e42b7592dec22c` |
| Current deployed Bridge rollback | 816624 | `ca8cc976be5391a90c12cce97727f6fbe83d97516ba904e9afbfb7ebc7f6cfe7` |

Candidate chỉ+240B. Static DRAM51672B/IRAM99946B không tăng theoidf_size; app_main
frame432B, newrestrict/availability32B, receive176B; actual HWM/WCET chưa đo, không
claim timingcertification. STM39084/SHA2bc85095…49dea, Handf463b1d8…5ee56, bootloader/
partition/NVS, ASR và mọi currentraw/deployment checkpoint giữ nguyên.

[Candidate manifest](evidence/M10_VOICE_TERMINAL_FIX/build_20261221_01/candidate_manifest.json)
chứa exact dirtysource map, buildoutputs/config và rollback. Archive4.55MB giữ
candidate+deployedrollback, test restore/SHA PASS; không xóaoriginal. New built
bootloader lưu như output nhưng **không chọn nạp**. RF4/RF5 historical artifacts
và failed deployment/readback/ABORT không bị sửa.

## Bước operator nhỏ nhất, chưa chạy

**Khuyến nghị:** review/duyệt correction rồi Bridge-only application deployment
ở38400 bằng sequence recovery đã thành công, fullwrite/readback; không STM/Hand
rebuild/reflash, không lặp idle. Cần approval phần cứng riêng; chưa tạo command
ghi chip trỏ vào candidate chưa review. Sau identity cập nhật, một secured
riderless raised-wheel Forward/manualconfirm→spokenSTOP, trace+8765pcap+STM RAM
với readiness đã sửa, cutoff ngay khi abnormal, khôngretry. Hệ thống chỉ có thể
được nhận là ổn định sau practicaloperator evidence tương ứng, không sau hostPASS.

Nếu cần **causal trace trước khi đổi Bridge**, đã prepare một session riêng dùng
**firmware diagnostic đang triển khai**, không dùng candidate chưa flash:
`voice_active_first_stop_20261221_02`. Không chạy nếu chưa duyệt một lượt mới.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/run_voice_active_first_stop.py --session docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_active_first_stop_20261221_02
```

Một terminal: VMoff/Handreleased →postopenproof/BT_ARM1/actualVOICEACK →pcap+micREADY
→operator VMconnect/idleverification →oneForward/manualconfirm→spokenSTOP ngay khi
quay →cutoff/rútVM/quit. First event frozen/checksum114words phân biệt inactiveRF
expiry, genuineHandSTOP, UARTrecovery và downstreamUDPgap. Đây **lựa chọn thay thế**
cho bước deploycandidate, không phải yêu cầu làm cả hai hoặc campaign mới.
Không dùng command này sau khi flashcandidate mà chưa cập nhật retainedidentity
pins; không trình bày currentca8cc976 như deployed2a6da194.

Sau rootcause correction và một controlled trial được review, demo ngắn cần
freshauthorization qua stationary HAND→VOICE→HAND→VOICE, F/B+spokenSTOP,L/Rcomplete.
Tái dùng accepted motion scopes, chỉ kiểm delta stability/transition, không bắt
đầu lại direction acceptance campaign hoặc statistical reliability study.

Roadmap: Voice operational blocker →approved Hand manualNeutral2click+hold3s/NVS,
4clickmode,Backward13°/Neutral12°,continuousF/B nofixed30s withallguards →practical
Hand/Voice →2VL53L0X →minimumsafety →ground/90°measurement →thesis/release.
Watchdog/CPUhang deferred limitation; M11mobile optional. Physicalobstacle chưa
deployed, currentSTM_OBSTACLE0; không claim operational obstacle protection.
