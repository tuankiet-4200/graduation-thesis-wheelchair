from pathlib import Path
import json,hashlib,subprocess,sys
r=Path('/home/kietnt/Projects/graduation-thesis-wheelchair');e=r/'docs/testing/evidence/M9_ACK_D1_HARDWARE/session_20261211_01';p=json.loads((e/'preparation.json').read_text());arts=p['D1']['artifacts']
for a in arts:assert hashlib.sha256((r/a['path']).read_bytes()).hexdigest()==a['sha256']
elf=r/next(a['path'] for a in arts if a['path'].endswith('.elf'));binary=next(a for a in arts if a['path'].endswith('.bin'));readback=e/'stm32_D1_readback.bin';assert not readback.exists()
cli='/opt/st/stm32cubeide_2.2.0/plugins/com.st.stm32cube.ide.mcu.externaltools.cubeprogrammer.linux64_2.2.500.202603051304/tools/bin/STM32_Programmer_CLI'
subprocess.run([sys.executable,'/tmp/m9d1_run.py','flash_stm32_D1',cli,'-c','port=SWD','sn=37FF71064E57343643E71443','mode=NORMAL','reset=SWrst','freq=4000','-d',str(elf),'-v','-u','0x08000000',str(binary['bytes']),str(readback),'-rst'],check=True)
assert readback.read_bytes()==(r/binary['path']).read_bytes();sha=hashlib.sha256(readback.read_bytes()).hexdigest();assert sha==binary['sha256']
(e/'readback_verification.json').write_text(json.dumps({'address':'0x08000000','bytes':len(readback.read_bytes()),'sha256':sha,'byte_identical':True,'scope':'BIN region read before final explicit boot reset in same flash command'},indent=2)+'\n')
with (e/'boot_snapshot.console.txt').open('w') as f:subprocess.run([sys.executable,'/tmp/m9d1_snapshot.py','boot_snapshot'],stdout=f,stderr=subprocess.STDOUT,check=True)
d=json.loads((e/'boot_snapshot.json').read_text());print('D1 verified/readback',sha,'boot',d['app'],'diag version/press/edge',d['ack_diag']['version'],d['ack_diag']['physical_presses'],d['ack_diag']['edge']['valid'],flush=True)
