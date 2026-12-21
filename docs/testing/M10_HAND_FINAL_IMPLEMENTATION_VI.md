# Final HAND Phases2–5 — software/build closeout

**IMPLEMENTED / SOFTWARE-TESTED / BUILT — NOT DEPLOYED/HARDWARE-VERIFIED.**
Không hardware access/reset/readback/flash/push. Giữ Voice checkpoints134f4016 và
cc171ab2; VOICE development không mở lại, intermittent feedback silence còn limitation.
Hand checkpoint3f5c927a; continuous STM32 checkpointee76e7f8.

## Quyết định cuối

Giữ Triple Click, không Four Click. Debounce20ms, short60–400ms, gap60–600ms,
sequence≤2000ms, request chỉ sau thirdrelease debounce. Thirdpress sau2click được
reserve trước ordinarycontrol; prepare candidate, giữ3s sau debounced press mới
commit. Timerhold tách khỏi timer2s/press400ms. Shortthirdrelease không cal; longhold
không mode; duration không thuộc hai nhánh thì hủy. Normal deadman không prefix
không bị thêmdelay. STOP-release vẫn chạy/publish trước observer. Gesture cancel,
cal success/fail, modeACK đều không cấp motion; release/Neutral/freshpress bắt buộc.

Calibration tách candidate khỏi referencegood. Dùng samplevalid/fresh sau final
mountV2; existing settle/window kiểm spread≤6°,RMS≤2°,gyro mean≤5dps/excursion≤8°,
thêm wholehold bounding và sample continuity; invalid/unstable/missingdata reject,
không retry trong hold. New reference không phải khớp oldNeutral. Boot chỉ restore
record, khôngautocal; missingref giữ inhibit. Sampler soleowner, static mailboxes
request/result; thao tác NVS không chạy trong RF/STOP task.

Record24bytes: magic/version1/mount-profile/pitch-rollfloat32/CRC32. Kiểm length,
version/profile,finite/range/integrity. NVS standard set_blob/commit/readback, namespace
hand_neutral, reference/previous. Backup old validated blob trước replacement; không
erase/auto-repair. FailIMU không write; failpersist không apply candidate, previous
good record vẫn recoverable. Sau interruption chỉ restore complete valid old/new,
không lấy poseboot làm reference. Không tuyên bố đã physical power-loss/NVS tested.

Backward entry13°, Neutral12°, F/L/R14°, dwell40/120, diagonal/max60° và invalid-pose
recovery giữ. HysteresisBackward1° là candidate đã được hosttest, ergonomics hardware
chưa acceptance. NVS/mount/profile validation áp đúng finalmountV2 hiện có.

## Compatibility need: vì sao Bridge cũng bị ảnh hưởng

Source `app_b_lite.c` trước chiếu IDLE cho mọi STATUS, kể cảRUNNING. Dùng oldIDLE làm
calibration admission là sai. Minimalchange giữ RF5/46bytes: READY=HR_OUTPUT_OFF khi
central nonrunning/inhibited, RUNNING khi active; FAULT vẫn có released-proof cho
K0. Hand mới chỉcal khi markerfresh +rawIMUvalid; oldBridge IDLE không enablecal.
Không đổi layout/CRC/protocolversion, stationaryMODEACK/anti-replay, STOP/revocation,
VOICE session correction hoặc deadlines. ActualBridge nativecases kiểm payload và
ordinary/release/loss/VOICEmodebehavior. Không phải redesign/reopenVOICEdebug.

Marker là **logical output-off**, không encoderstationary witness. Operator vẫn
phải mô hình đứngyên/VMrời khical; không suy ra physicalwheelstationarity từ RF.
Không triển khai Hand-only với oldBridge rồi kỳ vọngmanualcal hoạt động. OldHand
vẫn wirecompatible vớinewBridge. Deployment cầnreview coordinated3app candidates.

## Continuous chỉ HAND F/B

`B2_HAND_CONTINUOUS=1`: adapter `continuous_hand` chọn đúng sourceHAND vàintentF/B,
per-step existingeligible/rx/session/proof/deadman. Backend API riêng validate initial
ARM/stationary/generation/request trong finiteenvelope, rồi giữ mộtrun dưới live
HAND authority, khôngduration expiry; không largeconstant, không periodicSTART.
STOP/off/fault xóa continuousflag. Mấtproof/modechange/invalid/Monitor/encoder/PI
và loop/serviceguards vẫnrestrict trướcoutput. HANDturn90°/finiteexistingbudget,
VOICE4s/ARM500ms không thay. Không có độc lậpCPUhang protection được bổ sung.

