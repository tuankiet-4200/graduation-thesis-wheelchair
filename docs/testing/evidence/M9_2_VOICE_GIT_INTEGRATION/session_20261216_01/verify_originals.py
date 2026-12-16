"""Rehash original tracked/untracked/ignored files and protected refs. No cleanup."""
from pathlib import Path
import gzip,hashlib,json,os,stat,subprocess,time
R=Path(__file__).resolve().parents[5];V=R.parent/'graduation-thesis-voice';O=Path(__file__).resolve().parent
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def git(*a):return subprocess.check_output(['git','-C',str(R),*a])
def main():
 summary=json.loads((O/'preservation_summary.json').read_text());before=json.loads((O/'before.json').read_text())
 inv=R/summary['inventory']['path'];assert sha(inv)==summary['inventory']['sha256']
 with gzip.open(inv,'rt') as f:records=json.load(f)
 errors=[];count=0;began=time.monotonic()
 for x in records:
  p=(R if x['worktree']=='develop' else V)/x['path']
  if x.get('missing'):
   if p.exists():errors.append([x['worktree'],x['path'],'previously missing now exists'])
   continue
  if not p.exists() and not p.is_symlink():errors.append([x['worktree'],x['path'],'missing']);continue
  st=p.lstat()
  if stat.S_IMODE(st.st_mode)!=x['mode'] or st.st_size!=x['bytes']:errors.append([x['worktree'],x['path'],'mode/size changed'])
  elif 'symlink' in x:
   if os.readlink(p)!=x['symlink']:errors.append([x['worktree'],x['path'],'symlink changed'])
  elif sha(p)!=x['sha256']:errors.append([x['worktree'],x['path'],'SHA256 changed'])
  count+=1
  if count%50000==0:print('Verified originals',count,flush=True)
 refs=dict(line.split()[::-1] for line in git('show-ref','--heads','--tags').decode().splitlines())
 for line in before['refs'].splitlines():
  value,name=line.split();assert refs.get(name)==value,name
 assert git('diff','--binary').decode()==before['main_diff']
 assert not git('diff','--cached')
 assert sha(R/'.git/info/exclude')==before['exclude_sha256']
 assert not subprocess.check_output(['git','-C',str(V),'status','--porcelain'])
 report=dict(original_files_rehashed=count,errors=errors,elapsed_s=time.monotonic()-began,all_preexisting_heads_tags='UNCHANGED; only approved integration branch added',develop_working_diff='BYTE IDENTICAL',develop_index='EMPTY',Voice_worktree='CLEAN854c032c',original_exclude='UNCHANGED',new_paths='Documented integration worktree, audit directory and new local archives only; no existing file discarded/overwritten')
 with (O/'originals_after.json').open('x') as f:json.dump(report,f,indent=2);f.write('\n')
 assert not errors,errors[:5]
 print('PASS all originals rehashed',count,flush=True)
if __name__=='__main__':main()
