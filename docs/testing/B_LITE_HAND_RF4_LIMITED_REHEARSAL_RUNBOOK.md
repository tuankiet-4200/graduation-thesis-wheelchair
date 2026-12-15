# RF4 — bounded idle requalification và một rehearsal HAND unloaded

**Superseded for the next session by operator decision to retain RF4 and stop
wrapper development.** Both rehearsals have original FAIL/INTERRUPTED evidence;
do not run this wrapper again. Use the proposed
[passive functional collection procedure](B_LITE_HAND_RF4_PASSIVE_FUNCTIONAL_RUNBOOK.md)
only after operator approval. Earlier preparation text below is historical.

**Phiên mới chưa chạy hardware.** Original zero-incident120s vẫn FAIL; rehearsal
`limited_powered_once_20261215_01/capture/capture_tl44e_53` giữ nguyên
`FAIL/INTERRUPTED: Bridge-origin STOP`. Phiên cũ có65 cặp, START0/output0/fault0,
STOP6459267 sau admission tick6446999 đúng12,268s; đã recover READY/session mới.
Không đổi tên, xóa hoặc diễn giải lại hai kết quả cũ thành PASS.

Operator duyệt sửa wrapper và thủ tục bounded idle recovery; firmware giữ nguyên.
**VM tiếp tục ngắt vật lý cho tới khi operator đã review thủ tục cập nhật này.**
Không chạy lại lệnh deployment/reset/baseline của runbook cũ.

Giữ Hand772608/f5dfbd47…, Bridge811344/d17b2971…, STM32 Option C38092/1bfef681…
theo final manifest RF4. Không build/flash/reset, source-loss/30s test, trace,
PI tuning hoặc ground motion. Không chạy hardware commands trong Codex.

Toàn bộ dùng **Home Wi-Fi**, không đổi mạng. USB logic giữ nguyên nguồn.
Fixture chắc chắn, hai bánh nâng, không người ngồi; cutoff VM với tới ngay.
VM **ngắt vật lý** khi chuẩn bị C/B/A. Nhả dead-man và giữ Hand Neutral.
Đóng mọi debug/capture/serial client cũ trước khi bắt đầu; không reset board.

Evidence mới duy nhất:
`docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/two_stage_20261215_01/bounded_idle_rehearsal_once_20261215_01/`.
Directory/attempt guard chặn chạy lại. Hai renewal bên trong capture được giới hạn
bên dưới; không xóa/đổi tên evidence để có thêm lượt.

## 1. Terminal C trước — setup, thử âm thanh; VM ngắt

