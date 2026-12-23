# M11 mode-release — Hand-only continuation sau session03

Không rebuild. STM32 cap30 và Bridge của session03 đều full byte/SHA256 identity
PASS. Kiểm lại source pins, MCU UID words, Bridge MAC, exact image/readback files
trên đĩa trước mọi Hand IO. Overall ABORT và Hand ABORT của session01/03 giữ nguyên.
Hand session03: ROM115200 MAC38:18:2b:2e:e9:d4 →19200 →stub PASS;
`write_may_have_occurred=false`, `written_sectors=[]`, stage FULL_PRESERVATION_SPAN_BEFORE.
Không có erase/write Hand, không có full readback PASS. App cũ không bị ghi, nhưng
không suy luận rằng nó đang chạy: lần thất bại đã để board ở bootloader/stub.

Lệnh `deploy_m11_mode_release.py hand --session <mới>` trước đây yêu cầu một paired
stage ngay trong thư mục đó. Không dùng nó cho continuation này. Helper mới đọc
receipt STM32/Bridge từ session03 có ABORT vì Hand, kiểm độc lập các PASS theo role;
không xóa ABORT, không nạp lại hoặc reset hai board đó.

## Đọc theo vùng nhỏ, giữ acceptance

- Cùng ClassicReset tự động, ROM115200→19200 đã thành công. Kiểm MAC trước stub/read;
  giữ cổng Hand0:4, không phải ttyUSB theo số. Không cần BOOT/EN thủ công.
- Tái dùng nguyên `deploy_hand_recalibration.deploy/plan_sectors` và ROM sector writer.
  Chỉ thay `Hardware.read_image`: SDK `esptool.cmds.read_flash` từng4096byte với digest
  check của stub; không sửa/bỏ parser, ACK hay check16byte.
- `esptool4.13.loader.read_flash` chờ packet4096byte khi còn dữ liệu và digest16byte
  sau vùng. Lỗi cũ là16byte đến lúc còn chờ data. Độ dài trùng digest không chứng minh
  nguyên nhân; không nuốt packet hoặc coi là thành công. Một command4KiB giảm chiều
  dài transaction, không bảo đảm loại bỏ nguyên nhân transport chưa rõ.
- File/receipt mỗi chunk chỉ được fsync/atomic-save sau SDK return thành công và
  exact length. Before-read chỉ là transport-verified bytes; so với candidate sau khi
  toàn span đã đầy đủ. Không coi552960byte đã in là verified prefix: SDK chưa trả
  dữ liệu/digest PASS và session03 không có cache chunk hoàn tất.
- Span đầy đủ gồm bootloader/partition/NVS và sector sau app. Chỉ các app sector
  khác candidate mới được ghi sau Enter riêng. Tail sector được giữ nguyên; không
  erase-all. Sau ghi, đọc lại toàn span theo4KiB, so byte với desired, xác minh
  app783824byte SHA2561d1458abf60489c2f10a4ff8af80596956d0e12fca73214b1bedbd402e2b0585.
  Chỉ reset Hand vào app sau full identity +neighbor preservation PASS.
- Mọi interruption dừng; không retry hoặc rollback tự động. Chunk thành công giữ
  trong `hand_stage/hand/regions/before_span|after_span/`. Explicit `--resume-from`
  với session mới chỉ tái dùng pre-write cache của helper này sau MAC/baud/provenance,
  phase/size/address/hash/candidate và no-intervening-write attestation. Không tái
  dùng pre-write bytes sau một lần ghi. Nếu post-write capture fail, progress vẫn
  giữ để review verification-only; tool không tự viết lại firmware.
- Budget Hand2400s như helper cũ, không đổi bất kỳ runtime deadline nào.

## Đúng một lệnh operator

VM rút vật lý/cutoff OFF; Hand thả, giữ Bridge/STM32 có nguồn. Đóng Android/PCVoice,
serial console và debugger. Không chạm EN/BOOT của Bridge/STM32, không cấp thêm nguồn.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/continue_m11_mode_hand.py deploy
```

Enter để xác nhận điều kiện. Chờ đọc theo chunk; Enter thêm đúng khi tool trình bày
số sector khác cần ghi. Không rút USB hoặc thao tác nút khi tool đang chạy. Mong đợi:
`PASS — HAND FULL BYTE/SHA256; STM32/Bridge PASS receipts reused. VM vẫn RỜI.`

Evidence mới: `evidence/B_LITE/hardware/m11/mode_release_hand_continue_20261223_04/`.
Lỗi thì dừng, giữ evidence; không chạy lại cùng session hoặc tự nạp ba board.
Sau PASS dùng receipt gộp của helper này; `idle` của chính helper nhận receipt mới
và reuse layout hiện tại, không dùng lại idle bị ABORT của paired session cũ.
Không có MODE/ARM/START/K0/UDP/microphone trong deployment; powered chưa được duyệt.

Offline verification:8 focused tests PASS; actual SDK parser rejecting early16byte,
Hand-only full span/sector writes, neighbor corruption, cache reuse/tampering,
wrong MAC, pre/post-write interruptions; STM32/Bridge IO forbidden in mocks. New
hardware execution has not occurred. Old source/artifacts, all ABORT retained.
