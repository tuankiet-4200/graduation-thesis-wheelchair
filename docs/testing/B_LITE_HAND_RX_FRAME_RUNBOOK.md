# STM32 RX frame completion — operator runbook

**STOP — historical37980 runbook. Hardware readiness functional FAIL; this
candidate is NOT approved for powered operation. Do not repeat deployment or
execute the powered continuation below.**
[Evidence review and pending STM32-only C proposal](B_LITE_HAND_RX_RUNTIME_REGRESSION_REVIEW.md).
New executable deployment instructions require a tested new artifact and separate
operator deployment approval. Old commands are retained only as evidence/history.

**Candidate chưa flash/hardware-verified. Chỉ chạy sau phê duyệt deployment mới.**
Giữ runbook offline trong IDE. Toàn bộ ở **Home Wi-Fi**; không nối wheelchair-b-lite,
không Voice. Không Hand/Bridge flash, không cold-boot/reset campaign hoặc tune.
Bánh treo/bench không tải/cố định, cutoff/fuse/wiring giữ nguyên.

## 1. Terminal C — STM32-only; VM ngắt vật lý

Đóng capture/debug và Bridge console cũ. Hand nhả/Neutral, USB logic có nguồn,
VM ngắt vật lý. Lệnh deployment reset **chỉ STM32**; giữ Hand/Bridge powered.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_hardware.py --flash --phase powered \
  --manifest docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/rx_frame_completion_20261215_01/final_manifest.json \
  --stlink 37FF71064E57343643E71443 \
  --session docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/rx_frame_completion_20261215_01/deploy_stm32
```

Bắt buộc FLASH/VERIFY/READBACK PASS,37980 bytes/SHA256
`3868e2fb3b0eaf19bd8e61f0a4bcc34493ce6df77ee2ce40de707fc111dab505`.
Sai hash/transport: VM giữ ngắt, lưu evidence, dừng. Không retry loop.

## 2. Terminal B — console; VM vẫn ngắt, Home Wi-Fi

Đây là cùng console nonblocking; thêm newline prelude đồng bộ line và log full
TX byte count. Không automatic retry, không coi LOCAL TX là central ACK. Prelude
chỉ kết thúc dòng dở; không sửa protocol hoặc thay thế source/stationary gates.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B -u -c '
from pathlib import Path
import datetime, select, serial, sys, tempfile, time, os
root=Path("docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/rx_frame_completion_20261215_01/console")
root.mkdir(parents=True,exist_ok=True)
fd,name=tempfile.mkstemp(prefix="console_",suffix=".log",dir=root);os.close(fd)
s=serial.Serial(port=None,baudrate=115200,timeout=0)
s.dtr=False;s.rts=False;s.port="/dev/serial/by-path/pci-0000:00:14.0-usb-0:2:1.0-port0"
s.open();ready=time.monotonic()+5;local_id=0
print("Evidence:",name,"; wait5s AND Bridge readiness, then mode hand ONCE")
try:
    with open(name,"ab") as f:
        while True:
            data=s.read(4096)
            if data:f.write(data);f.flush();print(data.decode(errors="replace"),end="",flush=True)
            if select.select([sys.stdin],[],[],.03)[0]:
                line=sys.stdin.readline()
                if not line:break
                line=line.strip()
                if time.monotonic()<ready:print("WAIT5s; not sent");continue
                if line not in ("mode hand","mode off"):print("Use exact mode hand/off");continue
                local_id+=1;wire=("\n"+line+"\n").encode()
                n=s.write(wire);s.flush()
                record=(datetime.datetime.now(datetime.timezone.utc).isoformat()+" LOCAL_TX id="+str(local_id)+" bytes="+str(n)+" hex="+wire.hex()+" command="+line+"\n")
                f.write(record.encode());f.flush();print(record,end="",flush=True)
                if n!=len(wire):raise RuntimeError("Partial serial TX; keep VM OFF, preserve log")
                print("Require actual MODE_RESULT; LOCAL id is not central request ID. No automatic retry.")
except KeyboardInterrupt:pass
finally:s.close();print("Evidence:",name)
'
```

Sau≥5s **và Bridge ready**, gõ `mode hand` đúng1 lần. Bắt buộc actual
`MODE_RESULT ... outcome=10 selected=1 state=0`. Không ACK sau5s: giữ B mở để lưu
log, VM giữ ngắt, dừng; **không nhập lần2** trong lần kiểm này. Giữ B mở suốt A.

## 3. Terminal A — một readiness capture120s; VM ngắt

Đợi Hand released Neutral/READY ổn định ít nhất5s. Không lặp Hand serial hoặc
orientation. **Không nghiêng sang hướng ở VM-OFF với powered image**: sẽ chạm
Monitor startup440ms như lần trước.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/hand_v2_capture.py --capture --phase powered --startup-vm-off-confirmed \
  --manifest docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/rx_frame_completion_20261215_01/final_manifest.json \
  --stlink 37FF71064E57343643E71443 --seconds 120 --interval 0.25 --quiet \
  --session docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/rx_frame_completion_20261215_01/readiness_once
