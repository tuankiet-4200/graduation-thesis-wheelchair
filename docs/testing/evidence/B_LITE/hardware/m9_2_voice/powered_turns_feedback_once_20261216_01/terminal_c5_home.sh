#!/usr/bin/env bash
set -e
cd /home/kietnt/Projects/graduation-thesis-voice
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools/voice
source tools/voice/demo.env
export VOICE_VM_SESSION=/home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_feedback_once_20261216_01
VOICE_HOME=$(python3 -B -c 'import json,sys;print(json.load(open(sys.argv[1]))["home_connection"])' "$VOICE_VM_SESSION/home_ready.json")
set +e
printf '%s\n' 'VM DISCONNECTED and PC/A/B ended: refresh sudo credentials for recorder cleanup.'
/usr/bin/sudo -v
python3 -B "$VOICE_VM_SESSION/packet_capture.py" stop
VOICE_CAPTURE_EXIT=$?
nmcli --wait 20 connection up id "$VOICE_HOME"
VOICE_HOME_EXIT=$?
set -e
printf 'Preserve evidence: %s\n' "$VOICE_VM_SESSION"
if test "$VOICE_CAPTURE_EXIT" -ne 0; then exit "$VOICE_CAPTURE_EXIT"; fi
exit "$VOICE_HOME_EXIT"
