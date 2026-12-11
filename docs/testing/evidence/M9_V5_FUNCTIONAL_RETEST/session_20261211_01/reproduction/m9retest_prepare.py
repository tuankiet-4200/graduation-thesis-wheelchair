from pathlib import Path
import json,datetime,hashlib,subprocess,shutil
r=Path.cwd();e=r/'docs/testing/evidence/M9_V5_FUNCTIONAL_RETEST/session_20261211_01';e.mkdir(parents=True,exist_ok=False);(e/'serial').mkdir();(e/'observer').mkdir();(e/'reproduction').mkdir()
v=json.loads((r/'docs/testing/evidence/M9_TIMEBASE/software_20261210_01/verification.json').read_text());h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for n,s in v['source_sha256'].items():assert h(r/n)==s,n
for a in v['build']['artifacts']:assert h(r/a['path'])==a['sha256']
(e/'preparation.json').write_text(json.dumps({'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'operator_confirmation':'Đúng tất cả, cho phép functional retest V5 VM-OFF','confirmed':['VM physically disconnected','UART/common GND correct','all logic power connected','Hand/K0 released','Neutral fixed'],'mode':'Hardware-only V5 functional retest; DWT limitation OPEN; no source/build/V6/flash; stop affected tests on firmware faults/unexpected recovery/authorization/output/STOP failure','V5':v['build']['artifacts'],'source_sha256':v['source_sha256'],'HEAD':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()},indent=2,ensure_ascii=False)+'\n')
(e/'git_status_before.txt').write_text(subprocess.check_output(['git','status','--short'],text=True));old=r/'docs/testing/evidence/M9_V5_HARDWARE/session_20261210_01'
for n in ['V5_symbols.txt','V5_layouts.txt']:shutil.copy2(old/n,e/n)
for n in ['run','serial','snapshot']:
 s=Path('/tmp/m9v5_'+n+'.py').read_text().replace('M9_V5_HARDWARE/session_20261210_01','M9_V5_FUNCTIONAL_RETEST/session_20261211_01');Path('/tmp/m9retest_'+n+'.py').write_text(s)
print('New retest session ready;205 inputs and V5 artifacts verified')
