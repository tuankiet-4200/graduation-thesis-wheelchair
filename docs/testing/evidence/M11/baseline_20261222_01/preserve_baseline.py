"""Approved file-only checkpoint archive; originals and historical outcomes retained."""
from pathlib import Path
import hashlib,json,os,stat,subprocess,tarfile,tempfile
R=Path(__file__).resolve().parents[5];P=Path(__file__).parent;A=R/'archives/m11_hand_voice_baseline_20261222_01'
sha=lambda p:hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
rows=[s[3:] for s in subprocess.check_output(['git','status','--porcelain=v1','-uall','-z'],cwd=R).decode().split('\0') if s]
selected={R/n for n in rows if (R/n).is_file() and not n.startswith(('archives/','.m11-deps/','docs/testing/evidence/M11/'))}
for n in ['B_LITE/hardware/m10_rf5','M10_HAND_FINAL','M10_HAND_RECAL','M10_VOICE_TERMINAL_FIX','M10_VOICE_PATH_DIAG','M10_SYSTEM']:
 for base,dirs,files in os.walk(R/'docs/testing/evidence'/n):
  dirs[:]=[d for d in dirs if d not in ('work','build','__pycache__','.git','serial_bin')]
  for name in files:
   q=Path(base)/name
   if q.is_file():selected.add(q)
# Explicit target config records stay recoverable; generated build trees stay local.
for prefix in ('M10_HAND_FINAL/build_20261221_01','M10_HAND_RECAL/build_20261222_01'):
 for build in (R/'docs/testing/evidence'/prefix/'work').glob('*/build'):
  for n in ('sdkconfig','CMakeCache.txt','compile_commands.json','project_description.json'):
   q=build/n
   if q.is_file():selected.add(q)
old=json.loads((R/'docs/testing/evidence/M9_2_VOICE_MERGE/session_20261217_01/local_payload.json').read_text());assert old['count']==75
for item in old['files']:
 q=R/item['path'];assert q.stat().st_size==item['bytes'] and sha(q)==item['sha256'];selected.add(q)
for q in selected:assert not q.is_symlink(),str(q)
A.mkdir(parents=True,exist_ok=False)
index={str(q.relative_to(R)):dict(bytes=q.stat().st_size,sha256=sha(q),mode=stat.S_IMODE(q.stat().st_mode)) for q in sorted(selected)}
save(A/'inventory.json',index);archive=A/'baseline_payload.tar.gz';print('ARCHIVE',len(index),'files',sum(i['bytes'] for i in index.values()),'bytes',flush=True)
with tarfile.open(archive,'w:gz',compresslevel=2) as tf:
 for n in index:tf.add(R/n,arcname=n,recursive=False)
with tempfile.TemporaryDirectory(prefix='m11-baseline-restore-',dir='/tmp') as restore:
 with tarfile.open(archive,'r:gz') as tf:tf.extractall(restore,filter='data')
 for n,item in index.items():
  q=Path(restore)/n;assert q.stat().st_size==item['bytes'] and sha(q)==item['sha256'],n
for n,item in index.items():assert (R/n).stat().st_size==item['bytes'] and sha(R/n)==item['sha256'],n
save(A/'manifest.json',dict(archive=str(archive.relative_to(R)),bytes=archive.stat().st_size,sha256=sha(archive),members=len(index),inventory_sha256=sha(A/'inventory.json'),actual_full_restore_rehash_PASS=True,originals_retained=True,historical75_PASS=True))
save(P/'archive_verification.json',json.loads((A/'manifest.json').read_text()));save(P/'existing_archives.json',[dict(path=str(q.relative_to(R)),bytes=q.stat().st_size,sha256=sha(q)) for q in sorted((R/'archives').rglob('*.tar.gz')) if q!=archive])
print('RESTORE/REHASH PASS',archive.stat().st_size,'bytes; old75 preserved',flush=True)
