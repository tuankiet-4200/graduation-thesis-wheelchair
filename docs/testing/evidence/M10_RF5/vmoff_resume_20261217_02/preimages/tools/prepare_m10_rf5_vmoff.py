"""Offline session assembly only. No serial, ST-Link, mic, Wi-Fi or UDP calls."""
from pathlib import Path
import argparse,hashlib,json,shlex
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def prepare(session,manifest,mock_only=False):
 session=Path(session).resolve();manifest=Path(manifest).resolve();m=json.loads(manifest.read_text())
 assert m['status']=='BUILT / NOT DEPLOYED / PENDING HARDWARE VERIFICATION'
 session.mkdir(parents=True,exist_ok=False)
 for folder in ['console/requests','capture/idle','capture/fault','pc/udp_stop','pc/idle','pc/fault','network']:(session/folder).mkdir(parents=True,exist_ok=False)
 old=json.loads((ROOT/'docs/testing/evidence/M10_SYSTEM/session_20261217_01/deployment_pins.json').read_text())
 files={**old['PC_source_files'],**old['M10_1_helpers']}
 for p in [ROOT/'tools/m10_rf5_operator.py',ROOT/'tools/prepare_m10_rf5_vmoff.py',ROOT/'tools/b2_hardware.py']:files[str(p.relative_to(ROOT))]=sha(p)
 images=[]
 for role,board in m['boards'].items():
  for f in board['artifacts']:
   files[f['path']]=f['sha256']
   if f['path'].endswith('.bin'):images.append(dict(name=role+'/'+Path(f['path']).name,bytes=f['bytes'],sha256=f['sha256']))
 wp=ROOT/'tools/voice/demo.env';files[str(wp.relative_to(ROOT))]=sha(wp)
 pins=dict(mock_only=mock_only,mock_backend_sha256=sha(ROOT/'tests/m10_rf5/mock_io.py') if mock_only else None,classification=m['status'],manifest_path=str(manifest),manifest_sha256=sha(manifest),files=files,identity_images=images,
  snapshot=m['boards']['stm32']['snapshot'],diagnostics=m['boards']['stm32']['hand_diagnostics'],
  whisper=dict(binary='/home/kietnt/Projects/voice-whisper-deps/whisper.cpp/build/bin/whisper-cli',model='/home/kietnt/Projects/voice-whisper-deps/whisper.cpp/models/ggml-tiny.en.bin'))
 for key,h in [('binary',old['whisper_metadata_reused']['binary_sha256']),('model',old['whisper_metadata_reused']['model_sha256'])]:
  assert sha(pins['whisper'][key])==h;pins['whisper'][key+'_sha256']=h
 (session/'pins.json').write_text(json.dumps(pins,indent=2)+'\n');(session/'state.json').write_text(json.dumps(dict(fault_armed=False))+'\n')
 python='/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python'
 command=shlex.join([python,'-B','-u',str(ROOT/'tools/m10_rf5_operator.py'),'--session',str(session)])
 scripts={'terminal_c0_preflight.sh':'preflight','terminal_b_console.sh':'console','terminal_a_idle.sh':'capture-idle','terminal_c2_pc_idle.sh':'pc-idle','terminal_a_fault.sh':'capture-fault','terminal_c3_f01.sh':'fault','terminal_c4_finish.sh':'finish','offline_review.sh':'review','abort.sh':'abort'}
 for name,action in scripts.items():
  (session/name).write_text('#!/usr/bin/env bash\nset -euo pipefail\ncd '+shlex.quote(str(ROOT))+'\nexec '+command+' '+action+'\n')
 s='''#!/usr/bin/env bash
set -euo pipefail
cd ROOT
trap 'COMMAND abort' ERR
COMMAND_CHECK
M10_WIFI_IF=$(LC_ALL=C nmcli --escape no -t -f DEVICE,TYPE device status | awk -F: '$2=="wifi" {print $1;exit}')
test -n "$M10_WIFI_IF"
nmcli --wait 20 connection up id wheelchair-b-lite
test "$(LC_ALL=C nmcli --escape no -g GENERAL.CONNECTION device show "$M10_WIFI_IF")" = wheelchair-b-lite
test "$(LC_ALL=C nmcli -g 802-11-wireless.powersave connection show id wheelchair-b-lite | cut -d' ' -f1)" = 2
test "$(LC_ALL=C iw dev "$M10_WIFI_IF" get power_save)" = 'Power save: off'
COMMAND udp-stop
'''
 check=shlex.join([python,'-B','-c',"import sys;sys.path.insert(0,'tools');from m10_rf5_operator import *;s=Session(Path(sys.argv[1]),IO());s.wait_admit('idle')",str(session)])
 (session/'terminal_c1_connect_stop.sh').write_text(s.replace('ROOT',shlex.quote(str(ROOT))).replace('COMMAND_CHECK',check).replace('COMMAND',command))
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
