# M9.2 Voice — operator-led VM-OFF check

**Latest remaining-batch result:** scoped M9.2 VM-OFF gates now PASS, including
expiry revocation, fresh-proof logical STOP before deadline and source exclusion.
Do not repeat completed VM-OFF cases. [Updated hardware closeout](B_LITE_M9_2_VOICE_VM_OFF_HARDWARE_CLOSEOUT.md),
[existing first powered Voice section3](B_LITE_M9_2_VOICE_NEXT_SESSION_RUNBOOK.md).
No powered/physical/cross-source active STOP or microphone acceptance is implied.
Older pending-batch/first-FORWARD-only statements below retain their historical scope.


**Operator execution update:** deployment and bounded FORWARD/KEEP/STOP-ACK already
completed; do not repeat them. Raw capture remains operator-interrupted; STOP
first cause overlaps expiry. Continue with
[the complete grouped next-session instructions](B_LITE_M9_2_VOICE_NEXT_SESSION_RUNBOOK.md),
not this historical deployment sequence. Console open needs≥5s/readiness before
mode; keep one console open across the batch because boot was observed on open.
[Verified hardware closeout](B_LITE_M9_2_VOICE_VM_OFF_HARDWARE_CLOSEOUT.md).


Prepared13December2026; **not executed**. Candidate is software/build verified
only. Keep VM physically disconnected for this entire runbook. Existing Hand4/4
and Dead-man bench evidence is retained; do not repeat mapping/calibration or
flash Hand. Do not use the powered image in this first check. Any identity error,
unexpected reset, new hard fault, output invariant violation, missing central
ACK or unexpected START: stop and return the saved evidence; no retry/reset/K0 loop.

## Local check and one deployment, only when operator starts hardware phase

From a fresh terminal, validate all candidate hashes without contacting boards:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_hardware.py --verify-local --phase vmoff \
  --manifest docs/testing/evidence/B_LITE/M9_2_VOICE/software_20261213_02/final_manifest.json
```

With VM physically disconnected, close competing Bridge/ST-LINK sessions. Program
only STM32 VM-OFF and Bridge; Hand stays unchanged. These **operator-only commands
write/reset the named board during deployment**; Codex has not run them.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_hardware.py --flash --phase vmoff \
  --manifest docs/testing/evidence/B_LITE/M9_2_VOICE/software_20261213_02/final_manifest.json \
  --stlink 37FF71064E57343643E71443 \
  --session docs/testing/evidence/B_LITE/hardware/m9_2_voice/deploy_stm32
```