## Focused host results

26 normal/sanitizer executions PASS, receipts tại
`evidence/M10_HAND_FINAL/software_20261221_01/`. Portable cal/NVScodec+fakeIO/missing/
restore/corrupt/failwrite/interruption, Backward/hysteresis, thirdhold/Triple timing;
actual Hand mainloop no-ref/oldBridge/RUNNING/active-mid-hold/normalTriple;
actual Bridge7ordinary/release/loss/VOICEmode cases; realadapter/backend F/B35s,
wrap/release/proofloss/no-restart/fault +VOICE4s/turnscope; retainedmotion10cases/
1100checks normal+san, retainedTriple64groups/664checks normal+san. Fresh GCC builds,
không cached native binaries hoặc hardware PASS. Existing M7 historicalhashfreeze
không phù hợp core được duyệt thay đổi; guardfile đó không bị sửa/bypass để giảPASS.
Executable safetychecks đã chạy; failedtestfixture receipts trước được giữ.

## Build và pin

Mỗi affectedboard một targetbuild, jobs1 qua existing RF5 builder optionhand-final.
STM32_OBSTACLE0, VPD1 giữ, B2_ALLOW_VM1 profile vẫn safe-boot STBY/PWM off, motorVM
không nối. Source commit/hash/config và actualcompiledefs trong manifest.

| Board | App bytes | SHA256 |
|---|---:|---|
| Hand | 780592 | `56f487f3eaeb4a6e5269da16d2c342df7d044b6436c6b5736c6bf59751ba7666` |
| Bridge | 816880 | `9885f88142926d362188123d69a996db16786d651da1ef976a00ef0eb688efb7` |
| STM32 | 39316 | `985030277f65557a6214b7fc8eaf59e1b1e40e58b08bb2e7e928085aa35531c1` |

Compilererrors/warnings0. ESP SDKconfigure có existing Kconfig `visible if` warning,
đã giữ trong receipts; STMcompilerGNU14.3.1, ESPIDF5.4.1/Xtensa14.2/esptool4.13.
HandstaticDRAM(data+bss)40160B; Bridge51672B; STMdata+bss10100B (không gồm mọiheap/
stack/section). Hand appfree267984B, Bridgefree231696B trong1MiBpartition.
Hand mainframe688B/stack3584, IMUframe256/stack4096; manual_sample144/hm_store_save112B.
Đây là compilerframes, không measuredHWM/call-chainWCET. Library/NVS/RFheap runtime
và actual thermal/mechanical/groundangles chưa được suy ra từ builds.

[Candidate manifest](evidence/M10_HAND_FINAL/build_20261221_01/candidate_manifest.json),
[archive inventory](evidence/M10_HAND_FINAL/build_20261221_01/archive_inventory.json),
[hardware plan](M10_HAND_FINAL_HW_RUNBOOK_VI.md).
Current deployedrollbackapps vẫn Handf463b1d8/776816, Bridge2a6da194/816864,
STM2bc85095/39084, hashesrechecked. Newgeneratedbootloader không phải deployscope;
retainedpartitiontablehash khớp, app-onlyfuturedeployment không eraseboot/NVS.
Không đổi wiring/GPIO/encoder/VoiceASR/PCMODE_WAIT. Archive mới fullrestoreverified,
originals giữ; Git lưusource/tests/manifest/receipts, không commitbuildcache/binaries.

Next: reviewmanifest, approvephysicaldeployment riêng; VMoff calibration/restore/
Triple disambiguation; review xong mới securedriderless raised-wheelbench vớicutoff,
35smanual continuous +releaseSTOP, minimalVoicecompatibility. Không thửground/rider
hoặc prolongedpowered tự động. Sensorphysical/IWDG deferred; M11optional. SauHAND
hardwarePASS mớiđến sensorintegration khi cómodule, minimumessentialfault/no-restart,
physicalspeed/90° measurements vàthesisrelease; không broadcampaign.
