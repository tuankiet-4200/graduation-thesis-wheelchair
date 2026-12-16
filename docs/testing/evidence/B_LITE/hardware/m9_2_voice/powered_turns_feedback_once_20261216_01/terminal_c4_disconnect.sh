#!/usr/bin/env bash
set -e
cd /home/kietnt/Projects/graduation-thesis-voice
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools/voice
source tools/voice/demo.env
export VOICE_VM_SESSION=/home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_feedback_once_20261216_01
python3 -B - "$VOICE_VM_SESSION" <<'PYTAIL'
from pathlib import Path
import json,sys,time
sys.path.insert(0,sys.argv[1]);from session_support import admit,live,save,utc
p=Path(sys.argv[1])
for kind in ('left','right'):assert json.loads((p/'pc'/kind/'result.json').read_text())['central']=='COMPLETED'
assert json.loads((p/'pc/turns/result.json').read_text())['operator_review']=='PASS'
assert all((p/'pc'/kind/'settled.json').is_file() for kind in ('left','right'))
print('Retain7s output-off tail; VM OFF immediately if any abnormality.',flush=True)
began=time.monotonic()
while time.monotonic()-began<7:live(p);time.sleep(.1)
tick=admit(p)
print('Settled output-off PASS. Physically disconnect motor VM now. Confirm both wheels stopped. Enter VM_DISCONNECTED:',flush=True)
with open('/dev/tty') as tty:assert tty.readline().strip()=='VM_DISCONNECTED'
save(p/'vm_disconnected.json',{'host_utc':utc(),'tick_before_cut':tick,'operator':'VM physically disconnected and both wheels stopped'})
began=time.monotonic()
while time.monotonic()-began<3:live(p);time.sleep(.1)
save(p/'operator_finished.json',{'host_utc':utc(),'scope':'Powered rehearsal ended, VM physically disconnected, offline correlation pending'})
print('TAIL/DISCONNECTION RECORDED. Close A then B, return Home. No new START.',flush=True)
PYTAIL
