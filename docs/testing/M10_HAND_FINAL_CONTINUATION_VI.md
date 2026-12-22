> **Current:** deviceROMMD5 đã MATCH và revisedacceptance được operator duyệt.
> Hand/Bridge accepted, không truy cập lại ESP. STM32 dừng trước UID do CLI không
> tìm thấy ST-LinkSN. Dùng [STM32-only continuation07](M10_HAND_FINAL_STM32_ONLY_VI.md).
> Trạng thái pending/repeatESP trong phần lịch sử không còn là bước hiện tại.

> **Current:** dừng bulk-readback campaign. Đã giữ393216byte exact readback.
> Dùng [đề xuất ROM MD5 +approval gate](M10_HAND_FINAL_MD5_ACCEPTANCE_PROPOSAL_VI.md),
> chưa claim fullbyte/SHA256 readback hoặc approval mới. Nội dung cũ dưới đây là lịch sử.

> **Current:** Bridge có5vùng readback PASS từsession04. Dùng
> [resume05](M10_HAND_FINAL_BRIDGE_RESUME_VI.md), không nạp Bridge hoặc đọc lại prefix.
> Các command VM-OFF sau identityPASS dùng session05; chưa được chạy trước fullPASS.

> **Current:** Bridge application write/hash đã PASS ở session03. Không ghi Bridge
> lại bằng command cũ. Dùng [readback-only continuation04](M10_HAND_FINAL_BRIDGE_READBACK_VI.md).
> Phần deployment03 dưới đây là lịch sử; phần VM-OFF vẫn dùng được với session04.

> **Session03 manual:** session01 và session02 đều ABORT trước MAC/stub/erase/write.
> Cả hai ABORT và 29 file được giữ nguyên. Không chạy lại hai session đã dùng.
> Nhánh BOOT/EN hiện có được tái sử dụng; không có thử nghiệm auto-reset mới.

# Tiếp tục Bridge/STM32 sau Hand recovery PASS

Hand đã có **DEPLOYMENT / APPLICATION IDENTITY PASS** từ
`hand_final_sector_recover_20261221_01`, actual exit 0, không ABORT.
Offline review xác nhận 155 sector được giữ nguyên, 36 sector từ `0xAB000` đến
`0xCE000` có ROM MD5 PASS. Full 780592-byte readback khớp candidate SHA256:
`56f487f3eaeb4a6e5269da16d2c342df7d044b6436c6b5736c6bf59751ba7666`.
Boot/partition/NVS/PHY, 1744 byte đuôi và vùng lân cận không đổi so với bản đọc trước.

Đây chưa phải functional PASS cho calibration, NVS, mode switching hoặc continuous
motion của candidate mới. Không kết luận nguyên nhân checksum đã được khắc phục.
89 file của session thành công và 32 file thuộc ba lần ABORT được giữ nguyên.

## 1. Một command deploy Bridge → STM32

VM phải rút vật lý, cutoff OFF. Đóng Voice, serial console và debugger. Giữ Hand
nguyên trạng: không rút USB, reset, mở console hay readback Hand trong deployment.