```

A lưu88+**45** words/raw CLI/ACK. Để tay **nhả nút/Neutral suốt120s**, không press
hoặc nghiêng hướng. Không phải quan sát liên tục. Press/release chủ động sẽ retire
session và làm gate zero-STOP bên dưới không còn phù hợp; để bước đó cho rehearsal.
Không gửi mode command khác trong capture. Chờ A tự kết thúc; C dùng để xem kết quả.

**Terminal C**, sau A kết thúc, đọc gate offline (không truy cập thiết bị):

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B - <<'PY'
from pathlib import Path
import hashlib,json
M=Path('docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/rx_frame_completion_20261215_01/final_manifest.json')
root=Path('docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/rx_frame_completion_20261215_01/readiness_once')
files=list(root.glob('capture_*/manifest.json'));assert len(files)==1,'Expected ONE capture; preserve all, select exact session for offline review'
p=files[0];m=json.loads(p.read_text());assert m['status'].startswith('CAPTURE COMPLETE'),m['status']
assert m['started_manifest_sha256']==hashlib.sha256(M.read_bytes()).hexdigest()
rows=[json.loads(x) for x in (p.parent/'snapshots.jsonl').read_text().splitlines()]
ss=[x['snapshot'] for x in rows];dd=[json.loads(x)['diagnostics'] for x in (p.parent/'hand_diagnostics.jsonl').read_text().splitlines()]
assert len(ss)==len(dd)>1 and rows[-1]['host_elapsed_s']>=110
assert all(d['version']==0xB2D20002 and d['ack']==s['ack'] and d['tick']==s['tick'] for s,d in zip(ss,dd))
assert all(not s[k] for s in ss for k in ('starts','authorized','drive_permit','faults','icr_fault','first_valid','stby','ccr1','ccr2','pi_enabled_mask'))
assert all(s['feedback_valid']==1 and d['selected']==1 for s,d in zip(ss,dd))
delta={k:ss[-1][k]-ss[0][k] for k in ('comm_soft','comm_resyncs','icr_stops','uart_errors','parse_errors','overflows')}
assert all(x==0 for x in delta.values()),delta
assert dd[-1]['accepted']>dd[0]['accepted'] and ss[-1]['rx_bytes']>ss[0]['rx_bytes']
assert len({(s['session_hi'],s['session_lo']) for s in ss})==1
assert len({(d['packet_bridge_hi'],d['packet_bridge_lo'],d['packet_hand_hi'],d['packet_hand_lo']) for d in dd})==1
print('PASS scoped120s VM-OFF communication baseline ONLY; physical HAND acceptance remains pending.')
print('Evidence:',p.parent,'counter deltas:',delta)
print('Diagnostics last:',{k:dd[-1][k] for k in ('rx_pending_max','rx_oldest_age_max','rx_slice_bytes_max','rx_slice_ms_max','rx_tail_batches','rx_tail_bytes','rx_left_max','feedback_ms_max','publish_ms_max','accepted_rx_at','accepted_beacon','received_beacon')})
PY
```

FAIL/new incident/mode ACK failure: VM giữ ngắt, gửi A+B+deployment; không tự
reset/reflash/tăng deadline/retry hoặc thử powered. Maxima có thể chứa startup;
đối chiếu timestamp/delta, không tự coi mọi maximum là incident trong baseline.

## 4. Một rehearsal powered, chỉ sau baseline được chấp nhận

Cần phê duyệt/đủ gates bench hiện có. B còn mở; không reset/reflash giữa các hướng.
VM còn ngắt khi mở A mới, Hand nhả/Neutral:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/hand_v2_capture.py --capture --phase powered --startup-vm-off-confirmed \
  --manifest docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/rx_frame_completion_20261215_01/final_manifest.json \
  --stlink 37FF71064E57343643E71443 --seconds 180 --interval 0.25 --quiet \
  --session docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/rx_frame_completion_20261215_01/powered_once
```

Sau identity/baseline outputs0/fault0/READY, operator bật VM, kiểm idle không twitch.
Cutoff sẵn tay. Giữ dead-man: F→Neutral→B→Neutral→L→Neutral→R, không fixed500ms
wait; current fresh direction chờ measured stationary200ms. Ordinary rejected
transition: Neutral mới rồi hướng mới trong cùng hold. True invalid/loss/STOP/
expiry/fault vẫn cần nhả→valid Neutral→press mới. Kiểm Neutral STOP và release
STOP, không stale restart. Không thử kéo30s/loss/reset/PI tuning trong lần này.

Unexpected START, sai hướng, mất STOP, fault/communication incident: nhả+cắt VM,
giữ evidence và dừng. Kết thúc nhả/Neutral+cắt VM trước khi đóng A/B; capture end/
Ctrl+C không thay STOP. Giữ raw interrupted status nếu operator phải ngắt.

Gửi folder deployment/readiness/powered và console; mô tả hướng thực tế, giữ nút,
Neutral/release STOP và recovery cùng hold. Không gọi toàn bộ HAND hardware PASS
trước offline review; Voice hardware và các acceptance scope còn thiếu vẫn OPEN.
