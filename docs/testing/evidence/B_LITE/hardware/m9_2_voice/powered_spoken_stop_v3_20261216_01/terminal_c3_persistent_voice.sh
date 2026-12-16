#!/usr/bin/env bash
set -e
cd /home/kietnt/Projects/graduation-thesis-voice
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools/voice
source tools/voice/demo.env
export VOICE_VM_SESSION=/home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_spoken_stop_v3_20261216_01
printf '%s\n' 'ONE FORWARD ONLY. After ACTIVE say STOP IMMEDIATELY. After STOP/LIMIT/REVOKE/FAULT do NOT say Forward or confirm again; quit and end.'
python3 -B "$VOICE_VM_SESSION/run_pc.py" forward
python3 -B - "$VOICE_VM_SESSION" <<'PYOBS'
from pathlib import Path
import json,sys
sys.path.insert(0,sys.argv[1]);from session_support import save,utc
p=Path(sys.argv[1])
print('Record actual active STOP cause: SPOKEN / KEYBOARD_FALLBACK / EXPIRY / CUTOFF / OTHER. This is operator evidence, not an automatic verdict:',flush=True)
with open('/dev/tty') as tty:
    cause=tty.readline().strip()
    assert cause in ('SPOKEN','KEYBOARD_FALLBACK','EXPIRY','CUTOFF','OTHER')
    print('Describe actual RIGHT/A and LEFT/B wheel rotation/direction/stop, any twitch, keyboard commands and cutoff use:',flush=True)
    observation=tty.readline().strip()
    assert observation,'Physical observation required'
save(p/'physical_observation.json',{'host_utc':utc(),'operator_active_STOP_cause':cause,'wheel_observation':observation,'scope':'Operator observation, must correlate events/telemetry; no automatic safety acceptance'})
PYOBS
