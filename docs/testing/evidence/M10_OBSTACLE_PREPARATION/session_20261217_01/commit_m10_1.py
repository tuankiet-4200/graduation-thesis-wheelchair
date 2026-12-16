"""Approved M10.1-only local commit. Exact allowlist; no firmware/runtime/main/push."""
from pathlib import Path
import hashlib,json,subprocess,tempfile
R=Path(__file__).resolve().parents[5];O=Path(__file__).resolve().parent
def git(*a):return subprocess.check_output(['git','-C',str(R),*a])
def main():
 assert git('rev-parse','HEAD').decode().strip()=='62840410febbb45ca69d70dcf818a3d0b0f2a915'
 assert git('branch','--show-current').decode().strip()=='develop'
 assert not git('diff','--cached')
 assert not git('diff','--','firmware','tools/voice')
 manifest=O/'M10_1_commit_paths.json';records=json.loads(manifest.read_text())
 records.append(dict(path=str(manifest.relative_to(R)),sha256=hashlib.sha256(manifest.read_bytes()).hexdigest()))
 paths=[r['path'] for r in records];assert len(paths)==len(set(paths))
 assert not any(p in ('PROJECT_STATUS.md','CODEX_HANDOVER.md','docs/testing/M10_COMPLETION_PLAN.md','docs/testing/M10_2_ARBITRATION_AND_SCOPE_REVIEW.md') for p in paths)
 for x in records:assert hashlib.sha256((R/x['path']).read_bytes()).hexdigest()==x['sha256'],x['path']
 with tempfile.NamedTemporaryFile(suffix='.nul') as f:
  f.write(b'\0'.join(p.encode() for p in paths)+b'\0');f.flush()
  subprocess.run(['git','-C',str(R),'add','-f','--pathspec-from-file='+f.name,'--pathspec-file-nul'],check=True)
 assert set(filter(None,git('diff','--cached','--name-only','-z').decode().split('\0')))==set(paths)
 subprocess.run(['git','-C',str(R),'diff','--cached','--check'],check=True)
 body='fix(tooling): enforce campaign anomaly policy and classify recorder cleanup\n\nAbort promptly on actual V3 timeout/recovery events and retain first-anomaly\nlatch. Preserve recorder raw exits and require owned-process, signal, monotonic\nand evidence-quality provenance for intentional cleanup.\n\n30 targeted regressions PASS; frozen Voice/RF4 and historical outcomes unchanged.\nRetain prior8 arbitration host/8 cached native results; no hardware or build.\n'
 with tempfile.NamedTemporaryFile(mode='w') as f:
  f.write(body);f.flush();subprocess.run(['git','-C',str(R),'commit','--quiet','--file='+f.name],check=True)
 assert not git('diff','--cached')
 assert git('rev-parse','HEAD:tools/voice')==git('rev-parse','854c032c:tools/voice')
 assert not git('diff','62840410','HEAD','--','firmware')
 result=dict(commit=git('rev-parse','HEAD').decode().strip(),parent='62840410febbb45ca69d70dcf818a3d0b0f2a915',scope='M10.1 tooling/tests/closeout/retention only',paths=len(paths),push=False,firmware_runtime_changes=False,unrelated_status_M10_2_planning='LEFT UNSTAGED')
 with (O/'M10_1_commit_result.json').open('x') as f:json.dump(result,f,indent=2);f.write('\n')
 print(json.dumps(result))
if __name__=='__main__':main()
