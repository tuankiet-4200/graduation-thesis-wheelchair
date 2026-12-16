"""Read-only repository/topology and selective content proposal. No index/ref writes."""
from pathlib import Path
import collections,hashlib,json,subprocess,tempfile
R=Path(__file__).resolve().parents[6];O=Path(__file__).resolve().parent
V=R.parent/'graduation-thesis-voice'
def git(*a,cwd=R):return subprocess.check_output(['git','-C',str(cwd),*a])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,value):
 with (O/name).open('x') as f:json.dump(value,f,indent=2);f.write('\n')
base=git('merge-base','develop','feature/voice-whisper').decode().strip()
conflicts={}
with tempfile.TemporaryDirectory(prefix='voice-merge-preview-') as t:
 for name in ('.gitignore','README.md','PROJECT_STATUS.md'):
  files=[]
  for i,rev in enumerate(('develop',base,'feature/voice-whisper')):
   p=Path(t)/str(i);p.write_bytes(git('show',rev+':'+name));files.append(str(p))
  result=subprocess.run(['git','merge-file','-p',*files],capture_output=True)
  assert result.returncode in (0,1)
  conflicts[name]=dict(conflict_hunks=result.stdout.count(b'<<<<<<<'),exit=result.returncode,scope='Committed content only, temp files; not a git merge or working-tree resolution')
source=[]
for n in git('ls-tree','-r','--name-only','feature/voice-whisper','--','tools/voice').decode().splitlines():
 p=V/n;data=p.read_bytes();assert data==git('show','feature/voice-whisper:'+n)
 category='source_config'
 if '/tests/' in n or '/host-tests/' in n:category='tests_fixture'
 elif '/docs/' in n or n.endswith('README.md'):category='source_docs'
 source.append(dict(path=n,sha256=sha(p),bytes=len(data),category=category,origin='feature/voice-whisper@854c032c',mode=git('ls-tree','feature/voice-whisper','--',n).decode().split()[0]))
assert len(source)==62
checkpoint=[]
for n in git('diff','--name-only',base,'feature/voice-whisper','--','docs/testing').decode().splitlines():
 checkpoint.append(dict(path=n,bytes=(V/n).stat().st_size,sha256=sha(V/n),category='checkpoint_documentation_evidence',origin='feature/voice-whisper@854c032c'))
raw_status=git('status','--porcelain=v1','--untracked-files=all','-z')
status=[dict(status=x[:2].decode(),path=x[3:].decode()) for x in raw_status.split(b'\0') if x]
assert not git('diff','--cached')
tracked=set(git('ls-files','-z').decode().split('\0'))
roots=[p for n in ['docs/testing/evidence/B_LITE/M9_2_VOICE','docs/testing/evidence/B_LITE/hardware/m9_2_voice'] for p in (R/n).iterdir() if p.is_dir() and p.name.endswith('20261216_01')]
evidence=[];excluded=[]
for root in roots:
 for p in sorted(root.rglob('*')):
  if not p.is_file() or p.parent==O:continue # proposal directory inventoried separately after final docs
  n=str(p.relative_to(R));parts=p.relative_to(root).parts
  with p.open('rb') as f:magic=f.read(4)
  generated=any(x in parts for x in ('__pycache__','build','work','.cache','.pytest_cache')) or p.suffix in ('.pyc','.so','.o','.elf') or magic==b'\x7fELF'
  target=excluded if generated else evidence
  target.append(dict(path=n,bytes=p.stat().st_size,sha256=sha(p),category='retain_local_generated_not_commit' if generated else 'raw_or_derived_evidence',already_tracked=n in tracked))
new_docs=[dict(path=x['path'],sha256=sha(R/x['path']),category='main_documentation') for x in status if x['path'].endswith('.md') and (x['path'] in ('PROJECT_STATUS.md','CODEX_HANDOVER.md') or x['path'].startswith('docs/testing/B_LITE_VOICE') or x['path'].startswith('docs/testing/M9_2_VOICE')) and (R/x['path']).is_file()]
support_names=['tests/icr_lite/test_voice_session.py','tests/icr_lite/voice_session_fixture.c','tests/icr_lite/Makefile.voice_laptop','tests/icr_lite/test_voice_laptop.py','tests/icr_lite/test_voice_laptop_process.py','tools/voice_laptop_bridge.py','tools/voice_vad_indoor_measurement.py']
support=[dict(path=n,sha256=sha(R/n),category='review_existing_host_support_not_V3_runtime',bytes=(R/n).stat().st_size) for n in support_names]
ignored=[]
proc=subprocess.run(['git','-C',str(R),'check-ignore','-z','--stdin'],input=b'\0'.join(x['path'].encode() for x in evidence+checkpoint)+b'\0',capture_output=True)
assert proc.returncode in (0,1)
ignored=proc.stdout.decode().strip('\0').split('\0') if proc.stdout else []
refs=git('show-ref','--heads','--tags').decode()
archives=[]
for p in sorted((V/'archives').glob('*/*.tar.gz')):archives.append(dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size,decision='Preserve in place; no generated/runtime/archive import in source commit'))
summary=dict(scope='READ ONLY. No stage/commit/merge/worktree creation/fetch/push. All proposed paths require final review and rehash.',worktrees=git('worktree','list','--porcelain').decode(),common_git_dir=git('rev-parse','--git-common-dir',cwd=V).decode().strip(),develop=git('rev-parse','develop').decode().strip(),voice=git('rev-parse','feature/voice-whisper').decode().strip(),merge_base=base,divergence_develop_voice=git('rev-list','--left-right','--count','develop...feature/voice-whisper').decode().strip(),local_voice_ahead_cached_origin=git('rev-list','--count','origin/feature/voice-whisper..feature/voice-whisper').decode().strip(),remote_note='Cached origin refs only; no fetch/network operation',committed_overlap=conflicts,working_obstructions=['Dirty PROJECT_STATUS.md','Untracked main CODEX_HANDOVER.md collides with feature tracked addition','Untracked docs/evidence must not be overwritten or blanket-staged'],index_empty=True,source_files=len(source),checkpoint_files=len(checkpoint),proposal_evidence_count=len(evidence),proposal_evidence_bytes=sum(x['bytes'] for x in evidence),retained_generated_count=len(excluded),retained_generated_bytes=sum(x['bytes'] for x in excluded),ignored_evidence_requires_explicit_reviewed_force_add_count=len(ignored),archives=archives,refs_sha256=hashlib.sha256(refs.encode()).hexdigest(),refs=refs,modified_tracked=[x for x in status if x['status']!='??'])
write('git_topology.json',summary)
write('selective_source_paths.json',source)
write('checkpoint_paths.json',checkpoint)
write('main_documentation_paths.json',new_docs)
write('host_support_review_paths.json',support)
write('necessary_voice_evidence_paths.json',evidence)
write('generated_retention_only.json',excluded)
write('ignored_evidence_paths.json',ignored)
write('working_tree_status.json',status)
print(json.dumps({k:summary[k] for k in ['develop','voice','merge_base','divergence_develop_voice','committed_overlap','index_empty','source_files','checkpoint_files','proposal_evidence_count','proposal_evidence_bytes','retained_generated_count','ignored_evidence_requires_explicit_reviewed_force_add_count','archives']},indent=2))
