"""Offline session assembly only. No serial, ST-Link, mic, Wi-Fi or UDP calls."""
from pathlib import Path
import argparse,hashlib,json,shlex
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def prepare(session,manifest,mock_only=False,requires_audio=True):
 session=Path(session).resolve();manifest=Path(manifest).resolve();m=json.loads(manifest.read_text())
 assert m['status']=='BUILT / NOT DEPLOYED / PENDING HARDWARE VERIFICATION'
 session.mkdir(parents=True,exist_ok=False)
 for folder in ['console/requests','capture/idle','capture/fault','pc/udp_stop','pc/idle','pc/fault','network']:(session/folder).mkdir(parents=True,exist_ok=False)
 old=json.loads((ROOT/'docs/testing/evidence/M10_SYSTEM/session_20261217_01/deployment_pins.json').read_text())
 files={**old['PC_source_files'],**old['M10_1_helpers']}
 for p in [ROOT/'tools/m10_rf5_operator.py',ROOT/'tools/prepare_m10_rf5_vmoff.py',ROOT/'tools/b2_hardware.py',ROOT/'tools/m10_rf5_console_view.py',ROOT/'tools/m10_rf5_nm_powersave.py']:files[str(p.relative_to(ROOT))]=sha(p)
 images=[]
 for role,board in m['boards'].items():
  for f in board['artifacts']:
   files[f['path']]=f['sha256']
   if f['path'].endswith('.bin'):images.append(dict(name=role+'/'+Path(f['path']).name,bytes=f['bytes'],sha256=f['sha256']))
 wp=ROOT/'tools/voice/demo.env';files[str(wp.relative_to(ROOT))]=sha(wp)
 pins=dict(requires_audio=requires_audio,mock_only=mock_only,mock_backend_sha256=sha(ROOT/'tests/m10_rf5/mock_io.py') if mock_only else None,classification=m['status'],manifest_path=str(manifest),manifest_sha256=sha(manifest),files=files,identity_images=images,
  snapshot=m['boards']['stm32']['snapshot'],diagnostics=m['boards']['stm32']['hand_diagnostics'],
  whisper=dict(binary='/home/kietnt/Projects/voice-whisper-deps/whisper.cpp/build/bin/whisper-cli',model='/home/kietnt/Projects/voice-whisper-deps/whisper.cpp/models/ggml-tiny.en.bin'))
 for key,h in [('binary',old['whisper_metadata_reused']['binary_sha256']),('model',old['whisper_metadata_reused']['model_sha256'])]:
  if requires_audio:assert sha(pins['whisper'][key])==h
  pins['whisper'][key+'_sha256']=h
 (session/'pins.json').write_text(json.dumps(pins,indent=2)+'\n');(session/'state.json').write_text(json.dumps(dict(fault_armed=False))+'\n')
 python='/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python'
 command=shlex.join([python,'-B','-u',str(ROOT/'tools/m10_rf5_operator.py'),'--session',str(session)])
 scripts={'terminal_c0_preflight.sh':'preflight','terminal_b_console.sh':'console','terminal_a_idle.sh':'capture-idle','terminal_c2_pc_idle.sh':'pc-idle','terminal_a_fault.sh':'capture-fault','terminal_c3_f01.sh':'fault','terminal_c4_finish.sh':'finish','offline_review.sh':'review','abort.sh':'abort'}
 for name,action in scripts.items():
  (session/name).write_text('#!/usr/bin/env bash\nset -euo pipefail\ncd '+shlex.quote(str(ROOT))+'\nexec '+command+' '+action+'\n')
 s='''#!/usr/bin/env bash
set -euo pipefail
cd ROOT
COMMAND check-c1
M10_C1_STAGE=admission
M10_C1_LOG=SESSION/network/c1_console.log
m10_c1_stage() {
 M10_C1_STAGE=$1
 PYTHON -B -c 'import sys;sys.path.insert(0,"tools");from m10_rf5_operator import *;append(Path(sys.argv[1])/"network/c1_steps.jsonl",dict(utc=UTC(),stage=sys.argv[2],status="BEGIN"))' SESSION "$M10_C1_STAGE"
 printf 'C1 step: %s\n' "$M10_C1_STAGE"
}
m10_c1_failed() {
 M10_C1_EXIT=$1
 trap - ERR
 PYTHON -B -c 'import sys;sys.path.insert(0,"tools");from m10_rf5_operator import *;p=Path(sys.argv[1]);r=dict(utc=UTC(),stage=sys.argv[2],actual_exit=int(sys.argv[3]),shell_line=int(sys.argv[4]));save(p/"network/c1_failure.json",r);latch(p,"C1/network","C1 step="+r["stage"]+" exit="+str(r["actual_exit"])+"; see network/c1_console.log");print(r)' SESSION "$M10_C1_STAGE" "$M10_C1_EXIT" "$2"
 exit "$M10_C1_EXIT"
}
trap 'm10_c1_failed "$?" "$LINENO"' ERR
m10_c1_stage admission
COMMAND_CHECK 2>&1 | tee -a "$M10_C1_LOG"
m10_c1_stage interface
M10_WIFI_IF=$(LC_ALL=C nmcli --escape no -t -f DEVICE,TYPE device status 2>>"$M10_C1_LOG" | awk -F: '$2=="wifi" {print $1;exit}')
test -n "$M10_WIFI_IF"
m10_c1_stage connect
nmcli --wait 20 connection up id wheelchair-b-lite 2>&1 | tee -a "$M10_C1_LOG"
m10_c1_stage connection_check
M10_C1_ACTUAL=$(LC_ALL=C nmcli --escape no -g GENERAL.CONNECTION device show "$M10_WIFI_IF" 2>>"$M10_C1_LOG")
printf 'Connection: %s\n' "$M10_C1_ACTUAL" | tee -a "$M10_C1_LOG"
test "$M10_C1_ACTUAL" = wheelchair-b-lite
m10_c1_stage profile_powersave
M10_C1_ACTUAL=$(LC_ALL=C nmcli -g 802-11-wireless.powersave connection show id wheelchair-b-lite 2>>"$M10_C1_LOG")
printf 'Profile powersave: %s\n' "$M10_C1_ACTUAL" | tee -a "$M10_C1_LOG"
PROFILE_VALIDATE "$M10_C1_ACTUAL" 2>&1 | tee -a "$M10_C1_LOG"
m10_c1_stage actual_powersave
M10_C1_ACTUAL=$(LC_ALL=C iw dev "$M10_WIFI_IF" get power_save 2>>"$M10_C1_LOG")
printf '%s\n' "$M10_C1_ACTUAL" | tee -a "$M10_C1_LOG"
test "$M10_C1_ACTUAL" = 'Power save: off'
m10_c1_stage udp_stop
COMMAND udp-stop 2>&1 | tee -a "$M10_C1_LOG"
m10_c1_stage complete
'''
 check=shlex.join([python,'-B','-c',"import sys;sys.path.insert(0,'tools');from m10_rf5_operator import *;s=Session(Path(sys.argv[1]),IO());s.wait_admit('idle')",str(session)])
 validator=shlex.join([python,'-B',str(ROOT/'tools/m10_rf5_nm_powersave.py')])
 (session/'terminal_c1_connect_stop.sh').write_text(s.replace('ROOT',shlex.quote(str(ROOT))).replace('PYTHON',shlex.quote(python)).replace('SESSION',shlex.quote(str(session))).replace('PROFILE_VALIDATE',validator).replace('COMMAND_CHECK',check).replace('COMMAND',command))
 s='''#!/usr/bin/env bash
set -euo pipefail
cd ROOT
M10_HOME_CONNECTION=$(PYTHON -B -c 'import json,sys;print(json.load(open(sys.argv[1]))["home_connection"])' SESSION/preflight.json)
PYTHON -B -c 'import json,sys;from pathlib import Path;p=Path(sys.argv[1]);assert (p/"console/ending.json").exists(),"Close B first";assert all((p/"capture"/n/"ending.json").exists() for n in ("idle","fault") if (p/("capture_"+n+".once")).exists()),"Close A first"' SESSION
nmcli --wait 20 connection up id "$M10_HOME_CONNECTION"
COMMAND review
'''
 (session/'terminal_c5_home_review.sh').write_text(s.replace('ROOT',shlex.quote(str(ROOT))).replace('PYTHON',shlex.quote(python)).replace('SESSION',shlex.quote(str(session))).replace('COMMAND',command))
 pins['scripts']={p.name:sha(p) for p in session.glob('*.sh')}
 (session/'script_hashes.json').write_text(json.dumps(pins['scripts'],indent=2)+'\n')
 (session/'pins.json').write_text(json.dumps(pins,indent=2)+'\n')
 print('PREPARED, NOT EXECUTED:',session)
 return session
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--session',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True);a=p.parse_args();prepare(a.session,a.manifest)
