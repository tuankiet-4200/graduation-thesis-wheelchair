from pathlib import Path
import json,hashlib,datetime,subprocess,shutil
r=Path.cwd();e=r/'docs/testing/evidence/M9_UART_DIAGNOSTIC/session_20261211_01';e.mkdir(parents=True,exist_ok=False);(e/'serial').mkdir();(e/'reproduction').mkdir()
v=json.loads((r/'docs/testing/evidence/M9_TIMEBASE/software_20261210_01/verification.json').read_text());h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for n,s in v['source_sha256'].items():assert h(r/n)==s,n
for x in v['build']['artifacts']:assert h(r/x['path'])==x['sha256']
paths=['firmware/esp32_hand/build/m9_physical_inputs/wheelchair_hand_m4_2a.elf','firmware/esp32_hand/build/m9_physical_inputs/wheelchair_hand_m4_2a.bin','firmware/esp32_bridge/build/m9_physical_inputs/wheelchair_bridge_m4_1.elf','firmware/esp32_bridge/build/m9_physical_inputs/wheelchair_bridge_m4_1.bin']
(e/'preparation.json').write_text(json.dumps({'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'UART diagnostics only; no firmware edit/build/flash/D2 fix/clock or firmware baud change; read-only hardware diagnostics authorized by current request; reset/re-wire needs separate confirmation','safety':'User states VM remains disconnected, STM32 output inhibited; no ACK/ARM/RUN','STM32':v['build']['artifacts'],'ESP_expected':[{'path':p,'bytes':(r/p).stat().st_size,'sha256':h(r/p)} for p in paths],'source_sha256':v['source_sha256'],'HEAD':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()},indent=2)+'\n')
(e/'git_status_before.txt').write_text(subprocess.check_output(['git','status','--short'],text=True))
for n in ['run','serial','snapshot']:
 s=Path('/tmp/m9v5_'+n+'.py').read_text().replace('M9_V5_HARDWARE/session_20261210_01','M9_UART_DIAGNOSTIC/session_20261211_01');Path('/tmp/m9uart_'+n+'.py').write_text(s)
old=r/'docs/testing/evidence/M9_V5_HARDWARE/session_20261210_01'
for n in ['V5_symbols.txt','V5_layouts.txt']:shutil.copy2(old/n,e/n)
print('Prepared UART diagnostic evidence;205 inputs and expected artifacts verified')
