from pathlib import Path
import sys,subprocess,json,hashlib
r=Path('/home/kietnt/Projects/graduation-thesis-wheelchair');e=r/'docs/testing/evidence/M9_V5_HARDWARE/session_20261210_01';v=json.loads((e/'preparation.json').read_text());assert not json.loads((e/'preflash_comparison.json').read_text())['already_V5']
for a in v['V5']['artifacts']:assert hashlib.sha256((r/a['path']).read_bytes()).hexdigest()==a['sha256']
elf=r/v['V5']['artifacts'][0]['path'];a=next(a for a in v['V5']['artifacts'] if a['path'].endswith('.bin'));cli='/opt/st/stm32cubeide_2.2.0/plugins/com.st.stm32cube.ide.mcu.externaltools.cubeprogrammer.linux64_2.2.500.202603051304/tools/bin/STM32_Programmer_CLI';readback=e/'stm32_V5_readback.bin'
subprocess.run([sys.executable,'/tmp/m9v5_run.py','flash_stm32_v5',cli,'-c','port=SWD','sn=37FF71064E57343643E71443','mode=NORMAL','reset=SWrst','freq=4000','-d',str(elf),'-v','-u','0x08000000',str(a['bytes']),str(readback),'-rst'],check=True)
assert hashlib.sha256(readback.read_bytes()).hexdigest()==a['sha256'];assert readback.read_bytes()==(r/a['path']).read_bytes()
(e/'readback_verification.json').write_text(json.dumps({'address':'0x08000000','bytes':a['bytes'],'sha256':a['sha256'],'byte_identical':True,'scope':'V5 BIN region; upload before final explicit boot reset'},indent=2)+'\n')
subprocess.run([sys.executable,'/tmp/m9v5_snapshot.py','boot_snapshot'],check=True)
subprocess.run([sys.executable,'/tmp/m9v5_testA.py'],check=True)
