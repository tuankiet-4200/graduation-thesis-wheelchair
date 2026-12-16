#!/usr/bin/env python3
"""Copy exact PC/dependencies/cross-repo evidence. Never builds or uses devices."""
from pathlib import Path
import hashlib,json,subprocess,tarfile
V=Path(__file__).resolve().parents[5];O=Path(__file__).resolve().parent
WHEEL=Path('/home/kietnt/Projects/graduation-thesis-wheelchair')
W=Path('/home/kietnt/Projects/voice-whisper-deps/whisper.cpp')
A='archives/voice_pc_offline_20261216/voice_pc_offline_payload.tar.gz'
CACHE={'work','build','__pycache__','.gradle','.git','CMakeFiles','managed_components','serial_bin'}
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()
def info(p):return {'bytes':p.stat().st_size,'sha256':sha(p)}
def main():
 assert not (V/A).exists() and not (O/'archive_inventory.json').exists(),'Never overwrite archive'
 paths={}
 names=subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z','--','tools/voice','README.md','PROJECT_STATUS.md','AGENTS.md','.gitignore'],cwd=V).decode().split('\0')
 for name in names:
  if not name:continue
  p=V/name
  if p.is_file() and not any(x in CACHE for x in p.relative_to(V).parts):paths[name]=p
 # Fixture WAVs are intentionally ignored by older repository rules.
 for p in (V/'tools/voice/tests/fixtures').rglob('*'):
  if p.is_file():paths[p.relative_to(V).as_posix()]=p
 evidence=['laptop_20261214_01','pc_runtime_usability_20261215_01','vad_pcm_calibration_20261215_01','vad_startup_fix_20261215_01','final_pc_runtime_20261215_01','recognition_usability_20261216_01','rf4_integration_preparation_20261215_01']
 for name in evidence:
  base=WHEEL/'docs/testing/evidence/B_LITE/M9_2_VOICE'/name
  for p in base.rglob('*'):
   if p.is_file() and not any(x in CACHE for x in p.relative_to(base).parts):paths['wheelchair_repository/'+p.relative_to(WHEEL).as_posix()]=p
 base=WHEEL/'docs/testing/evidence/B_LITE/hardware/m9_2_voice/rf4_integration_once_20261215_01'
 for p in base.rglob('*'):
  if p.is_file():paths['wheelchair_repository/'+p.relative_to(WHEEL).as_posix()]=p
 for p in (WHEEL/'docs/testing').glob('B_LITE_VOICE_*.md'):paths['wheelchair_repository/'+p.relative_to(WHEEL).as_posix()]=p
 # Supporting local test assets; preserve unchanged rather than rebuild.
 for name in ['tools/voice_laptop_bridge.py','tests/icr_lite/Makefile.voice_laptop','tests/icr_lite/test_voice_laptop.py','tests/icr_lite/test_voice_laptop_process.py','tests/icr_lite/test_voice_session.py','tests/icr_lite/voice_session_fixture.c','tests/icr_lite/build/voice_host_server']:
  p=WHEEL/name
  if p.is_file():paths['wheelchair_repository/'+name]=p
 for p in WHEEL.glob('tests/icr_lite/build/**/voice_session_*.so'):
  if p.is_file():paths['wheelchair_repository/'+p.relative_to(WHEEL).as_posix()]=p
 # Exact installed dependency source plus runtime/model; no Git internals/cache.
 for name in subprocess.check_output(['git','ls-files','-z'],cwd=W).decode().split('\0'):
  if name and (W/name).is_file():paths['dependencies/whisper.cpp/'+name]=W/name
 for p in [W/'build/bin/whisper-cli',W/'build/CMakeCache.txt',W/'models/ggml-tiny.en.bin',*(W/'build/src').glob('*.so*'),*(W/'build/ggml/src').glob('*.so*')]:
  if p.is_file():paths['dependencies/whisper.cpp/'+p.relative_to(W).as_posix()]=p
 dependencies=json.loads((O/'dependencies.json').read_text())
 assert sha(Path(dependencies['model']['path']))==dependencies['model']['sha256']
 for x in dependencies['runtime_files']:assert info(Path(x['path']))=={k:x[k] for k in ('bytes','sha256')}
 registry={n:info(p) for n,p in sorted(paths.items())}
 destination=V/A;destination.parent.mkdir(parents=True,exist_ok=True)
 with tarfile.open(destination,'w:gz',compresslevel=3,dereference=True) as t:
  for name,p in sorted(paths.items()):t.add(p,arcname=name,recursive=False)
 destination.chmod(0o600)
 (O/'archive_inventory.json').write_text(json.dumps({'schema':1,'archive':A,'bytes':destination.stat().st_size,'sha256':sha(destination),'files':registry,'model':'dependencies/whisper.cpp/models/ggml-tiny.en.bin','whisper_binary':'dependencies/whisper.cpp/build/bin/whisper-cli','source_root_original':str(V),'dependency_root_original':str(W),'cross_repo_original':str(WHEEL),'originals_unchanged':True,'local_only':'Archive outside Git object storage; copy it with tag/clone. No push/off-machine backup implied.','system_runtime_not_bundled':'See dependencies.json; require compatible Linux x86_64/Python/ALSA/standard shared libraries.'},indent=2)+'\n')
 print(json.dumps({'bytes':destination.stat().st_size,'sha256':sha(destination),'members':len(registry)},indent=2))
if __name__=='__main__':main()
