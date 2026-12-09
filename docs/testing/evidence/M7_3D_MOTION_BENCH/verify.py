#!/usr/bin/env python3
"""Read-only M7.3D integrity gate. No builds/tests/probe/Git mutations."""
from pathlib import Path
import hashlib,json,subprocess,struct,xml.etree.ElementTree as ET
D=Path(__file__).resolve().parent
R=D.parents[3]
def read(name):return json.loads((D/name).read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def checked(root,records):
    for record in records:
        p=root/record['path']
        assert p.is_file() and sha(p)==record['sha256'],p
        if 'bytes'in record:assert p.stat().st_size==record['bytes'],p
v=read('verification.json');assert v['classification']=='M7.3D — CODE/HOST/BUILD VERIFIED'
assert subprocess.check_output(['git','branch','--show-current'],cwd=R,text=True).strip()==v['branch']
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==v['HEAD']
manifest=read('manifest.json');checked(D,manifest['files'])
source=read('source_manifest.json');checked(R,source['files'])
p=read('preservation.json');checked(R,p['preserved_entry_files'])
for name in p['allowed_updates']:
    assert (D/'approved_pre_D'/name).is_file(),name
assert p['entry_file_count']==p['preserved_file_count']+len(p['allowed_updates'])==3245
art=read('artifact_manifest.json');checked(R,art);assert len(art)==173
protected=read('protected_artifacts.json');assert len(protected)==72
checked(R,protected)
backup_missing=[]
for r in protected:
    q=Path(r['protected_copy'])
    if q.is_file():assert sha(q)==r['sha256'],q
    else:backup_missing.append(str(q))
index=subprocess.check_output(['git','ls-files','--stage','-z'],cwd=R)
assert hashlib.sha256(index).hexdigest()==p['index_sha256']
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=R)
ide=R/'firmware/stm32_controller/.settings/language.settings.xml'
assert sha(ide)==p['IDE_sha256'] and ide.stat().st_size==p['IDE_bytes']==13935
old=ET.parse(D/'approved_pre_D/firmware/stm32_controller/.cproject').findall('./storageModule/cconfiguration')
current=ET.parse(R/'firmware/stm32_controller/.cproject').findall('./storageModule/cconfiguration')
by_name={c.find('storageModule').get('name'):c for c in current};assert len(old)==19 and len(current)==21
for c in old:
    name=c.find('storageModule').get('name')
    assert ET.canonicalize(ET.tostring(c).decode(),strip_text=True)==ET.canonicalize(ET.tostring(by_name[name]).decode(),strip_text=True),name
assert set(by_name)-{c.find('storageModule').get('name')for c in old}=={'M73_Motion_Logic_Bench','M73_Motion_Powered_Bench'}
base=read('../M7_3BC_MOTION_ODOMETRY_CORE/source_manifest.json')
checked(R,[r for r in base['files']if r['path'].startswith('firmware/stm32_controller/MotionControl/')])
tests=read('test_results.json');latest=tests['latest'];assert len(latest)==68 and len({r['suite']for r in latest.values()})==34
assert all(r['exit_code']==0 for r in latest.values())
for r in tests['all_recorded_attempts']:assert sha(D/r['archive_log'])==r['log_sha256']
for target in ('test','sanitize'):
    n=tests['new_motion_suite'][target];assert sum(n['six_variant_checks'])==n['C_checks_sum']==51349 and n['offline_Python_tests']==12
build=read('build_report.json');assert build['profile_count']==21 and build['existing19_loadable_MATCH']
baseline=read('../M7_2B_PI/verification.json')['build_results']
for name,r in build['profiles'].items():
    if not name.startswith('M73_'):assert r['old_loadable_MATCH']and r['bin_sha256']==r['accepted_bin_sha256']==baseline[name]['bin_sha256'],name
    assert r['M73_symbols_isolated'],name
attempts=read('build_attempts.json');assert attempts['all21_canonical_configs_match_built_copy']
assert all(r['exit_code']==r['compiler_errors']==r['compiler_warnings']==0 for r in attempts['attempts'])
logic=read('inspect_logic.json');powered=read('inspect_powered.json')
assert logic['profile_vm']==0 and logic['geometry']['kind']==1 and not logic['geometry']['powered_ready']
assert powered['profile_vm']==1 and powered['geometry']['track_m']==0 and not powered['geometry']['numeric_valid']and not powered['geometry']['powered_ready']
for r in read('fake_HAL_wire_fixtures.json')['fixtures']:
    raw=bytes.fromhex(r['hex']);assert len(raw)==r['bytes']and hashlib.sha256(raw).hexdigest()==r['sha256']
    assert struct.unpack_from('<I',raw)[0]==0x70301
assert not any(v[k]for k in ('hardware_access','flash_reset_halt_motor_command','hardware_PASS_claim','stage_commit_push','M73E_M74_started'))
print(f'PASS M7.3D offline integrity: {len(manifest["files"])} archive files,{source["file_count"]} source/doc files,3233 preserved entry files,173 artifacts,72 ELF/BIN identities,68 host targets,21 build profiles/19 accepted BINs;index/IDE unchanged.')
if backup_missing:print(f'NOTE {len(backup_missing)} optional temporary backup copies unavailable;all original working artifact identities still verified.')
print('No hardware/build/test execution;no Git mutation. M7.3E NOT STARTED.')
