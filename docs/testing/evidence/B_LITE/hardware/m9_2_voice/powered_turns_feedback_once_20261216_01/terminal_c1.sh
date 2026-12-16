#!/usr/bin/env bash
set -e
cd /home/kietnt/Projects/graduation-thesis-voice
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools/voice
source tools/voice/demo.env
export VOICE_VM_SESSION=/home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_feedback_once_20261216_01
VOICE_HOME=$(python3 -B -c 'import json,sys;print(json.load(open(sys.argv[1]))["home_connection"])' "$VOICE_VM_SESSION/home_ready.json")
VOICE_WIFI_IF=$(python3 -B -c 'import json,sys;print(json.load(open(sys.argv[1]))["wifi_device"])' "$VOICE_VM_SESSION/home_ready.json")
(
  set -e
  python3 -B - "$VOICE_VM_SESSION" <<'PYA'
import sys
from pathlib import Path
sys.path.insert(0,sys.argv[1]);from session_support import admit
print('Fresh existing Voice5s output-off admission PASS at tick',admit(Path(sys.argv[1])))
PYA
  VOICE_CURRENT=$(LC_ALL=C nmcli --escape no -g GENERAL.CONNECTION device show "$VOICE_WIFI_IF")
  if test "$VOICE_CURRENT" != wheelchair-b-lite; then
    nmcli --wait 20 connection up id wheelchair-b-lite
  fi
  test "$(LC_ALL=C nmcli --escape no -g GENERAL.CONNECTION device show "$VOICE_WIFI_IF")" = wheelchair-b-lite
  python3 -B - "$VOICE_VM_SESSION" <<'PYW'
import subprocess,sys
sys.path.insert(0,sys.argv[1]);from session_support import powersave_disabled
value=subprocess.check_output(['nmcli','-g','802-11-wireless.powersave','connection','show','id','wheelchair-b-lite'],text=True)
assert powersave_disabled(value),value
PYW
  test "$(LC_ALL=C iw dev "$VOICE_WIFI_IF" get power_save)" = 'Power save: off'
  python3 -B "$VOICE_VM_SESSION/packet_capture.py" start
  python3 -B "$VOICE_VM_SESSION/run_pc.py" udp_stop
  python3 -B "$VOICE_VM_SESSION/packet_capture.py" verify-stop
)
