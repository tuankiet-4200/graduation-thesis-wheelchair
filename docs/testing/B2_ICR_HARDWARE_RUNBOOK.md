# B2 Hand Motor Integration — operator-led hardware runbook

Prepared SOFTWARE-ONLY,11/12/2026; completed across midnight. **NOT EXECUTED.**
Operator + ChatGPT thực hiện; Codex không duy trì live capture.
Không sửa/rebuild firmware giữa hardware tests. Không tự kết luận B2 hardware PASS.
[Software closeout](B2_ICR_SOFTWARE_CLOSEOUT.md),
[manifest](evidence/B2_ICR/software_20261211_01/final_manifest.json).

## Quy tắc chung

- Chỉ bắt đầu khi operator chủ động mở hardware phase. Mọi flash đều khi VM ngắt vật lý,
  Hand nhả/Neutral và K0 nhả. Không lấy việc sở hữu linh kiện làm bằng chứng đã lắp.
- Chọn đúng board: Hand nối MPU6050/glove; Bridge nối UART sang STM32; STM32 có K0.
  UART PA2→Bridge GPIO16, Bridge GPIO17→PA3, common GND. Giữ GPIO27 Hand.
- STM32F407VETx, clock16MHz; PWM TIM4 PSC0/ARR799=20kHz cấu hình, PD12/PD13;
  STBY PD2/external pull-down; AIN PD0/PD1, BIN PD3/PD4. Encoder A TIM2 PA0/PA1,
  B TIM3 PA6/PA7. A RIGHT/−1, B LEFT/+1. Không đổi wiring/polarity/phần mềm để làm PASS.
- Gains4/10, cap200permille, encoder10ms/speed100ms, PI20ms, startup440ms/no boost.
  Geometry: track120mm measured; diameter43mm/CPR1400 nominal.
- Motor permission là profile compile-time + ICR authority + Motion permit + monitor/PI/driver gates.
  VM-OFF profile luôn STBY LOW/CCR1=CCR2=0, dù logical command/PI có hoạt động.
- Run hiện có tối đa4s; pivot kết thúc tại90° encoder-derived. Refresh không gia hạn run này.
  Completion/timeout thu hồi intent/session; không tự nối run mới. Đổi hướng hợp lệ
  ngắt output trước, chờ stationary200ms theo feedback rồi tạo request mới.
- FAIL/safety violation: **nhả Hand, ngắt VM vật lý ngay**, giữ raw evidence và dừng case bị ảnh hưởng.
  Không reset/K0 lặp để che lỗi. Capture kết thúc không phải lệnh dừng motor.
  Artifact mismatch/identity không rõ: dừng trước flash/energize.

## A1 — chuẩn bị VM-OFF và identities

Kiểm VM ngắt thật, logic được cấp đúng, GND/UART không đổi; kiểm lại motor/encoder wiring khi cần.
Giữ glove đúng Neutral, Hand/K0 nhả. B1 artifacts được giữ nguyên cho ESP32, không cần rebuild/flash lại.
Local hashes (không chạm board):

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_hardware.py --verify-local
```

Nếu cần xác nhận ESP identities trực tiếp, nhóm sau đọc app slots, có thể reset ESP qua ROM loader;
chỉ chạy lúc VM OFF trước calibration. Paths là mapping đã xác nhận của host này; nếu USB đổi,
đối chiếu board labels/MAC Hand38:18:2b:2e:e9:d4, Bridge38:3e:51:cb:11:dc trước khi thay port.
Không tiếp tục khi port/board identity không rõ. Mỗi nhóm tự khởi tạo environment và output directory:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash -c '
set -eu
source /home/kietnt/esp/esp-idf/export.sh >/dev/null
mkdir -p docs/testing/evidence/B2_ICR/hardware
b2_ids=$(mktemp -d docs/testing/evidence/B2_ICR/hardware/esp_identity_XXXXXX)
timeout 45s python -m esptool --chip esp32 --port /dev/serial/by-path/pci-0000:00:14.0-usb-0:4:1.0-port0 read_flash 0x10000 770640 "$b2_ids/hand.bin" >"$b2_ids/hand.log" 2>&1
timeout 45s python -m esptool --chip esp32 --port /dev/serial/by-path/pci-0000:00:14.0-usb-0:2:1.0-port0 read_flash 0x10000 757920 "$b2_ids/bridge.bin" >"$b2_ids/bridge.log" 2>&1
python3 - "$b2_ids" <<"PY"
from pathlib import Path
import hashlib,json,sys
v=json.loads(Path("docs/testing/evidence/B2_ICR/software_20261211_01/final_manifest.json").read_text())
for name,record in v["retained_esp"].items():
 p=Path(sys.argv[1])/(name+".bin")
 assert p.stat().st_size==record["bytes"] and hashlib.sha256(p.read_bytes()).hexdigest()==record["sha256"],name
 print(name,"app readback PASS",record["sha256"])
PY
printf "Evidence: %s\n" "$b2_ids"
'
```

