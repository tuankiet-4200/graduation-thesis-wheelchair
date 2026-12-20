**21December execution update:** this session ABORTed before capture at post-open boot/BT_ARM rejection. Do not rerun/rearm/reset. See [focused failure review](M10_VOICE_ACTIVE_ARM_FAILURE_REVIEW_VI.md). Earlier operator command below is retained as historical.

# Một ACTIVE diagnostic — first Bridge stop, đã được operator duyệt

Session `voice_active_first_stop_20261221_01`. Codex chỉ chuẩn bị/check/mock, chưa
thực thi hardware. Hai firmware diagnostic đã full identity PASS được giữ nguyên;
Hand và Voice ASR4threads/2s không sửa, không firmware build/flash/reset/readback.
Observer8766 đã dùng không được tái đăng ký; lượt này chỉ first-stop trace +8765
pcap +STM RAM. Không lặp idle/direction/TripleClick/Hand acceptance tests.

## Source-specific authority và global safety

| Event | Semantics phải giữ |
|---|---|
| HAND proof expiry khi HAND có authority | Invalidate/STOP/release+Neutral/fresh authorization; không tự restart |
| Inactive HAND proof trong VOICE | Không phải heartbeat của VOICE. Source hiện invalidate Hand RF khi đổi mode và lọc report HAND thường ngoài HAND; không được cấp/renew Hand authority ngầm |
| Actual HR_STOP từ Hand | Restrictive cross-source STOP, vẫn ưu tiên toàn cục; không blanket-ignore chỉ vì modeVOICE. Wire STOP không đủ phân biệt button/IMU cause nên không tự suy nguồn ý định |
| UART recovery/integrity/shared transport failure | STOP/discard/revoke theo policy hiện có; không cho VOICE bỏ qua hỏng shared UART |
| MODE transition | Actual central ACK +epoch revoke, cache invalidation; không giữ pending/old authority để auto movement |
| VOICE START/KEEP | Manual confirmation, current central grant/token/epoch, source300ms/publisher50ms và existing proof120/160/200ms |

`hr_bridge_expire()` gọi trước xử lý RF; về thiết kế source_valid phải false khi
HAND inactive. Trace reason1/detail3 với voice_mode4/phaseACTIVE4 và fresh Voice
proof là evidence cần xem để quyết định owner-specific correction; không kết luận
chỉ từ counter reset hoặc historical why. Genuine HandSTOP reason6 và UART reason5/
parser2/3 có semantics khác và không được bỏ bảo vệ để testPASS.

Nếu trace xác nhận lỗi non-owner HAND expiry, đề xuất nhỏ nhất là invalidate đúng
Hand proof và chỉ retire movement owner theo đúng policy; không renew stale proof,
bỏ HandSTOP hoặc thay timeout. Nếu UART thật lỗi, giữ globalSTOP và sửa đúng cause.
Nếu retirement không được báo terminal, xem đường bounded terminal-query đã có,
không fake STOPPED/health. **Chưa sửa nhánh nào trước evidence ACTIVE.**

## Một terminal — một command

1. **VM rời hoàn toàn, cutoffOFF**, prototype cố định, bánh nâng, không người.
   Cutoff trong tầm tay. Để Hand yên trên bàn, deadman nhả; không thao tác glove.
   Đóng Voice/serial/SWD debugger cũ. Giữ USB/SWD/wiring hiện có, không thêm nguồn.
   Bắt đầu từ current HAND/released READY như snapshot vừa review.
