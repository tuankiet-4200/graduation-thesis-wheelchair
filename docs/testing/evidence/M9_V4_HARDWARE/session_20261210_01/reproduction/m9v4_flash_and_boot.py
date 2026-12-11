from pathlib import Path
import sys,subprocess,json,hashlib
r=Path('/home/kietnt/Projects/graduation-thesis-wheelchair');e=r/'docs/testing/evidence/M9_V4_HARDWARE/session_20261210_01';v=json.loads((e/'preparation.json').read_text())
assert not json.loads((e/'preflash_comparison.json').read_text())['already_V4']
for a in v['V4']['artifacts']: assert hashlib.sha256((r/a['path']).read_bytes()).hexdigest()==a['sha256']
elf=r/v['V4']['artifacts'][0]['path'];cli='/opt/st/stm32cubeide_2.2.0/plugins/com.st.stm32cube.ide.mcu.externaltools.cubeprogrammer.linux64_2.2.500.202603051304/tools/bin/STM32_Programmer_CLI'
subprocess.run([sys.executable,'/tmp/m9v4_run.py','flash_stm32_v4',cli,'-c','port=SWD','sn=37FF71064E57343643E71443','mode=NORMAL','reset=SWrst','freq=4000','-d',str(elf),'-v','-rst'],check=True)
subprocess.run([sys.executable,'/tmp/m9v4_snapshot.py','boot_snapshot'],check=True)
