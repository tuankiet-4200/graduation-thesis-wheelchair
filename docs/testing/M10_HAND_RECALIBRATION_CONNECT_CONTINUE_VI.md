# Hand recalibration — continuation sau ROM sync failure

22/12/2026. Giữ nguyên8files của `hand_recalibration_20261222_01/` và ABORT/exit1.
[Inventory và review](evidence/M10_HAND_RECAL/connection_resume_preparation_20261222_02/review.json).

Exact stage `READ_FIRST_ROM_MAC`; traceback dừng ở installed esptool
`chip.connect(mode='default_reset', attempts=1)` tại19200. Chưa return device nên
chưa read MAC, upload stub, SPI attach, read flash, erase hoặc write. Receipt
`write_may_have_occurred=false`, `written_sectors=[]`; không có connection receipt,
before_span/sector_plan/write_plan/readback. App/NVS không bị thay bởi lần này;
không gọi candidate mới là deployed hoặc suy app hiện đang boot bình thường.
Port by-path0:4→ttyUSB0, fuser exit1 tại preflight. Không có chứng cứ USB reset,
cáp hỏng hoặc competing owner giữa phiên; byte0x20 không chứng minh nguyên nhân.

Giữ nguyên artifact783168/SHA
`3e8efccb416ac3da8e8026c6e5e3bb1d74bcc0ec48e949b843bdb2e8b0301ac9`,
helper và manifest pins khớp original receipt. Không build hoặc đổi baud/config.
Retained sector recovery đã dùng cùng automatic default_reset19200 path; không
thử reset-strategy mới, không yêu cầu BOOT/EN hay thay cáp. Một connect invocation
có esptool intrinsic bounded sync exchanges; helper không loop/reconnect sau lỗi.

## Operator — một continuation, VM phải rút

1. CutoffOFF/VM rút vật lý. Đóng Voice/UDP và console Hand. **Chỉ rút USB Hand**,
   chờ5s rồi cắm lại cùng cáp/cổng0:4; Hand thả nút, giữ cáp yên. Không rút/reset
   Bridge (đang cấp STM32), không chạm STM32. Không nhấn BOOT/EN.
2. Chạy:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_hand_recalibration.py deploy \
  --session docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_recalibration_20261222_02
```

Gõ `HAND RECAL VM OFF`. Automatic ROM entry → actual MAC check → full read-first;
chỉ Enter đồng ý sector list sau khi tool hiện số sector khác. ROM write19200
no-compress4KiB; giữ mọi matching sector/NVS/boot/partition/tail/guard. Đây là
deployment candidate mới, không phải recovery write chỉ vì session01 lỗi connect.
Không unnecessary rollback/full rewrite. Chỉ sau full byte/SHA256 +preservation
PASS mới reset Hand vào app. Expect `HAND_RECAL_APPLICATION_IDENTITY_PASS`.

Mọi lỗi: giữ VM rút, preserve new ABORT/evidence, dừng review; không tự retry/reset
thêm hoặc đổi sang baud/reset strategy khác. Nếu PASS, các bước VM-OFF trong
[runbook](M10_HAND_RECALIBRATION_DEPLOY_VI.md) phải truyền **`--session .../hand_recalibration_20261222_02`**;
không dùng default session01 đã ABORT. Chưa chạy observation hoặc access Bridge/STM
trong continuation này.

## Offline preparation

Exact assembled launcher được mock lại đúng FatalError0x20: một connect call,
không stub/read/erase/write/reset, original8files rehash unchanged, repeat execution
bị chặn trước IO. Existing candidate/helper/API/rollback checks PASS. Không lặp
toàn campaign, không đổi firmware/helper/source hoặc historical verdicts. Codex
không execute hardware, không commit/push.
