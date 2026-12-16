"""Exact allowlisted import into isolated worktree; originals retained. No staging/commit."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess,tarfile
R=Path(__file__).resolve().parents[5];O=Path(__file__).resolve().parent
I=R/'.integration-worktrees/m9_2_voice_20261216_01';V=R.parent/'graduation-thesis-voice'
D=R/'docs/testing/evidence/B_LITE/M9_2_VOICE/powered_turns_closeout_20261216_01';A=R/'archives/m9_2_voice_integration_20261216_01'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(n):return json.loads((D/n).read_text())
def save(p,x):
 p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('x') as f:json.dump(x,f,indent=2);f.write('\n')
def copy(n,root=R,replace=False):
 src=root/n;target=I/n;target.parent.mkdir(parents=True,exist_ok=True)
 if target.exists():
  if sha(src)==sha(target):return
  assert replace,'Existing differing import '+n
  assert n in ('PROJECT_STATUS.md','tests/icr_lite/test_voice_session.py','tests/icr_lite/voice_session_fixture.c')
 target.write_bytes(src.read_bytes());target.chmod(src.stat().st_mode&0o777)
def main():
 assert subprocess.check_output(['git','-C',str(I),'branch','--show-current'],text=True).strip()=='integration/m9-2-voice-v3-20261216'
 imported=[]
 for x in read('selective_source_paths.json'):
  assert sha(V/x['path'])==x['sha256'];copy(x['path'],V)
  # Git tracks executable/non-executable, not the source worktree's group-write bit.
  (I/x['path']).chmod(0o755 if x['mode']=='100755' else 0o644)
  assert sha(I/x['path'])==x['sha256'];imported.append(x)
 assert len(imported)==62
 for x in read('host_support_review_paths.json'):
  assert sha(R/x['path'])==x['sha256'];copy(x['path'],replace=x['path'].startswith('tests/icr_lite/') and x['path'] in ['tests/icr_lite/test_voice_session.py','tests/icr_lite/voice_session_fixture.c'])
 for x in read('main_documentation_paths.json'):
  assert sha(R/x['path'])==x['sha256'];copy(x['path'],replace=x['path']=='PROJECT_STATUS.md')
 for x in read('checkpoint_paths.json'):
  assert sha(V/x['path'])==x['sha256'];copy(x['path'],V)
 # Archive complete selected success/failure evidence, not just favorable summaries.
 evidence={x['path']:x for x in read('necessary_voice_evidence_paths.json')}
 for p in sorted(D.rglob('*')):
  if p.is_file() and '__pycache__' not in p.parts:evidence[str(p.relative_to(R))]=dict(path=str(p.relative_to(R)),sha256=sha(p),bytes=p.stat().st_size)
 # Retain original host-fixture provenance and logs; native binaries remain a separately verified cache.
 L=R/'docs/testing/evidence/B_LITE/M9_2_VOICE/laptop_20261214_01'
 for p in sorted(L.rglob('*')):
  if p.is_file() and 'host' not in p.relative_to(L).parts:evidence[str(p.relative_to(R))]=dict(path=str(p.relative_to(R)),sha256=sha(p),bytes=p.stat().st_size)
 archive=A/'voice_integration_evidence.tar.gz'
 with tarfile.open(archive,'x:gz',compresslevel=6) as t:
  for n,x in sorted(evidence.items()):
   assert sha(R/n)==x['sha256'];t.add(R/n,arcname=n,recursive=False)
 registry=dict(schema=1,archive=str(archive.relative_to(R)),archive_bytes=archive.stat().st_size,archive_sha256=sha(archive),files={n:dict(bytes=x['bytes'],sha256=x['sha256']) for n,x in sorted(evidence.items())},policy='Local hash-indexed payload, all originals retained, full restore required; no raw campaign verdict changed',RF4_dependency_archive='archives/demo_hand_rf4_20261215/rf4_hand_payload.tar.gz',absolute_original_root=str(R))
 save(O/'archive_inventory.json',registry)
 # Metadata/reproduction scripts enter Git; large payload remains in the verified archive.
 metadata=[]
 for n,x in evidence.items():
  p=Path(n)
  if p.suffix not in ('.json','.md','.py','.sh','.c','.h','.diff','.patch') or 'pre_checkpoint_images' in p.parts:continue
  copy(n);metadata.append(n)
 for name in ('.gitignore','README.md','PROJECT_STATUS.md','CODEX_HANDOVER.md'):
  dst=O/'historical_feature_root'/name;dst.parent.mkdir(parents=True,exist_ok=True)
  with dst.open('xb') as f:f.write(subprocess.check_output(['git','-C',str(R),'show','854c032c:'+name]))
 save(O/'import_manifest.json',dict(source=imported,host_support=read('host_support_review_paths.json'),checkpoint_files=read('checkpoint_paths.json'),main_documentation=read('main_documentation_paths.json'),evidence_metadata_paths=sorted(metadata),firmware_changes=False,runtime_changes=False,branch='integration/m9-2-voice-v3-20261216',base='83314ff9d1d7a6675589f1b7210e2d74cf1ffd78'))
 for p in O.rglob('*'):
  if p.is_file():copy(str(p.relative_to(R)))
 # The original payload archives stay in main. A documented extra copy makes the
 # review worktree self-contained for restoration; no symlinks to mutable originals.
 for p in A.iterdir():
  if p.is_file():copy(str(p.relative_to(R)))
 print('PASS exact62 import; metadata',len(metadata),'archive members',len(evidence),'archive bytes',registry['archive_bytes'])
if __name__=='__main__':main()
