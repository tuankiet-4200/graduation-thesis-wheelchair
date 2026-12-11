from pathlib import Path
import json,hashlib,datetime,subprocess,shutil
r=Path.cwd();e=r/'docs/testing/evidence/M9_V5_FUNCTIONAL/session_20261211_01';e.mkdir(parents=True,exist_ok=False);(e/'serial').mkdir();(e/'reproduction').mkdir()
v=json.loads((r/'docs/testing/evidence/M9_TIMEBASE/software_20261210_01/verification.json').read_text());h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for p,s in v['source_sha256'].items():assert h(r/p)==s,p
for a in v['build']['artifacts']:assert h(r/a['path'])==a['sha256']
old=r/'docs/testing/evidence/M9_V5_HARDWARE/session_20261210_01'
for n in ['V5_symbols.txt','V5_layouts.txt']:shutil.copy2(old/n,e/n)
(e/'git_status_before.txt').write_text(subprocess.check_output(['git','status','--short'],text=True));assert not subprocess.check_output(['git','diff','--cached','--name-only'],text=True)
(e/'preparation.json').write_text(json.dumps({'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'operator_confirmation':'Đúng tất cả, cho phép functional test V5 VM-OFF','conditions':['VM physically disconnected','UART PA2->G16/G17->PA3/common GND','3 boards connected','Hand/K0 released'],'decision':'Operator approved A: functional VM-OFF integration allowed; historical Test A FAIL unchanged, DWT limitation OPEN; no powered integration; no deadline/guard changes','firmware':v['build']['artifacts'],'source_sha256':v['source_sha256'],'source_inputs_verified':len(v['source_sha256']),'HEAD':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()},indent=2,ensure_ascii=False)+'\n')
# Host-only logging helpers, no firmware changes; preserve old session paths.
s=Path('/tmp/m9v5_serial.py').read_text().replace('M9_V5_HARDWARE/session_20261210_01','M9_V5_FUNCTIONAL/session_20261211_01');Path('/tmp/m9func_serial.py').write_text(s)
s=Path('/tmp/m9v5_snapshot.py').read_text().replace('M9_V5_HARDWARE/session_20261210_01','M9_V5_FUNCTIONAL/session_20261211_01');Path('/tmp/m9func_snapshot.py').write_text(s)
s=Path('/tmp/m9v5_run.py').read_text().replace('M9_V5_HARDWARE/session_20261210_01','M9_V5_FUNCTIONAL/session_20261211_01');Path('/tmp/m9func_run.py').write_text(s)
print('Prepared new session;205 inputs and V5 artifacts verified; operator confirmation saved')
