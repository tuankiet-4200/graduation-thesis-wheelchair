# Hand continuation08 — BOOT/EN thủ công, không nạp lại STM32/Bridge

Session06/07 dừng tại `READ_FIRST_ROM_MAC`: `write_may_have_occurred=false`,
`written_sectors=[]`, không có durable chunk mới.06 báo download mode nhưng không
có SYNC reply;07 không có serial data. Chưa đủ bằng chứng kết luận lỗi cáp hay chip.
Giữ nguyên ABORT và toàn bộ raw/trace của cả hai lần.

Tái sử dụng110chunk/450560byte từ04→05 sau kiểm manifest, provenance, MAC đã ghi,
địa chỉ, kích thước và SHA từng chunk; vùng đầu chưa đọc `0x6e000`. Không dùng phần
đọc dở. STM32 cap30 và Bridge PASS từ paired03 được kiểm receipt/file tại host;
không mở port, reset hay nạp lại hai board này.

## Một lệnh cho operator

VM **rút vật lý**, cutoff OFF. Đóng ứng dụng Voice, console và debugger; giữ cùng
Hand/cáp/cổng USB0:4, giữ STM32/Bridge có nguồn và không chạm nút của hai board.
Không calibration hoặc ghi/erase Hand giữa các phiên cache này.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/resume_m11_hand_manual.py deploy \
  --session docs/testing/evidence/B_LITE/hardware/m11/mode_release_hand_manual_20261223_08 \
  --resume-from docs/testing/evidence/B_LITE/hardware/m11/mode_release_hand_resume_20261223_05
```

1. Enter xác nhận VM rời và Hand chưa bị ghi/erase kể từ cache nguồn.
2. **Chờ `ACTION — HAND ROM #...`**; lúc này port đã mở. Giữ BOOT của **Hand**,
   nhấn rồi thả EN/RST, chờ1giây, thả BOOT, sau đó Enter. Không thao tác trước ACTION.
3. Chờ `VERIFIED — manual ESP32 ROM magic/Hand MAC115200→19200`. Công cụ SYNC một lần
   bằng `no_reset`, kiểm magic ESP32, MAC `38:18:2b:2e:e9:d4` ở cả hai baud. Không
   generic autodetection hoặc auto-reset fallback. Không upload stub/ghi trước identity.
4. Khi ACTION xuất hiện lại, làm đúng bước2. Đây là kết nối theo kế hoạch sau mỗi
   nhóm16chunk đọc thành công hoặc handoff đọc→ghi, **không phải retry sau lỗi**.
   Đọc4KiB bằng SDK4.13, kiểm digest và lưu progress sau từng chunk; parser giữ nguyên.
5. Sau khi đủ preservation span856064byte, công cụ in số sector khác và hỏi Enter
   cho phép ghi đúng các sector đó. Chỉ Enter khi VM vẫn rời. Ghi ROM không nén,
   mỗi sector4096byte với MD5; không erase-all, không đụng boot/partition/NVS.
6. Chờ full readback, so toàn bộ span với baseline+candidate, byte/SHA application và
   neighbor preservation PASS. **Chỉ sau PASS** mới reset Hand vào application.

Candidate Hand:783824byte tại `0x10000`, SHA256
`1d1458abf60489c2f10a4ff8af80596956d0e12fca73214b1bedbd402e2b0585`.

Giữ nguyên ngân sách2400s và mọi điều kiện ghi/acceptance; thao tác BOOT/EN cũng nằm
trong ngân sách này. Mọi lỗi, EOF, input khác Enter hoặc Ctrl+C đều dừng/lưu ABORT;
không tự retry, rollback hoặc chuyển qua auto-reset. Không chạy lại session08.
Nếu lỗi sau ghi, giữ nguyên progress: helper hỗ trợ resume **read-only** khi đủ
receipt mọi sector đã ghi, cùng baseline ban đầu và cache `after_span`; không ghi lại
sector chỉ vì readback ngắt. Nếu ghi chưa hoàn tất phải review trước, không tự replay.

Evidence mới: `docs/testing/evidence/B_LITE/hardware/m11/mode_release_hand_manual_20261223_08/`.
Inventory06/07 và kết quả mock nằm tại `docs/testing/evidence/M11/mode_hand_manual_20261223_08/`.
Mock/software PASS không phải hardware deployment PASS. Chưa chạy lệnh hardware bởi Codex.
