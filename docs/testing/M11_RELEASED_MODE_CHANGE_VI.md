# M11 — đổi HAND/VOICE bằng released-deadman proof, không dùng Neutral

Baseline: develop `defc22b3`. Operator đã cài APK1.3 và nạp STM32 cap30% full
application identity PASS tại `evidence/B_LITE/hardware/m11/pwm30_deploy_20261223_01`.
First-fault lưu trước flash valid/origin/monitor_reason/tick đều0. Hand và Bridge
vẫn là các image được chấp nhận trước đó. Không đọc lại board để xác nhận thông tin
này; receipt và readback lưu trên đĩa được kiểm hash. Mọi lỗi/lịch sử vẫn giữ nguyên.

## Predicate thực tế và thay đổi

| Chặng | Trước | Candidate mới |
|---|---|---|
|Hand click observer|`neutral=link && valid && !transitioning && command==0`; manual short3 cần mode_prefix giữ Neutral|`mode_safe`: RF fresh, mailbox/sample/raw IMU valid, sample≤40ms, reference tồn tại, chưa moved, central context OUTPUT_OFF; không xét góc/Neutral/direction|
|Hand request assembly|neutral && released, post-challenge sample|mode_safe && raw released && debounce RELEASED; vẫn post-challenge, assembly200ms, UI500ms|
|RF input witness|Không có proof nút độc lập|Piggyback flags16/32 trên report hiện hữu: raw validity và HELD; debounce riêng20ms, mọi LOW phủ định released ngay. Không thêm RF packet hoặc đổi period|
|Bridge|Report HAND được lọc khi VOICE/chuyển mode; release gắn motion lease|`hr_bridge_input` kiểm identity/session/challenge/seq/sample/queue, watermark riêng; không tạo/renew motion lease. Chỉ forward proof riêng khi idle, không ARMED/ACTIVE VOICE|
|Physical coordinator|STOP→STATUS→MODE|STOP→fresh STATUS và released proof thuộc epoch sau STOP đã thực sự submit UART→MODE. Không retry MODE, hạn500ms giữ nguyên|
|STM32|`hand_released` từ source_released/Hand motion RX; software chỉ yêu cầu khi selected HAND; direct MODE có thể revoke rồi chọn|Proof nút riêng ở cả HAND/VOICE: RX<200ms, central beacon<120ms, identity/session/sequence đúng. Đổi mode cần stationary backend, output-inhibited, không authorized/intent/VOICE ARM authority, không FAULT; thu hồi epoch và clear proof sau ACK|
|Android|HAND→VOICE cần hand_released; thông báo nhắc Neutral|Cả hai chiều cần actual released witness; không có pose/Neutral predicate phía Android; kiểm off/stationary/no-authority/no-fault/fresh status như cũ|

UART flags8/16 là mode-input validity/HELD; RF flags16/32 là cùng witness phía RF.
Giữ wire3/RF5 và chiều dài/CRC; đây là extension schema cần **cả ba board cùng
candidate**. Input identities có watermark/retired peers riêng. Idle peer reboot retire epoch
rồi đòi proof mới; peer change không được retire VOICE khi đang có authority.
Metadata này không phải Neutral, không đưa vào `released`, `have_rx`,
`hand_neutral` hay K0 proof; không làm mới KEEP/Voice health. Regular HAND reports
vẫn qua motion lease và state machine cũ. Legacy report bits vẫn được hiểu như cũ.
Bridge/STM32 cần đổi vì nếu chỉ bỏ Neutral tại Hand/UI thì VOICE không có proof nút
fresh độc lập, hoặc sẽ lẫn input witness vào authority/freshness chuyển động.

