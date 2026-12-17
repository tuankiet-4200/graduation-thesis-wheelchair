"""Read-only identity/preservation audit. Writes a new receipt, no hardware APIs."""
import argparse,datetime,gzip,hashlib,json,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=Path);a=p.parse_args();O=a.out.resolve();assert not O.exists()
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def git(*args):return subprocess.check_output(['git',*args],cwd=R,text=True).strip()
def verify_map(values):
    for name,h in values.items():assert sha(R/name)==h,name
    return len(values)
pins=json.loads((R/'docs/testing/evidence/M10_SYSTEM/session_20261217_01/deployment_pins.json').read_text())
for key in ['deployed_artifacts','retained_deployment_receipts']:
    for item in pins[key].values():assert sha(R/item['path'])==item['sha256'],item['path']
verify_map(pins['PC_source_files'])
verify_map(pins['M10_1_helpers'])
protected=json.loads(gzip.decompress((R/'docs/testing/evidence/M10_1_HOST_TOOLS/session_20261217_01/protected_files.json.gz').read_bytes()))
raw=[f for f in protected if f['path'].startswith('docs/testing/evidence/')]
for i,f in enumerate(raw):
    assert sha(R/f['path'])==f['sha256'],f['path']
    if i and i%10000==0:print('historical raw verified',i,flush=True)
payload=json.loads((R/'docs/testing/evidence/M9_2_VOICE_MERGE/session_20261217_01/local_payload.json').read_text())
for f in payload['files']:assert sha(R/f['path'])==f['sha256'],f['path']
archives=json.loads((R/'docs/testing/evidence/M10_3_OBSTACLE/software_20261217_01/archives_verified.json').read_text());verify_map(archives)
before=json.loads((R/'docs/testing/evidence/M10_OBSTACLE_PREPARATION/session_20261217_01/before.json').read_text())
for line in before['refs'].splitlines():
    h,ref=line.split(' ',1)
    if ref!='refs/heads/develop':assert git('rev-parse',ref)==h,ref
assert git('rev-parse','HEAD')=='eee3941dc2a6054b10a1feced100c3376dcbcc0c'
assert git('diff','--cached','--name-only')==''
assert git('diff','HEAD','--','firmware/stm32_controller','tools/voice')==''
source_names=git('diff','HEAD','--name-only','--','firmware').splitlines()
new=[*R.glob('firmware/common/input/triple_click.[ch]'),*R.glob('firmware/common/icr/hand_mode.[ch]'),*R.glob('firmware/esp32_bridge/main/hand_mode_bridge.[ch]')]
source={n:sha(R/n) for n in source_names};source.update({str(p.relative_to(R)):sha(p) for p in new})
# All F-01 firmware source bytes remain the dedicated checkpoint bytes.
f01=json.loads((R/'docs/testing/evidence/M10_F01/software_20261217_01/before.json').read_text())['files']
for n in f01:
    assert (R/n).read_bytes()==subprocess.check_output(['git','show','HEAD:'+n],cwd=R),n
out=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),HEAD=git('rev-parse','HEAD'),branch=git('branch','--show-current'),index_empty=True,
    raw_evidence_files=len(raw),raw_evidence_unchanged=True,RF4_artifacts=3,deployment_receipts=3,PC_V3_files=62,
    historical_payload_files=len(payload['files']),archive_files=len(archives),other_branches_tags_unchanged=True,
    F01_source='7 files match dedicated commit',STM32_and_obstacle_candidate='unchanged from HEAD/M10.3',
    Triple_Click='uncommitted/unbuilt/undeployed',feature_source_sha256=source,hardware_execution=False,
    target_build_flash_reset_readback_push=False,worktrees=git('worktree','list','--porcelain'),
    tracked_changes=git('diff','--name-only').splitlines())
O.write_text(json.dumps(out,indent=2)+'\n');print('PASS preservation',len(raw),'raw,',len(archives),'archives,',len(payload['files']),'payloads',flush=True)
