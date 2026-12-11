from pathlib import Path
import collections,json,os,subprocess
R=Path.cwd();O=R/'docs/testing/evidence/B1_CONDITIONAL_CLOSEOUT/session_20261211_01'
def files(*args):return [os.fsdecode(n) for n in subprocess.check_output(['git',*args]).split(b'\0') if n]
def classify(n):
 p=Path(n);parts=p.parts
 if n.startswith('archives/') or (n.startswith('docs/testing/evidence/') and not n.startswith(('docs/testing/evidence/B1_ICR/','docs/testing/evidence/B1_CONDITIONAL_CLOSEOUT/'))):return 'historical_evidence_archive'
 if '__pycache__' in parts or p.suffix in ['.o','.d','.pyc','.a','.su'] or any(x in parts for x in ['build','Debug','Release','managed_components','.metadata']):return 'build_intermediates_cache'
 if p.suffix in ['.bin','.elf','.hex','.map']:return 'firmware_artifacts'
 if n.startswith('docs/testing/evidence/'):
  if any(x in parts for x in ['raw','logs','serial']) or p.suffix in ['.raw','.jsonl'] or p.name.endswith('.stop'):return 'raw_logs_snapshots'
  if any(x.startswith('source_snapshot') or x=='source' for x in parts):return 'historical_evidence_archive'
  return 'evidence_summaries_manifests_reproduction'
 if n.startswith('docs/') or p.name in ['PROJECT_STATUS.md','AGENTS.md']:return 'documentation'
 if n.startswith(('firmware/','tests/','tools/')):return 'source_test_configuration'
 if p.name=='.gitignore':return 'git_organization_configuration'
 return 'other_requires_review'
def collect():
 sets={'tracked_modified':files('diff','--name-only','--diff-filter=M','-z'),'tracked_deleted':files('diff','--name-only','--diff-filter=D','-z'),'untracked':files('ls-files','--others','--exclude-standard','-z'),'ignored':files('ls-files','--others','--ignored','--exclude-standard','-z')}
 sets['staged']=files('diff','--cached','--name-only','-z')
 out={'branch':subprocess.check_output(['git','branch','--show-current'],text=True).strip(),'head':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),'states':{},'groups':{},'changed_files':[]}
 groups=collections.defaultdict(lambda:{'files':0,'bytes':0,'by_state':{}})
 for state,names in sets.items():
  # New organization outputs excluded from BEFORE to preserve original task boundary.
  if os.environ.get('B1_INVENTORY_BEFORE'):names=[n for n in names if not n.startswith(str(O.relative_to(R))+'/')]
  total=0
  for n in names:
   size=(R/n).stat().st_size if (R/n).is_file() else 0;total+=size;g=classify(n);groups[g]['files']+=1;groups[g]['bytes']+=size
   rec=groups[g]['by_state'].setdefault(state,{'files':0,'bytes':0});rec['files']+=1;rec['bytes']+=size
   if state!='ignored':out['changed_files'].append({'path':n,'state':state,'group':g,'bytes':size})
  out['states'][state]={'files':len(names),'bytes':total}
 out['groups']=dict(groups);return out
if __name__=='__main__':
 import sys
 out=collect();p=O/('git_inventory_before.json' if '--before' in sys.argv else 'git_inventory_after.json')
 if '--before' in sys.argv and p.exists():raise SystemExit('Refuse overwrite of original inventory')
 out['phase']='before organization' if '--before' in sys.argv else 'organized/staged; before final documentation commit'
 p.write_text(json.dumps(out,indent=2)+'\n')
 print(json.dumps({'states':out['states'],'groups':{g:{k:v for k,v in x.items() if k!='by_state'} for g,x in out['groups'].items()}}))