Expected `FLASH/VERIFY/READBACK PASS` for the exact new VM-OFF BIN. Then the existing
MAC/flash/full-readback routine is reused directly for **Bridge only** (its old
peer-only CLI intentionally requires unchanged STM32, which this candidate lacks):

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
PYTHONPATH=tools python3 -B - <<'PY'
from pathlib import Path
import datetime, json, tempfile
import b2_policy_retest as p
m=Path('docs/testing/evidence/B_LITE/M9_2_VOICE/software_20261213_02/final_manifest.json')
v=p.load(m)
root=Path('docs/testing/evidence/B_LITE/hardware/m9_2_voice/deploy_bridge')
root.mkdir(parents=True,exist_ok=True)
out=Path(tempfile.mkdtemp(prefix='bridge_',dir=root))
result={'status':'INCOMPLETE','manifest_sha256':p.hw.sha(m),'VM':'physically disconnected',
        'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
try:
    p.flash_esp('bridge',p.PORTS['bridge'],v,out,baud=38400,timeout=300,read_chunk=32768)
    result['status']='BRIDGE MAC/FLASH/FULL READBACK PASS'
finally:
    result['ended_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
    (out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    print('Evidence:',out,result['status'])
PY
```

Expected actual Bridge MAC `38:3e:51:cb:11:dc`, complete hashes at offsets1000/8000/
10000, `BRIDGE MAC/FLASH/FULL READBACK PASS`. No Hand access. Keep original failed/
partial logs if this fails; do not rerun automatically.

## Capture and explicit USB mode selection

Wait6s, keep Hand released/Neutral and K0 released. In terminal A record up to120s
of exact-image snapshots, using the new symbol addresses from the manifest:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_hardware.py --capture --phase vmoff --startup-vm-off-confirmed \
  --manifest docs/testing/evidence/B_LITE/M9_2_VOICE/software_20261213_02/final_manifest.json \
  --stlink 37FF71064E57343643E71443 --seconds 120 --interval 0.05 \
  --session docs/testing/evidence/B_LITE/hardware/m9_2_voice/capture
```

This writes only the diagnostic snapshot-request word. It is neither a motor
command nor a physical cutoff. Expect profile1, snapshotv3/88 words, STBY/CCR0 and
output_inhibited1 throughout. It prints a capture path; preserve its raw files.
Sampled SWD can miss a200ms active interval and cannot measure physical STOP latency.
If START/target evidence is missed, mark that part PARTIAL rather than repeating
Hand or inventing a trace. Central JSON ACCEPTED alone is not motor-motion proof.

Terminal B: send one exact console mode request. Keep the positional argument
`voice` for initial admission; later use `off` or `hand` only at rest. Port settings
are prepared before opening, with DTR/RTS false; no reset sequence is requested.
The saved log contains STM32's actual MODE_RESULT, not a local mode assumption.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B - voice <<'PY'
from pathlib import Path
import datetime, os, serial, sys, tempfile, time
mode=sys.argv[1];assert mode in ('hand','off','voice')
root=Path('docs/testing/evidence/B_LITE/hardware/m9_2_voice/console')
root.mkdir(parents=True,exist_ok=True)
fd,name=tempfile.mkstemp(prefix=mode+'_',suffix='.log',dir=root)
os.close(fd);log=Path(name)
s=serial.Serial(port=None,baudrate=115200,timeout=.1)
s.dtr=False;s.rts=False
s.port='/dev/serial/by-path/pci-0000:00:14.0-usb-0:2:1.0-port0'
s.open()
try:
    time.sleep(5)  # Operator-observed console readiness workaround; no reset request.
    s.write(('mode '+mode+'\n').encode());s.flush()
    with log.open('ab') as f:
        f.write((datetime.datetime.now(datetime.timezone.utc).isoformat()+' mode '+mode+'\n').encode())
        end=time.monotonic()+5
        while time.monotonic()<end:
            data=s.read(4096)
            if data:f.write(data);f.flush();print(data.decode(errors='replace'),end='',flush=True)
finally:s.close();print('\nEvidence:',log)
PY
```

Expected `MODE_RESULT outcome=10 selected=4 state=0` for voice, selected0 for off,
selected1 for hand. An accepted mode always leaves authority revoked. outcome0
means selection rejected; stop if it was the initial at-rest selection. No UDP or
speech command can select mode. Hand movement packets in VOICE cannot authorize
or refresh it; Hand STOP remains restrictive. No automatic fallback to HAND.

Connect the PC Wi-Fi to `wheelchair-b-lite`, channel6, then use192.168.4.1:8765.
This is an isolated open bench AP, not an authenticated deployment network. STA
never associates to an external router; ESP-NOW keeps its existing STA MAC/channel.
No Hand reset, SSID credentials, external channel retune or ASR reinstall is needed.

## One confirmed intent at a time; no fast operator reaction

Terminal B now runs the existing PC package. First check normal STOP automatically
at200ms from START send, safely before unchanged440ms no-feedback startup detection.
VM must remain physically disconnected. Type the printed `/confirm 1` within10s;
there is no implicit confirmation. Do not pipe EOF immediately after confirmation:
EOF itself intentionally invokes STOP.

```bash
cd /home/kietnt/Projects/graduation-thesis-voice
mkdir -p /home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/B_LITE/hardware/m9_2_voice/pc
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools/voice python3 -B -m voice_control \
  --text forward --udp 192.168.4.1:8765 --device-profile B_LITE_DEVICE --vmoff-check stop \
  2>&1 | tee /home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/B_LITE/hardware/m9_2_voice/pc/forward_stop_$(date +%Y%m%d_%H%M%S).log
```

Expected AUTHORIZED→ACCEPTED→STOPPED from STM32, no FAULT/retry. New START/generation
and forward+30/+30RPM may be sampled, then intent/authorization/PI/duty/STBY/CCR0;
no restart. KEEP is50ms from send time, not50ms+RTT. The200ms PC action is a host
check, not a physical watchdog; all firmware deadlines remain in force.

Only after reviewing that result, a separate invocation with a new confirmation
checks PC silence/no replay. It sends **no KEEP for250ms**, then queries the old
active ID exactly once; STM32 must already have revoked on its original proof.

```bash
cd /home/kietnt/Projects/graduation-thesis-voice
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools/voice python3 -B -m voice_control \
  --text forward --udp 192.168.4.1:8765 --device-profile B_LITE_DEVICE --vmoff-check loss \
  2>&1 | tee /home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/B_LITE/hardware/m9_2_voice/pc/forward_loss_$(date +%Y%m%d_%H%M%S).log
```

Expected ACCEPTED→REVOKED, active0/token empty, no replay/automatic OPEN/START.
CLI exit2 for REVOKED is deliberate; acceptance depends on that correlated result
and inhibited snapshots, not shell exit alone. A subsequent movement requires a
new invocation and new confirmation; reconnect/KEEP alone cannot resume it. This
future VM-OFF Voice case does **not** close the deferred powered Hand-loss gate.

For an independent confirmation-free STOP, at any selected mode:

```bash
cd /home/kietnt/Projects/graduation-thesis-voice
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools/voice python3 -B -m voice_control \
  --text stop --udp 192.168.4.1:8765 --device-profile B_LITE_DEVICE
```

After the initial case passes, use the USB selector at rest to request OFF, then
a new confirmed bounded Voice movement: expect rejection/no new START. Repeat at
rest in HAND for the same nonselected-source check, with Hand kept released. No
Hand motion retest is required. Return VOICE explicitly before another Voice case.
A Bridge/STM32 reboot must leave no automatic Voice START; any future reset case
is separately operator-led, VM disconnected, with new identity/context evidence.

Turn completion and LIMIT4s are host-tested only here. Do not hold a VM-OFF request
for4s or manually turn encoders just to manufacture completion; the real440ms
startup monitor would correctly fault. Real90-degree completion, longer continuous
motion, RF/UDP coexistence timing, active reset, powered Voice and spoken STOP
while active remain later scoped hardware work. The current one-utterance CLI
listens to terminal `/stop` during ACTIVE, not another microphone utterance.

Return the deployment readbacks, console log, PC JSON and capture directory plus
physical VM-disconnected confirmation. No powered/ground/full B2 acceptance follows
from this runbook; M9.1 originals, active-loss DEFERRED and MOTOR-STARTUP-01 OPEN stay.