Truy đúng Bridge USB by-path `0:2`, MAC `38:3e:51:cb:11:dc`; ST-Link serial
`37FF71064E57343643E71443`, MCU UID `0053004F / 30395119 / 35353239`.
Giữ nguồn logic hiện tại; ST-Link không cấp thêm nguồn target.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/recover_hand_final.py continue --session docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_final_continue_20261221_03 --bridge-boot manual
```

Cần thấy `retained Hand full identity PASS; không Hand USB/reset/readback/write`.

**Chỉ BOOT/EN thủ công trong session03:** không bấm nút trước khi launcher mở
port và hiện ACTION. Sau khi đã nhập attestation bên dưới, làm đúng thứ tự:

1. Giữ **BOOT của Bridge** (không phải nút Hand).
2. Trong khi vẫn giữ BOOT, nhấn rồi thả **EN/RST của Bridge** một lần.
3. Đợi khoảng **1 giây sau khi thả EN**, rồi thả BOOT.
4. Khi cả hai nút đã thả, nhấn **Enter** ở terminal.

Launcher sync ở38400 với `no_reset`, không gọi ClassicReset hay reset thêm khi
kết nối. Actual ROM MAC phải là `38:3e:51:cb:11:dc` trước stub/erase/write.
Sau Bridge full identity PASS mới bắt đầu STM32. Nếu nút không bấm được, dừng;
không tự đổi về auto, tháo board hoặc thử lại. Nếu lỗi bất kỳ, giữ ABORT/session03,
không chạy lại directory đã dùng. Application reset sau full readback PASS vẫn
là bước deployment đã duyệt, không phải thử nghiệm auto-reset để vào ROM.

Nhập **CONTINUE BRIDGE STM32 VM OFF** khi đã kiểm VM và dây USB.

- Bridge: 816880 byte, SHA256 `9885f88142926d362188123d69a996db16786d651da1ef976a00ef0eb688efb7`.
  Giữ procedure 38400/8N1, kiểm MAC, ghi application tại `0x10000`, verify và full readback.
- STM32: 39316 byte, SHA256 `985030277f65557a6214b7fc8eaf59e1b1e40e58b08bb2e7e928085aa35531c1`.
  Kiểm ST-Link/UID, program/verify tại `0x08000000`, rồi full readback và so byte.
- Không rebuild, erase-all hoặc thay bootloader/partition/NVS. Không tự retry/rollback.
  Lỗi đầu tiên sẽ dừng; giữ actual exit, ABORT và mọi PASS riêng đã đạt.

Hand chỉ được kiểm bằng file đã lưu. Receipt/readback được copy cùng nguồn gốc và
hash tham chiếu; không tạo Hand execution marker mới.
Cuối phải có **THREE_APPLICATION_IDENTITIES_PASS**: Hand retained, Bridge/STM32 mới.
Evidence mới ở `docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_final_continue_20261221_03/`.
Directory đã dùng sẽ bị từ chối trước hardware; không xóa marker để chạy lại.

## 2. Sau ba identity PASS: kiểm VM-OFF hiện có

VM vẫn rời, mô hình cố định và bánh đứng yên. Kiểm output-off, encoder stationary
và zero START qua RAM snapshot STM32; không firmware readback lại:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_m10_hand_final.py idle --session docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_final_readback_resume_20261221_05
```

Sau gate PASS, quan sát Hand RX để kiểm calibration:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_m10_hand_final.py listen --session docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_final_readback_resume_20261221_05
```

1. Chờ STATUS mới đọc được, nút thả. Nếu chưa có NVS hợp lệ cần thấy calibration
   chưa sẵn sàng và movement inhibited. Nếu record đã hợp lệ, giữ nó; không xóa để ép ca missing.
2. Đặt Hand cố định tại Neutral mong muốn trước khi click. Hai click ngắn
   60–400 ms, gap 60–600 ms; lần ba giữ ít nhất 3 giây tới **SUCCESS STORED**.
   `PREVIEW` chưa phải thành công. Hai click đầu vẫn là deadman thật: giữ nguyên
   pose, không tilt/directional gesture khi VM rời.
3. Thả nút: cần `cal=1`, `NEUTRAL`, `need_neutral=0`. Calibration không được sinh mode REQUEST.
4. Kiểm fresh press/release ở Neutral, không START. Đóng RX bằng Ctrl+C trước
   Hand-only USB power-cycle 5 giây theo kế hoạch persistence. Đây là restart cần
   thiết của bước functional VM-OFF, không thuộc deployment. Giữ Bridge/STM32 chạy.
   Mở lại RX: cần **NVS RESTORED**; tư thế lúc boot không tự định nghĩa Neutral mới.
5. Stationary Triple Click mỗi chiều: cần REQUEST/RESULT tương ứng với actual
   central ACK. Không suy thành công từ click count. Calibration hold không được switch mode.
6. Đóng RX, chạy lại `idle` với cùng session: output-off, stationary, zero START
   trên STM32 không restart. Giữ raw để review; chưa cấp motor power.

Mở Hand serial có thể gây startup transient/reset do USB/DTR; không cần thao tác
này để chấp nhận deployment identity. Chỉ thực hiện ở bước quan sát functional trên.
Powered verification vẫn chờ VM-OFF review và phê duyệt riêng.

## Preparation lần này

Không sửa helper hoặc firmware. Đã chạy lại đúng một test nhánh manual hiện có
và mock exact argv continuation03/manual: Bridge→STM32 full identity PASS trên
fake hardware, không Hand I/O. Các test/gates trước được tái sử dụng, không chạy
lại full campaign. Nhận Hand sector-recovery receipt từ file đã lưu như trước.
Không hardware execution, build, flash hoặc push bởi Codex.

Nguồn về BOOT/EN: [Espressif flashing troubleshooting](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/get-started/flashing-troubleshooting.html).
No serial data chưa phân biệt được sai boot strap, đường TX/RX, nguồn hay USB.
Receipt chỉ chứng minh port/by-path có mặt và không bị chiếm tại preflight; không
có waveform/DTR/RTS capture hay actual ROM MAC trong lần fail. Không có căn cứ đổi
firmware hoặc xử lý Bridge như một application write bị hỏng.
