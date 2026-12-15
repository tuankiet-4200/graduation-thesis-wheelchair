#!/usr/bin/env python3
"""Read-only RF4 preservation. No build/device/Voice-repository snapshots."""
from pathlib import Path
import hashlib,json,subprocess,tarfile
R=Path(__file__).resolve().parents[5];O=Path(__file__).resolve().parent
A='archives/demo_hand_rf4_20261215/rf4_hand_payload.tar.gz'
M='docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01/final_manifest.json'
ROOTS=('docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2','docs/testing/evidence/B_LITE/hardware/hand_interactive_v2')
CACHE={'work','build','CMakeFiles','__pycache__','managed_components','serial_bin','.git','.cache'}
SUFFIX={'.o','.obj','.a','.d','.su','.cyclo','.pyc','.jar','.ninja','.gcda','.gcno'}
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def info(p):return {'bytes':p.stat().st_size,'sha256':sha(p)}
def write(n,v):(O/n).write_text(json.dumps(v,indent=2)+'\n')
def main():
 assert not (R/A).exists() and not (O/'archive_inventory.json').exists(),'Never overwrite'
 manifest=json.loads((R/M).read_text());assert sha(R/M)=='6316f535774e1f1ecbc0b3f8bf7bb224aed077706714f4eba744867434254025'
 selected=[a for g in ('profiles','esp_builds') for b in manifest[g].values() for a in b['artifacts']]
 paths={};excluded={}
 for root in ROOTS:
  for p in sorted((R/root).rglob('*')):
   if not p.is_file():continue
   n=p.relative_to(R).as_posix()
   if any(part in CACHE for part in p.relative_to(R/root).parts) or p.suffix in SUFFIX or p.name.endswith('.lock'):
    excluded[n]={'bytes':p.stat().st_size,'reason':'Generated work/cache retained at original path'};continue
   assert not p.is_symlink(),p
   paths[n]=p
 for a in selected:
  p=R/a['path'];assert info(p)=={'bytes':a['bytes'],'sha256':a['sha256']},p;paths[a['path']]=p
 # Previous Bridge retained by final RF4 manifest; no ongoing PC Voice files.
 a=manifest['retained_bridge']['artifact'];assert info(R/a['path'])=={'bytes':a['bytes'],'sha256':a['sha256']};paths[a['path']]=R/a['path']
 sources={};build_inputs={}
 for board,record,prefixes in [
  ('hand',manifest['esp_builds']['hand'],('firmware/esp32_hand/','firmware/esp32_components/','firmware/common/')),
  ('bridge',manifest['esp_builds']['bridge'],('firmware/esp32_bridge/','firmware/esp32_components/','firmware/common/')),
  ('stm32',manifest['profiles']['powered'],('firmware/stm32_controller/','firmware/common/'))]:
  receipt=record['verification'];v=json.loads((R/receipt).read_text());d={f:h for f,h in v['source_sha256'].items() if f.startswith(prefixes)}
  for f,h in d.items():assert sha(R/f)==h,f;paths[f]=R/f
  sources[board]={'receipt':receipt,'receipt_sha256':sha(R/receipt),'sources':d,'matched':len(d)}
  build_inputs[board]={k:v[k] for k in ('commands','hand_demo_ms','hand_interactive_v2','approved_config_overrides','input_config_sha256','effective_config_sha256','configuration_note') if k in v}
 write('source_binding.json',{'board_dependencies':sources,'build_inputs':build_inputs,'bit_identical_rebuild_not_attempted':True,'restore_exact_binaries_instead':True})
 previous=json.loads((R/'docs/testing/evidence/DEMO_HAND_INTERACTIVE/session_20261214_01/archive_inventory.json').read_text())
 old=R/previous['archive'];assert info(old)=={'bytes':previous['archive_bytes'],'sha256':previous['archive_sha256']}
 registry={n:info(p) for n,p in sorted(paths.items())}
 destination=R/A;destination.parent.mkdir(parents=True,exist_ok=True)
 with tarfile.open(destination,'w:gz',compresslevel=3) as t:
  for n,p in sorted(paths.items()):t.add(p,arcname=n,recursive=False)
 destination.chmod(0o600)
 write('excluded_cache.json',{'originals_retained':True,'files':excluded})
 write('archive_inventory.json',{'schema':1,'archive':A,'archive_bytes':destination.stat().st_size,'archive_sha256':sha(destination),'files':registry,'firmware_manifest':M,'firmware_manifest_sha256':sha(R/M),'selected_artifacts':selected,'previous_archives':[{'path':previous['archive'],'bytes':previous['archive_bytes'],'sha256':previous['archive_sha256'],'purpose':'V1 checkpoint payload preserved unchanged; not selected for redeployment'}],'originals_unchanged':True,'archive_scope':'HAND V2/RF4 history, successful/failed hardware evidence, selected exact binaries/config, board build-source inputs; no ongoing PC Voice work','local_only':'Git tag/clone requires separately copied matching local archive; no push/off-machine backup','excluded_cache_manifest':'excluded_cache.json'})
 print(json.dumps({'archive':A,'bytes':destination.stat().st_size,'sha256':sha(destination),'members':len(registry),'selected_artifacts':len(selected),'board_source_counts':{k:v['matched'] for k,v in sources.items()}},indent=2))
if __name__=='__main__':main()
