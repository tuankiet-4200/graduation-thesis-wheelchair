"""Approved selective develop documentation commit; hash/path guards, no code edits/push."""
from pathlib import Path
import hashlib,json,subprocess,tempfile
O=Path(__file__).resolve().parent;R=O.parents[4]
MERGE='5757e4af644f5f14102efea3b86b8dbd51677005'
def git(*a):return subprocess.check_output(['git','-C',str(R),*a])
def main():
 assert git('branch','--show-current').decode().strip()=='develop'
 assert git('rev-parse','HEAD').decode().strip()==MERGE
 assert not git('diff','--cached')
 assert not git('diff','01886914','--','tools/voice','firmware','tests','tools/voice_laptop_bridge.py','tools/voice_vad_indoor_measurement.py')
 manifest=O/'documentation_paths.json';records=json.loads(manifest.read_text())
 records.append(dict(path=str(manifest.relative_to(R)),sha256=hashlib.sha256(manifest.read_bytes()).hexdigest()))
 paths=[x['path'] for x in records];assert len(paths)==len(set(paths))
 for x in records:
  n=x['path'];assert n in ['.gitignore','PROJECT_STATUS.md','CODEX_HANDOVER.md','README.md'] or n.startswith('docs/')
  assert hashlib.sha256((R/n).read_bytes()).hexdigest()==x['sha256'],n
 with tempfile.NamedTemporaryFile(prefix='merge-docs-allowlist-',suffix='.nul') as f:
  f.write(b'\0'.join(n.encode() for n in paths)+b'\0');f.flush()
  subprocess.run(['git','-C',str(R),'add','-f','--pathspec-from-file='+f.name,'--pathspec-file-nul'],check=True)
 assert set(filter(None,git('diff','--cached','--name-only','-z').decode().split('\0')))==set(paths)
 subprocess.run(['git','-C',str(R),'diff','--cached','--check'],check=True)
 text='docs: record reviewed M9.2 develop merge and M10 completion gates\n\nRecord merge '+MERGE+' and original checkout preservation.\nPost-merge260 Python tests and102 retained native executions passed; no rebuild.\nPreserve raw failures, exact V3/RF4 identities and all historical checkpoints.\nPrioritize required system completion separately from optional optimization.\n'
 with tempfile.NamedTemporaryFile(mode='w',prefix='merge-docs-body-') as f:
  f.write(text);f.flush();subprocess.run(['git','-C',str(R),'commit','--quiet','--file='+f.name],check=True)
 assert not git('diff') and not git('diff','--cached')
 assert git('show','-s','--format=%P','HEAD').decode().strip()==MERGE
 assert git('rev-parse','HEAD:tools/voice')==git('rev-parse','854c032c:tools/voice')
 assert not git('diff','83314ff9','HEAD','--','firmware')
 print(json.dumps(dict(documentation_commit=git('rev-parse','HEAD').decode().strip(),parent=MERGE,paths=len(paths),tracked_index_clean=True,Voice_tree_exact=True,firmware_changes=0,push=False)))
if __name__=='__main__':main()
