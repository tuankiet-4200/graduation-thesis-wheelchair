# VOICE: candidate chẩn đoán từng chặng — đã build, chưa triển khai

Phạm vi được duyệt: instrumentation STM32/Bridge và host tests/build. **Chưa được
duyệt flash/reset/device access.** VM vẫn rời. Không có kết quả chẩn đoán phần cứng
mới; chưa xác định hoặc sửa nguyên nhân feedback silence. Các PASS/FAIL/ABORT cũ
giữ nguyên. Phần Hand Phases2–5 tiếp tục HOLD.

## Candidate và identity

Evidence: `docs/testing/evidence/M10_VOICE_PATH_DIAG/build_20261220_01/`.
Manifest: [candidate_manifest.json](evidence/M10_VOICE_PATH_DIAG/build_20261220_01/candidate_manifest.json).
Base HEAD `ed3eb76ce13439e409159f44ce7ca308776bbfbb` **cộng source map SHA256 của
working tree được ghi trong manifest**; không trình bày đây là clean-commit build.

| Application | Bytes | SHA256 |
|---|---:|---|
| STM32 | 39084 | `2bc850950e31380713ab8f83dc5b67bf1ba6dbf8115967ec2db4654259749dea` |
| Bridge | 816624 | `ca8cc976be5391a90c12cce97727f6fbe83d97516ba904e9afbfb7ebc7f6cfe7` |

STM32 build một lần PASS. Bridge compile lần đầu bị `misleading-indentation` trong
hook diagnostic; giữ log/failed-source/verification_failed_compile_01, sửa braces
và bổ sung cause tại nhánh stale STATUS sẵn có, incremental build PASS. Không có
C compiler warning ở build cuối; còn warning BT Kconfig `visible if` vốn có.
Không che lần build lỗi hoặc gọi đó là hai lần PASS.

Cấu hình: `VPD_ENABLED=1`, `STM32_OBSTACLE=0`, `B2_ALLOW_VM=1`, HAND30000ms/interactive V2,
VOICE4000ms theo profile hiện có; không bật obstacle/DEMO_DEGRADED. “VM-OFF” là
điều kiện dây VM rời của phép đo, không phải đổi profile motor hoặc motion cap.
RF5 / UART wire3 / UDP control2 giữ nguyên. ARM500ms, source300ms,
publisher50ms, STATUS40ms, proof160ms, UART timeout200ms, queue20ms và PC148ms
giữ nguyên. PC KEEP50ms và feedback-age300ms cũng không đổi.

Không build/sửa Hand; 26 source/config Hand và 12 PC voice-control sources được
so hash với inventory trước task: không đổi. ASR4 threads giữ nguyên. Những thay
đổi PC đã có trước task vẫn tồn tại, không rollback. Common control/protocol,
encoder, PI, Monitor và authority logic không sửa.

## Những gì được đo

- STM32 RAM riêng `g_vpd_stm32` tại **0x2000000c,112 bytes**: STATUS attempt /
  HAL_OK / TX-complete, RESULT TX/complete, HAL errors, TX busy age/duration,
  last beacon/session và max main/STATUS begin/complete gaps. Callback giữ nguyên
  việc clear `tx_busy` trước hook; không fake completion, không thêm printf/IRQ mask.
- Bridge RAM `g_vpd_bridge`,196 bytes: UART bytes/STATUS/RESULT/errors, queue
  high-water, loop/status gaps, ACTIVE feedback eligible/selected, control UDP
  send attempt/OK/error+errno, reset phase/binding/cause trước xóa context,
  RF API duration/error/callback counters, stack high-water lấy tối đa1Hz.
- Observer UDP8766, `OBSERVATION_ONLY`: mirror **STATUS thật từ UART** qua latest
  slot; subscribe `OBS1` một lần/boot, tối đa30s; không tạo beacon mới, không gia
  hạn authority. PC control decoder reject observer. Không gọi MODE/ARM/START/K0.
  B0…B6 đọc baseline; D0 đóng observer và chụp final, D1…D6 đọc tiếp, cùng peer,
  trong35s. Control8765 không đổi schema hoặc cadence.

Không task/logger mới. Payload512B và snapshot buffers static. Socket nonblocking,
một recv/poll và tối đa một send/poll; mirror spacing ít nhất10ms, thực tế STATUS
nominal40ms. Hết30s không phát mirror nữa; socket còn bound và counters vẫn chạy.
Không tuyên bố không có SDK heap: lwIP socket vẫn dùng tài nguyên SDK. Một số ít
sendto observation có thể ảnh hưởng scheduling; chưa có WCET phần cứng để loại trừ.