Hand calibration/session phải ổn định lại sau các ESP reset. Không dùng build ICR_Communication9896-byte
compatibility image cho B2. Chọn **ICR_Motion_VMOff**32612 bytes theo full hashes manifest.
Flash + verify + full readback STM32 (script ghi commands/timestamps/log hashes; timeout có giới hạn):

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_hardware.py --flash --phase vmoff --stlink 37FF71064E57343643E71443 --session docs/testing/evidence/B2_ICR/hardware/stage_a
```

Đợi calibration PASS, disabled valid Neutral/session. Baseline initial fault có thể cần đúng một K0
sau khi cause đã hết và fresh disabled Neutral nhận được; READY thì không K0.
Capture baseline/recovery riêng,60s; `--allow-fault` chỉ cho phép ghi nhận fault dự kiến,
không biến fault thành PASS. Snapshot/output-invariant violations luôn dừng capture.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_hardware.py --capture --phase vmoff --seconds 60 --interval 0.15 --allow-fault 1 2 4 --stlink 37FF71064E57343643E71443 --session docs/testing/evidence/B2_ICR/hardware/stage_a_baseline
```

Expected: version0xB2000001/profile1/initialized1; startup feedback warmup rồi valid1;
ICR READY, auth0, starts0, pi_enabled_mask0; stby0/CCR0/output_inhibited1.
So delta RX/UART/parser/overflow, không lấy counter cumulative làm lỗi mới.

## A2 — START, refresh, bốn hướng và STOP

Mỗi hướng độc lập: Neutral/nhả≥2s → press/hold Neutral1s → nghiêng vừa phải một trục.
FORWARD roll âm, BACKWARD roll dương, LEFT pitch âm, RIGHT pitch dương.
Không sweep bốn hướng dưới cùng intent. Ghi operator thao tác/thứ tự, không thay pose bằng kết quả classifier.
Capture trước thao tác và để tự kết thúc; không cần agent theo dõi liên tục:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_hardware.py --capture --phase vmoff --seconds 120 --interval 0.05 --allow-fault 4 --stlink 37FF71064E57343643E71443 --session docs/testing/evidence/B2_ICR/hardware/stage_a_controls
```

PASS từng hướng cần command1/2/3/4, auth1, drive_permit1, Motion state2/3/4/5,
new request/generation và pi_enables +2. Refresh: sequence/refreshes/controls tiến triển,
nhưng request/generation/start_ms/monitor_start_ms/pi_enables giữ nguyên trong cùng run.
Normalized targets RIGHT/LEFT: F +/+, B −/−, LEFT +/−, RIGHT −/+.
Electrical A=−RIGHT, B=LEFT. Monitor STARTUP→RUNNING chỉ khi feedback thật đủ điều kiện.

**VM-OFF với encoder không quay:** startup fault440ms là expected, không vô hiệu detector.
Dùng các press cycles ngắn để STOP trước deadline nếu có thể. Nếu fault xảy ra trước thao tác STOP,
case STOP đó chưa được xác minh. Không gọi fault-safe-off là physical release-to-STOP PASS.
Một case riêng giữ command với zero feedback để ghi monitor_reason1/STARTUP_FAILURE,
trip_ms−monitor_start_ms≈440ms theo target clock, fault ICR4, PI/outputs off.
K0 chỉ khi feedback thật stationary, disabled Neutral fresh và cause đã hết; recovery không auto-start.
Nếu không giữ được RUNNING/valid encoder feedback đủ lâu cho case, đánh dấu PARTIAL; không tăng440ms.

STOP cases từ một run mới mỗi lần:

1. Nhả Hand khi vẫn nghiêng: auth/command0, PI off, stby0/CCR0; session đổi.
2. Về Neutral khi vẫn giữ: STOP/revoke; nghiêng lại vẫn giữ không resume.
3. AMBIGUOUS/INVALID khi RUNNING: revoke/safe-off; valid trở lại không resume.
4. Idle INVALID đúng phiên có thể giữ liveness, không tạo motor authority.

Snapshot là frozen copy: host chỉ ghi diagnostic request word; firmware ack cuối rồi giữ
copy bất biến đến request mới. Không halt/reset MCU trong capture. Tần suất SWD polling hữu hạn;
không suy tight STOP latency từ host timestamps. Nếu không bắt được state/transition, PARTIAL.

## A3 — timeout/reconnect và missing essential reset safety

Chạy capture riêng trước mỗi case; dùng cùng mẫu command dưới đây và session directory riêng.
Fault1=source timeout,2=transport,4=motion; chỉ allow các fault dự kiến của case.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_hardware.py --capture --phase vmoff --seconds 120 --interval 0.05 --allow-fault 1 2 4 --stlink 37FF71064E57343643E71443 --session docs/testing/evidence/B2_ICR/hardware/stage_a_loss_reset
```

