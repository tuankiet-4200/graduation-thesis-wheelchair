#!/usr/bin/env bash
set -e
cd /home/kietnt/Projects/graduation-thesis-voice
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools/voice
source tools/voice/demo.env
export VOICE_VM_SESSION=/home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/tooling_continuation_01
python3 -B - "$VOICE_VM_SESSION" <<'PYE'
import json,sys,time
from pathlib import Path
sys.path.insert(0,sys.argv[1]);from session_support import admit,save,utc
p=Path(sys.argv[1])
assert json.loads((p/'pc/forward/result.json').read_text())['operator_review']=='PASS'
print('Keep VM physically disconnected; retain a further5s safe tail.')
time.sleep(5)
print('Fresh settled output-off tail at tick',admit(p))
save(p/'operator_finished.json',{'host_utc':utc(),'scope':'VM-OFF only; preliminary results require offline correlation'})
PYE
