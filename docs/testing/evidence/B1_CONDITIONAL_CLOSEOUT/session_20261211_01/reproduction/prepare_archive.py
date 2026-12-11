"""One-time offline preservation; no firmware/build/device commands."""
from pathlib import Path
import hashlib,json,os,subprocess,tarfile
R=Path.cwd();O=R/'docs/testing/evidence/B1_CONDITIONAL_CLOSEOUT/session_20261211_01'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
before=json.loads((O/'git_inventory_before.json').read_text())
old=json.loads((R/'docs/testing/evidence/B1_ICR/preservation/archive.json').read_text())
oldfiles=json.loads((R/'docs/testing/evidence/B1_ICR/preservation/inventory.json').read_text())['files']
assert sha(R/old['archive'])==old['sha256']
tracked=set(os.fsdecode(x) for x in subprocess.check_output(['git','ls-files','-z']).split(b'\0') if x)
U=[r['path'] for r in before['changed_files'] if r['state']=='untracked']
I=[os.fsdecode(x) for x in subprocess.check_output(['git','ls-files','--others','--ignored','--exclude-standard','-z']).split(b'\0') if x]
payload={};reuse={};git_keep=[];unclassified=[]
for n in sorted(set(U+I)):
 p=Path(n);parts=p.parts
 if not n.startswith('docs/testing/evidence/') or '__pycache__' in parts:continue
 if n.startswith('docs/testing/evidence/B1_ICR/'):
  bulk=(any(x in ['raw','logs','artifacts','source'] or x.startswith('source_snapshot') for x in parts)
        or p.suffix in ['.raw','.jsonl','.txt','.bin','.elf','.hex','.map','.stop'])
  if not bulk:git_keep.append(n);continue
 elif n in U:
  bulk=True
 else:
  # Existing ignored historical files are already under prior preservation policies.
  continue
 record={'bytes':(R/n).stat().st_size,'sha256':sha(R/n)}
 if n in oldfiles and oldfiles[n]==record:reuse[n]=record
 else:payload[n]=record
assert payload and reuse
new_path='archives/b1_icr_checkpoint_20261211/b1_evidence_firmware.tar.gz'
target=R/new_path;target.parent.mkdir(parents=True,exist_ok=True)
assert not target.exists(),'Never overwrite an evidence archive'
with tarfile.open(target,'w:gz',compresslevel=6) as t:
 for n in payload:t.add(R/n,arcname=n,recursive=False)
registry={'schema':1,'original_head':before['head'],'path_mapping':'Archive member name equals original repository relative path. Originals remain in place.',
 'archives':{'m9_existing':{'path':old['archive'],'bytes':old['bytes'],'sha256':old['sha256'],'member_inventory':'docs/testing/evidence/B1_ICR/preservation/inventory.json'},
 'b1_new':{'path':new_path,'bytes':target.stat().st_size,'sha256':sha(target)}},
 'files':{n:{**v,'archive':'m9_existing'} for n,v in reuse.items()}}
registry['files'].update({n:{**v,'archive':'b1_new'} for n,v in payload.items()})
(O/'archive_inventory.json').write_text(json.dumps(registry,indent=2)+'\n')
(O/'evidence_git_keep.json').write_text(json.dumps(git_keep,indent=2)+'\n')
# Exact closed directories can be ignored only when every current file is preserved,
# and there are no tracked files below. Other archive members get exact path rules.
candidates=set();checked_parents=set()
for n in registry['files']:
 p=Path(n)
 for parent in p.parents:
  if parent.name in ['raw','logs','artifacts','source','codecheck','critical_objects','critical_sections'] or parent.name.startswith('source_snapshot'):
   if parent in checked_parents:continue
   checked_parents.add(parent)
   prefix=str(parent)+'/'
   present=[str(x.relative_to(R)) for x in (R/parent).rglob('*') if x.is_file()]
   if present and all(x in registry['files'] for x in present) and not any(x.startswith(prefix) for x in tracked):candidates.add(prefix)
compressed=[]
for n in sorted(candidates,key=lambda x:(x.count('/'),x)):
 if not any(n.startswith(x) for x in compressed):compressed.append(n)
rules=sorted('/'+x for x in compressed)
rules+=sorted('/'+n for n in registry['files'] if n not in tracked and not any(n.startswith(x) for x in compressed) and n in U)
(O/'verified_ignore_rules.txt').write_text('\n'.join(rules)+'\n')
print(json.dumps({'new_archive_files':len(payload),'new_uncompressed_bytes':sum(x['bytes'] for x in payload.values()),'new_archive_bytes':target.stat().st_size,'reused_existing_archive_files':len(reuse),'git_summary_files':len(git_keep),'ignore_rules_prepared_not_applied':len(rules)}))