Mở đủ ba terminal Ubuntu thật. C kiểm âm thanh local `spd-say`, không cần Internet.
Chỉ nhập `PREPARED` khi **nghe rõ** câu thử và đúng toàn bộ gate vật lý ở trên.
Nếu không nghe, dừng VM-OFF; không thay bằng đoán thời gian hoặc nhìn lịch sử READY.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B -u tools/rf4_hand_rehearsal.py --control
```

C chờ acknowledgment, không điều khiển VM/motion. Giữ terminal này mở. Chuẩn bị
biết trước các token, không phải gõ trong lúc gesture:

| Token C | Chỉ nhập khi | Ý nghĩa vật lý operator xác nhận |
|---|---|---|
| `VM_ON` | Sau cue initial admission và **đã bật VM** | Chỉ ghi nhận nguồn ON; không cho phép nhấn nút |
| `IDLE_OK` | Sau cue post-power qualification10s | Đã quan sát bánh đứng yên, Hand nhả/Neutral; cho phép A phát PRESS cue |
| `REQUALIFY_OFF` | PAUSED, VM đã ngắt, physical gates chắc chắn | Xác nhận released/Neutral, bánh đứng yên, VM OFF; bắt đầu10s mới |
| `REQUALIFY_ON` | PAUSED sau initial VM-OFF admission, VM thực sự ON, physical gates chắc chắn | Xác nhận released/Neutral, bánh đứng yên, VM ON; bắt đầu10s post-power mới |
| `CUT` | Cuối sequence, **đã nhả nút và cắt VM** | Ghi nhận cutoff; A vẫn cần safe ending live |

Không chắc trạng thái nguồn/fixture/bánh đứng yên, hoặc thấy nhúc nhích ngoài ý
muốn: nhả nút/cắt VM và **abort**, không dùng REQUALIFY để bỏ qua sự không chắc chắn.

## 2. Terminal B — actual HAND ACK một lần; VM vẫn ngắt

Block dùng console hiện có với newline prelude. Mở port không pulse reset;
đợi5s, gửi `mode hand` đúng1 lần, bắt buộc central ACK trong5s. Không phải
LOCAL_TX/ACK giả. Startup panic/console failure chặn A hoặc báo abort cho A.
Giữ B mở đến **sau khi cắt VM và A đã kết thúc**; không gõ mode khác trong phiên.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u - <<'PY'
import datetime,json,re,sys,time
from pathlib import Path
import serial
sys.path.insert(0,'tools')
from rf4_hand_rehearsal import SESSION,MANIFEST,M_SHA,save
from b2_hardware import sha
from bridge_first_incident import StartupMonitor
assert sha(MANIFEST)==M_SHA
assert (SESSION/'operator_setup.json').is_file()
assert not (SESSION/'control_abort.json').exists()
log=(SESSION/'console.log').open('xb')  # One console attempt; no overwrite.
s=serial.Serial(port=None,baudrate=115200,timeout=0,exclusive=True)
s.dtr=False;s.rts=False
s.port='/dev/serial/by-path/pci-0000:00:14.0-usb-0:2:1.0-port0'
monitor=StartupMonitor();sent=None;acked=False;tail='';reason=None
try:
    s.open();opened=time.monotonic()
    print('Home Wi-Fi / VM OFF / Hand released Neutral. Wait5s; one mode request.',flush=True)
    while True:
        now=time.monotonic();data=s.read(4096)
        if data:
            log.write(data);log.flush();print(data.decode(errors='replace'),end='',flush=True)
            monitor.feed(data)
            tail=(tail+data.decode(errors='replace'))[-8192:]
            if sent is not None and not acked:
                clean=re.sub(r'\x1b\[[0-9;]*[A-Za-z]','',tail)
                match=re.search(r'MODE_RESULT request=(\d+) outcome=(\d+) selected=(\d+) state=(\d+) session=([0-9a-fA-F]{16})(?![0-9a-fA-F])',clean)
                if match:
                    request,outcome,selected,state=map(int,match.groups()[:4])
                    assert (outcome,selected,state)==(10,1,0),'HAND mode refused; no retry'
                    save(SESSION/'hand_ack.json',{'request':request,'outcome':outcome,'selected':selected,'state':state,'session':match[5],'host_mono':time.monotonic(),'host_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()})
                    acked=True;print('\nACTUAL HAND ACK PASS. Open A; KEEP B OPEN.',flush=True)
        if sent is None and now-opened>=5:
            tail='';wire=b'\nmode hand\n';sent=time.monotonic()
            n=s.write(wire);s.flush()
            log.write((f'\nLOCAL_TX mono={sent} bytes={n} hex={wire.hex()} command=mode hand\n').encode());log.flush()
            assert n==len(wire),'Partial TX; no retry'
        if sent is not None and not acked and now-sent>5:raise RuntimeError('No actual HAND ACK within5s; no retry')
        if now-opened>600:raise RuntimeError('Console budget ended; release/cut VM')
        time.sleep(.02)
except KeyboardInterrupt:
    reason='Operator closed console; must be AFTER physical cutoff and A completion'
except BaseException as exc:
    reason=f'{type(exc).__name__}: {exc}'
    save(SESSION/'control_abort.json',{'host_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reason':reason})
    print('\a ABORT — NHA DEAD-MAN / CAT VM. NO RETRY.',reason,flush=True)
    raise
finally:
    s.close();log.close()
    save(SESSION/'console_ended.json',{'reason':reason,'HAND_ACK':acked,'host_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()})
    print('\nConsole evidence:',SESSION/'console.log',flush=True)
PY
```

Không ACK/panic/error: giữ VM ngắt, kết thúc C, lưu evidence; không chạy A/retry.

## 3. Terminal A — một capture xuyên suốt admission và rehearsal