Giữ STOP ở first raw HIGH và priority UART/UDP; restrictive MODE OFF vẫn có thể
revoke khi đang held/active như trước. Restricted F-01 recovery API giữ nguyên fault
latch/K0 điều kiện; mode bình thường không có ngoại lệ FAULT. Expiry của motion
proof đã retire không được biến thành "Neutral" hoặc xóa proof nút fresh thuộc epoch
mới; mọi revoke/fault/epoch change thật vẫn invalidates witness. Không nâng deadline.

Short3 chỉ phát request sau release3 đủ20ms. Ngoài Neutral, Hand reserve từ raw LOW
đầu tiên; sau short release1 các press còn lại được giữ khỏi motion path. Một ordinary
HAND press đã được Neutral-qualified vẫn giữ responsiveness cũ: nếu người dùng cố
ý giữ và tạo direction trước khi có short-click prefix, đó là HAND input, và khi đã
moved thì gesture không còn đủ stationary admission, không được đổi mode. Không có
buffer/replay movement sau gesture. Khi ACK HAND, reset local authorization; central
revoke epoch: release→Neutral qualification→fresh press vẫn bắt buộc.

Không sửa MPU6050 acquisition, calibration/NVS algorithm, mapping, Backward13°,
Neutral12°, PI/PWM source hoặc motion thresholds. Third hold3s vẫn là calibration
riêng chỉ qua admission đã duyệt; first-reference và reference-preservation giữ nguyên.

## Build và verification

Manifest authoritative: `evidence/M11/mode_release_20261223_01/deployment_manifest.json`.
Chỉ dùng publish_pair Hand/Bridge và publish30/40/50 STM32 được pin ở manifest.
Giữ các interim build/check failures ở namespace cũ; không deploy các image khác.
Bản Bridge trước final bị source-identity guard loại; một review bổ sung giữ
restrictive OFF semantics và raw-valid/unclassified input đã được test trước release.
Các artifact cũ và rollback cap30% giữ nguyên; không tự rollback.

APK1.4 giữ ASR, automatic execution, continuous listening, STOP, MODE_WAIT và genuine
FAULT/UNCERTAIN latch của1.3. JUnit56 executions PASS. Native regression dùng actual
Hand/Bridge main loops, real RF/central codecs và fake IO; gồm outside-Neutral hai
chiều, mixed/unclassified input, released vs Neutral, held/stale/FAULT/active/ARM
refusal, epoch/seq/tick-wrap, immediate STOP, no START, fresh movement authorization,
calibration/NVS/backward và M11 Voice paths. Đây là software/mock, chưa hardware PASS.

## Operator — deployment, VM luôn rời

Đóng Android/PCVoice/console/debugger. Giữ Hand có nguồn/thả; logic Bridge→STM32 và
ST-Link như hiện tại, không thêm target power. Review manifest rồi chạy:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_m11_mode_release.py deploy --cap 30
```

Tool nạp **STM32→Bridge→Hand**, default30% đúng baseline vừa triển khai. Cả ba đều có
thay đổi cần thiết. Không chỉ nạp Android hoặc Hand trong bộ này. Identity SN/UID và
MAC/by-path cũ giữ nguyên; application-only, full byte/SHA256 readback bắt buộc.

- STM32: ST-Link37FF71064E57343643E71443, UID0053004F/30395119/35353239, full readback.
- Bridge:0:2, MAC38:3e:51:cb:11:dc. Khi tool nhắc: **giữ BOOT → nhấn/thả EN → chờ1s
  → thả BOOT → Enter**. ROM115200→38400, application write/verify/full readback.
- Hand:0:4, MAC38:18:2b:2e:e9:d4. Automatic ClassicReset/ROM115200→19200; đọc trước,
  chỉ ghi sector khác bằng ROM uncompressed, verify full app và bytes ngoài app.
  Giữ NVS/boot/partition. Có một handoff ROM read→write được lên kế hoạch; không retry.
  Timeout deployment Hand2400s như helper cũ, không phải runtime safety timeout.

Bất kỳ lỗi: dừng, giữ VM rời/evidence; không chạy lại hoặc tự rollback. Chưa có phê
chuẩn powered từ deployment PASS. Session mặc định `.../m11/mode_release_deploy_20261223_01`.
Nếu đổi cap40/50 sau review, chỉ nạp STM32, bắt buộc có acceptance bộ mới:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_m11_mode_release.py deploy --boards stm32 --cap 40 --prior-session docs/testing/evidence/B_LITE/hardware/m11/mode_release_deploy_20261223_01 --session docs/testing/evidence/B_LITE/hardware/m11/mode_release_pwm40_20261223_01
```

