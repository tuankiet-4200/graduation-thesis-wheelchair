#!/usr/bin/env bash
set -e
cd /home/kietnt/Projects/graduation-thesis-voice
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools/voice
source tools/voice/demo.env
export VOICE_VM_SESSION=/home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_remaining_directions_v3_20261216_01
python3 -B - "$VOICE_VM_SESSION" <<'PYOBS'
from pathlib import Path
import json,sys
sys.path.insert(0,sys.argv[1]);from session_support import save,utc
p=Path(sys.argv[1]);assert (p/'vm_disconnected.json').exists() and (p/'console_ended.json').exists() and (p/'capture/manifest.json').exists()
record={}
with open('/dev/tty') as tty:
    for kind in ('backward','left','right'):
        print('Describe actual '+kind+' RIGHT/A and LEFT/B directions, visible stop and cause (SPOKEN/COMPLETED/keyboard/expiry/cutoff), any abnormality; no invented times:',flush=True)
        record[kind]=tty.readline().strip();assert record[kind]
with (p/'physical_observations.json').open('x') as f:json.dump({'host_utc':utc(),'operator':record,'scope':'Retrospective observations, not measured physical timestamps'},f,indent=2)
PYOBS
