#!/usr/bin/env bash
set -e
cd /home/kietnt/Projects/graduation-thesis-voice
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools/voice
source tools/voice/demo.env
export VOICE_VM_SESSION=/home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_feedback_once_20261216_01
python3 -B - "$VOICE_VM_SESSION" <<'PYPOWER'
from pathlib import Path
import json,sys,time
sys.path.insert(0,sys.argv[1]);from session_support import admit,live,save,utc
p=Path(sys.argv[1]);assert json.loads((p/'operator_powered_approval.json').read_text())['approved'] is True
assert json.loads((p/'pc/udp_stop/result.json').read_text())['operator_review']=='PASS'
from packet_capture import require_capture,verify_stop
require_capture(p);verify_stop(p,write=False)
admit(p)
with (p/'power_once.json').open('x') as f:json.dump({'host_utc':utc(),'scope':'One manual VM ON transition, no START'},f)
print('Confirm no rider/secured fixture/raised wheels, independent cutoff at hand, source/protection/wiring unchanged and reviewed. Turn VM ON manually once. Any twitch/noise/fault: cut VM immediately. Enter VM_ON:',flush=True)
with open('/dev/tty') as tty:assert tty.readline().strip()=='VM_ON'
save(p/'vm_on_attestation.json',{'host_utc':utc(),'operator':'VM ON manually; no rider, fixture secured, wheels raised, cutoff ready; no twitch observed'})
began=time.monotonic()
while time.monotonic()-began<3:
    live(p);time.sleep(.1)
tick=admit(p)
save(p/'powered_idle.json',{'host_utc':utc(),'tick':tick,'scope':'Powered idle admission, at least3s live off/settled telemetry after VM ON; physical power operator attested'})
print('POWERED IDLE PASS. Exactly TWO turns, Left then Right; one persistent microphone process and one START each. Keep cutoff ready.',flush=True)
PYPOWER
