**Operator update14December: demonstration deadline is17:00 Asia/Bangkok.**
Recover HAND V2; rollback to V1 is NOT approved at this time. Next: one full-live
Hand readback (zero cache reuse), then controlled cold boot of all3 boards with
VM physically disconnected, fresh HAND ACK/calibration/Neutral/dead-man/link/
source readiness. Only after baseline passes: one powered wheels-raised rehearsal.
Use existing diagnostics; no repeated broad host campaign. Any concrete software
fix remains targeted; any new firmware deployment needs separate approval.
No Codex hardware/flash/reset/commit/push. Voice mic rehearsal still outstanding.
Older16:00/immediate-rollback recommendations below are superseded.

# HAND V2 identity/readiness and V1 recovery — offline operator

Không có image sửa mới. Hand hiện **UNVERIFIED**, STM32 V2 full readback PASS.
Codex không truy cập hardware. Toàn bộ bước phần cứng do operator chạy; rollback
cần phê duyệt triển khai riêng. Giữ runbook trong IDE trên Home Wi-Fi; HAND và
các bước này không cần đổi mạng. Không build, tune hoặc flash Bridge.
Ưu tiên phục hồi V2 cho17:00. Không rollback V1 lúc này; giữ nguyên artifacts
fallback để dùng khi có phê duyệt riêng sau này.

## 1. Một lần xác minh Hand live — Home Wi-Fi, VM ngắt vật lý

Đóng mọi serial Hand/monitor, giữ USB/logic và wiring cũ. Bước này chỉ read_mac /
read_flash, không write/erase firmware, không đụng STM32/Bridge. **Esptool sẽ có
thể reset Hand khi kết nối/đọc**; đây là thao tác operator chủ động, VM phải ngắt.
Dùng helper read-only đã có, bỏ toàn bộ payload cache để chứng minh identity
hiện tại. Chỉ đọc tiếp/ghép cache mặc định không đủ dưới uncertainty lần này.

Terminal C, một lệnh đầy đủ; script lưu session mới, không sửa evidence gốc:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B - <<'PY_READ'
from pathlib import Path
import json, sys
sys.path.insert(0, str(Path("tools").resolve()))
import b2_policy_retest as policy
import hand_readback_resume as reader
manifest = Path("docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/software_20261214_01/final_manifest.json").resolve()
source = Path("docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/deploy_hand/flash_hand_ds3q9lvy").resolve()
session = Path("docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/identity_live_once").resolve()
v = policy.load(manifest)
inspect_original = reader.inspect_source
# Preserve/validate origin; discard cache reuse, not original evidence.
def inspect_all_live(v, manifest, directory, mac):
    origin, cached, excluded = inspect_original(v, manifest, directory, mac)
    excluded = list(excluded) + [dict(c, reason="Not reused: require all present flash bytes live") for c, file in cached]
    return origin, [], excluded
reader.inspect_source = inspect_all_live
out = reader.resume(v, manifest, source, session,
    "/dev/serial/by-path/pci-0000:00:14.0-usb-0:4:1.0-port0",
    "38:18:2b:2e:e9:d4", baud=38400, timeout=300, chunk=32768)
state = json.loads((out / "readback_state.json").read_text())
assert all("reused_from" not in c for c in state["chunks"])
assert set(state["full_readbacks"]) == {"0x1000", "0x8000", "0x10000"}
print("ALL CURRENT BYTES READ LIVE; save evidence:", out)
PY_READ
```

Chờ kết thúc, không cần xem liên tục. Expected live MAC38:18:2b:2e:e9:d4, all3
full readback PASS, app771232/SHA
`83bc0586e6bab4e8704c50142abbe3184322c05b9b551c5d9d111d0c4bfe1425`, không có
`reused_from` trong chunk records. Prior WRITE PASS là lịch sử; READBACK mới phải
FULL PASS. Error/mismatch/timeout: VM giữ ngắt, giữ session mới và dừng, không
retry/correct source evidence hoặc gọi flash-all. Không thay đổi firmware suy đoán.

## 2. Một cold boot/readiness check — VM vẫn ngắt, Home Wi-Fi

Chỉ sau identity PASS. Sau read cuối, operator thực hiện **một cold boot logic**
như session mới: Hand được đeo/mount đúng, giữ yên ở Neutral, dead-man nhả ngay từ
trước khi cấp USB/logic. Giữ VM ngắt. Không reset/đóng-mở serial lặp để thử vận may.

B mở Bridge console và giữ mở (DTR/RTS false, không chủ động reset):

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B -u -c '
from pathlib import Path
import datetime, select, serial, sys, tempfile, time, os
root=Path("docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/console")
root.mkdir(parents=True,exist_ok=True)
fd,name=tempfile.mkstemp(prefix="hand_v2_identity_",suffix=".log",dir=root);os.close(fd)
s=serial.Serial(port=None,baudrate=115200,timeout=0)
s.dtr=False;s.rts=False;s.port="/dev/serial/by-path/pci-0000:00:14.0-usb-0:2:1.0-port0"
s.open();ready=time.monotonic()+5;announced=False
print("Console log:",name,"; wait5s before mode; keep this terminal open.")
try:
    with open(name,"ab") as f:
        while True:
            data=s.read(4096)
            if data:f.write(data);f.flush();print(data.decode(errors="replace"),end="",flush=True)
            if not announced and time.monotonic()>=ready:
                announced=True;print("\nLOCAL ready to send: mode voice | mode off | mode hand; require MODE_RESULT.")
            if select.select([sys.stdin],[],[],.03)[0]:
                line=sys.stdin.readline()
                if not line:break
                line=line.strip()
                if time.monotonic()<ready:print("WAIT5s; command NOT sent");continue
                if line not in ("mode voice","mode off","mode hand"):print("Use exact mode command");continue
                f.write((datetime.datetime.now(datetime.timezone.utc).isoformat()+" "+line+"\n").encode());f.flush()
                s.write((line+"\n").encode());s.flush()
                print("LOCAL sent; wait for central MODE_RESULT")
except KeyboardInterrupt:pass
finally:s.close();print("Console closed; evidence:",name)
'
```



