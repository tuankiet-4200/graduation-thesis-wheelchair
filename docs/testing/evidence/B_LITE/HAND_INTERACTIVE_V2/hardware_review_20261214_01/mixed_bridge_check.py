#!/usr/bin/env python3
"""One focused mixed-build host check; no firmware target build or devices."""
from pathlib import Path
import hashlib,json,shlex,subprocess
R=Path(__file__).resolve().parents[6];O=Path(__file__).resolve().parent
old=R/'docs/testing/evidence/B_LITE/M9_2_VOICE/voice_session_20261214_01/work/bridge/firmware/common'
proof=json.loads((R/'docs/testing/evidence/B_LITE/M9_2_VOICE/voice_session_20261214_01/bridge/verification.json').read_text())
files=[old/p for p in ('icr/icr.c','icr/icr_lite.c','icr/icr.h','protocol/protocol.c','protocol/cobs.c')]
for p in files:assert hashlib.sha256(p.read_bytes()).hexdigest()==proof['source_sha256']['firmware/common/'+str(p.relative_to(old))]
a=O/'artifacts';a.mkdir(exist_ok=True);lib=a/'retained_bridge.so'
cmd=['cc','-std=c11','-O1','-fPIC','-shared','-fvisibility=hidden','-DICR_LITE=1',*[f'-I{old/p}' for p in ('icr','input','protocol')],str(O/'retained_bridge_wrapper.c'),*[str(p) for p in files if p.suffix=='.c'],'-o',str(lib)]
log=[]
def run(args,cwd=R):
 p=subprocess.run(args,cwd=cwd,text=True,capture_output=True);log.append(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
run(cmd)
commands=(R/'docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/software_20261214_01/final_affected_gates.log').read_text().splitlines()
line=next(l for l in commands if l.startswith('cc ') and l.endswith('-o build/hand_v2_platform_1'))
args=shlex.split(line);args[args.index('test_hand_v2_platform.c')]='test_hand_v2_retained_bridge.c';args[-1]=str(a/'mixed_hand_stm32');args.extend([str(lib)])
run(args,R/'tests/icr_lite')
for case in ('natural','loss','mode','stop','turn'):run([str(a/'mixed_hand_stm32'),case])
(O/'mixed_bridge.log').write_text('\n'.join(log))
(O/'mixed_bridge.json').write_text(json.dumps({'status':'PASS5 focused mixed-build host scenarios','retained_Bridge_sources_verified_against_build_manifest':True,'Bridge_ICR_HAND_INTERACTIVE_V2':0,'Hand_STM32_ICR_HAND_INTERACTIVE_V2':1,'scenarios':['natural','loss','mode','stop','turn'],'scope':'Retained actual Bridge codec/core bytes with V2 actual Hand publisher/STM32 UART+Motion/Monitor/PI; fake radio/HAL/peripherals','not_covered':'Physical radio/callbacks/boot/calibration readiness; no claim actual hardware compatible in all runtime conditions','no_target_build_or_device_access':True},indent=2)+'\n');print(log[-5:])
