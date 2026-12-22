# Current 21/12 — deployment accepted qua recovery

Dùng [VM-OFF command và record tổng hợp](M10_HAND_FINAL_ACCEPTED_VM_OFF_VI.md).
Không chạy lại deployment hoặc legacy recovery. Hand/STM32 full byte/SHA256 PASS;
Bridge approved ROM MD5 +write verification +393216 exact bytes, không full SHA
readback. Các phần deployment/restart bên dưới giữ làm lịch sử; **không reset**
trong thủ tục hiện tại. NVS commit kiểm ngay; restore qua mất nguồn chờ khởi động
được operator cho phép.


---

Nội dung dưới đây là lịch sử, không phải thủ tục deployment hiện tại.

> **Current:** Handsectorrecovery fullidentity đã PASS. Không nạp/reset/readbackHand
> lại đểtiếptục. Dùng [Bridge/STM continuation +VM-OFF steps](M10_HAND_FINAL_CONTINUATION_VI.md).
> Các cảnhbáo HandINCOMPLETE trướcđó giữlịch sử, đã superseded bởi evidence mới.

> **Current:** ROM fullwrite cũng ABORT. Không chạy lại các command cũ.
> [Read-first partial sector recovery](M10_HAND_FINAL_SECTOR_RECOVERY_VI.md)
> đã chuẩn bị, chờ approval; VM vẫn rời, Bridge/STM chưa deploy. Nội dung dưới là lịch sử.

> **Superseded:** recovery19200 compressed cũng đã ABORT, Handapp vẫn INCOMPLETE.
> Không chạy lại command cũ hay Bridge/STM continuation. Dùng
> [ROM không nén recovery mới, chờ duyệt](M10_HAND_FINAL_ROM_RECOVERY_VI.md).
> Giữ nguyên các bước lịch sử dưới đây, chưa phải quyền thực thi lại.

> **Cập nhật sau lần deploy lỗi:** Hand application hiện INCOMPLETE. Không chạy lại
> command deployment gốc hoặc dùng default session đã ABORT. Dùng
> [Hand-only recovery và continuation](M10_HAND_FINAL_RECOVERY_VI.md), chờ approval.
> Sau3identityPASS, các lệnh idle/listen bên dưới phải thêm `--session
> docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_final_continue_20261221_01`.
> Hướng dẫn calibration/VM-OFF vẫn giữ nguyên; chưa được cấp motor power.

# HAND final — deployment đã chuẩn bị, CHỜ PHÊ DUYỆT RIÊNG

Review file/API/mock PASS; **chưa hardware access, chưa deploy/function PASS**.
Giữ3f5c927a/ee76e7f8/68f9a974 và toàn bộ firmware/raw/rollback. Không rebuild.
[Manifest cố định](evidence/M10_HAND_FINAL/build_20261221_01/candidate_manifest.json),
[preparation evidence](evidence/M10_HAND_FINAL/deployment_preparation_20261221_01/verification.json).

## 1 — Chuẩn bị vật lý, chưa chạy cho tới khi được duyệt

VM rút vật lý, cutoffOFF, bánh đứng yên/mô hình cố định không người. Hand đặt yên,
thảdeadman. Đóng Voice/serial/debugger. Giữ nguồn logic/wiring hiện tại, không thêm
nguồn ST-Link/USB vào rail đã có nguồn. Truy dâyUSB đúng board: Handby-path0:4/MAC
38:18:2b:2e:e9:d4; Bridge0:2/MAC38:3e:51:cb:11:dc; ST-LinkSN37FF71064E57343643E71443; MCU UID0053004F/30395119/35353239 từreceipt trước.
Không dựa ttyUSB0/1. Helper kiểm quyền/ownership/uniqueVIDPID-SN, MAC trướcwrite;
chưa thể xác nhận currentUSB/ownership trong review offline này.

