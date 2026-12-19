# M10 — checkpoint mô hình vật lý,20/12/2026

## Operator observations mới

Operator xác nhận mô hình đã chạy trên nền: HAND Forward, Backward, Left, Right
hoạt động; stationary Triple Click HAND→VOICE và VOICE→HAND hoạt động. PC nhận
actual central ACK VOICE/STOPPED/IDLE. Đây là lời xác nhận chức năng của operator;
chưa có capture ground telemetry/video/đo góc/đo STOP latency mới để independently
instrumented acceptance hoặc gán timing, số START hay duration.

VOICE: STOP được nhận, các movement chưa nhận được đáng tin cậy. Microphone app
báo recognition timeout và unhealthy worker nhiều lần. Chưa claim powered ground
VOICE movement hoặc recognition reliability. Cần đọc event logs trước khi đổi
tham số; hai threads và ASR budget2s là cấu hình launcher hiện tại.

## Evidence và giới hạn được giữ

- Input recovery sau một Hand USB cycle: central VALID released proof/READY,
  accepted372, zero START; calibration inferred qua deployed gate, không direct cal1.
- Assembled Forward observer vẫn ABORT trước action: Bridge-source STOP, source
  revocation, không START/output. Operator xác nhận VM đã nối/cutoff OFF. Ground
  observations mới không giải thích hoặc đổi verdict failure này.
- Trước đó mọi FAIL/ABORT/INTERRUPTED giữ nguyên, bao gồm F-01 chưa closed,
  intermittent ELIGIBILITY_LOST và M10-XSTOP-ACK-01. Source protection không bị bỏ.
- HAND/VOICE bench và stationary switching scopes đã closed được reuse. Chưa có
  communication reliability, loaded motor-current/thermal, measured90° ground
  accuracy hoặc whole-system safety acceptance. IWDG/WWDG và physical obstacle
  integration vẫn deferred; deployed STM32_OBSTACLE=0 không bảo vệ vật cản.

## Git và retention

Không đổi firmware hoặc tools/voice. Reuse Hand diagnostic5b6f6d88/f463b1d8…475ee56,
BridgeRF5 a66b6413…488c, STM32F-01 d839cf56…627a và PC indoorV3.
Bảy retained full-readback images kiểm offline, không đọc lại thiết bị.

[Local archive](../../archives/m10_physical_prototype_20261220_01/README.md) theo
[EVIDENCE_RETENTION](EVIDENCE_RETENTION.md):267 members,490817bytes compressed,
SHA-bound inventory và full temporary restore PASS. Bao gồm raw debug/recovery/
idle-ABORT và cả năm voice_standalone logs, không đổi original paths/bytes. Các
pre-checkpoint document copies trong archive là lịch sử; final Git docs ưu tiên.
75 retained historical payloads SHA/size PASS. Archives/branches/tags trước giữ
nguyên. Clone Git cần mang theo archive và các deployment/model dependencies.

Selective staging chỉ current docs, observer/mocks/wrappers và concise metadata.
25 older unreviewed helpers và ba generated preimages còn local/untracked có
inventory; không giấu source hoặc stage chúng để làm status đẹp. Tracked/index
sẽ clean sau checkpoint; preserved untracked không có nghĩa discarded.
[Before/preservation audit](evidence/M10_REPOSITORY_CHECKPOINT/physical_20261220_01/).

## Tiếp theo: review-only

Phân loại event logs Voice; đọc actual deployed Hand thresholds, calibration,
Triple state machine, authority/rearm và HAND duration. Chốt design/parameters với
operator trước mọi thay đổi. Không build, flash, reset, hardware action hoặc push.
