#!/usr/bin/env python3
"""Checkpoint preservation only: copy evidence/artifacts, exclude build cache; no devices."""
from pathlib import Path
import hashlib,json,subprocess,tarfile
R=Path(__file__).resolve().parents[5];O=Path(__file__).resolve().parent
A='archives/demo_hand_interactive_20261214/demo_hand_interactive_payload.tar.gz'
V=Path('/home/kietnt/Projects/graduation-thesis-voice')
ROOTS=('docs/testing/evidence/B_LITE/M9_2_VOICE','docs/testing/evidence/B_LITE/hardware/m9_2_voice')
CACHE={'work','build','CMakeFiles','__pycache__','managed_components','serial_bin','.git','.cache'}
SUFFIX={'.o','.obj','.a','.d','.su','.cyclo','.pyc','.jar','.ninja','.gcda','.gcno'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def info(p):return {'bytes':p.stat().st_size,'sha256':sha(p)}
def write(n,d):(O/n).write_text(json.dumps(d,indent=2)+'\n')
def main():
 assert not (R/A).exists() and not (O/'archive_inventory.json').exists(),'Never overwrite'
 paths={};excluded={}
 for root in ROOTS:
  for p in sorted((R/root).rglob('*')):
   if not p.is_file():continue
   n=p.relative_to(R).as_posix()
   if any(x in CACHE for x in p.relative_to(R/root).parts) or p.suffix in SUFFIX or p.name.endswith('.lock'):
    excluded[n]={'bytes':p.stat().st_size,'reason':'Generated build/cache left at original path'};continue
   assert not p.is_symlink(),p
   paths[n]=p
 f='docs/testing/evidence/B_LITE/M9_2_VOICE/interactive_demo_20261214_01/final_manifest.json';manifest=json.loads((R/f).read_text())
 selected=[a for group in ('profiles','esp_builds') for b in manifest[group].values() for a in b['artifacts']]
 for a in selected:
  p=R/a['path'];assert info(p)=={'bytes':a['bytes'],'sha256':a['sha256']};paths[a['path']]=p
 names=subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z','tools/voice','README.md','PROJECT_STATUS.md','AGENTS.md','.gitignore'],cwd=V).decode().split('\0')
 for n in sorted(set(names)-{''}):
  p=V/n
  if p.is_file() and '__pycache__' not in p.parts:paths['voice_repository/'+n]=p
 voice_meta={'root':str(V),'head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=V,text=True).strip(),'branch':subprocess.check_output(['git','branch','--show-current'],cwd=V,text=True).strip(),'git_status':subprocess.check_output(['git','status','--porcelain=v1'],cwd=V,text=True),'snapshot_prefix':'voice_repository/','separate_Voice_commit_created':False,'external_whisper_model_not_archived':'Persistent dependency path/checksum in current final manifest and whisper_restore.json'}
 write('voice_snapshot.json',voice_meta)
 registry={n:info(p) for n,p in paths.items()}
 destination=R/A;destination.parent.mkdir(parents=True,exist_ok=True)
 with tarfile.open(destination,'w:gz',compresslevel=3) as t:
  for n,p in paths.items():t.add(p,arcname=n,recursive=False)
 destination.chmod(0o600)
 write('excluded_cache.json',{'originals_retained':True,'files':excluded})
 write('archive_inventory.json',{'schema':1,'archive':A,'archive_bytes':destination.stat().st_size,'archive_sha256':sha(destination),'files':registry,'firmware_manifest':f,'firmware_manifest_sha256':sha(R/f),'selected_artifacts':selected,'previous_archives':[],'Voice_source_original_root':str(V),'voice_prefix':'voice_repository/','originals_unchanged':True,'local_only':'Git clone/tag requires matching local archive; no remote/off-machine backup','excluded_cache_manifest':'excluded_cache.json'})
 print(json.dumps({'archive':A,'bytes':destination.stat().st_size,'sha256':sha(destination),'members':len(registry),'selected_artifacts':len(selected),'excluded_cache_files':len(excluded)},indent=2))
if __name__=='__main__':main()