- Genuine Hand source loss: trước rút Hand phải có RUNNING/auth1/drive_permit1 trong evidence.
  Giữ nút qua disconnect, đưa Neutral sau mất nguồn rồi reconnect held. Link loss phải off;
  no-auto-resume sau boot/session; K0 khi đủ điều kiện không START; release/Neutral/new press mới START.
- Hand EN reset: đúng board glove/MPU6050, xác minh new Hand session và safe-off.
- **Bridge reset từ RUNNING:** đúng board UART→STM32, new Bridge session, motion/PI/output off,
  stale frames không restart. Không nhầm Hand như historical attempt.
- **STM32 NRST từ RUNNING:** kiểm off ngay reset/boot, new STM32 session, không reauthorize từ cached
  movement/held Hand. Firmware identity/profile phải vẫn khớp sau boot.
- Với zero feedback, cửa sổ RUNNING trước startup440ms ngắn. Muốn kéo dài cần real encoder motion
  phù hợp trong khi VM OFF (có thể cần người hỗ trợ); không giả feedback/CLEAR để vượt gate.
  Chỉ thực hiện intentional reset khi đã đạt precondition. Snapshot cũ hoặc chỉ operator báo pose
  không chứng minh RUNNING ngay trước reset; thiếu precondition thì PARTIAL, không reset liên tục.

**Gate sang Stage B:** active Bridge và STM32 reset-safety cases còn thiếu phải có evidence
VM-OFF đạt yêu cầu; các STOP/dead-man/timeout/no-auto-resume phải được xác minh trong B2 path.
Blocker/violation mới hoặc không đủ evidence: dừng Stage B và closeout, không tự nới acceptance.
B1 conditional acceptance không tự mở powered gate.

## B — powered wheel-off-ground, chỉ chuẩn bị

Chỉ khi operator chủ động bắt đầu powered phase và Stage A gate đã đạt:

- VM vẫn OFF trong kiểm tra/flash. Kiểm battery actual polarity/voltage, pack/connectors/ground,
  logic rails và đường VM/VCC theo hardware BOM; không dùng việc mua pin để xác nhận đấu đúng.
- Kiểm fuse **thực sự đã lắp**, type/rating/location phù hợp với đường nguồn và switch ngắt VM
  trong tầm tay; không mặc định rating3A. Kiểm tụ470µF/16V được ghi nhận gần driver thực sự có,
  đúng cực/rating; wiring, dây/terminal, STBY external pull-down. Chưa chứng nhận coordination/transients.
- Hai bánh nâng khỏi đất, model cố định, không người ngồi/không loaded/ground test;
  có người sẵn nhả dead-man/ngắt switch. Xác minh A RIGHT/B LEFT, encoder supply/output levels/GND.
- Flash **ICR_Motion_Powered**32772 bytes chỉ khi VM ngắt, Hand/K0 nhả/Neutral:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_hardware.py --flash --phase powered --stlink 37FF71064E57343643E71443 --session docs/testing/evidence/B2_ICR/hardware/stage_b
```

Sau boot/profile2, disabled Neutral/READY: stby0/CCR0, PI off. Xác minh STBY thực tế LOW
và motor inhibit trước nối VM. Không tiếp tục khi baseline không khớp. Operator sau đó mới cấp VM.
Capture riêng; default unexpected fault dừng helper, operator phải nhả/ngắt VM:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_hardware.py --capture --phase powered --seconds 120 --interval 0.10 --stlink 37FF71064E57343643E71443 --session docs/testing/evidence/B2_ICR/hardware/stage_b_controls
```

Một hướng một fresh cycle; trước hết trial ngắn≤1s, nhả khi còn hướng; quan sát đúng chiều điện/bánh,
normalized feedback sign và measured speed, cap≤200permille/CCR≤160. Mở rộng từng bước tới bốn hướng,
Neutral/INVALID STOP, genuine source loss/reconnect và no-auto-resume. Không duy trì một intent để sweep.
Startup monitor phải confirm từ real feedback; fault440ms/no motion thì nhả/ngắt VM, lưu first fault;
MOTOR-STARTUP-01 vẫn OPEN, không reset/retry liên tiếp hoặc thêm boost/tuning trong hardware phase.
Đánh giá encoder-derived odometry/pivot90° trong scope unloaded; không suy trajectory accuracy trên đất.
Duty cap là bound, không phải giá trị cố định phải luôn200; PI có thể ra0 khi error0.

Kết thúc mọi case: Hand nhả/Neutral, ngắt VM vật lý, lưu report operator (các thao tác/thời điểm/ngoại lệ),
raw session directories và manifest. PASS/FAIL/PARTIAL/NOT RUN từng chức năng, firmware identities,
reset preconditions, fault/recovery/no-resume và limitations phải tách rõ. Gửi cho Codex closeout offline;
correction nếu cần thuộc software task riêng. Không tự tuyên bố powered/B2 acceptance từ script exit0.