## 2 — Một command deploy3app (chỉ sau phê duyệt)

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && bash docs/testing/evidence/M10_HAND_FINAL/deployment_preparation_20261221_01/deploy_once.sh
```

Shell kiểmSHA helper/dependencies trước khi gọi launcher.
Gõ đúng **NAP 3 BOARD VM OFF** một lần, khi đã kiểm vật lý. Không bấm nút/tilt glovekhi
đang nạp. Thứ tựHand→Bridge→STM32. ESP38400/8N1, mộtROMconnect/stub/write, supported
read_flash fullimage;MD5writeverify +byte/SHA256fullreadback. App-only0x10000,
không eraseboot/partition/NVS/wholechip. STM32identifyUID/family/size/SN trước
program/verify/reset, full39316B readback0x08000000; không thay optionbytes.
Mỗi board600s host deploymentbudget; firmware/control deadlines không đổi.
ESP chỉ appreset sau completeidentityPASS, không reset/retry sau mismatch.

Phải thấy lần lượt **HAND/BRIDGE/STM32 full application identity PASS**, cuối
`identity của các board đã chọn ... Chưa functional PASS`. Evidence mặc định:
`evidence/B_LITE/hardware/m10_rf5/hand_final_deploy_20261221_01/`.
Giữ worker logs, actual exit, MAC/UID, readback toànimage và ABORTnếu có.
Folder đã tồn tại thì command từ chối trướcIO, không tự resume/retry.

## 3 — Current VM-OFF gate, không START

Sau3identityPASS, vẫnVMrời/bánh đứng yên, một frozenRAMsnapshot quaSWD HOTPLUG:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && /home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_m10_hand_final.py idle
```

Enter xác nhận. Chỉ ghi diagnostic snapshot-request word, không MODE/ARM/START/K0/
reset hoặc firmware readback nữa. Dùng đúng layout mới88words/version/profile2
(VM rời vật lý, không nhầm với buildVM-inhibited profile1). Cần actualauthorized0,
output_inhibited1, STBY/CCR1/CCR2/PI/drivepermit0, fault0, stateIDLE/READY, feedback
valid và measured stationary≥200ms, **starts=icr_starts=0**. RFmarker không thay thế
các kiểm này hoặc quan sát vật lý. Nếu chưa ready/fault/kháczero thì dừngreview,
không tựclear/reset hay làmgesture để vượtgate. Không theo đuổi thêmdiagnosticcampaign.

