"""File/Git-only checkpoint audit. No hardware, network, build or raw outcome edits."""
from pathlib import Path
import hashlib,json,subprocess,sys
R=Path(__file__).resolve().parents[5];E=Path(__file__).parent
A=R/'archives/m10_held_source_checkpoint_20261218_01'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def git(*args):return subprocess.check_output(['git',*args],cwd=R).decode()
def names(*args):return [n for n in git(*args,'-z').split('\0') if n]
def load(p):return json.loads(p.read_text())
before=load(E/'git_before.json');index=load(A/'inventory.json')
tracked=set(names('ls-files'));assert set(before['tracked'])<=tracked,'Original tracked path removed'
restored=load(R/'docs/testing/evidence/M9_2_VOICE_MERGE/session_20261217_01/local_payload.json')['files']
assert len(restored)==75
for v in restored:
 p=R/v['path'];assert p.stat().st_size==v['bytes'] and sha(p)==v['sha256'] and v['path'] not in tracked
old_archives=load(E/'existing_archives.json')
for v in old_archives:
 p=R/v['path'];assert p.stat().st_size==v['bytes'] and sha(p)==v['sha256']
archives=[]
for fn in ('manifest.json','f01_manifest.json','f01_final_manifest.json'):
 v=load(A/fn);p=R/v['path'];assert p.stat().st_size==v['bytes'] and sha(p)==v['sha256']
 inv=A/('inventory.json' if fn=='manifest.json' else fn.replace('manifest','inventory'))
 assert sha(inv)==v['inventory_sha256']
 assert v['all_members_restored_and_rehashed']
 archives.append(dict(path=v['path'],bytes=v['bytes'],sha256=v['sha256']))
raw=[(n,v) for n,v in index.items() if n.startswith('docs/testing/evidence/B_LITE/hardware/')]
for n,v in raw:
 p=R/n;assert p.stat().st_size==v['bytes'] and sha(p)==v['sha256'],n
preimages=load(E/'preimage_retention.json')
assert git('diff','9d6f1aaa','--name-only','--','firmware','tools/voice')=='','Firmware/Voice tree changed'
# Check all actual deployment files and current source/script pins without IO.
sys.path.insert(0,str(R/'tools'));import m10_independent_operator as m
p=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/f01_recovery_vmoff_20261218_06'
refs=m.check(p);pin=load(p/'pins.json');assert not pin['mock_only'] and pin['planned_STARTs']==1
assert not list(p.rglob('*.once')) and not list(p.rglob('*.jsonl')) and not (p/'ABORT.json').exists()
mock=E/'f01_mock_eof/f01_normal'
for f in p.glob('*.sh'):
 a=f.read_text().replace(str(p),'SESSION');b=(mock/f.name).read_text().replace(str(mock),'SESSION')
 assert a==b,f.name
assert load(E/'f01_mock_eof/results.json')[0]['PASS']
oldrefs={r:h for h,r in (s.split() for s in before['refs'].splitlines()) if r.startswith(('refs/heads/','refs/tags/','refs/remotes/'))}
newrefs={r:h for h,r in (s.split() for s in git('show-ref').splitlines())}
for r,h in oldrefs.items():
 if r!='refs/heads/develop':assert newrefs.get(r)==h,r
untracked=names('ls-files','--others','--exclude-standard')
intentional=[n for n in untracked if n.startswith(('tools/','tests/'))]
assert len(intentional)==25
for n in intentional:assert n in index and sha(R/n)==index[n]['sha256']
record=dict(scope='OFFLINE final checkpoint verification; no F-01 hardware verdict',
 before_counts=before['counts'],after_index_counts=dict(tracked=len(tracked),visible_untracked=len(untracked),ignored_untracked=len(names('ls-files','--others','--ignored','--exclude-standard')),unstaged_tracked=len(names('diff','--name-only')),staged=len(names('diff','--cached','--name-only'))),
 baseline_tracked_paths_all_retained=True,historical75=dict(count=75,all_SHA256_size_match=True,original_paths_untracked=True),
 original_archives_unchanged=len(old_archives),new_archives=archives,
 original_hardware_evidence_files_unchanged=len(raw),firmware_and_Voice_source_unchanged=True,
 deployed_readback_files_verified=len(refs),Voice_tree=git('rev-parse','HEAD:tools/voice').strip(),
 historical_refs_unchanged_except_approved_develop=True,worktrees=git('worktree','list','--porcelain'),
 intentional_visible_untracked=intentional,retention='All originals remain local; archived payload integrity and temporary restoration verified separately; no remote backup claimed',
 final_preparation=dict(session=str(p.relative_to(R)),mock_PASS=True,source_script_identity_PASS=True,not_executed=True,planned_STARTs=1),
 checkpoints=[git('rev-parse',c).strip() for c in ['3fa9673c','8e47d1ef','7e228321']],
 review_note='68 newly-added generated preimages removed from index only; not original baseline tracked files. Originals and before-state archive retained. final commit identity reported after commit, avoiding self-reference.')
(E/'final_audit.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({k:record[k] for k in ['after_index_counts','original_archives_unchanged','original_hardware_evidence_files_unchanged','deployed_readback_files_verified','final_preparation']},indent=2))