Cap50 tương tự `--cap 50` và session mới `mode_release_pwm50_20261223_01`; không nạp
lại Hand/Bridge. Chưa có current/thermal acceptance cho40/50; task này không cho
phép powered hoặc đổi gain/target.

Cài APK mới sau khi bộ firmware PASS, giữ Hand powered:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
.m11-deps/android-sdk/platform-tools/adb -d install -r docs/testing/evidence/M11/mode_release_20261223_01/artifacts/Wheelchair-Control-M11-1.4.apk
```

## Kiểm VM-OFF ngắn

1. Không mở Listening/PCVoice. App actual mode/IDLE/no-fault, thả deadman; không cần
   trở về Neutral cũ. Chạy snapshot trước:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_m11_mode_release.py idle
```

2. Giữ Hand tại một góc ổn định ngoài Neutral, nút thả. Dùng Android đổi HAND↔VOICE;
   cần actual central ACK đúng mode, không motion/FAULT, không chỉ UI button highlight.
3. Cùng góc đó, ba click ngắn bình thường (<2s tổng) để đổi mỗi chiều. Chỉ được ACK
   sau release3; không nhấn giữ3s (đó vẫn là calibration). Không có movement START.
4. Khi actual VOICE, giữ deadman và yêu cầu HAND bằng app: phải REJECT; thả để proof
   mới cập nhật. Không cố tạo FAULT/stale/running bằng hardware; các negative này đã
   có focused host tests. Không thử fresh press+direction sau Neutral khi VM OFF.
5. Kết thúc chạy lại cùng lệnh idle: output-off, encoder stationary và starts/icr_starts
   vẫn0, cùng boot. App logs giữ ở sessions như bình thường. Không power-cycle/reset
   để làm sạch số đếm hoặc đạt gate. Fault/UNCERTAIN/unexpected motion→dừng/rútVM,
   không retry. Hand reference/calibration đã chấp nhận không cần làm lại.

Sau review scoped VM-OFF result mới quyết định bước powered; giữ các limitation
VOICE feedback silence/Hand-powered SoftAP và các historical ABORT nguyên trạng.

## Artifact cuối và kết quả chốt

Native mode/main-loop36 executions +calibration/NVS2 +M11 Voice/control28 PASS;
Android56 JUnit executions, exact deployment7mock tests và offline plan PASS.
Không coi host/mock là hardware acceptance. Source chưa commit để review; không push.

|Artifact|Bytes|SHA256|
|---|---:|---|
|Hand|783824|`1d1458abf60489c2f10a4ff8af80596956d0e12fca73214b1bedbd402e2b0585`|
|Bridge|819472|`2a948daf74f36ca015079d9e6c4f748bd6e8976fd28aa805c3e0ac269fcf148f`|
|STM32 cap30%|40188|`3e9563f0517e72c958be300f71fe86098d1be7ebfbf0cc5e7923cf99664a5939`|
|STM32 cap40%|40188|`786ab0a5c4d6574bf963f7aa73c7beec01d229f8ef941f3df7d9dc5176308d47`|
|STM32 cap50%|40188|`b3bd869d058e5518c2198f07c6a0b9f18d7598b335399a9a02193f238d3f53c9`|
|APK1.4|73818123|`9e2c48c9c7305bef5dbf8f526f47f6b489c7ad7b789cdbd143c62817415c5af4`|
