#!/usr/bin/env python3
"""Restore/verify at a separate path, never overwrite different bytes or use devices."""
from pathlib import Path,PurePosixPath
import argparse,hashlib,json,os,subprocess,tarfile,tempfile
V=Path(__file__).resolve().parents[5];O=Path(__file__).resolve().parent
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def verify(dest):
 inv=json.loads((O/'archive_inventory.json').read_text());archive=V/inv['archive']
 assert archive.stat().st_size==inv['bytes'] and sha(archive)==inv['sha256']
 dest=dest.absolute();assert not dest.is_symlink();dest.mkdir(parents=True,exist_ok=True)
 # Cannot target production Voice/dependency/wheelchair worktrees.
 for original in ('source_root_original','dependency_root_original','cross_repo_original'):
  p=Path(inv[original]).resolve()
  assert dest.resolve()!=p and p not in dest.resolve().parents,'Use a separate restoration folder'
 seen=set();created=0
 with tarfile.open(archive,'r|gz') as t:
  for m in t:
   n=PurePosixPath(m.name);assert m.isfile() and not n.is_absolute() and '..' not in n.parts
   assert m.name in inv['files'] and m.name not in seen;seen.add(m.name)
   expected=inv['files'][m.name];assert m.size==expected['bytes']
   target=dest/n;assert not any(p.is_symlink() for p in [target,*target.parents])
   target.parent.mkdir(parents=True,exist_ok=True);existed=target.exists()
   if existed:assert target.is_file() and target.stat().st_size==expected['bytes'] and sha(target)==expected['sha256'],'Refuse overwrite: '+str(target)
   digest=hashlib.sha256();count=0
   with t.extractfile(m) as src:
    if existed:
     for data in iter(lambda:src.read(1024*1024),b''):digest.update(data);count+=len(data)
    else:
     with target.open('xb') as out:
      for data in iter(lambda:src.read(1024*1024),b''):out.write(data);digest.update(data);count+=len(data)
     target.chmod(m.mode&0o777);created+=1
   assert count==expected['bytes'] and digest.hexdigest()==expected['sha256'] and sha(target)==expected['sha256']
 assert seen==set(inv['files'])
 dependency=dest/'dependencies/whisper.cpp'
 env={**os.environ,'LD_LIBRARY_PATH':str(dependency/'build/src')+os.pathsep+str(dependency/'build/ggml/src')}
 process=subprocess.run([str(dest/inv['whisper_binary']),'--help'],capture_output=True,text=True,env=env,timeout=10)
 assert process.returncode==0 and 'usage:' in (process.stdout+process.stderr).lower(),'Restored whisper binary/library execution failed'
 return {'status':'FULL ARCHIVE RESTORE/HASH/WHISPER --help PASS','archive_bytes':inv['bytes'],'archive_sha256':inv['sha256'],'members':len(seen),'new_files':created,'model_sha256':sha(dest/inv['model']),'restored_whisper_help_exit':process.returncode,'actual_inference_microphone_network':False,'production_untouched':True}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--restore',type=Path);p.add_argument('--report',type=Path);a=p.parse_args()
 if a.restore:result=verify(a.restore)
 else:
  with tempfile.TemporaryDirectory(prefix='voice_checkpoint_verify_') as tmp:result=verify(Path(tmp))
 if a.report:
  with a.report.open('x') as f:json.dump(result,f,indent=2);f.write('\n')
 print(json.dumps(result,indent=2))
