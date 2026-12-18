"""Approved local preservation; file-only. Never deletes or changes originals."""
from pathlib import Path
import hashlib,json,tarfile,tempfile,stat,sys
R=Path(__file__).resolve().parents[5];E=Path(__file__).parent;A=R/'archives/m10_held_source_checkpoint_20261218_01'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
before=json.loads((E/'git_before.json').read_text());selected=set()
for n in before['visible_untracked']+before['modified_tracked']+['.gitignore']:
 p=R/n
 if not n.startswith('archives/') and p.is_file():selected.add(p)
for root in ['docs/testing/evidence/M10_RF5','docs/testing/evidence/M10_SYSTEM','docs/testing/evidence/M10_TRIPLE_CLICK','docs/testing/evidence/B_LITE/hardware/m10_rf5']:
 for p in (R/root).rglob('*'):
  rel=p.relative_to(R)
  if p.is_file() and not any(x in rel.parts for x in ('work','__pycache__','.git')):selected.add(p)
selected.add(E/'git_before.json')
# Explicit build configuration dependencies stay recoverable even inside work/.
for name in ['docs/testing/evidence/M10_RF5/build_20261217_02/candidate_manifest.json','docs/testing/evidence/M10_TRIPLE_CLICK/hand_diag_build_20261218_01/candidate_manifest.json']:
 m=json.loads((R/name).read_text())
 for b in m['boards'].values():
  for n,h in b.get('configuration_sha256',{}).items():
   p=R/n;assert sha(p)==h;selected.add(p)
old75=json.loads((R/'docs/testing/evidence/M9_2_VOICE_MERGE/session_20261217_01/local_payload.json').read_text());assert old75['count']==75
for v in old75['files']:
 p=R/v['path'];assert p.stat().st_size==v['bytes'] and sha(p)==v['sha256'];selected.add(p)
assert all(not p.is_symlink() for p in selected)
A.mkdir(exist_ok=False,parents=True)
index={str(p.relative_to(R)):dict(bytes=p.stat().st_size,sha256=sha(p),mode=stat.S_IMODE(p.stat().st_mode)) for p in sorted(selected)}
save(A/'inventory.json',index);archive=A/'checkpoint_payload.tar.gz'
print('Archiving',len(index),'files,',sum(v['bytes'] for v in index.values()),'bytes before compression',flush=True)
with tarfile.open(archive,'w:gz',compresslevel=4) as t:
 for n in index:t.add(R/n,arcname=n,recursive=False)
with tempfile.TemporaryDirectory(prefix='m10-checkpoint-restore-',dir='/tmp') as tmp:
 with tarfile.open(archive) as t:t.extractall(tmp,filter='data')
 for n,v in index.items():
  p=Path(tmp)/n;assert p.stat().st_size==v['bytes'] and sha(p)==v['sha256'] and stat.S_IMODE(p.stat().st_mode)==v['mode'],n
for n,v in index.items():assert (R/n).stat().st_size==v['bytes'] and sha(R/n)==v['sha256'],n
save(A/'manifest.json',dict(path=str(archive.relative_to(R)),bytes=archive.stat().st_size,sha256=sha(archive),members=len(index),inventory_sha256=sha(A/'inventory.json'),all_members_restored_and_rehashed=True,originals_retained=True,historical75_PASS=True,excluded_work_caches='Original work/cache files remain in place and in pre-inventory; existing source/artifact archives retained. Referenced build configs explicitly included.',remote_backup_claimed=False))
# Every existing archive stays byte-identical; new retention rules concern only
# the previously visible archives, each additionally restored below.
archives=[]
for p in sorted((R/'archives').rglob('*.tar.gz')):
 if p==archive:continue
 rec=dict(path=str(p.relative_to(R)),bytes=p.stat().st_size,sha256=sha(p),newly_ignored=False)
 if str(p.relative_to(R)) in before['visible_untracked']:
  with tempfile.TemporaryDirectory(prefix='m10-legacy-restore-',dir='/tmp') as tmp:
   with tarfile.open(p) as t:
    names=[m.name for m in t.getmembers() if m.isfile()];t.extractall(tmp,filter='data')
    for n in names:
     stream=t.extractfile(n);rest=Path(tmp)/n
     h=hashlib.sha256()
     for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
     assert sha(rest)==h.hexdigest(),n
  rec.update(all_regular_members_restored_and_rehashed=len(names),newly_ignored=True)
 archives.append(rec)
save(E/'existing_archives.json',archives)
save(E/'archive_verification.json',json.loads((A/'manifest.json').read_text()))
print('Archive/restore PASS:',archive.stat().st_size,'bytes; original75 intact; legacy archives verified',flush=True)