## 4 — Calibration, đọc Hand RX trong cùng một terminal

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && /home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_m10_hand_final.py listen
```

Enter xác nhận VM rời. Chỉ HandRX bằng existing single-descriptor57600→115200 init;
không mở Bridge console/Wi-Fi, UARTapplicationTX0, không MODE/START. Giữ toànraw+
timestamps, chỉ hiện important events và status5s. Không tựreopen. Initialpartial/
garbled/backlog không bị gán firmwareFAIL hay functionalPASS. Mởserial có thể tạo
startuptransient/reset Hand do USB/DTR; không thể bảo đảm electricalreset-free.
Không lặp console nếu không đọc được; giữevidence và dừngreview.

1. Chờ2STATUS mới đọc được, Handreleased. Nếu thật sự chưa có validNVS, cần thấy
   `MISSING/INVALID; movement inhibited`, cal0/INVALID không thể cấp movement.
   Nếu recordđãvalid thì giữ nó, không xóaNVS để ép ca missing; ghi ca đó NOTOBSERVED.
2. Đặt **trước** khi click ở Neutralpose mong muốn, giữIMU/mô hình yên suốtgesture.
  2clickngắn (mỗi60–400ms, gap60–600ms), nhấn lần3 giữtới **SUCCESS STORED** (≥3s
   saudebounce). Không cần gõ gì khi giữ. `PREVIEW` không phải success. Chỉ dùng
   SUCCESS mới saugesture vừa làm, không lấy dòngbacklog lúc mở làmreceipt.
3. Thả, chờcal1/NEUTRAL/need_neutral0 và released telemetry. Cal phải không có
   `hand_mode REQUEST`/MODEACK đi kèm. FAILED thìdừng; không retry tự động.
4. Freshauthorization kiểm **chỉpress/release ở Neutral, không tilt**, không cho
   directionalgesture khiVMrời. Host không phát START. Giữcounters0 ởgate cuối.

Hai click đầu vẫn là deadman thật; giữHand cố định để chúng chỉcó Neutralcontrol,
không directional command. Không hứa firmware biết từfirstpress làgesture tươnglai.
Thirdpress/persistence/waitMODEACK được hold/revoke, không được fallthrough movement.

## 5 — Persistence và TripleClick, VM vẫn rời

Ctrl+C đóng RX trước; giữ actualexit130, statusINTENTIONAL_OPERATOR_CLOSURE, không
phải campaignABORT. Sau phê duyệt Handrestart trong scopeVM-OFF: rút **chỉUSBHand**,
đợi5s, cắm lại với nútthả, giữBridge/STM32 chạy. Mở lại `listen` command ởtrên;
đây là hai cửa sổRX theo bước plannedrestart, không auto retry serial.

- Cần `NVS RESTORED` với referencecũ. Startup ở posekhác không được định nghĩa
  reference mới; đưa về Neutralđãcal mớiđược ready. Các lờiRX startup không phải
  bằngchứng chỉ cómột physicalreset; mọibootrecords giữraw, không bịa resetcount.
- Mô hình đứngyên, HandNeutral:3shortpress/releases. Cần `REQUEST gesture=N attempt=M`
  rồi `RESULT` cùngN/M, **outcome=1 known=1 actual=4** choVOICE hoặc **actual=1** choHAND,
  epochkhôngzero. Đây là RFresultđãcorrelate từ centralACK quaBridge, không suy từclick.
  Làm một lần mỗi chiều, khôngđổi khiactive. Nếu đangVOICE trước thì thứtự đảo.
- Thirdshort có thể hiệncalPREVIEW/CANCELLED: đó là hủy preview, không NVScommit;
  switch thànhcông phải bằngcorrelatedRESULT. Thirdholdcal không được modeREQUEST.
- Ctrl+C đóng RX, chạy lại `idle` để kiểm hiệnoutputoff/stationary vàcounters vẫn0
  trênSTM32khôngrestart. Giữ toànraw để review; chưa tự ghi hardwarePASS.

## 6 — Powered chỉ sau reviewVM-OFF và phê duyệt riêng

Mô hình khôngngười, bánh nâng/cốđịnh, nguồn/cầu chì/cutoffđãan toàn, cutofftrongtầm
tay. Poweredidle trước; HAND F/B/L/R, deadmanreleaseSTOP, Backward13° usability;
turn actualCOMPLETED, không claim ground90°. Một sustainedF **hoặc** B35s chỉ khi
motor/driver/fixturephù hợp: operatorgiữ, đúng1generation/START qua30s, thảSTOP.
Không auto hold/reSTART; bất thường/fault/loss thì cutVM, dừng, không giữ đểđủgiây.
StationaryTripleClick→actualVOICEACK, normalapp một movement speech/manualconfirm+
spokenSTOP compatibility. Cắt/rútVM trước `/quit`. Không rider/ground/chẩn đoán rộng.
VOICEuncertainty/BLOCKED bất thường:cutVMngay, không `/resume`/retry. IWDG/sensor
physical/continuous thermal/physicalNVS-powerloss acceptance cònchờ.

## 7 — Nếu deployment lỗi

GiữVMrời; dừng ởABORT, không chạy lạicombinedcommand, không tựrollback. CácboardPASS
vẫn giữPASS riêng; boardwrite_may_have_occurred=True có thể partial, không coi appcũ
còn bootable. Review kết quả/actualexit/laststage trước khi chọn recovery.

Rollbackapp sẵn trong manifest: Handf463b1d8…/776816, Bridge2a6da194…/816864,
STM2bc85095…/39084, archive97members đãrestoreverified. Nếu được duyệt riêng, rollback
**chỉ board cần thiết** bằng freshsession, ví dụHand:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && /home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_m10_hand_final.py rollback --board hand --session docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_final_rollback_hand_20261221_01
```

Prompt **ROLLBACK HAND VM OFF**; Bridge/STM32 không ghi trong ví dụ này. Dùngboard
bridge/stm32 +freshsession khác chỉ khi đượcduyệt. CũngverifyMAC/SN/write/fullreadback;
không eraseboot/partition/NVS. Chỉrestorecả3 nếu review kết luận cần. OldHandrollback
có oldautocal behavior, oldSTM có30s cap, không xóa recordNVS mới. Handmới +oldBridge
không cho manualcal, nên phải cânnhắc compatibility trướckhi rollbackriêngBridge.
Không chạy rollbackvì chưa có functionalPASS nếu không có lỗi thật. Không push.
