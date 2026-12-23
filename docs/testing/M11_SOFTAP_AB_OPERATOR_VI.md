**Latest operational finding23December:** Hand must staypowered. Operator reproduced
HandOFF/APmissing andHandON/APreturn, includingindependentHandpower; nofurtherRF/scan/
reset/NVSerase campaign. [RestoreM11 andresumeAndroid1.2](M11_HAND_POWER_RESTORE_ANDROID_VI.md).
PriorrawFAIL/ABORToutcomes remain unchanged; internalRFcoexistence mechanismunproven.

# M11 SoftAP — operator nạp B=M10 riêng Bridge, một lần

Operator đã duyệt đúng một lần thay appBridge bằng baselineM10. Đây là AP-only A/B;
không pairedrollback, không chứng nhận mixed-version movement, không tự restoreM11.
Preparation manifest/tests: evidence/M11/softap_ab_preparation_20261223_01/.
6exactlauncher +4retainedconnector mock tests PASS; offlineplan PASS. Chưa nạp hardware.

1. **VM rút vật lý, cutoff OFF.** Hand thả/Neutral. Đóng Android app, PCVoice,
   serialconsole và debugger/CubeProgrammerGUI. Giữ nguồn logic/cáp hiện tại;
   không rútUSBBridge đang cấp5VSTM32, không thêm nguồn. Không chạm Hand hoặcST-Link.
2. Chạy duy nhất lệnh sau trong một terminal:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_m11_softap_ab.py deploy
```

3. Enter xác nhận VM rời ở prompt đầu. Chỉ khi **ACTION — chỉ Bridge** xuất hiện:
   giữ **BOOT**, nhấn/thả **EN**, giữBOOT thêm khoảng1giây, thảBOOT, rồi Enter.
   Không nhấnEN thêm khi đang write/readback. Helper mở port đúngby-path0:2, một
   knownESP32 ROM sync115200, chipmagic/MAC38:3e:51:cb:11:dc, SDK chuyển38400 và kiểmMAC
   lại trước stub/appwrite. Không dùng ttyUSB numbering/auto detect/reconnect.
4. Chờ builtinwriteverification và toàn bộreadback816880byte. Chỉ tiến khi thấy:
   `VERIFIED — BRIDGE full application identity PASS.` và
   `PASS — BRIDGE M10 FULL APPLICATION IDENTITY ONLY.`
   Fullfile phải byte-equal/SHA256
   `9885f88142926d362188123d69a996db16786d651da1ef976a00ef0eb688efb7`.
   Chỉ sau identityPASS helper mới resetBridge vào application. Bootloader/partition/
   NVS/PHY sector không nằm trong vùngwrite/erase[0x10000,0xd8000).
5. SauPASS, **không mở serial, không reset/rútUSB**. Chờ khoảng10s rồi trênphone
   vàoWi-Fi settings: có wheelchair-b-lite không? Nếu có, nối **một lần**, giữ mạng
   khôngInternet và ghiIPv4/gateway. Mong đợi192.168.4.x/gateway192.168.4.1.
   Laptop không nốiAP; APmax1client. Nếu đang tự nối, ngắt connectionwheelchair-b-lite
   trênlaptop trước khiphonejoin (không sửa profile). Không mở AndroidM11 vì M10Bridge
   không hỗ trợ QUERY/softwareMODE; không lấy lỗiappM11 làmBFAIL.

Nếu bất kỳ connect/write/readback lỗi: giữVMrời, dừng, giữ ABORT và báo lỗi/evidence.
Không chạy lại, khôngeraseNVS/flashall, không nạpSTM32 hoặcHand, không tựrestoreM11.
Nếu appidentityPASS nhưngAPkhônghiện hoặcDHCPkhôngđạt, cũng dừng; khôngscan/reset thêm.
NếuAP/DHCPđạt, giữVMrời và báokếtquả để review trước bước quaylạiM11/Android1.2.
Không motioncommand, modechange,ARM,START,K0, microphone hoặcpoweredtest.

Evidence mới, khôngghiđè cácsessioncũ:
`evidence/B_LITE/hardware/m11/softap_ab_m10_deploy_20261223_01/`:
connection.json/magic/MAC/bauds, deployment.log, operations/write.once,
application_readback.bin, byte/SHAresult, actualexit, ABORTnếucólỗi.
Sessionđãtạo bịchặn trướcIO ở lầnchạylại. Toolkhôngcó restore hoặc other-board option.

M11Bridge818288/SHA72e4c6b7… và STM39788/SHA61bf144c… artifacts cònnguyên để rollback
vềsupportedM11 saureview/phêduyệt; không đổi chúng hoặc candidate manifest banđầu.
Hand783168/SHA3e8efccb… và calibrationNVS không được truycập. No build/push.
