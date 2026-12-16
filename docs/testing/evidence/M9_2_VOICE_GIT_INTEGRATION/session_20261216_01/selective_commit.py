"""Approved isolated local commits only; strict path/hash/index checks. Never merges/pushes."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,tempfile
O=Path(__file__).resolve().parent;R=O.parents[4]
def git(*a):return subprocess.check_output(['git','-C',str(R),*a])
def main():
 group=sys.argv[1];assert group in ('source','tests','documentation')
 assert git('branch','--show-current').decode().strip()=='integration/m9-2-voice-v3-20261216'
 assert git('rev-parse','develop').decode().strip()=='83314ff9d1d7a6675589f1b7210e2d74cf1ffd78'
 if group!='documentation':assert not git('diff','--cached')
 groups=json.loads((O/'commit_groups.json').read_text())
 if group=='documentation':
  manifest=O/'documentation_paths.json';records=json.loads(manifest.read_text())
  records.append(dict(path=str(manifest.relative_to(R)),sha256=hashlib.sha256(manifest.read_bytes()).hexdigest()))
 else:records=groups[group]
 names=[x['path'] for x in records]
 assert len(names)==len(set(names)) and all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in names)
 for x in records:assert hashlib.sha256((R/x['path']).read_bytes()).hexdigest()==x['sha256'],x['path']
 staged=set(filter(None,git('diff','--cached','--name-only','-z').decode().split('\0')))
 assert staged<=set(names),'Unexpected existing index paths'
 assert not git('diff','develop','--','firmware')
 with tempfile.NamedTemporaryFile(prefix='voice-reviewed-paths-',suffix='.nul') as f:
  f.write(b'\0'.join(n.encode() for n in names)+b'\0');f.flush()
  subprocess.run(['git','-C',str(R),'add','-f','--pathspec-from-file='+f.name,'--pathspec-file-nul'],check=True)
 actual=set(git('diff','--cached','--name-only','-z').decode().strip('\0').split('\0'))
 assert actual==set(names),(actual-set(names),set(names)-actual)
 assert not any(n.startswith('firmware/') or n.startswith('archives/') for n in actual)
 check=subprocess.run(['git','-C',str(R),'diff','--cached','--check'],capture_output=True,text=True)
 if check.returncode:
  assert group=='documentation'
  preserved=json.loads((O/'preserved_whitespace.json').read_text())
  flagged=set(re.findall(r'^(.+?):\d+:',check.stdout,re.M))
  assert flagged==set(preserved['files'])
  for n,expected in preserved['files'].items():assert hashlib.sha256((R/n).read_bytes()).hexdigest()==expected
  subprocess.run(['git','-C',str(R),'diff','--cached','--check','--','.']+[':(exclude)'+n for n in sorted(flagged)],check=True)
 titles=dict(source='feat(voice): import pinned indoor V3 source and configuration',tests='test(voice): retain V3 fixtures and host integration coverage',documentation='docs(voice): consolidate M9.2 acceptance and verified evidence retention')
 body=titles[group]+'\n\nSelective integration from Voice indoor V3 854c032c and develop 83314ff9.\nPreserve RF4 firmware and all raw ABORT/FAIL limitations. No hardware action.\n'
 if group=='tests':body+='Adapt the existing process-test launcher to required V3 JSON/event logging; runtime source unchanged.\n'
 with tempfile.NamedTemporaryFile(prefix='voice-commit-body-',mode='w') as f:
  f.write(body);f.flush();subprocess.run(['git','-C',str(R),'commit','--file='+f.name],check=True)
 print(json.dumps(dict(group=group,commit=git('rev-parse','HEAD').decode().strip(),files=len(names),index_empty=not bool(git('diff','--cached')))))
if __name__=='__main__':main()
