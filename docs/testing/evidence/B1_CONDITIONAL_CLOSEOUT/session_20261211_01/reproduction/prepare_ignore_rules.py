from pathlib import Path
import json,subprocess,os
R=Path.cwd();O=R/"docs/testing/evidence/B1_CONDITIONAL_CLOSEOUT/session_20261211_01"
registry=json.loads((O/"archive_inventory.json").read_text())
tracked=set(os.fsdecode(x) for x in subprocess.check_output(["git","ls-files","-z"]).split(b"\0") if x)
U=set(x["path"] for x in json.loads((O/"git_inventory_before.json").read_text())["changed_files"] if x["state"]=="untracked")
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
print("prepared rules",len(rules))
