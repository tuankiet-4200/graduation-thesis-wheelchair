"""Inventory both worktrees, including ignored files. No Git/file mutation except new receipts."""
from pathlib import Path
import collections,gzip,hashlib,json,os,stat,subprocess,tarfile,time
R=Path(__file__).resolve().parents[5];V=R.parent/'graduation-thesis-voice';O=Path(__file__).resolve().parent
A=R/'archives/m9_2_voice_integration_20261216_01'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def git(root,*a):return subprocess.check_output(['git','-C',str(root),*a])
def save(p,d):
 with p.open('x') as f:json.dump(d,f,indent=2);f.write('\n')
def skip(root,n):return root==R and (n.startswith('archives/m9_2_voice_integration_20261216_01/') or n.startswith('docs/testing/evidence/M9_2_VOICE_GIT_INTEGRATION/') or n.startswith('.integration-worktrees/'))
def category(n):
 if any(s in Path(n).parts for s in ['build','work','__pycache__','.metadata','.cache','node_modules']):return 'generated_cache'
 if n.startswith('archives/'):return 'retained_archive'
 if '/evidence/' in n:return 'evidence'
 if n.startswith('firmware/'):return 'firmware_source_config'
 if n.startswith('tests/') or '/tests/' in n:return 'tests'
 if n.startswith('tools/'):return 'source_tools'
 return 'documentation_config'
def main():
 assert git(R,'rev-parse','HEAD').decode().strip()=='83314ff9d1d7a6675589f1b7210e2d74cf1ffd78'
 assert git(V,'rev-parse','HEAD').decode().strip()=='854c032c00259d170a1801d14dff66258f049f2e'
 assert not git(R,'diff','--cached') and not git(V,'status','--porcelain')
 before=dict(worktrees=git(R,'worktree','list','--porcelain').decode(),refs=git(R,'show-ref','--heads','--tags').decode(),common_git_dir=git(V,'rev-parse','--git-common-dir').decode().strip(),remote=git(R,'config','--get','remote.origin.url').decode().strip(),main_status=git(R,'status','--porcelain=v1','--untracked-files=all').decode(),main_diff=git(R,'diff','--binary').decode(),index_empty=True,exclude_sha256=sha(R/'.git/info/exclude'))
 save(O/'before.json',before)
 records=[];counts=collections.Counter();sizes=collections.Counter();began=time.monotonic()
 for label,root in [('develop',R),('voice',V)]:
  for state,args in [('tracked',['ls-files','-z']),('untracked',['ls-files','--others','--exclude-standard','-z']),('ignored',['ls-files','--others','--ignored','--exclude-standard','-z'])]:
   names=git(root,*args).decode().split('\0')
   for n in filter(None,names):
    if skip(root,n):continue
    p=root/n
    if not p.exists() and not p.is_symlink():
     records.append(dict(worktree=label,path=n,state=state,missing=True));continue
    st=p.lstat();rec=dict(worktree=label,path=n,state=state,category=category(n),bytes=st.st_size,mode=stat.S_IMODE(st.st_mode),mtime_ns=st.st_mtime_ns)
    if p.is_symlink():rec['symlink']=os.readlink(p)
    elif p.is_file():rec['sha256']=sha(p)
    else:continue
    records.append(rec);counts[label+'/'+state+'/'+rec['category']]+=1;sizes[label+'/'+state]+=st.st_size
  print(label,'inventoried',len(records),'files',flush=True)
 with gzip.open(A/'preservation_inventory.json.gz','xt',encoding='utf8') as f:json.dump(records,f,separators=(',',':'))
 # Original tracked modifications and untracked non-generated files get a local
 # recovery copy as well as remaining untouched at their paths. Caches stay local.
 backup=[]
 modified=set(git(R,'diff','--name-only','-z').decode().split('\0'))
 for x in records:
  if x['worktree']!='develop' or x.get('missing') or (x['state']!='untracked' and x['path'] not in modified):continue
  p=R/x['path']
  if not p.is_file() or p.is_symlink() or x['category']=='generated_cache':continue
  with p.open('rb') as f:magic=f.read(4)
  if magic==b'\x7fELF':continue
  backup.append(x)
 with tarfile.open(A/'original_changes.tar.gz','x:gz',compresslevel=6) as t:
  for x in backup:t.add(R/x['path'],arcname=x['path'],recursive=False)
 # Verify archive content before any Git mutation.
 expected={x['path']:x for x in backup}
 with tarfile.open(A/'original_changes.tar.gz','r|gz') as t:
  found=set()
  for m in t:
   f=t.extractfile(m);h=hashlib.sha256();length=0
   for b in iter(lambda:f.read(1024*1024),b''):h.update(b);length+=len(b)
   assert m.name in expected and h.hexdigest()==expected[m.name]['sha256'] and length==expected[m.name]['bytes'];found.add(m.name)
  assert found==set(expected)
 save(O/'preservation_summary.json',dict(scope='Both original worktrees, tracked/untracked/ignored; no cleanup or device action',files=len(records),categories=dict(counts),bytes=dict(sizes),elapsed_s=time.monotonic()-began,inventory=dict(path=str((A/'preservation_inventory.json.gz').relative_to(R)),sha256=sha(A/'preservation_inventory.json.gz'),bytes=(A/'preservation_inventory.json.gz').stat().st_size),backup=dict(path=str((A/'original_changes.tar.gz').relative_to(R)),sha256=sha(A/'original_changes.tar.gz'),bytes=(A/'original_changes.tar.gz').stat().st_size,members=len(backup),verified=True),generated_policy='Inventoried and left in place; existing caches/ELFs not copied to changes backup',no_original_files_modified=True))
 print('PASS inventory, changes backup and full member verification',len(records),'files',flush=True)
if __name__=='__main__':main()