B đang mở, đã in **ACTUAL HAND ACK PASS**; C vẫn chờ. **VM ngắt vật lý,
nhả nút/Neutral** khi chạy A. Không nhấn/tilt hướng trong admission: powered
profile có thể authorize dù VM ngắt và gây Monitor startup fault.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B -u tools/rf4_hand_rehearsal.py --capture
```

A tái sử dụng `b2_hardware` HOTPLUG identity readback38092 và snapshot88/companion45;
chỉ write diagnostic request word, không gửi lệnh motion/reset. Mỗi cặp frozen
phải đúng ACK/tick/schema/mode, source boot IDs/session, source/proof tuổi hợp lệ,
accepted reports/RX/beacon tiến triển, output gates và counter kiểm tra trực tiếp.
Admission cần **cả host và STM tick trải ít nhất10s**, mọi sample READY/released,
VALID/command0/control0, hold0/fault0/output0; session/counters không đổi. Sample
xấu/gap không được bỏ qua hoặc reset cửa sổ để thử lại. STM stationary dwell phải
≥200ms; operator vẫn phải quan sát bánh thực tế. A tiếp tục kiểm trong
suốt thời gian chờ operator, không chỉ kiểm lúc in cue đầu tiên.

`released/VALID/command0` là telemetry source; companion không lưu góc IMU/calibration
độc lập. Operator phải thực sự giữ tư thế Neutral; không diễn giải các flag thành
phép đo góc mới. Hand vẫn tự áp dụng press-in-Neutral qualification.

Thủ tục bình thường, khi không có PAUSED/ABORT:

1. Sau **“Initial admission passed”**, vẫn nhả/Neutral, bật VM thủ công rồi C nhập
   `VM_ON`. Cue này chỉ cho phép cấp nguồn cho trạng thái inhibited; **chưa được
   press/gesture**. VM_ON không renew authority/session và không tạo motion.
2. A yêu cầu **10s hoàn toàn mới sau VM_ON acknowledgment**, với cùng điều kiện
   fresh source/session, progressing reports/proof, outputs0/fault0/hold0, không
   intent/control/START/generation mới hoặc incident trong cửa sổ. Quan sát bánh
   phải đứng yên suốt lúc này. Không tái dùng thời gian VM-OFF hoặc idle5s cũ.
3. Sau **“Idle qualification passed”**, chỉ khi bánh thực sự đứng yên và mọi gate
   vật lý còn chắc chắn, C nhập `IDLE_OK`. A đọc pair mới, kiểm epoch/conditions
   lần nữa rồi mới phát **“At neutral, press and hold”**. **Từ lúc phát PRESS cue,
   strict abort khóa xuyên suốt phần còn lại**, kể cả đang Neutral giữa hai hướng.

Nếu nghe **PAUSED trước PRESS cue**:

- Giữ nhả/Neutral; không thực hiện permission cue cũ, không tự nhấn nút hoặc gửi
  mode lại. A đã invalidate admission epoch/cửa sổ cũ và ghi incident đầy đủ.
- Nếu VM chắc chắn ngắt: nhập `REQUALIFY_OFF`. Nếu VM đã bật sau initial admission
  và bạn xác nhận mọi gate vật lý + bánh đứng yên: nhập `REQUALIFY_ON`.
- Mỗi acknowledgment hợp lệ dùng **một renewal** và bắt đầu10s mới từ pair live
  hiện tại; không tính thời gian PAUSED trước acknowledgment. Với OFF, phải chờ
  admission mới rồi VM_ON và10s post-power. Với ON, chờ10s post-power mới.
- Nếu VM_ON/IDLE_OK đã gõ nhưng retirement được A phát hiện cùng lúc, A reject
  request epoch cũ và vẫn PAUSED. Không nhận cue PRESS thì không nhấn. Đối chiếu
  trạng thái nguồn thực tế rồi REQUALIFY tương ứng; VM_ON bị reject vẫn được lưu
  như physical observation, **không phải grant**.

**Giới hạn cố định:** tối đa **hai renewal acknowledgments**; **90s tính từ pair
live đầu tiên**, bao gồm initial10s, thời gian thao tác VM/nhập token, post-power10s,
PAUSED và renewal. Không reset/extend90s khi đổi session hoặc acknowledgment.
Lượt thứ3, hết90s trước PRESS, stale source/telemetry, mất safe output evidence,
mode/boot change hoặc UART/parser/hard-fault event: **abort và cắt VM**.
Nếu không kịp trong ngân sách, lưu phiên incomplete; không khởi động phiên khác.
Chuẩn bị C/B và đọc hết workflow trước mở A; không có yêu cầu phản ứng dưới1s.

PAUSED chỉ áp dụng nếu **mọi pair vẫn fresh/released/source-valid/output-inhibited
và không có authority/intent/START/generation mới**. Không chờ qua mẫu hold1 hoặc
stale proof để tìm mẫu đẹp về sau; các mẫu đó abort. Trạng thái `UNCERTAIN` trong
file chỉ có nghĩa A chưa biết operator đã bật VM sau cue hay chưa, không thay
thế việc operator phải biết chắc trạng thái vật lý trước xác nhận.

A publish PAUSED/ABORT trước xử lý cue; abort latch và admission epoch được C
kiểm cả trước/sau chuẩn bị request. A kiểm lại epoch, reference ACK và dữ liệu
pair mới trước transition; request cũ được ghi reject, không tái dùng grant.
Speech đang chờ/đang phát được yêu cầu cancel khi cue mất hiệu lực. Software,
serial capture và thao tác VM vật lý **không atomic**; không thể thu hồi lời nói
đã nghe hoặc thay thế cutoff vật lý. Nếu nghe PAUSED/ABORT, bỏ permission cũ.

Sau PRESS cue, mỗi bước gesture có≤25s chuẩn bị; VM cutoff acknowledgment≤60s;
capture tổng≤300s, không tự gia hạn. Bounded idle recovery không bật motor hoặc
re-arm: motion vẫn cần fresh physical press-in-Neutral và authorization STM32.

## 4. Gesture theo cue — không cần gõ khi đang chuyển động

Nhìn bánh/cutoff, làm tự nhiên theo cue tiếng Anh ngắn. Không cần đếm chính xác
1–2s: cue Neutral/release chỉ được xếp sau khi đã thấy actual START + Monitor
RUNNING và ít nhất0.7s dữ liệu active; độ trễ âm thanh/phản ứng thường cho pulse
ngắn. **Không cố giữ để chạm cap30s.** Wrapper abort nếu sampled drive kéo dài>5s;
đây là giới hạn phiên operator, không đổi deadline/cap firmware và không tự STOP.

| Cue | Thao tác | Gate trước cue kế |
|---|---|---|
| Forward. Hold. | FORWARD, tiếp tục giữ nút | START đúng hướng, Monitor RUNNING |
| Neutral. Hold. | Về Neutral, **không nhả nút** | output off, control/Neutral retained, stationary≥200ms |
| Backward. Hold. | BACKWARD, vẫn cùng lần giữ | Tương tự; rồi Neutral |
| Left. Hold. | LEFT, vẫn giữ | Tương tự; rồi Neutral |
| Right. Hold. | RIGHT, vẫn giữ | START/RUNNING; chờ cue release |
| Release now. Return to neutral. | **Nhả nút khi đang chạy**, rồi Neutral | Hand-origin STOP/retirement, output off, fresh released READY/stationary |
| …press and hold again… | **Một lần nhấn mới** tại Neutral | actual held Neutral qualification |
| Forward. Hold. | Một FORWARD mới | START/RUNNING mới, không replay |
| Release now. Cut motor power… | Nhả nút, **cắt VM vật lý**, về Neutral | output off, released READY |
| …confirm…CUT… | C nhập `CUT`, chỉ sau đã cắt nguồn | sampled safe ending; A kết thúc |

F→Neutral→B→Neutral→L→Neutral→R kiểm ordinary transition recovery trong cùng lần
giữ nút. Không thêm thử diagonal/invalid gesture ngoài scope này. Góc90deg/cap
vẫn giữ nguyên; nếu turn đã hoàn tất trước phép thử release-active, báo phạm vi
release chưa đủ, không diễn giải thành lỗi firmware hoặc tự lặp test.

**Từ PRESS cue trở đi:** uncommanded STOP/retirement/incident/fault/START sai/hướng sai/
không STOP/mất cue hoặc dữ liệu → **nhả nút, cắt VM vật lý, kết thúc A bằng Ctrl+C
nếu còn chạy, sau đó đóng B/C, giữ tất cả evidence. Không re-arm hoặc retry.**
Bất kỳ phase nào có fault, mất telemetry/fresh source, output-state bất thường,
physical conditions không chắc chắn hoặc bánh chuyển động ngoài ý muốn đều abort.
Operator có thể abort trước wrapper khi thấy hiện tượng vật lý bất thường.

A phát ABORT bằng speech + terminal bell khi phát hiện vi phạm; watchdog host
cảnh báo khi không có cặp mới>1.5s. Capture period dự kiến≈0.35s; không phải
giám sát liên tục/đo latency STOP. Wrapper **không có khả năng cắt VM hoặc STOP**;
deadline firmware và cutoff vật lý vẫn là bảo vệ thực tế. Cụm “release confirmed”
chỉ mô tả sampled Hand STOP + off/recovery trong bước operator được yêu cầu nhả,
không chứng minh nguyên nhân vật lý của mọi Hand STOP; operator phải xác nhận.

Khi kết thúc bình thường: VM đã ngắt, Hand released/Neutral, C đã nhận `CUT`,
đợi A in `CAPTURE COMPLETE`. **Rồi mới Ctrl+C ở B.** Không đóng capture/console
trước khi cắt VM. Capture completion không phải motor STOP.

## 5. Terminal C — offline review, chỉ sau khi VM ngắt và A/B đã đóng

Nếu ABORT: không chạy lại; gửi `rehearsal_result.json`, `abort.json`, console và
toàn capture folder để review. Giữ raw FAIL/INTERRUPTED và terminal sample cuối,
kể cả sample fault chưa có companion. Không sửa thành COMPLETE/PASS.

Nếu sequence hoàn tất:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B -u tools/rf4_hand_rehearsal.py --review
```

