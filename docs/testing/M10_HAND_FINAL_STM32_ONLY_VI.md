# STM32-only: khôi phục nhận diện ST-Link, giữ accepted Hand/Bridge

## Lỗi thực tế và phạm vi

Raw `stm32/cli_00.txt` của session06 ghi:

```text
Error: Serial number not found. Wrong parameter: sn=37ff71064e57343643e71443
```

CubeProgrammer2.23.0 thoát1 sau0.105s, chưa báo ST-LINKSN/FW/targetvoltage/MCUID.
Chỉ có một command `-r32 0x1FFF7A10 12`, chưa có `-d`, verify hoặc readback.
State `READ_ONLY_TARGET_PREFLIGHT`, `write_may_have_occurred=false`, `readbacks={}`.
Vì vậy **flash STM32 không bị sửa trong lần này**. Marker `write.once` chỉ là guard
cho lượt đã dùng, không phải bằng chứng flash đã ghi. Giữ nguyên session06/ABORT.

Sysfs trước đó thấy đúng0483:3748/SN đã normalize và fuser=1; điều này không chứng
minh CubeProgrammer/libUSB đang nhìn thấy probe. Không có cơ sở đổi SWD4MHz,
HOTPLUG, UID hoặc reset/đổi nguồn target. Cùng canonicalSN và CubeProgrammer2.23.0
đã từng đọc UID thành công trong receipt deployment diagnostic ngày21December.

## Acceptance giữ lại

- Hand: full application byte/SHA256 identity PASS từ sector recovery, không deviceIO mới.
- Bridge: independentROMMD5 `7aa443c4158b568cdeb03ef360ccc419` MATCH toàn816880B;
  revised method đã được operator phê duyệt bằng câu chính xác. Kèm writeverification
  PASS và retained393216-byte exact readback. Không claim fullBridgebyte/SHA256readback.
- Các receipt và20file session06 được inventoried/hash; tất cảABORT trước/rollback giữ nguyên.

## Thao tác cần thiết, một command

1. VM vẫn **rút vật lý**, cutoffOFF. Dừng/đóng debugger CubeIDE, CubeProgrammerGUI,
   OpenOCD nếu đang chạy.
2. Rút rồi cắm lại **riêng đầu USB của ST-Link** để USB re-enumerate. Giữ nguyên
   dây SWD/GND và nguồn logic STM32 từ Bridge. Không rút/reset Hand hoặc Bridge.
   Không nối thêm5V/3V3 từ ST-Link, STM32USB hoặc powerbank.
3. Chạy một lần:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/continue_stm32_final.py
```

Nhập **STM32 ONLY VM OFF**. Không bấm nút khác hoặc đổi cáp trong lúc chạy.

Tool tự kiểm USBVID/PID/serial/ownership hiện có, rồi gọi CubeProgrammer
`-l st-link-only` trước targetaccess. Installed2.23.0 binary hỗ trợ filter này;
không enumerateUART Hand/Bridge. Danh sách phải có đúng một SN
`37FF71064E57343643E71443`. Không tự chọn index hoặc bỏ qua serialidentity.

Sau đó giữ nguyên procedure đã dùng thành công:

- HOTPLUG/freq4000, đọc UID `0x1FFF7A10`, cần **0053004F /30395119 /35353239**,
  chip0x413/flash512KiB và đúngST-LinkSN trước mọiwrite.
- Nạp application **39316byte** tại0x08000000, verify; fullreadback byte/SHA256
  **985030277f65557a6214b7fc8eaf59e1b1e40e58b08bb2e7e928085aa35531c1**.
- Cuối **STM32 UID/write/full readback PASS**. Giữ nguyên metadata BridgeMD5accepted,
  không gán nó thành fullreadbackPASS.

Evidence mới:
`docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_final_stm32_continue_20261221_07/`.
Nếu CLI vẫn không liệt kê đúngSN, dừng **trước UID/write**, giữ `probe_list.txt`.
Không hạSWDclock, cấp thêmnguồn hoặc retry tự động. Nếu lỗi khác xuất hiện, giữ raw
và review lỗi mới; không suy từ lỗi probe hiện tại rằng STM32 firmware có vấn đề.

## Offline software verification

6focused testmethods PASS: actualretainedacceptance/prewritecause, listparser
uniqueSN/duplicate/wrong/malformed, STM-onlypreflight, exactUID/write/fullreadback
mock, noProbe/wrongUID/wrongSN/readbackfail no retry, plan/invalidinput/consumedfolder.
Tất cảdeviceIO là fake; không hardware/build/reset/reflash ESP hoặc push bởi Codex.

Sau actualSTM PASS, review tổng hợp deployment và phương thức Bridge đã duyệt trước
VM-OFF calibration/admission; không dùng legacyfullBridge-readback gate để tự tạo PASS.
