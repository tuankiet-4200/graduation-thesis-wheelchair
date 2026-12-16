"""Explicit approved local branch preservation/worktree/merge. No discard, stage or push."""
from pathlib import Path
import json,subprocess,sys,tempfile
R=Path(__file__).resolve().parents[5];O=Path(__file__).resolve().parent
N=R/'.integration-worktrees/develop_20261217_01'
BASE='83314ff9d1d7a6675589f1b7210e2d74cf1ffd78';TIP='0188691477fc012f37ae15492c3de85a290fd09c'
BRANCH='preservation/pre-m9-2-voice-20261217';FEATURE='integration/m9-2-voice-v3-20261216'
def git(root,*a):return subprocess.check_output(['git','-C',str(root),*a])
def run(root,*a):
 p=subprocess.run(['git','-C',str(root),*a],capture_output=True,text=True)
 print(p.stdout,p.stderr,flush=True)
 assert p.returncode==0,'Stop for review; no reset/clean/forced conflict handling'
 return p
def main():
 phase=sys.argv[1];assert phase in ('preserve-branch','worktree','merge')
 before=json.loads((O/'before.json').read_text());assert (O/'inventory_summary.json').exists()
 assert git(R,'rev-parse','develop').decode().strip()==BASE
 assert git(R,'rev-parse',FEATURE).decode().strip()==TIP
 assert git(R,'diff','--binary').decode()==before['original_diff']
 assert git(R,'diff','--cached','--binary').decode()==before['original_index_diff']
 if phase=='preserve-branch':
  assert git(R,'branch','--show-current').decode().strip()=='develop'
  assert subprocess.run(['git','-C',str(R),'show-ref','--verify','--quiet','refs/heads/'+BRANCH]).returncode==1
  run(R,'switch','-c',BRANCH,BASE)
  assert git(R,'rev-parse','HEAD').decode().strip()==BASE
  assert git(R,'diff','--binary').decode()==before['original_diff'] and git(R,'diff','--cached','--binary').decode()==before['original_index_diff']
 elif phase=='worktree':
  assert git(R,'branch','--show-current').decode().strip()==BRANCH and not N.exists()
  run(R,'worktree','add',str(N),'develop')
  assert git(N,'rev-parse','HEAD').decode().strip()==BASE and not git(N,'status','--porcelain')
 else:
  assert git(N,'branch','--show-current').decode().strip()=='develop'
  assert git(N,'rev-parse','HEAD').decode().strip()==BASE and not git(N,'status','--porcelain')
  assert git(N,'merge-base','HEAD',FEATURE).decode().strip()==BASE
  run(N,'merge','--no-ff','--no-edit','-m','Merge verified M9.2 Voice indoor V3 integration into develop',FEATURE)
  actual=git(N,'rev-parse','HEAD').decode().strip()
  assert git(N,'show','-s','--format=%P','HEAD').decode().split()==[BASE,TIP]
  assert git(N,'rev-parse','HEAD^{tree}')==git(N,'rev-parse',TIP+'^{tree}')
  assert git(N,'rev-parse','HEAD:tools/voice')==git(N,'rev-parse','854c032c:tools/voice')
  assert not git(N,'diff',BASE,'HEAD','--','firmware') and not git(N,'status','--porcelain')
  with (O/'merge.json').open('x') as f:json.dump(dict(merge_commit=actual,parents=[BASE,TIP],tree=git(N,'rev-parse','HEAD^{tree}').decode().strip(),reviewed_tree_exact=True,Voice62_tree_exact=True,firmware_diff_empty=True,clean_worktree=True,develop_worktree=str(N),original_preservation_branch=BRANCH,original_HEAD=BASE,conflicts=False,push=False,main_changed=False),f,indent=2);f.write('\n')
  print('PASS local no-ff merge',actual,flush=True)
if __name__=='__main__':main()