Review chỉ đọc local: hash manifest/readback/raw files/CLI exit; decode lại88/45
words từ raw CLI và đối chiếu từng pair; replay mọi judgment không bỏ sample;
10s initial admission,10s post-power qualification, renewal count≤2/fixed90s,
operator acknowledgment và epoch đúng;5 START theo F/B/L/R/F, Neutral cùng hold/session,
hai release retirements/resync dự kiến; idle retirements/counter changes vẫn được
liệt kê nguyên vẹn, **không Bridge STOP/new incident sau PRESS cue**,
fault0/cap/gates và safe ending. Xuất `offline_review.json` (không overwrite).
Kèm START/STOP/duration từng generation, targets, sampled RPM/encoder/PWM,
`idle_incidents`, `renewed_admissions`, command rejection và full counter deltas.
Scoped functional checks PASS có thể đi kèm idle incidents đã qualification lại;
không diễn giải thành zero-incident communication PASS. File được tạo một lần.

**Không tự công nhận physical PASS.** Gửi evidence và operator report ngắn:

- Hai bánh thực sự quay đúng F/B/L/R? Có mismatch/khựng bất thường?
- Neutral dừng và F→B→L→R vẫn cùng lần giữ nút? Có phải nhả ngoài cue không?
- Nhả dead-man khi đang RIGHT và FORWARD cuối có dừng thực tế?
- Sau release, một press mới ở Neutral đã tạo FORWARD mới?
- Có STOP/START/retirement ngoài ý muốn hoặc khó dừng ở bất kỳ lúc nào?
- VM đã cắt trước đóng A/B? Mọi mục không quan sát rõ ghi **UNVERIFIED**.

Chỉ sau software checks **và** review quan sát vật lý phù hợp mới đóng scoped
functional rehearsal. Baseline zero-incident120s **vẫn FAIL**, exact Bridge STOP
producer chưa giải thích, full safety/ground/source-loss/30s acceptance chưa có.
Sau scoped PASS, ưu tiên runbook VOICE physical integration hiện có, dưới approval
hardware riêng; không tự tiến hành Voice trong phiên HAND này.
