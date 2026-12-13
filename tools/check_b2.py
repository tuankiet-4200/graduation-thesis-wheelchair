#!/usr/bin/env python3
"""Read-only B2 software checkpoint check. No hardware or regression execution."""
from pathlib import Path
import hashlib,json,subprocess,xml.etree.ElementTree as ET
R=Path(__file__).resolve().parents[1];B=R/'docs/testing/evidence/B2_ICR/software_20261211_01'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    v=json.loads((B/'final_manifest.json').read_text());baseline=json.loads((B/'baseline.json').read_text())
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==baseline['head']
    assert subprocess.check_output(['git','branch','--show-current'],cwd=R,text=True).strip()=='develop'
    assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=R)
    old=ET.fromstring(subprocess.check_output(['git','show','HEAD:firmware/stm32_controller/.cproject'],cwd=R));new=ET.parse(R/'firmware/stm32_controller/.cproject').getroot()
    def configs(t):return {c.find('storageModule').get('name'):c for c in t.findall('./storageModule/cconfiguration')}
    oc,nc=configs(old),configs(new);assert set(nc)-set(oc)=={'ICR_Motion_VMOff','ICR_Motion_Powered'}
    for n,c in oc.items():assert ET.canonicalize(ET.tostring(c).decode(),strip_text=True)==ET.canonicalize(ET.tostring(nc[n]).decode(),strip_text=True),n
    ioc='firmware/stm32_controller/STM32_GPIO_Register.ioc';assert (R/ioc).read_bytes()==subprocess.check_output(['git','show','HEAD:'+ioc],cwd=R)
    unchanged=[n for n in baseline['input_sha256'] if not n.startswith(('firmware/common/icr/','firmware/stm32_controller/ICR/')) and n not in ['firmware/stm32_controller/.cproject','firmware/stm32_controller/Core/Inc/runtime_profile.h','AGENTS.md','PROJECT_STATUS.md']]
    for n in unchanged:assert sha(R/n)==baseline['input_sha256'][n],n
    for n,h in v['source_after'].items():assert sha(R/n)==h,n
    for name,p in v['profiles'].items():
        build=json.loads((R/p['verification']).read_text());assert build['status']=='PASS' and not build['warnings']
        for n,h in build['source_sha256'].items():assert sha(R/n)==h,n
        for a in p['artifacts']:assert sha(R/a['path'])==a['sha256'],a['path']
    for a in v['communication_compatibility']['artifacts']:assert sha(R/a['path'])==a['sha256']
    # All selected B1 firmware/configs remain intact, including retained ESP images.
    prep=json.loads((R/'docs/testing/evidence/B1_ICR/hardware/session_20261211_04_freshness_intent/preparation.json').read_text())
    for record in prep['records'].values():
        for a in record['artifacts']:assert sha(R/a['path'])==a['sha256'],a['path']
    for a in v['evidence_files']:
        assert sha(R/a['path'])==a['sha256'],a['path']
    subprocess.run(['git','diff','--check'],cwd=R,check=True)
    print(f'PASS B2: {len(oc)} existing profile configurations/ioc unchanged,2 isolated B2 profiles;{len(unchanged)} protected Motion/PI/Monitor/Encoder/ESP inputs; firmware/test evidence hashes; B1 artifacts intact; HEAD/index unchanged. No device accessed.')
if __name__=='__main__':main()
