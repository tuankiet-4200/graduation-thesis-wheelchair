# M11 — ST-Link USB preflight failure và continuation02

Session01 vẫn ABORT, không bị chỉnh/xóa. Raw `stm32/probe_list.txt` có ANSI màu,
nhưng sau bỏ ANSI nội dung thật là:

```text
ST-LINK error (DEV_USB_COMM_ERR)
ST-LINK SN  : -
ST-LINK FW  : -
Access Port Number  : -
Board Name  : -
```

CubeProgrammer `-l st-link-only` trả exit0 trong81.48ms nhưng không đọc được probe.
Sysfs vẫn có VID0483/PID3748 và SN UTF-8/Latin-1 reversible đúng37FF71064E57343643E71443;
fuser trả1. Vì vậy không có bằng chứng sai định dạng của một SN hợp lệ, cũng không
có bằng chứng MCU/firmware lỗi. Chặng USB→probe của CubeProgrammer thất bại; nguyên
nhân vật lý/driver/transient cụ thể chưa được xác định. Không bỏ qua `-` để lấy PASS.

Host đã gọi normalizer trên placeholder `-`, nên báo phụ `Malformed serial` che
mất lỗi USB thật. Sửa nhỏ trong `listed_expected_probe()`:
- Nhận diện ST-LINK error trước khi parse SN, kể cả process exit0.
- Phân biệt placeholder/empty SN với malformed SN; whitespace không nuốt sang dòng FW.
- Giữ nguyên normalizer24hex/reversible12byte, unique expected SN, VID/PID và silicon UID.

Không đổi firmware/baud/source authority/deadline. Candidate manifest M11 giữ nguyên
SHAacfb34fc…; launcher thay đúng một dependency pin từ bản parser cũ sang bản đã review,
kiểm cả expected-original và exact-new hash, rồi ghi hai pin vào session mới. Không
có generic bypass/ignore-hash. Các helper khác và artifact/rollback pins giữ nguyên.

## Scope thực tế session01

`f.run()` preflight **cả hai board trước** marker deployment và trước vòng nạp.
Bridge chỉ có `usb_preflight.json`; chưa serial-open/ROM/MAC/stub/erase/write/reset.
STM32 chỉ có sysfs preflight và CLI-list; chưa connect SWD/UID/program/readback/reset.
Không có deployment.once, write.once, connection.json, target commands hoặc write result.
Vì vậy cả Bridge và STM32 không bị sửa bởi lần này; Hand không bị truy cập.
Đây chưa phải deployment M11 PASS. Toàn bộ7 file phiên01 đã lập inventory/SHA256.

## Một continuation, operator-only

Giữ VM **rút vật lý**, cutoff OFF; đóng debugger/CubeProgrammer GUI/serial/Voice.
Rút **chỉ USB ST-Link** khỏi laptop, chờ5s rồi cắm lại. Giữ USB Bridge đang cấp nguồn
STM32 và USB Hand nguyên; không bấm reset board nào, không cấp thêm target power.
Đây là một thao tác khôi phục kết nối probe, không khẳng định đã chữa được nguyên
nhân DEV_USB_COMM_ERR. Preflight phải đọc đúng SN thật mới được tiếp tục.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_m11_candidate.py deploy --session docs/testing/evidence/B_LITE/hardware/m11/deploy_20261222_02
```

Nhập `DEPLOY M11`. Sau preflight PASS, khi ACTION Bridge hiện: giữ BOOT, nhấn/thả EN,
chờ1s, thả BOOT rồi Enter. Không chạm Hand. Vẫn dùng connector manual38400/8N1 đã
review, MAC38:3e:51:cb:11:dc, app-only write và full byte/SHA256 readback. Bridge chưa
được nạp ở session01 nên đây là lần nạp M11 đầu, không phải reflash lặp app đã PASS.
Sau Bridge PASS mới kiểm STM UID0053004F/30395119/35353239, write và full readback.

Terminal cần hai dòng `VERIFIED — BRIDGE full application identity PASS.` và
`VERIFIED — STM32 full application identity PASS.`, rồi paired identity PASS.
Giữ VM rời sau đó; dùng quy trình VM-OFF đã chuẩn bị, chưa powered/START.
Nếu USB/probe/identity/write/readback lỗi: dừng và giữ session02; không tự retry,
rollback, bỏ kiểm tra hay nạp STM khi Bridge chưa PASS.

10 focused tests PASS (retained raw716bytes, ANSI/CRLF/canonical/reversible SN,
placeholder/error/wrong/duplicate/malformed, wrongUID, exact paired mock và no-I/O
preflight failure). Không build, flash, reset hay hardware access bởi Codex.
