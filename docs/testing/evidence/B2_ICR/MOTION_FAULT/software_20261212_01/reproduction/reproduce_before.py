"""Build/run the known1ms bug against preserved BEFORE source. Host only."""
from pathlib import Path
import shlex,subprocess
R=Path(__file__).resolve().parents[7];O=Path(__file__).resolve().parent.parent
p=subprocess.run(['make','-Bn','-C','tests/icr_motion','build/fault'],cwd=R,capture_output=True,text=True,check=True)
line=next(x for x in p.stdout.splitlines() if ' -std=c11 'in x)
args=shlex.split(line)
args.insert(1,'-DB2_REPRO_OLD=1')
args[args.index('../../firmware/stm32_controller/ICRMotion/Src/icr_motion.c')]=str(O/'before/firmware/stm32_controller/ICRMotion/Src/icr_motion.c')
args[args.index('-o')+1]='build/fault_before'
subprocess.run(args,cwd=R/'tests/icr_motion',check=True)
subprocess.run([R/'tests/icr_motion/build/fault_before'],cwd=R,check=True)
