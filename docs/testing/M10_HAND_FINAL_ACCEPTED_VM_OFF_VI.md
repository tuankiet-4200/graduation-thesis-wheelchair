> **22/12: VM-OFF đã review scoped PASS**, gồm NVS restore sau Hand power-cycle do operator thực hiện. Xem [closeout](M10_HAND_FINAL_VM_OFF_CLOSEOUT_VI.md) và [powered procedure](M10_HAND_FINAL_POWERED_FUNCTIONAL_VI.md). Phần PENDING/restart bên dưới là trạng thái chuẩn bị lịch sử.

# HAND final — deployment accepted, kiểm chức năng VM-OFF

Ngày 21/12/2026. Không nạp lại, reset, đọc flash lại hoặc đổi firmware.

## Kết quả đối chiếu offline

[Record tổng hợp](evidence/M10_HAND_FINAL/deployment_acceptance_20261221_01/acceptance.json)
có SHA256 `8b9bb029395a2bc6cdb1add3bab1fca97488697afb52ca029381b683b1c302d3`.

| Board | Evidence gốc | Acceptance |
|---|---|---|
| Hand | `hand_final_sector_recover_20261221_01` | Full 780592 byte bằng candidate, SHA256 `56f487f3…51ba7666`; 155 sector giữ nguyên, 36 sector sửa |
| Bridge | `hand_final_md5_continue_20261221_06` | Write verification PASS; ROM MD5 toàn 816880 byte tại 0x10000 = `7aa443c4158b568cdeb03ef360ccc419`; 393216 byte exact readback được giữ; phương thức đã được operator phê duyệt |
| STM32 | `hand_final_stm32_continue_20261221_07` | UID `0053004F/30395119/35353239`, write/verify và full 39316 byte/SHA256 `98503027…35531c1` PASS; cả ba CLI exit0 |

Bridge **không** có full byte readback hoặc device SHA256 readback PASS. SHA256
`9885f881…688efb7` xác minh candidate cục bộ. Record giữ nguyên phân biệt này.
ABORT ở session06 thuộc STM32 preflight cũ; không hủy receipt Bridge độc lập.
Session07 chỉ tác động STM32, không lặp thao tác ESP.

Đã kiểm chuỗi receipt/producer/approval gốc trước khi sửa host helper và lập
inventory SHA256/size của **251 file** deployment/recovery. Mọi PASS/ABORT cũ giữ
nguyên. Bản helper được review `338e9b89…f15d43` đóng băng cùng record, không sửa
pin của các session cũ. Archive rollback vẫn 11285270 byte, SHA256
`d81d4748889be9154fa2ac5b250da600a621b8a5fa1cbcfac85b0a364aade952`.

Lỗi cũ là host admission: mặc định trỏ vào deployment đầu đã ABORT, pin helper
`a48fbe54…` khác bản review `338e9b89…`; schema cũ còn đòi ba full readback cùng
session. `idle/listen` nay mặc định dùng vùng chức năng **mới**
`docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_final_vmoff_20261221_01/`.
Mỗi lần admission kiểm record, toàn inventory, candidate/rollback/layout/boot pins
và pin helper hiện tại. Không giả lập legacy full-readback receipt cho Bridge.
Các helper recovery/manifest cũ là lịch sử; không chạy lại để kiểm chức năng.

## Một terminal, không START

