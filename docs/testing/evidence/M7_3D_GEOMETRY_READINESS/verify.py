#!/usr/bin/env python3
"""Read-only geometry-readiness integrity; --local checks durable archive too.
Never executes builds/tests/helpers/probe commands or writes Git/device state.
"""
from pathlib import Path
import argparse,hashlib,json,subprocess,xml.etree.ElementTree as ET
D=Path(__file__).resolve().parent;R=D.parents[3]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def checked(root,records):
    for r in records:
        p=root/r['path'];assert p.is_file()and sha(p)==r['sha256'],p
        if 'bytes'in r:assert p.stat().st_size==r['bytes'],p
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--local',action='store_true');args=p.parse_args()
j=json.loads((D/'verification.json').read_text());checked(R,j['source_files'])
assert not j['M73E_started']and not j['hardware_operations_executed']and not j['stage_commit_push']and not j['M74_started']
assert subprocess.check_output(['git','branch','--show-current'],cwd=R,text=True).strip()==j['branch']
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==j['HEAD']
index=subprocess.check_output(['git','ls-files','--stage','-z'],cwd=R);assert hashlib.sha256(index).hexdigest()==j['preservation']['index_sha256']
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=R)
oldD=R/'docs/testing/evidence/M7_3D_MOTION_BENCH'
checked(oldD,json.loads((oldD/'manifest.json').read_text())['files'])
checked(R,json.loads((oldD/'artifact_manifest.json').read_text()))
# Core/PI/drivers remain exactly as approved;only current geometry header changes.
core=json.loads((R/'docs/testing/evidence/M7_3BC_MOTION_ODOMETRY_CORE/source_manifest.json').read_text())
checked(R,[r for r in core['files']if r['path'].startswith('firmware/stm32_controller/MotionControl/')])
for directory in ['SpeedControl','M7PIBench','M6DualBench','M6EncoderBench','M6Bench','Core']:
    for f in (R/'firmware/stm32_controller'/directory).rglob('*'):
        if f.suffix in('.c','.h'):assert f.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(f.relative_to(R))],cwd=R),f
old=ET.fromstring(subprocess.check_output(['git','show','HEAD:firmware/stm32_controller/.cproject'],cwd=R));current=ET.parse(R/'firmware/stm32_controller/.cproject')
by={c.find('storageModule').get('name'):c for c in current.findall('./storageModule/cconfiguration')};assert len(by)==21
for c in old.findall('./storageModule/cconfiguration'):
    name=c.find('storageModule').get('name');assert ET.canonicalize(ET.tostring(c).decode(),strip_text=True)==ET.canonicalize(ET.tostring(by[name]).decode(),strip_text=True)
    assert not any(e.get('name')in('MotionControl','M73MotionBench')for e in by[name].findall('.//sourceEntries/entry'))
ide=R/'firmware/stm32_controller/.settings/language.settings.xml';assert sha(ide)==j['preservation']['IDE_sha256']and ide.stat().st_size==13935
assert len(j['focused_host_results'])==8 and all(r['exit_code']==0 for r in j['focused_host_results'])
assert j['build']['exit_code']==j['build']['compiler_errors']==j['build']['compiler_warnings']==0
for mode in ['logic','powered']:
    a=j['artifacts'][mode]
    for kind in ['ELF','BIN']:
        f=R/a[kind];assert f.is_file()and sha(f)==a[kind+'_sha256']and f.stat().st_size==a[kind+'_bytes'],f
assert j['artifacts']['logic']['BIN_matches_approved_D']
assert j['artifacts']['logic']['geometry']['track_m']==.172 and not j['artifacts']['logic']['geometry']['powered_ready']
g=j['artifacts']['powered']['geometry'];assert g['track_m']==.120 and g['revision']==2 and g['measured_mask']==1 and g['powered_ready']and g['minimum_turn_ms']==1896
if args.local:
    archive=R/j['local_archive'];manifest=archive/'local_manifest.json';assert sha(manifest)==j['local_manifest_sha256']
    checked(archive,json.loads(manifest.read_text())['files'])
    preserved=json.loads((archive/'preservation.json').read_text());checked(R,preserved['unchanged_entry_files'])
print('PASS geometry readiness integrity:120mm physical vs172mm synthetic,4 suites/8 targets,2 builds,19 historical profiles isolated,173 original artifacts/index/IDE unchanged.')
print('No hardware/build/test execution;no Git mutation. M7.3E NOT STARTED.')
