#!/usr/bin/env bash
set -e
cd /home/kietnt/Projects/graduation-thesis-voice
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools/voice
source tools/voice/demo.env
export VOICE_VM_SESSION=/home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_remaining_directions_v3_20261216_01
printf '%s\n' 'ONE BACKWARD only; one manual confirmation. Quit after expected ending; no second command.'
python3 -B "$VOICE_VM_SESSION/run_pc.py" backward
