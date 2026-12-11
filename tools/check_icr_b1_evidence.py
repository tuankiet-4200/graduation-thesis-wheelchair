#!/usr/bin/env python3
"""Read-only verification of the sealed B1 software results; no device access."""
from pathlib import Path
import hashlib,json,re,subprocess
ROOT=Path(__file__).resolve().parents[1]
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    path=ROOT/'docs/testing/evidence/B1_ICR/software/final_manifest_v2.json'
    m=json.loads(path.read_text());assert m['result']=='PASS'
    for name,h in m['source_sha256'].items():
        assert sha(ROOT/name)==h,name
        assert sha(path.parent/m['source_snapshot']/name)==h,name
    for record in m['records'].values():
        p=ROOT/record['path'];assert sha(p)==record['sha256']
        v=json.loads(p.read_text());assert v['status']=='PASS'
        for c in v['commands']: assert c['exit_code']==0 and sha(ROOT/c['log'])==c['sha256']
        for a in v.get('artifacts',[]): assert sha(ROOT/a['path'])==a['sha256']
    for a in m['attempts']: assert sha(ROOT/a['record'])==a['sha256']
    for c in m['commands']: assert c['exit_code']==0 and sha(ROOT/c['log'])==c['sha256']
    a=m['preservation_archive'];assert sha(ROOT/a['archive'])==a['sha256']
    inventory=json.loads((ROOT/'docs/testing/evidence/B1_ICR/preservation/inventory.json').read_text())['files']
    historical=[n for n in inventory if n.startswith(('docs/testing/evidence/M9','firmware/stm32_controller/build/','firmware/esp32_hand/build/','firmware/esp32_bridge/build/'))]
    assert all(sha(ROOT/n)==inventory[n]['sha256'] for n in historical)
    old=subprocess.check_output(['git','show',m['checkpoint']+':firmware/stm32_controller/.cproject'],cwd=ROOT,text=True)
    blocks=re.findall(r'<cconfiguration\b.*?</cconfiguration>',old,re.S)
    assert all(b in (ROOT/'firmware/stm32_controller/.cproject').read_text() for b in blocks)
    branch=subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip();assert branch=='develop'
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==m['checkpoint']
    assert subprocess.check_output(['git','rev-parse','feature/demo-runtime'],cwd=ROOT,text=True).strip()==m['checkpoint']
    assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=ROOT)
    subprocess.run(['git','diff','--check'],cwd=ROOT,check=True)
    print('PASS: selected host/build records, all attempt records, artifacts/config/source hashes, preservation archive,',len(historical),'historical files,',len(blocks),'legacy profiles; develop at checkpoint; index empty; whitespace clean. No hardware accessed.')
if __name__=='__main__': main()