Sau≥5s/Bridge ready, B gõ `mode hand`; phải actual `outcome=10 selected=1 state=0`.
Không dùng MODE_RESULT cũ làm ACK cho cold boot mới.

A lưu30s passive baseline (không gesture/press), VM ngắt:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_hardware.py --capture --phase powered --startup-vm-off-confirmed   --manifest docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/software_20261214_01/final_manifest.json   --stlink 37FF71064E57343643E71443 --seconds 30 --interval 0.10   --session docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/readiness_once
```

C sau readback đã kết thúc, thu15s log Hand có sẵn. Giữ Neutral/nút nhả suốt,
không cần quan sát terminal liên tục hay thao tác dưới1s:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B -u - <<'PY_HAND'
from pathlib import Path
import datetime, hashlib, json, os, serial, tempfile, time
root=Path("docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/readiness_once")
root.mkdir(parents=True, exist_ok=True)
fd,name=tempfile.mkstemp(prefix="hand_neutral_", suffix=".log", dir=root)
os.close(fd)
s=serial.Serial(port=None, baudrate=115200, timeout=.10)
s.dtr=False; s.rts=False
s.port="/dev/serial/by-path/pci-0000:00:14.0-usb-0:4:1.0-port0"
s.open()
print("Giữ Neutral, nút NHẢ15s; không gesture. Log:",name, flush=True)
start=time.monotonic(); started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(); total=0
try:
    with open(name,"ab") as f:
        while time.monotonic()-start<15:
            b=s.read(4096)
            if b:
                total+=len(b)
                f.write(b)  # Exact raw serial bytes; timestamps kept separately.
                f.flush()
finally:
    s.close()
    path=Path(name)
    path.with_suffix(".json").write_text(json.dumps({"started_utc":started_utc,
        "ended_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "bytes":total,"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
        "scope":"Hand serial released-Neutral only; no movement/flash command"},indent=2)+"\n")
    print("Kết thúc; bytes=",total," evidence=",name,flush=True)
PY_HAND
```

Expected Hand `state=NEUTRAL cal=1 need_neutral=0`, raw1/debounced1, why5
WAIT_PRESS/q1, recent diag age. Runtime START vẫn0; central phải thấy READY1 /
sequence/RX tiến triển, auth0/command0/STBY/CCR/PI0, fault/first0. Đọc `btn[...]`
theo thứ tự ok/raw/db/why/q/intent/age; why0=WAIT_LINK,2=INPUT_INVALID,
3=NEED_RELEASE,4=NEED_NEUTRAL,5=WAIT_PRESS,6=WAIT_DIRECTION,8=RF_HOLD.
Đây là dữ liệu để phân biệt blocker, không phải tự clear/reduce gate.

Nếu identity hoặc readiness không đạt: **không bật VM, không thử motion VM-OFF**
(với powered profile, thiếu encoder sẽ chạm Monitor440ms). Giữ evidence, dừng V2.
Không tiêu hết thời gian demo cho vòng chẩn đoán tiếp theo. Nếu đạt thì chỉ mới
qua identity/readiness; chưa chứng minh V2 motion. Rehearsal powered bánh treo chỉ
theo runbook V2 đã duyệt, không tự gọi V2 Hardware PASS.

## 3. Nếu V2 vẫn không authorize — dừng powered, giữ evidence

Không có firmware correction để flash. Chỉ tiếp tục targeted diagnostics từ log
Hand IMU/calibration/button/classifier/publisher, Bridge RX/binding và STM32 admission.
Không lặp broad tests hay sửa firmware suy đoán. Không tự rollback; cần approval
riêng nếu operator quyết định dùng V1 sau này. Các lệnh fallback bên dưới chỉ lưu
để tham chiếu, **KHÔNG CHẠY theo kế hoạch hiện tại**.

