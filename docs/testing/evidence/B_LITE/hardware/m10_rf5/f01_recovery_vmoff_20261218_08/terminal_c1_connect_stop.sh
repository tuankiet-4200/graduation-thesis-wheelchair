#!/usr/bin/env bash
set -euo pipefail
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01/tools/m10_rf5_operator.py --session /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01/docs/testing/evidence/B_LITE/hardware/m10_rf5/f01_recovery_vmoff_20261218_08 check-c1
M10_C1_STAGE=admission
M10_C1_LOG=/home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01/docs/testing/evidence/B_LITE/hardware/m10_rf5/f01_recovery_vmoff_20261218_08/network/c1_console.log
m10_c1_stage() {
 M10_C1_STAGE=$1
 /home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -c 'import sys;sys.path.insert(0,"tools");from m10_rf5_operator import *;append(Path(sys.argv[1])/"network/c1_steps.jsonl",dict(utc=UTC(),stage=sys.argv[2],status="BEGIN"))' /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01/docs/testing/evidence/B_LITE/hardware/m10_rf5/f01_recovery_vmoff_20261218_08 "$M10_C1_STAGE"
 printf 'C1 step: %s
' "$M10_C1_STAGE"
}
m10_c1_failed() {
 M10_C1_EXIT=$1
 trap - ERR
 /home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -c 'import sys;sys.path.insert(0,"tools");from m10_rf5_operator import *;p=Path(sys.argv[1]);r=dict(utc=UTC(),stage=sys.argv[2],actual_exit=int(sys.argv[3]),shell_line=int(sys.argv[4]));save(p/"network/c1_failure.json",r);latch(p,"C1/network","C1 step="+r["stage"]+" exit="+str(r["actual_exit"])+"; see network/c1_console.log");print(r)' /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01/docs/testing/evidence/B_LITE/hardware/m10_rf5/f01_recovery_vmoff_20261218_08 "$M10_C1_STAGE" "$M10_C1_EXIT" "$2"
 exit "$M10_C1_EXIT"
}
trap 'm10_c1_failed "$?" "$LINENO"' ERR
m10_c1_stage admission
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -c 'import sys;sys.path.insert(0,'"'"'tools'"'"');from m10_rf5_operator import *;s=Session(Path(sys.argv[1]),IO());s.wait_admit('"'"'idle'"'"')' /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01/docs/testing/evidence/B_LITE/hardware/m10_rf5/f01_recovery_vmoff_20261218_08 2>&1 | tee -a "$M10_C1_LOG"
m10_c1_stage interface
M10_WIFI_IF=$(LC_ALL=C nmcli --escape no -t -f DEVICE,TYPE device status 2>>"$M10_C1_LOG" | awk -F: '$2=="wifi" {print $1;exit}')
test -n "$M10_WIFI_IF"
m10_c1_stage connect
nmcli --wait 20 connection up id wheelchair-b-lite 2>&1 | tee -a "$M10_C1_LOG"
m10_c1_stage connection_check
M10_C1_ACTUAL=$(LC_ALL=C nmcli --escape no -g GENERAL.CONNECTION device show "$M10_WIFI_IF" 2>>"$M10_C1_LOG")
printf 'Connection: %s
' "$M10_C1_ACTUAL" | tee -a "$M10_C1_LOG"
test "$M10_C1_ACTUAL" = wheelchair-b-lite
m10_c1_stage profile_powersave
M10_C1_ACTUAL=$(LC_ALL=C nmcli -g 802-11-wireless.powersave connection show id wheelchair-b-lite 2>>"$M10_C1_LOG")
printf 'Profile powersave: %s
' "$M10_C1_ACTUAL" | tee -a "$M10_C1_LOG"
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01/tools/m10_rf5_nm_powersave.py "$M10_C1_ACTUAL" 2>&1 | tee -a "$M10_C1_LOG"
m10_c1_stage actual_powersave
M10_C1_ACTUAL=$(LC_ALL=C iw dev "$M10_WIFI_IF" get power_save 2>>"$M10_C1_LOG")
printf '%s
' "$M10_C1_ACTUAL" | tee -a "$M10_C1_LOG"
test "$M10_C1_ACTUAL" = 'Power save: off'
m10_c1_stage udp_stop
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01/tools/m10_rf5_operator.py --session /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01/docs/testing/evidence/B_LITE/hardware/m10_rf5/f01_recovery_vmoff_20261218_08 udp-stop 2>&1 | tee -a "$M10_C1_LOG"
m10_c1_stage complete
