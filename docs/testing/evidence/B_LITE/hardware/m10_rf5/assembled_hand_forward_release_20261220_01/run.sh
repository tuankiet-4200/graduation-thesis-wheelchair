#!/usr/bin/env bash
set -euo pipefail
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
exec /home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u docs/testing/evidence/B_LITE/hardware/m10_rf5/assembled_hand_forward_release_20261220_01/observe.py
