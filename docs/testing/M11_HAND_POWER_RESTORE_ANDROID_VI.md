**Latest23December:** Bridge M11 restore đã PASS. Không chạy restore lại; dùng
[Android1.3/PWM candidate runbook](M11_FINAL_ANDROID_PWM_RUNBOOK_VI.md). Hand vẫn phải
luôn có nguồn, raw kết quả cũ giữ nguyên. Android1.2 đã có3spokenSTOPACK vàrealFAULT;
không quyFAULT choVMoff hoặc feedbacksilence. APK1.3hardwaretest cònpending.

# M11 — Hand phải có nguồn; restore Bridge rồi kiểm Android1.2

## Phát hiện được ghi nhận, không điều tra lặp

Operator đã tắt/bật nguồnHand và tái hiện: HandOFF→wheelchair-b-lite mất,
HandON→APhiện lại; Hand dùngnguồnđộc lập laptop cũng khôi phục. Điều kiện này được
operator quan sát ở cảM10/M11. Không có timed repetitions/packet trace mới; không
bịa số lần, causal timing hoặc tuyên bố đã tìm chính xác lỗi driver. Đây là condition
vận hành đã tái hiện, không chứng minh tất cảscanABORT cũ có cùngnguyênnhân vì trạng
thái nguồnHand trướcđó không được ghi nhất quán. Giữ nguyên toàn bộ outcome cũ.

Source/build config đã kiểm: Hand STA-only/ESP-NOW; Bridge APSTA/SoftAP, cảhai fixed
channel6 và peerMAC allowlist. Không có Hand-channel-following code; RX kiểmchannel6,
không phải Hand ra lệnh tắt/bậtAP. Bridge initAP độc lập nhậnHand; không có explicit
AP-off gate khiHand mất. Genuine STATUS challenges vẫn được publish tớiHand mỗi40ms
khi cácguard cho phép, cùngradio/driver/task/buffers vớiSoftAP. HandOFF có thể làm
MAC retry/airtime/driver scheduling thay đổi; phù hợp observation nhưng **chưa chứng
minh nguyênnhân nội bộ**. Callback failure chỉ đếm tronglatestpolicy; sourcefreshness/
STOP/authority vẫn giữ. UDP socket có thể bị faultgate, khác vớiAP beacon bị tắt.

Không kết luận BridgeRFhỏng; khôngeraseNVS, đổi channel/powersave hoặc sửa firmware.
Không thêm capture hoặc power-toggle test. **Operational limitation: Hand luôn phải
có nguồn trước readiness và suốt PC/Android VOICE.** Chưa hỗ trợ chấp nhận standalone
VOICE khiHand unpowered. Dùng nguồnHand độc lập đã đượcoperator thử; không đổi rail
hoặc chồng USB+externalpower chưa được kiểm. KhôngrútHand để dànhUSB choADB nữa.
NếuHand/linkmất khiđangvận hành, giữ existingSTOP/failclosed và physicalcutoff; không
claim hardwareloss-stop timing mới được đo. Intermittent ACTIVEfeedback vẫn separate
unresolved reliability limitation, không gọi issueđó đãfixed nhờ powerHand.

## Restore đúng một Bridge application M11 — không build

Đã review actualM10AB deployment: full816880byte/SHA9885f881… readbackPASS, exit0,
MAC đúng. Sourcefiles được hash-inventory và giữ nguyên. Restore target:

- Existing M11Bridge:818288byte, SHA256
  `72e4c6b770b184b885d8754cb32f4e77af9023395c2ffc12d6b2fabc593e5a9f`.
- Chỉapp0x10000; erase-sector footprint[0x10000,0xd8000). Khôngeraseall/NVS/PHY,
  bootloader/partition. M10/M11/rollback artifacts và oldABORT vẫn giữ.
- STM32M11 và Handfirmware/NVS không được truy cập/nạp/reset bởitool.
- Reuse unchanged knownESP32 ROM115200→38400/MAC +writeverification/fullreadback.
  Không autodetect-securityprobe/reconnect, retry hoặcautomaticotherrollback.

