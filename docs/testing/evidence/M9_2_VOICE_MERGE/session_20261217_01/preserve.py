"""Before/after full byte inventory for the approved local merge; no hardware/Git writes."""
from pathlib import Path
import collections,gzip,hashlib,json,os,stat,subprocess,sys,time
R=Path(__file__).resolve().parents[5];V=R.parent/'graduation-thesis-voice'
I=R/'.integration-worktrees/m9_2_voice_20261216_01';O=Path(__file__).resolve().parent
A=R/'archives/m9_2_voice_merge_20261217_01';OLD=R/'docs/testing/evidence/M9_2_VOICE_GIT_INTEGRATION/session_20261216_01'
BASE='83314ff9d1d7a6675589f1b7210e2d74cf1ffd78';TIP='0188691477fc012f37ae15492c3de85a290fd09c'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def git(root,*a):return subprocess.check_output(['git','-C',str(root),*a])
def save(p,x):
 p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('x') as f:json.dump(x,f,indent=2);f.write('\n')
def excluded(root,n):
 return (root==R and (n.startswith('.integration-worktrees/') or n.startswith('docs/testing/evidence/M9_2_VOICE_MERGE/') or n.startswith('archives/m9_2_voice_merge_20261217_01/'))) or (root==I and n.startswith('.integration-worktrees/'))
def records():
 result=[];seen=set()
 for label,root in [('original',R),('feature',V),('integration',I)]:
  for state,args in [('tracked',['ls-files','-z']),('untracked',['ls-files','--others','--exclude-standard','-z']),('ignored',['ls-files','--others','--ignored','--exclude-standard','-z'])]:
   for n in filter(None,git(root,*args).decode().split('\0')):
    if excluded(root,n) or (label,n) in seen:continue
    seen.add((label,n));p=root/n
    if not p.exists() and not p.is_symlink():result.append(dict(root=label,path=n,state=state,missing=True));continue
    st=p.lstat();x=dict(root=label,path=n,state=state,bytes=st.st_size,mode=stat.S_IMODE(st.st_mode))
    if p.is_symlink():x['symlink']=os.readlink(p)
    elif p.is_file():x['sha256']=sha(p)
    else:continue
    result.append(x)
  print('Inventoried',label,len(result),flush=True)
 return result
def check(records):
 roots={'original':R,'feature':V,'integration':I};errors=[]
 for i,x in enumerate(records):
  p=roots[x['root']]/x['path']
  if x.get('missing'):
   if p.exists():errors.append([x['root'],x['path'],'was missing'])
   continue
  if not p.exists() and not p.is_symlink():errors.append([x['root'],x['path'],'missing']);continue
  st=p.lstat()
  if st.st_size!=x['bytes'] or stat.S_IMODE(st.st_mode)!=x['mode']:errors.append([x['root'],x['path'],'size/mode'])
  elif 'symlink' in x:
   if os.readlink(p)!=x['symlink']:errors.append([x['root'],x['path'],'link'])
  elif sha(p)!=x['sha256']:errors.append([x['root'],x['path'],'SHA256'])
  if i and i%50000==0:print('Rehashed',i,flush=True)
 assert not errors,errors[:10]
 return len(records)