VM **rút vật lý**, cutoff OFF, bánh/mô hình đứng yên; giữ nguồn logic hiện có.
Đóng Voice/serial/debugger khác. Không nghiêng Hand để ra lệnh hướng trong test này.
RF marker không chứng minh bánh đứng yên: vẫn cần điều kiện vật lý trên và snapshot
encoder đứng yên.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_m10_hand_final.py idle && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_m10_hand_final.py listen
```

1. Enter xác nhận VM rời/bánh đứng yên. Phải thấy `VERIFIED — current output-off
   +encoder stationary≥200ms +zero START`. Gate giữ nguyên state IDLE/READY,
   inhibited1, authorized0, STBY/CCR/PI/drive/fault0, starts0. SWD HOTPLUG chỉ yêu
   cầu frozen RAM snapshot, không reset/program/flash-readback.
2. Enter cho phép RX Hand. Chờ STATUS mới đọc được, nút thả. Chỉ mở một Hand
   descriptor, giữ full raw/timestamps, không mở Bridge, không application TX,
   không tự reopen. DTR/RTS yêu cầu false; không thể bảo đảm adapter không tạo
   transient điện khi mở cổng. Có reset/panic/lỗi mới bất thường: dừng và giữ log,
   không dùng dòng backlog làm functional PASS.
3. Đặt Hand cố định tại Neutral mong muốn. Bấm–thả hai lần ngắn (60–400ms,
   khoảng thả 60–600ms), nhấn lần ba **giữ đến `manual_cal: SUCCESS STORED`**
   (ít nhất 3s sau debounce). `PREVIEW` chưa phải thành công. Không được có
   `hand_mode REQUEST/RESULT` do calibration. Hai click đầu vẫn là deadman thật:
   giữ nguyên tư thế, không tilt.
4. Thả nút, đợi `cal=1`, `NEUTRAL`, `need_neutral=0`. Nếu NVS đã có reference hợp
   lệ, không xóa để ép case missing; nếu thật sự missing thì startup phải inhibited/
   cal0. Chỉ một press/release tại Neutral nếu kiểm fresh input; không ra lệnh hướng.
5. Mô hình và Hand vẫn đứng yên: **ba click ngắn**, mỗi press/thả khoảng 0,15–0,25s,
   toàn chuỗi trong 2s. Cần REQUEST rồi RESULT cùng `gesture/attempt`, `outcome=1
   known=1`, `actual=4` (VOICE) hoặc `actual=1` (HAND), epoch khác0. Đây là kết quả
   được correlate từ actual central ACK. Chờ Neutral/released ổn định, làm một lần
   chiều ngược lại. Đừng giữ lần ba 3s khi muốn chuyển mode. PREVIEW/CANCELLED
   thoáng qua khi third-release không phải NVS commit.
6. Ctrl+C đóng RX: `INTENTIONAL_OPERATOR_CLOSURE`, actualexit130, hostTX0 là trạng
   thái đúng khi operator chủ động đóng; không đổi thành deployment ABORT/PASS.
   Chạy snapshot cuối dưới đây để xác nhận off/stationary và starts vẫn0 trên cùng
   boot STM32. Nếu snapshot lỗi, session chức năng latch ABORT, không tự retry.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_m10_hand_final.py idle
```

`listen` có budget RX 300s; hết budget chỉ đóng capture, không tự công nhận hoàn tất.
Các snapshot là bằng chứng từng thời điểm, không phải giám sát liên tục toàn test.
Giữ raw RX để review ACK/calibration trước khi ghi functional hardware PASS.

## NVS: ghi thành công khác với khôi phục sau mất nguồn

`SUCCESS STORED` chỉ xuất hiện sau đường ghi blob + `nvs_commit` thành công.
Nó xác minh commit trong lần chạy này. `NVS RESTORED` có sẵn khi mở RX chỉ chứng
minh reference tồn tại trước đó, không tự chứng minh lần calibration vừa ghi.

Theo yêu cầu **không reset board**, thủ tục trên không power-cycle Hand. Vì thế
khôi phục reference mới qua mất nguồn vẫn **PENDING**. Ở lần khởi động Hand được
operator cho phép sau này, giữ nút thả, không calibration lại, cần `NVS RESTORED`
và Neutral ở tư thế đã lưu; tư thế khởi động khác không được thành Neutral mới.
Không xóa NVS hoặc reset Bridge/STM32 để lấy kết quả này.

## Kiểm phần mềm

7 focused tests PASS: actual retained acceptance file-only, phân biệt MD5/SHA,
evidence thay đổi bị chặn trước IO, exact `idle/listen` mock, wrong order/input,
output/fault/stationary/START guard, ABORT/no-retry và RX cleanup/raw/hostTX0.
[Receipt kiểm chuẩn bị](evidence/M10_HAND_FINAL/deployment_acceptance_20261221_01/preparation_result.json).
Đây là software/mock PASS, không phải hardware calibration/persistence/mode PASS.
Firmware, Voice runtime và mọi safety deadline giữ nguyên. Không powered test
trước review VM-OFF và phê duyệt riêng.