VM **rút vật lý/cutoffOFF**, Hand **cónguồn liên tục**, thảdeadman/Neutral. Đóng
Androidapp/PCVoice/serial/debugger. Giữlogicpower và USBBridge; không thêm targetpower.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/restore_m11_bridge.py deploy
```

Enter xác nhậnVMoff/Handpowered. KhiACTIONchỉBridge: giữBOOT→nhấn/thảEN→giữBOOT thêm1s
→thảBOOT→Enter. Không nhấn thêm lúcwrite/readback. Chờ:
`VERIFIED — BRIDGE full application identity PASS.` và
`PASS — M11 BRIDGE FULL APPLICATION IDENTITY.`
Write100% chưađủ; saufullbyte/SHAreadbackPASS helper mới resetBridge vàoapplication.

Freshsession: evidence/B_LITE/hardware/m11/bridge_restore_m11_20261223_01/.
Lỗi connect/write/readback: dừng, giữVMoff/Handpowered, khôngchạy lại/nạpboardkhác;
receipt/exit/ABORT giữ nguyên. Không openconsole/SWD/trace hoặc reset thêm sauPASS.
Preparation manifest/logs: evidence/M11/bridge_restore_hand_power_20261223_01/.
5focusedassembledmock testsPASS; không thêmfirmwarebuild hoặc hardware bởiCodex.

## Android1.2 bình thường, VM-OFF

APK1.2 đãinstalled/hashoperatorPASS; khônginstall/build lại.

1. GiữHandpowered, VMrời, PCVoiceđóng. Chỉphone nốiwheelchair-b-lite (APmax1client),
   giữmạng khôngInternet. Không lặpscan/observer; nếuAPvẫnmất vớiHandON thìdừngbáokếtquả.
2. Mởapp, chờ **Connected · actual central feedback**, khôngUNKNOWN/STALE/FAULT.
   ListeningOFF; Handthả/Neutral. BấmHAND, chờactualHAND/IDLE; sauđóVOICE, chờactual
   VOICE/IDLE. Đây là rebind/releasedHand-proof gate sauBridgeboot, khôngmovement.
   Refused/timeout: dừng, khôngnhấn liên tục, khôngclearfault/K0. Không lấyUIbutton
   làmACK hoặc coiHandpowered tự nó là authorization.
3. BấmSTOPđỏmộtlần, chờSTOPPED vàfreshVOICE/IDLE. Appphải cóactualstationary/outputoff,
   noauthority/nofault trước speechpreparation. ChỉsauđóStartListening, chờprofile/
   miccalibrationREADY; khôngnói trongcalibration. Nói **Stop**hai lần, nghỉgiữahai lần.
   Khôngnói hướng vìM11tựARM/START, khôngmanualconfirmation, dùVMrời.
4. StopListening. NếuASR_ERROR tựphátsinh, cóthểexplicit **Recover speech · VM OFF**:
   workerphảithoát, oldaudio/commandsđãbỏ vàfreshcentraloffproof. RecoverygiữListeningOFF,
   khôngreplay; chỉbấmStartListeningmới nếuđượcgatecho phép. Khôngcốgâylỗiđểtest.
   GenuineBLOCKED/UNCERTAIN/FAULT: dừng; Recover speech không đượcvượt latch.
5. GiữHandpowered tronglúccắmphoneADB, lấylogs bằnglệnh dưới. Reviewactualphone
   ASR_PROFILE/SELECTED vàASR_BEGIN/END/queue/timings, STOPorigins vàfreshcentralACK.
   ChưaclaimphoneASR/activeSTOP hardwarePASS từmock hoặc từviệcrestoration.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
m11_android_review=$(mktemp -d "$PWD/docs/testing/evidence/B_LITE/hardware/m11/android12_hand_on_XXXXXX")
.m11-deps/android-sdk/platform-tools/adb -d pull /sdcard/Android/data/org.thesis.voice/files/sessions "$m11_android_review/"
printf 'Evidence: %s\n' "$m11_android_review"
```

Khôngpoweredtest/ARM/START trongtask này. M11hardwarecloseout/checkpoint sau actual
Androidresult; khônggiữ dựánđểtốiưutoàn bộcoexistence. SauM11 practicalPASS mới đến
front/rearobstacleintegration; chưastartobstacle hoặcclaimdeployedprotection.
