"""Offline archive hash/read/restore verification. No builds or devices.
--restore DIR restores preserved payload at its original relative paths;
existing identical files are retained, conflicting files cause an error.
"""
from pathlib import Path,PurePosixPath
import argparse,hashlib,json,os,tarfile,tempfile
R=Path(__file__).resolve().parents[6]
O=Path(__file__).resolve().parent.parent

def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def consume(t,m,expected,destination=None):
 p=PurePosixPath(m.name);assert not p.is_absolute() and '..' not in p.parts
 assert m.isfile() and m.size==expected['bytes'],m.name
 with t.extractfile(m) as f:data=f.read()
 assert hashlib.sha256(data).hexdigest()==expected['sha256'],m.name
 if destination is not None:
  target=destination/str(p);target.parent.mkdir(parents=True,exist_ok=True)
  if target.exists():assert digest(target)==expected['sha256'],'Refuse overwrite: '+str(target)
  else:
   # Never follow a destination symlink, including a pre-existing parent symlink.
   assert not any(x.is_symlink() for x in [target,*target.parents])
   target.write_bytes(data);target.chmod(m.mode & 0o777)
  assert target.stat().st_size==expected['bytes'] and digest(target)==expected['sha256']
def verify(destination):
 registry=json.loads((O/'archive_inventory.json').read_text());total=0;restored=0
 for key,a in registry['archives'].items():
  ap=R/a['path'];assert ap.stat().st_size==a['bytes'] and digest(ap)==a['sha256'],str(ap)
  expected=({n:{'bytes':v['bytes'],'sha256':v['sha256']} for n,v in registry['files'].items() if v['archive']==key})
  all_expected=json.loads((R/a['member_inventory']).read_text())['files'] if 'member_inventory'in a else expected
  seen=set()
  with tarfile.open(ap,'r:gz') as t:
   for m in t:
    assert m.name not in seen and m.name in all_expected,m.name
    seen.add(m.name);consume(t,m,all_expected[m.name],destination if m.name in expected else None)
    total+=1;restored+=int(m.name in expected)
  assert seen==set(all_expected)
  print(f'PASS {key}:SHA256, full read/{len(seen)} member hashes; restore-check{len(expected)} payload files')
 assert restored==len(registry['files'])
 # Closed ignore directories must never conceal new, unpreserved evidence.
 for rule in (O/'verified_ignore_rules.txt').read_text().splitlines():
  if rule.endswith('/'):
   for p in (R/rule.strip('/')).rglob('*'):
    if p.is_file():assert str(p.relative_to(R)) in registry['files'],str(p)
 print(f'PASS original relative paths and disk restoration:{restored} files; no permanent original moved/deleted')
 return {'archive_member_hashes_checked':total,'payload_files_restored_and_rehashed':restored,'full_archive_hashes':True,'closed_ignore_directories_inventory_complete':True,'device_access':False}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--restore',type=Path);p.add_argument('--report',type=Path);args=p.parse_args()
 if args.restore:
  args.restore.mkdir(parents=True,exist_ok=True);v=verify(args.restore.resolve())
 else:
  with tempfile.TemporaryDirectory(prefix='b1_archive_restore_') as d:v=verify(Path(d))
 if args.report:args.report.write_text(json.dumps(v,indent=2)+'\n')
