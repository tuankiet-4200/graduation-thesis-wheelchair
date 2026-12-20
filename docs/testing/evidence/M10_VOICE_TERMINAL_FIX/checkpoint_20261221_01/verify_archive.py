"""Hash-indexed Voice evidence restore, files only; never overwrites differing data."""
from pathlib import Path,PurePosixPath
import argparse,hashlib,json,tarfile,tempfile
O=Path(__file__).resolve().parent;R=O.parents[4]
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def verify(target,inventory=None):
 reg=json.loads((inventory or O/'archive_inventory.json').read_text());archive=R/reg['archive']
 assert archive.stat().st_size==reg['archive_bytes'] and sha(archive)==reg['archive_sha256']
 target=target.absolute();target.mkdir(parents=True,exist_ok=True);seen=set();new=0
 with tarfile.open(archive,'r|gz') as t:
  for m in t:
   name=PurePosixPath(m.name);assert m.isfile() and not name.is_absolute() and '..' not in name.parts
   assert m.name in reg['files'] and m.name not in seen;seen.add(m.name);rec=reg['files'][m.name]
   assert rec['bytes']==m.size;p=target/str(name)
   assert not any(q.is_symlink() for q in [p,*p.parents])
   p.parent.mkdir(parents=True,exist_ok=True);exists=p.exists()
   if exists:assert p.is_file() and p.stat().st_size==rec['bytes'] and sha(p)==rec['sha256'],'Refuse overwrite: '+str(p)
   h=hashlib.sha256();size=0;f=t.extractfile(m)
   out=None if exists else p.open('xb')
   try:
    for b in iter(lambda:f.read(1024*1024),b''):
     h.update(b);size+=len(b)
     if out:out.write(b)
   finally:
    f.close()
    if out:out.close()
   if not exists:p.chmod(m.mode&0o777);new+=1
   assert size==rec['bytes'] and h.hexdigest()==rec['sha256'] and sha(p)==rec['sha256'],str(p)
 assert seen==set(reg['files'])
 return dict(archive=reg['archive'],sha256=reg['archive_sha256'],members_verified=len(seen),restored_new_files=new,existing_identical_files=len(seen)-new,hardware_build_Git_actions=False,scope='Raw success/failure bytes preserved; no campaign reclassification; local archive required with Git clone')
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--restore',type=Path);ap.add_argument('--inventory',type=Path);ap.add_argument('--report',type=Path,required=True);a=ap.parse_args();assert not a.report.exists()
 if a.restore:result=verify(a.restore,a.inventory)
 else:
  with tempfile.TemporaryDirectory(prefix='voice-evidence-restore-') as t:result=verify(Path(t),a.inventory)
 with a.report.open('x') as f:json.dump(result,f,indent=2);f.write('\n')
 print('PASS Voice payload/full restore',result['members_verified'],'members')
