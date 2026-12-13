"""Host builds/tests only. Never invokes CubeIDE, ESP-IDF, CLI or hardware tools."""
from pathlib import Path
import subprocess,json,os
R=Path(__file__).resolve().parents[7];O=Path(__file__).resolve().parent.parent
fw=R/'firmware/stm32_controller';common=R/'firmware/common'
src=[Path(__file__).parent/'test_comm.c',fw/'ICRMotion/Src/icr_motion.c',*sorted((fw/'MotionControl/Src').glob('*.c')),fw/'EncoderSpeed/Src/encoder_speed.c',fw/'SpeedControl/Src/pi_speed.c',fw/'MotionMonitor/Src/motion_monitor.c',common/'icr/icr.c',common/'protocol/protocol.c',common/'protocol/cobs.c',fw/'ICRMotion/Src/icr_motion_hw.c',fw/'ICR/Src/icr_stm32.c',fw/'M6DualBench/Src/dual_hw.c',fw/'M6EncoderBench/Src/stm32_encoder.c',fw/'M6EncoderBench/Src/encoder_count.c',fw/'EncoderSpeed/Src/wheel_speed.c']
inc=[R,*[fw/p/'Inc' for p in ['ICRMotion','MotionControl','EncoderSpeed','SpeedControl','MotionMonitor','ICR','M6DualBench','M6EncoderBench','M6Bench']],common/'icr',common/'input',common/'protocol',R/'tests/icr_motion/shim',R/'tests/dual_motor_encoder/fake_hal']
flags=['-std=c11','-O1','-g','-Wall','-Wextra','-Wpedantic','-Wconversion','-Wshadow','-Werror','-DSTM32_ICR_MOTION=1','-DSTM32_ICR_RUNTIME=1','-DB2_ALLOW_VM=0']
results=[]; env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1'}
for mode in ['normal','asan_ubsan']:
 binary=O/('host_comm_'+mode)
 cmd=['gcc',*flags,*(['-fsanitize=address,undefined,float-cast-overflow','-fno-omit-frame-pointer','-fno-pie','-no-pie'] if mode!='normal' else []),*[v for p in inc for v in ['-I',str(p)]],*map(str,src),'-lm','-o',str(binary)]
 p=subprocess.run(cmd,cwd=R,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(O/(mode+'_compile.txt')).write_text(p.stdout)
 results.append({'kind':'host_compile','mode':mode,'argv':cmd,'exit':p.returncode});assert p.returncode==0,p.stdout
 outputs=[]
 for case in ['idle_invalid','stale_status','hand_silence','session_sequence','crc','schema','partial']:
  p=subprocess.run([str(binary),case],cwd=R,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
  outputs.append(p.stdout);print(mode,p.stdout,end='');results.append({'mode':mode,'case':case,'exit':p.returncode,'output':p.stdout});assert p.returncode==0
 (O/(mode+'_tests.txt')).write_text(''.join(outputs))
(O/'host_results.json').write_text(json.dumps(results,indent=2)+'\n')