Counter control_send/gap gồm **mọi control reply**, không chỉ CENTRAL_STATUS.
Maxima và first abnormal cause là từ boot; so baseline/end và timestamp, không
quy một incident trước observation cho cửa sổ đo. SWD đọc RAM khi chạy không atomic;
đối chiếu tick/publication và không suy ra thứ tự dưới độ phân giải snapshot.
`sendto OK` chỉ chứng minh local enqueue, không chứng minh radio/host delivery.

## Tài nguyên và kiểm thử

- STM32: text38956/data124/bss11512; static RAM data+bss11636 bytes. BIN39084
  (alignment khác text+data). Diagnostic RAM112 bytes. Stack frame main-step168B,
  TX callback8B từ `.su`; đây không phải worst-case stack/ISR nesting measurement.
- Bridge: application còn231952B trong partition1MiB; static DRAM51672B,
  IRAM99946B (idf_size.json). Main stack3584B không đổi; app_main frame432B,
  observer frame208B; không cộng các frame này thành WCET/HWM. Runtime HWM chưa đo.
- **34 native C/PC regressions PASS**, **4 diagnostic native tests PASS** trên
  `.so` vừa compile từ source cuối, không phải cached binary: genuine TX callback,
  held TX không fabricate completion, active eligibility/STOP, uint32 tick wrap,
  observer không được chấp nhận làm feedback.
- **84 observer assertions PASS ở normal và ASan/UBSan**: sockets hoàn toàn fake,
  subscription/expiry/wrap/page/send error/no retry/no authority linkage. LeakSanitizer
  không dùng vì môi trường ptrace; sanitizer receipt dùng detect_leaks=0.
- **8 mock deployment/rollback tests PASS**: normal, wrong MAC, write failure,
  short read, reset failure, STM write/read mismatch; repeated invocation bị chặn
  trước IO. File-only installed esptool4.13 API/flash-header checks PASS.

Log initial host link thiếu cJSON được giữ; final fixtures link đúng cJSON.
Các kết quả trên là software/mock, không phải hardware PASS.

## VM-OFF có ích ở đâu, thiếu gì

Một observation30s có thể đo **actual STATUS producer/HAL callback → UART RX/parser
Bridge → sideband sendto → host ingress**, cùng RF challenge traffic bình thường.
STOP-only load20Hz trong10s giữa tạo RESULT traffic tương tự tần suất publisher,
không tạo START/ARM. Nó có thể khoanh vùng một stall nếu stall tái hiện.

**Không tương đương ACTIVE path**: observer bypass `vbl_status` ACTIVE eligibility
và `vbl_reply CONTINUING`; không kiểm binding/nonce/epoch retirement lúc ACTIVE,
source-cache renewal, UART KEEP publication/central proof, PC148ms clock trong
ACTIVE, motor EMI/power load, PI/Monitor hoặc turn COMPLETED. Native tests kiểm
một phần logic này, chưa phải bằng chứng phần cứng.

Vì vậy idle PASS không chứng minh đã hết lỗi; idle FAIL chỉ phân loại boundary theo
counters/beacon. Không ép START khi VM rời để tạo ACTIVE. Chưa có cơ sở đổi148ms,
thả guard, restamp hoặc suppress UNCERTAIN. HAND observation sau UNCERTAIN ở0RWEx8
đã được operator xác nhận là thao tác sau lỗi, không phải nguyên nhân khởi phát.

## Bước tiếp theo và rollback

[Quy trình triển khai ngắn](M10_VOICE_PATH_DIAG_DEPLOY_VI.md) chỉ dùng USB/SWD sẵn có;
cần user duyệt riêng trước thực thi. Nạp **Bridge application duy nhất + STM32**,
giữ bootloader/partition RF5 và toàn bộ Hand. Artifact mới bootloader được lưu
như build output nhưng **không chọn nạp**. Partition/config unchanged và installed
loader kiểm không sửa byte application. Full application readback trước PASS.

Rollback hai application cũ: Bridge `a66b6413…488c`, STM32 `d839cf56…627a`;
manifest giữ full hashes/paths, cùng helper có rollback mode, vẫn cần duyệt riêng.
Source/config/binaries cũ không bị thay thế; archive integrity/restore receipt
được ghi riêng, không xóa original payload.

Giới hạn bước kế tiếp: sau deployment được duyệt, **một** observation VM-OFF30s,
không microphone/MODE/ARM/START/K0, không tháo dây/analyzer. Nếu localize được thì
sửa đúng hop. Nếu idle không tái hiện, ghi rõ ACTIVE-only uncertainty và review
quyết định engineering kế tiếp; không mở thêm vòng campaign hoặc tăng timeout mò.
Các counters có thể giữ để thu khi dùng thực tế được duyệt riêng, thay vì lặp lại
direction acceptance. Không tuyên bố công việc chuẩn bị này đã khắc phục ổn định.
