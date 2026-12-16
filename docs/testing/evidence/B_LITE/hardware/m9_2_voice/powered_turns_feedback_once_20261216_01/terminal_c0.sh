#!/usr/bin/env bash
set -e
cd /home/kietnt/Projects/graduation-thesis-wheelchair
printf '%s\n' 'VM MUST STAY DISCONNECTED. Authenticate sudo now for the bounded passive tcpdump recorder and its cleanup only.'
/usr/bin/sudo -v
python3 -B docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_feedback_once_20261216_01/preflight_operator.py
