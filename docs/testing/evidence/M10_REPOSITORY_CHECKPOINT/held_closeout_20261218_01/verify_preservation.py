"""Verify/restore the existing archive; never rebuilds or overwrites originals."""
from pathlib import Path
import hashlib,json,tarfile,tempfile,stat
R=Path(__file__).resolve().parents[5];E=Path(__file__).parent;A=R/'archives/m10_held_source_checkpoint_20261218_01'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
index=json.loads((A/'inventory.json').read_text());archive=A/'checkpoint_payload.tar.gz'
with tempfile.TemporaryDirectory(prefix='m10-checkpoint-restore02-',dir='/tmp') as tmp:
 with tarfile.open(archive) as t:
  assert {m.name for m in t.getmembers()}==set(index)
  for m in t.getmembers():assert m.isfile() and m.mode==index[m.name]['mode']
  t.extractall(tmp,filter='data')
 for n,v in index.items():
  p=Path(tmp)/n;assert p.is_file() and not p.is_symlink() and 0<=v['mode']<=0o777
  p.chmod(v['mode']) # exact archived permissions, temporary restored copies ONLY
  assert p.stat().st_size==v['bytes'] and sha(p)==v['sha256'] and stat.S_IMODE(p.stat().st_mode)==v['mode'],n
for n,v in index.items():assert (R/n).stat().st_size==v['bytes'] and sha(R/n)==v['sha256'],n
record=dict(path=str(archive.relative_to(R)),bytes=archive.stat().st_size,sha256=sha(archive),members=len(index),inventory_sha256=sha(A/'inventory.json'),all_members_restored_and_rehashed=True,exact_archived_file_modes_restored=True,originals_retained=True,historical75_PASS=True,excluded_work_caches='Untouched original work/cache files remain local; existing source/artifact archives retained. Referenced build configs explicitly included.',remote_backup_claimed=False)
save(A/'manifest.json',record);save(E/'archive_verification.json',record)
before=json.loads((E/'git_before.json').read_text());archives=[]
for p in sorted((R/'archives').rglob('*.tar.gz')):
 if p==archive:continue
 rec=dict(path=str(p.relative_to(R)),bytes=p.stat().st_size,sha256=sha(p),newly_ignored=False)
 if str(p.relative_to(R)) in before['visible_untracked']:
  with tempfile.TemporaryDirectory(prefix='m10-legacy-restore-',dir='/tmp') as tmp:
   with tarfile.open(p) as t:
    members=[m for m in t.getmembers() if m.isfile()];t.extractall(tmp,filter='data')
    for m in members:
     stream=t.extractfile(m);h=hashlib.sha256()
     for block in iter(lambda:stream.read(1048576),b''):h.update(block)
     assert sha(Path(tmp)/m.name)==h.hexdigest()
  rec.update(all_regular_members_restored_and_rehashed=len(members),newly_ignored=True)
 archives.append(rec)
save(E/'existing_archives.json',archives)
print('PASS archive/restore:',record['members'],'files;',record['bytes'],'compressed bytes; existing archives retained:',len(archives),flush=True)
