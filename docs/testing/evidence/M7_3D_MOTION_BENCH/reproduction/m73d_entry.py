from pathlib import Path
import json,subprocess,hashlib,shutil,tempfile
R=Path.cwd();W=Path(tempfile.mkdtemp(prefix='m73d_',dir='/tmp'));Path('/tmp/m73d_work_path').write_text(str(W))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
paths={p.decode()for p in subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z']).split(b'\0')if p}
entry={p:sha(R/p)for p in sorted(paths)if (R/p).is_file()};art=[];protected=[]
for p in (R/'firmware/stm32_controller').rglob('*'):
 if p.is_file()and p.suffix in ('.elf','.bin','.map','.list'):
  r={'path':str(p.relative_to(R)),'bytes':p.stat().st_size,'sha256':sha(p)};art.append(r)
  if p.suffix in ('.elf','.bin'):
   dst=W/'protected'/r['path'];dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dst);assert sha(dst)==r['sha256'];protected.append({**r,'protected_copy':str(dst)})
(W/'entry.json').write_text(json.dumps(entry,indent=2)+'\n');(W/'artifacts.json').write_text(json.dumps(art,indent=2)+'\n');(W/'protected.json').write_text(json.dumps(protected,indent=2)+'\n')
(W/'entry_status.z').write_bytes(subprocess.check_output(['git','status','--porcelain=v1','-uall','-z']));(W/'entry_index.z').write_bytes(subprocess.check_output(['git','ls-files','--stage','-z']))
for p in ['firmware/stm32_controller/.cproject','PROJECT_STATUS.md','docs/design/M7_3_DIFFERENTIAL_DRIVE_ODOMETRY_DESIGN.md']:
 q=W/'accepted'/p;q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(R/p,q)
print(W,'entry',len(entry),'artifacts',len(art),'protected',len(protected),sum(r['bytes']for r in protected))
