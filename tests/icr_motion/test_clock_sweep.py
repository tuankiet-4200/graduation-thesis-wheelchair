"""Bounded fake-HAL SysTick phase sweep; no device access."""
from pathlib import Path
import subprocess,sys
root=Path(__file__).resolve().parent
san=len(sys.argv)>1 and sys.argv[1]=='sanitize'
for variant in [0,1]:
 binary=root/'build'/('platform_san_'+str(variant) if san else 'platform_'+str(variant))
 for phase in range(1,301):
  p=subprocess.run([str(binary),str(phase)],capture_output=True,text=True,timeout=5)
  if p.returncode:
   print(f'FAIL fake HAL VM={variant}, phase={phase}:\n{p.stdout}{p.stderr}');raise SystemExit(p.returncode)
 print(f'PASS fake HAL VM={variant}:300 SysTick clock-read phases; normal source heartbeat elapsed time, no Motion restart/false feedback fault')
