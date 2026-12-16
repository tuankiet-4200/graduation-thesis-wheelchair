"""Verify baseline or restore to a NEW empty directory; no live-repo overwrite."""
from pathlib import Path,PurePosixPath
import argparse,hashlib,json,tarfile,tempfile
B=Path(__file__).resolve().parent

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify(dest):
 inv=json.loads((B/'inventory.json').read_text());archive=B/'pc_voice_functional_baseline.tar.gz'
 assert archive.stat().st_size==inv['bytes'] and sha(archive)==inv['sha256']
 dest=dest.absolute();assert not dest.is_symlink()
 dest.mkdir(parents=True,exist_ok=True);assert not any(dest.iterdir()),'Require NEW empty destination; no overwrite'
 seen=set()
 with tarfile.open(archive,'r|gz') as t:
  for m in t:
   n=PurePosixPath(m.name);assert m.isfile() and not n.is_absolute() and '..' not in n.parts
   assert m.name in inv['files'] and m.name not in seen;seen.add(m.name)
   p=dest/n;p.parent.mkdir(parents=True,exist_ok=True)
   with t.extractfile(m) as src,p.open('xb') as out:
    for data in iter(lambda:src.read(1024*1024),b''):out.write(data)
   p.chmod(m.mode&0o777);expected=inv['files'][m.name]
   assert p.stat().st_size==expected['bytes'] and sha(p)==expected['sha256'],p
 assert seen==set(inv['files'])
 return {'status':'BASELINE FULL RESTORE PASS','members':len(seen),'sha256':inv['sha256'],'bytes':inv['bytes'],'destination':str(dest),'production_unchanged':True}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--restore',type=Path);p.add_argument('--report',type=Path);a=p.parse_args()
 if a.restore:result=verify(a.restore)
 else:
  with tempfile.TemporaryDirectory(prefix='voice_baseline_verify_') as tmp:result=verify(Path(tmp))
 if a.report:
  with a.report.open('x') as f:json.dump(result,f,indent=2);f.write('\n')
 print(json.dumps(result,indent=2))
