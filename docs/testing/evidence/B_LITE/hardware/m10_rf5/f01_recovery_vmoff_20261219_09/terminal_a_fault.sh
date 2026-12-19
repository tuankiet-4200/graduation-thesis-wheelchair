#!/usr/bin/env bash
set -euo pipefail
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
exec /home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01/tools/m10_rf5_operator.py --session /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01/docs/testing/evidence/B_LITE/hardware/m10_rf5/f01_recovery_vmoff_20261219_09 capture-fault
