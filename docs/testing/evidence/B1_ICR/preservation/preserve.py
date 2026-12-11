from pathlib import Path
import subprocess,json,hashlib,tarfile,os
r=Path.cwd(); e=r/'docs/testing/evidence/B1_ICR/preservation'; a=r/'archives/m9_before_icr_20261211'; a.mkdir(parents=True,exist_ok=False)
def git(*args): return subprocess.check_output(['git',*args])
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
modified=[x for x in git('diff','--name-only','-z').decode().split('\0') if x]
untracked=[x for x in git('ls-files','--others','--exclude-standard','-z').decode().split('\0') if x and not x.startswith(('archives/','docs/testing/evidence/B1_ICR/'))]
assert not git('diff','--cached','--name-only')
paths=set(modified+untracked)
for root in ('firmware','tests','docs/testing/evidence'):
 for p in (r/root).rglob('*'):
  if not p.is_file() or '__pycache__' in p.parts: continue
  rel=str(p.relative_to(r))
  if '/evidence/' in rel or p.suffix in ('.elf','.bin','.map','.hex','.raw') or ('build' in p.parts and (p.name.startswith('sdkconfig') or p.name in ('flasher_args.json','project_description.json') or p.suffix in ('.log','.txt'))): paths.add(rel)
inv={n:{'bytes':(r/n).stat().st_size,'sha256':sha(r/n)} for n in sorted(paths)}
(e/'inventory.json').write_text(json.dumps({'branch':git('branch','--show-current').decode().strip(),'head':git('rev-parse','HEAD').decode().strip(),'modified':modified,'untracked':untracked,'files':inv},indent=2)+'\n')
archive=a/'m9_sources_tests_evidence_firmware.tar.gz'
with tarfile.open(archive,'x:gz',compresslevel=3) as t:
 for n in inv: t.add(r/n,arcname=n,recursive=False)
with tarfile.open(archive) as t:
 for m in t:
  assert hashlib.sha256(t.extractfile(m).read()).hexdigest()==inv[m.name]['sha256'],m.name
# Validate latest protected manifest against current bytes; historical source manifests refer to snapshots.
v=json.loads((r/'docs/testing/evidence/M9_M2_BLOCKED/software_20261211_02/verification.json').read_text())
protected=json.loads((r/'docs/testing/evidence/M9_M2_BLOCKED/software_20261211_02/protected_artifacts.json').read_text())
assert all(sha(r/n)==h for n,h in protected.items())
# Check latest archived source copies, not later live files.
source=v['source_sha256']; base=r/'docs/testing/evidence/M9_M2_BLOCKED/software_20261211_02/source'
assert all(sha(base/n)==h for n,h in source.items())
result={'archive':str(archive.relative_to(r)),'bytes':archive.stat().st_size,'sha256':sha(archive),'entries':len(inv),'archive_members_verified':True,'latest_protected_hashes_verified':len(protected),'latest_source_snapshot_hashes_verified':len(source)}
(e/'archive.json').write_text(json.dumps(result,indent=2)+'\n')
(a/'.gitignore').write_text('*.tar.gz\n')
# Explicitly classify Git candidates; all excluded files are still in verified archive.
stage=[]; excluded=[]
for n in modified+untracked:
 p=r/n; data=p.read_bytes()
 reason=None
 if p.suffix in ('.elf','.bin','.hex','.map','.pyc') or b'\0' in data: reason='binary preserved in archive'
 if p.stat().st_size>2_000_000: reason='large raw evidence preserved in archive'
 if any(x in p.parts for x in ('__pycache__','.metadata','.cache')): reason='cache/metadata preserved in archive'
 if reason: excluded.append({'path':n,'reason':reason})
 else: stage.append(n)
(e/'git_classification.json').write_text(json.dumps({'tracked_modifications':len(modified),'stage_paths':stage,'archived_only':excluded},indent=2)+'\n')
Path('/tmp/icr_stage_paths').write_bytes(b'\0'.join(n.encode() for n in stage)+b'\0')
print(json.dumps(result,indent=2));print('Stage candidates',len(stage),'archive only',len(excluded))
