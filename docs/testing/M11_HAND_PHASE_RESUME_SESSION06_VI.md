# M11 Hand continuation06 — group16 và resume trước/sau ghi

Session05 là read-first ABORT, chưa erase/write. Đã kiểm toàn bộ cache chain:
83chunk từ04 +27chunk mới từ05 =110×4096=450560byte, liên tục qua0x6d000;
first missing0x6e000. Không dùng progress in terminal thay cho durable receipt.
Nguồn04/05 và các helper đã tạo chúng giữ nguyên byte/hash; mọi ABORT giữ nguyên.
STM32 cap30 và Bridge full application PASS của paired03 được reuse trên đĩa,
không truy cập, reset, nạp hoặc đọc flash lại hai board đó.

## Helper mới

`resume_m11_hand_phase.py` giữ SDK parser/digest, ROM115200→19200 và selective sector
writer cũ. Một fresh ROM/MAC/stub connection sau tối đa16fresh completed4KiB reads,
cả trước và sau ghi. Cached regions không tính vào interval và không đọc lại trong
cùng giai đoạn. Bound32planned read reconnects cho tối đa hai span209chunk; không
phải retry sau lỗi. Lỗi bất ngờ vẫn ABORT ngay, không tiếp tục/reset để thử lại.
Không coi interval16 là root-cause fix đã được chứng minh.

Mỗi source phải là closed interrupted session, đúng producer/manifest/candidate,
MAC/19200 settings, fresh ROM identity receipt, no-intervening-flash attestation;
chunk phase/geometry/path/size/SHA đúng. Inherited chunk links và parent chain được
kiểm tra, duplicate phải byte-identical. Không trộn before/after generations.

- **PRE**: reuse cả04/05, fresh MAC rồi chỉ đọc từ0x6e000. Chưa đủ full preservation
  span thì không có write. Full before-span→plan sector khác→operator Enter→ROM
  sector write/digest như cũ. NVS/boot/partition và final-sector tail giữ nguyên.
- **POST**: chỉ cho phép khi source chứng minh ALL planned writes đã ROM MD5 PASS;
  kiểm original before-span SHA, exact dirty-sector plan/payload/hash và write
  authorization. Khi đó continuation là **read-only verification**, không gọi
  writer/erase và không xác nhận ghi lần nữa. Reuse post-write chunks đúng với
  original desired bytes; chỉ đọc phần còn thiếu. Nếu post transport lỗi lần nữa,
  tiếp tục chain verification-only, vẫn không ghi.
- Full joined856064byte phải byte-identical với original protected before-span+
  candidate. App783824byte phải byte-identical và SHA256
  `1d1458abf60489c2f10a4ff8af80596956d0e12fca73214b1bedbd402e2b0585`.
  Không synthesize missing bytes, không thay full verification bằng MD5-only.
  Receipt nói rõ verified post-write cache +fresh reads, không gọi là all-live.
- Partial/uncertain write không đủ ALL-sector proofs hoặc actual byte mismatch:
  dừng để review; không tự replay writes. Parent ABORT không bị đổi thành PASS.
- Chỉ reset Hand vào app sau full byte/SHA và neighbor preservation PASS.
  Runtime deadlines giữ nguyên; bootloader budget2400s như helper trước.

## Một lệnh cho session hiện tại

VM rút vật lý/cutoff OFF, đóng Android/PCVoice/serial/debugger. Giữ nguồn/cáp Hand
hiện tại, STM32/Bridge không chạm. Xác nhận không flash/erase hoặc calibration ghi
NVS kể từ source cache. Không cần nút Hand BOOT/EN hay USB power-cycle thủ công.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/resume_m11_hand_phase.py deploy
```

Mong đợi `REUSED —110 chunks/450560 bytes; phase=before_span; first unread=0x6e000;
group16`. Enter xác nhận điều kiện; chỉ Enter thêm khi có sector plan cần ghi.
Tool tự làm planned read-only reconnects. Không thao tác cáp/nút giữa quá trình.
Evidence mới `evidence/B_LITE/hardware/m11/mode_release_hand_resume_20261223_06/`.
Lỗi thì giữ evidence, không chạy lại cùng session hoặc tự reflash.

Nếu post-write transport lỗi, cùng helper hỗ trợ explicit `--resume-from` trỏ tới
session bị ngắt và `--session` thư mục mới. Tool kiểm proofs rồi tự chọn phase POST
READ-ONLY; không phải chạy lại paired deployment. Đây không phải automatic retry.
Sau PASS VM vẫn rời; idle/functional mode checks theo scoped plan trước, không powered.

Offline5focused tests PASS:110cache union/missing99chunks, group16 cho cả hai phases,
full bytes/neighbors; post-write failure→verification-only failure→verification-only
PASS không erase/write; incomplete write proofs và bad post bytes bị chặn; actual
SDK still raises `Read more than expected`. Không build/flash/hardware IO/push.