def main():
 if sys.argv[1:]==['before']:
  assert git(R,'rev-parse','develop').decode().strip()==BASE
  assert git(R,'rev-parse','integration/m9-2-voice-v3-20261216').decode().strip()==TIP
  assert git(I,'rev-parse','HEAD').decode().strip()==TIP
  assert git(I,'log','--reverse','--format=%H','develop..HEAD').decode().splitlines()==['5bd98991288c223a68194712198764f2b99bd98c','f3ef65aed96e0c969ead5bc47c350ff4edd5fd49',TIP]
  assert not git(R,'diff','--cached') and not git(I,'diff') and not git(I,'diff','--cached') and not git(V,'status','--porcelain')
  final=json.loads((OLD/'final_review.json').read_text())
  for x in final['archives']:assert sha(R/x['path'])==x['sha256'],x['path']
  identity=json.loads((I/'docs/testing/evidence/M9_2_VOICE_GIT_INTEGRATION/session_20261216_01/pinned_identity.json').read_text())
  for x in [*identity['deployed_artifacts'].values(),*identity['deployment_receipts'].values()]:assert sha(R/x['path'])==sha(I/x['path'])==x['sha256']
  for x in identity['Voice_archives']:assert sha(Path(x['path']))==x['sha256']
  for x in [identity['RF4_archive'],*identity['previous_RF4_archives']]:assert sha(R/x['path'])==x['sha256']
  local=json.loads((I/'docs/testing/evidence/M9_2_VOICE_GIT_INTEGRATION/session_20261216_01/restored_payload_local.json').read_text());assert local['count']==75
  for x in local['files']:assert sha(I/x['path'])==x['sha256']
  # Verify the old206581-member baseline as well as inventorying additions from integration.
  prior=json.loads((OLD/'preservation_summary.json').read_text());inv=R/prior['inventory']['path'];assert sha(inv)==prior['inventory']['sha256']
  with gzip.open(inv,'rt') as f:old=json.load(f)
  old=[dict(root='original' if x['worktree']=='develop' else 'feature',**{k:v for k,v in x.items() if k!='worktree'}) for x in old]
  check(old)
  before=dict(base=BASE,reviewed_tip=TIP,worktrees=git(R,'worktree','list','--porcelain').decode(),refs=git(R,'show-ref','--heads','--tags').decode(),original_diff=git(R,'diff','--binary').decode(),original_index_diff=git(R,'diff','--cached','--binary').decode(),original_status=git(R,'status','--porcelain=v1','--untracked-files=all').decode(),integration_status=git(I,'status','--porcelain=v1','--untracked-files=all').decode(),original_exclude_sha256=sha(R/'.git/info/exclude'),old206581_baseline='PASS all bytes/modes; no changes',restored_payload75='PASS',reviewed_archives='PASS',time_utc=subprocess.check_output(['date','-u','+%Y-%m-%dT%H:%M:%SZ'],text=True).strip())
  save(O/'before.json',before);data=records()
  with gzip.open(A/'premerge_inventory.json.gz','xt') as f:json.dump(data,f,separators=(',',':'))
  save(O/'inventory_summary.json',dict(files=len(data),categories=dict(collections.Counter(x['root']+'/'+x['state'] for x in data)),inventory=str((A/'premerge_inventory.json.gz').relative_to(R)),sha256=sha(A/'premerge_inventory.json.gz'),bytes=(A/'premerge_inventory.json.gz').stat().st_size,exclusions='Only new merge audit/archive and nested private worktrees; old206581 original baseline independently rehashed; 75 integration payload files individually verified',originals_unchanged=True))
  print('PASS premerge inventory',len(data),flush=True)
 elif sys.argv[1:]==['after']:
  meta=json.loads((O/'inventory_summary.json').read_text());inv=R/meta['inventory'];assert sha(inv)==meta['sha256']
  with gzip.open(inv,'rt') as f:data=json.load(f)
  count=check(data);b=json.loads((O/'before.json').read_text())
  assert git(R,'diff','--binary').decode()==b['original_diff'] and git(R,'diff','--cached','--binary').decode()==b['original_index_diff']
  assert sha(R/'.git/info/exclude')==b['original_exclude_sha256']
  current=dict(line.split()[::-1] for line in git(R,'show-ref','--heads','--tags').decode().splitlines())
  for line in b['refs'].splitlines():
   value,name=line.split()
   if name!='refs/heads/develop':assert current[name]==value,name
  assert git(R,'branch','--show-current').decode().strip()=='preservation/pre-m9-2-voice-20261217'
  assert git(R,'rev-parse','HEAD').decode().strip()==BASE
  assert not git(V,'status','--porcelain')
  save(O/'preservation_after.json',dict(files_rehashed=count,all_original_file_bytes_modes='UNCHANGED',original_diff_and_index='BYTE IDENTICAL',original_branch='preservation/pre-m9-2-voice-20261217',original_HEAD=BASE,integration_payload75='UNCHANGED',all_old_refs_except_approved_develop='UNCHANGED',archives='Covered by full inventory SHA256 recheck',feature_worktree='CLEAN854c032c'))
  print('PASS final original preservation',count,flush=True)
 else:raise SystemExit('before or after required')
if __name__=='__main__':main()
