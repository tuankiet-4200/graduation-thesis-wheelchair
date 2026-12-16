#!/usr/bin/env bash
set -e
cd /home/kietnt/Projects/graduation-thesis-voice
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools/voice
source tools/voice/demo.env
export VOICE_VM_SESSION=/home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/tooling_continuation_01
VOICE_HOME=$(python3 -B -c 'import json,sys;print(json.load(open(sys.argv[1]))["home_connection"])' "$VOICE_VM_SESSION/home_ready.json")
nmcli --wait 20 connection up id "$VOICE_HOME"
printf 'Preserve evidence: %s\n' "$VOICE_VM_SESSION"