2. Chạy user thường:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/run_voice_active_first_stop.py
```

Enter xác nhận điều kiện ban đầu; sudo password nếu hỏi. Launcher kiểm retained
identities **từ files**, USB/ST-Link ownership, nguồn/mode actual qua RAM; không
đọc flash. Nếu Wi-Fi đã đúng SoftAP và powersaveOFF thì giữ kết nối, không reconnect
thừa; nếu chưa thì dùng setup đã có và verify profile/runtime OFF.

Bridge console mở đúng một descriptor, init57600→115200 đã dùng, DTR/RTSfalse,
HUPCLoff, không flush/reopen/reset. Giữ cả raw backlog/partial line, không chạy
strict console admission campaign cũ. Gửi đúng một `trace arm` (diagnostic only,
không ARM movement), phải BT_ARM1; sau đó một `mode voice`, phải actual central
MODE_RESULT outcome10/selected4/state0. Bridge uptime rollback so với captured
observation hoặc reset sau arm thì dừng, không tái arm/reset để thử lại.

Sau MODE ACK lấy baseline RAM mới: MODE có chủ đích thay epoch, không so hằng
epoch với HAND snapshot trước mode. Starts vẫn phải không tăng/output off.

3. Capture8765 bắt đầu khi **VM còn rời**, connectivitySTOP/actualVOICE ACK và
mic startup dùng launcher4threads hiện có. Chờ **microphone READY**. Tại cue
`ACTION — microphone READY, VM vẫn rời...`: cutoffOFF→nốiVM→ON; kiểm bánh đứng yên,
**Enter** để snapshot powered-idle/output-off. Nếu bất thường cắt/rútVM, gõ ABORT.
Chưa có movement authorization trong bước này.
4. Khi thấy **`VERIFIED — powered idle... BÂY GIỜ nói Forward`**: nói **Forward**,
đọc pending, tự gõ **`/confirm ID` đúng một lần** (thường `/confirm 1`). Ngay khi
bánh bắt đầu quay, nói **Stop**. Không chờ gần4s cap; không yêu cầu thêm hướng.
Parent chỉ chuyển manual confirmation đúng pending sau powered gate, không tạo
confirmation. EOF/premature/wrong input không được hiểu là authorization.
5. Khi STOPconfirmed: cutoffOFF/rútVM, rồi `/quit`. Sau app đóng, Enter xác nhận
VM đã rời. Nếu UNCERTAIN/ABORT/khác thường: **cắt và rútVM ngay**, không nhập thêm
movement/mode/rearm; launcher cleanup có giới hạn và yêu cầu final VM attestation.
Keyboard `/stop` luôn có cho emergency, nhưng không gọi đó là spokenSTOP PASS.

Không reset/đổi mode/thử command khác để “xem còn chạy không”. Record first-stop
được đóng băng trên Bridge trước reset context và chỉ export một lần, checksum114
words; subsequent safetySTOP/cleanup không ghi đè. STOP priority không bị trì hoãn
để chờ export. Giữ console mở để lấy record, không đóng/tái mở bằng tay.

Nếu first event xảy ra trước ACTIVE, capture record rồi dừng không START/retry.
Nếu BT_ARM0/không ACK/trace thiếu/reset/corruption: giữ ABORT; không reset để làm lại.
Nếu successful movement mà trace thiếu thì diagnostic vẫn INCOMPLETE, không fabricate
first cause. Recorder actual exit/provenance giữ theo corrected M10.1 helper.

## Evidence và tiêu chí phân biệt

Session chứa `console/bridge.bin`, timestamped RX/TX/lines, `first_incident.json`,
checksum receipt; `network/traffic.pcap`, clock anchors/recorder ending; PC event log
và TRANSPORT_END; `stm/before_setup`, `after_MODE_ACK`, `powered_idle`,
`after_START_receipt`, `after_run` raw CLI/snapshots. Tên after_START_receipt chỉ nói
thời điểm yêu cầu sample, không giả sample còn ACTIVE. SWD HOTPLUG chỉ RAM/request
diagnostic word, không reset/halt/flash read. Không SWD/serial IO trong UDP owner PC.

Trace là **first Bridge restrictive producer event**, không mặc định là earliest
whole-system cause: central fault/expiry có thể xảy ra trước và phải đối chiếu STM
start_ms/stop_ms/FIRST_FAULT/epoch cùng pcap. tx_ok chỉ driver submit, không centralACK.
Source fields/cached RF ages có thể thuộc report trước; không suy exact Hand IMU
cause nếu record không mang đủ dữ liệu. Dùng local clock order và paired beacon,
không trừ absolute STM/Bridge/PC clocks như đồng bộ.

Normal spokenSTOP có thể freeze reason7 sau khi PC đã reset Voice context; phải
ghép ASR/audio STOP serial/UDP request để xác nhận origin. Abnormal HAND expiry,
HandSTOP hoặc UART recovery phải ghép record.voice_mode/phase/bound/source_valid
và last genuine STATUS trước reset với PC last health/KEEP, actual central ending.
Chỉ sau correlation mới đề xuất firmware patch nhỏ đúng source. Không lấy một
lượt PASS để khẳng định intermittent feedback root cause đã được giải quyết.

## Offline preparation

10 focused tests/mocks PASS (including3causal-origin subcases), exact adapter+
existing supervisor, manual-only input, preACTIVE event, arm/mode/reset failures,
missing trace và cleanup. File-only checkPASS; no real hardware/network/ASR.
Original supervisor source được giữ trong preparation và hash khớp pin của capture03
đã PASS; optional hooks/input adapter không sửa Voice runtime/ASR/transport deadlines.
All deployed firmware source/artifact hashes retained. Evidence preparation:
`M10_VOICE_PATH_DIAG/active_first_stop_preparation_20261221_01/`.
No automatic retry, checkpoint commit, push hoặc actual hardware execution by Codex.
