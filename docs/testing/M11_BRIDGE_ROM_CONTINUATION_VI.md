# M11 — Bridge ROM continuation03, one fixed connection method

Session02 passed ST-Link SN preflight, then stopped inside Bridge connect. Its only
Bridge operation is ROM_CONNECT_ONCE; result has write_may_have_occurred=false and
empty readbacks. No MAC/stub/erase/write was reached. STM32 has only USB/probe-list
receipts, no UID/program/readback commands. `write.once` reserves an attempt and is
not evidence that write occurred. Both application flashes remain unchanged by
session02. Bridge was manually put into download mode; current boot state must not
be inferred as a running application. Sessions01/02 and all21 files/ABORTs preserved.

## Source finding and comparison

The previous connector already instantiates `esptool.targets.esp32.ESP32ROM`; this
was not generic chip-autodetection selecting a wrong loader. However inherited
`ESPLoader.connect(detecting=False)` first calls get_chip_id/get_security_info even
for legacy ESP32, before its magic-register fallback. The retained trace times out
there; get_security_info then makes a12-byte fallback on the exhausted SLIP reader,
which raises StopIteration. That masks the first FatalError; physical stream-loss
cause is not proven by this traceback.

- Bridge hand_final_continue_20261221_03: manual BOOT/EN +ROM38400 worked through MAC,
  stub and complete app write verification; independent full readback later failed.
- Bridge voice_diag_bridge_recover_20261221_01: app write/full readback PASS38400.
- Hand hand_recalibration_20261222_03: ROM115200 and SDK ESP32 change_baud19200,
  MAC verified at both speeds; that establishes the two-speed API path, not that
  Bridge physical transport is now proven fixed. No Hand procedure is executed here.

## One chosen path

Keep manual Bridge BOOT/EN (already successful). Use ESP32ROM at115200 for one bounded
sync call with the installed supported `detecting=True` API. Instead of the generic
security-info-based chip-ID probe, require exact read_reg(0x40001000)==0x00f01d83,
SDK CHIP_NAME ESP32 and no stale stub. This is the legacy ESP32 identity mechanism
also present in installed esptool4.13; there is no detect_chip search/reconnect loop.
Call the retained ESP32 post-connect hook, verify actual Bridge MAC115200, then
supported ESP32 clock-corrected change_baud38400, verify8N1 settings and MAC again.
Only then return to unchanged app-only stub/write/full-readback logic.

This replaces chip identification, not flash security checks: no secure flags,
eFuses or protections are modified; normal write_flash checks, force=false,
erase_all=false and single-attempt configuration stay unchanged. Wrong magic/MAC,
transport failure or stale stub aborts before stub/write, no fallback or retry.
All actual open/bulk settings and stages are saved in bridge/connection.json.
Hand is forbidden by this adapter. Bridge by-path0:2 and ST-Link SN/STM UID checks
remain. No firmware build, runtime deadline or application behavior change.

## Operator command

VM **rút vật lý**, cutoff OFF. Giữ USB Hand và nguồn logic STM32 qua USB Bridge;
không thêm nguồn target. Đóng serial/Voice/debugger/CubeProgrammer GUI. Không cần
rút/cắm thêm Hand, hoặc thử nhiều reset strategy.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_m11_candidate.py deploy --session docs/testing/evidence/B_LITE/hardware/m11/deploy_20261222_03
```

Nhập `DEPLOY M11`. Khi ACTION Bridge hiện: giữ BOOT → nhấn/thả EN → chờ1s → thả
BOOT → Enter. Chỉ một thao tác entry; không bấm reset Hand/STM32.

Cần thấy `VERIFIED — ESP32 ROM magic +Bridge MAC115200→38400 PASS`, sau đó Bridge
full application identity PASS, rồi STM32 UID/write/full application identity PASS.
Candidate vẫn Bridge818288/72e4c6b7… và STM39788/61bf144c…, cùng manifest gốc.
Bootloader, partition và NVS giữ nguyên; không erase-all. VM vẫn rời sau deployment.
Nếu bất cứ lỗi nào: giữ ABORT03, dừng, không chạy lại hay tự rollback/rewrite.

14 focused host tests PASS: new connector/real installed sync branch with fake IO,
wrong chip/MAC/stub/transport/post-baud identity blocking, no Hand IO, actual ST-Link
fixture, wrong STM UID and retained paired write/readback mocks. Offline plan PASS.
Connection success on actual Bridge remains pending operator execution.