## Fallback V1 lưu tham chiếu — CHƯA ĐƯỢC PHÊ DUYỆT HIỆN TẠI

V1 đã có bench rehearsal: tag `demo-hand-interactive-v1` /
`31c3c96371dd50e0e099d04f2bbbbb7df6796c57`, không phải candidate35820 cũ.
Rollback dùng checkout V1 riêng để giữ nguyên working V2, copy đúng archive
local (Git clone một mình không có BIN/raw). Không rebuild; Bridge giữ nguyên:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
git worktree add --detach /tmp/demo-hand-v1-restore demo-hand-interactive-v1
mkdir -p /tmp/demo-hand-v1-restore/archives/demo_hand_interactive_20261214
cp -n archives/demo_hand_interactive_20261214/demo_hand_interactive_payload.tar.gz   /tmp/demo-hand-v1-restore/archives/demo_hand_interactive_20261214/
cd /tmp/demo-hand-v1-restore
python3 -B docs/testing/evidence/DEMO_HAND_INTERACTIVE/session_20261214_01/verify_archive.py --restore .
```

Archive SHA `f61b37b6df3821b0974a2e76b20763a0d7fbf4b216556a853fe58fde7c2effd4`;
verifier phải PASS full restore/hash, không overwrite conflict. Sau restore PASS, nạp Hand V1 trước:

```bash
cd /tmp/demo-hand-v1-restore
python3 -B tools/b2_policy_retest.py --flash-hand-only  \
  --manifest docs/testing/evidence/B_LITE/M9_2_VOICE/interactive_demo_20261214_01/final_manifest.json  \
  --esp-baud 57600 --esp-timeout 300 --esp-read-chunk 32768  \
  --session docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/rollback_v1_hand
```

Chỉ sau `HAND MAC/FLASH/FULL READBACK PASS`, tiếp tục STM32:

```bash
cd /tmp/demo-hand-v1-restore
python3 -B tools/b2_hardware.py --flash --phase powered  \
  --manifest docs/testing/evidence/B_LITE/M9_2_VOICE/interactive_demo_20261214_01/final_manifest.json  \
  --stlink 37FF71064E57343643E71443  \
  --session docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/rollback_v1_stm32
```

Dừng nếu lệnh Hand chưa PASS; chỉ chạy STM32 sau đó. Expected Hand770784 bytes/
`de743027cc15e32ae51e738a38a8ddfbed1ac6405e46f2664eb2c43f55e62761`, STM3236308 bytes/
`20640400518ec36a87b76fa3944b1218dc963358ef16aba52cee612309640607`, full readback PASS.
V1 quay về thao tác **mỗi hướng nhả/Neutral/nhấn mới**, HAND30/VOICE4 như checkpoint;
30s expiry vẫn chưa hardware-accepted. Dùng manifest V1 cho A khi đã rollback.
Không có thao tác hardware hoặc rollback nào được Codex thực hiện trong task này.


## Sau rollback — cold boot/baseline trước rehearsal

Đóng A cũ trước STM32 flash. Sau hai readback PASS, giữ Hand Neutral/nút nhả qua
boot/calibration, B giữ console mở và gửi mới `mode hand` sau Bridge ready≥5s,
đợi actual ACK. A dùng **manifest V1** từ checkout đã restore:

```bash
cd /tmp/demo-hand-v1-restore
python3 -B tools/b2_hardware.py --capture --phase powered --startup-vm-off-confirmed   --manifest docs/testing/evidence/B_LITE/M9_2_VOICE/interactive_demo_20261214_01/final_manifest.json   --stlink 37FF71064E57343643E71443 --seconds 180 --interval 0.10   --session /home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/rollback_v1_rehearsal
```

VM ngắt, baseline≥5s phải image36308/profile2, starts0, outputs/PI off/fault0,
**READY/released Neutral và fresh sequence/RX** có bằng chứng. State0/STOP tăng mà
không READY: không bật VM, dừng; rollback không bảo đảm sửa một lỗi RF/boot vật lý.
Sau baseline/ACK: bật VM, idle≥3s rồi demo HAND, mỗi hướng có release/Neutral/new
press như V1. Không cần script theo hướng/reset board. Cutoff sẵn tay; fault/
hướng sai/twitch thì release+cắt VM, giữ capture. Không repeat campaign/tune.

VOICE microphone vẫn chưa hardware-rehearsed. Nếu HAND đã ổn và còn thời gian,
dùng phần Terminal C/mic của runbook V1 đã lưu offline; không thay PC/Bridge,
không lặp flash/capture cũ. Chuẩn bị command trước đổi wheelchair-b-lite; VOICE4s,
confirmation/keyboard STOP/cutoff giữ nguyên. Nếu không kịp, ưu tiên demo HAND
đã verified; không gọi --text hay host ASR smoke là microphone hardware PASS.
