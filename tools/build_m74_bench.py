#!/usr/bin/env python3
"""Build only two isolated M74 profiles from current source in a separate workspace.
No device access. Existing profile build directories/artifacts are never rebuilt.
"""
from pathlib import Path
import argparse,subprocess,shutil,json,hashlib,re
R=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work',type=Path,required=True);p.add_argument('--export-dir',type=Path);a=p.parse_args();w=a.work.resolve()
assert not w.exists(),'Use a new work directory to preserve prior build identity'
w.mkdir(parents=True)
files=subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z'],cwd=R).decode().split('\0')
identities=[]
for name in files:
 if not name.startswith(('firmware/stm32_controller/','firmware/common/')):continue
 src=R/name
 if not src.is_file() or name.endswith('.settings/language.settings.xml'):continue
 dst=w/'source'/name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
 identities.append({'path':name,'sha256':hashlib.sha256(src.read_bytes()).hexdigest()})
(w/'source_identity.json').write_text(json.dumps(identities,indent=2)+'\n')
project=w/'source/firmware/stm32_controller'
names=['M74_Motion_Logic_Bench','M74_Motion_Powered_Bench']
cmd=['/opt/st/stm32cubeide_2.2.0/headless-build.sh','-no-indexer','-configuration',str(w/'ide_config'),'-data',str(w/'workspace'),'-import',str(project)]
for name in names:cmd+=['-cleanBuild','STM32_GPIO_Register/'+name]
(w/'command.json').write_text(json.dumps(cmd,indent=2)+'\n')
with (w/'build.log').open('w') as log:r=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
text=(w/'build.log').read_text();assert r.returncode==0,text[-5000:]
assert not re.search(r'(?im)(?:^|\s)(?:fatal )?(?:error|warning):',text),text[-5000:]
assert text.count('0 errors, 0 warnings')==2,text[-3000:]
artifacts=[]
for name in names:
 for ext in ('elf','bin','map'):
  src=project/name/f'STM32_GPIO_Register_{name}.{ext}'
  if ext=='bin' and not src.exists():
   objcopy=next(Path('/opt/st/stm32cubeide_2.2.0/plugins').glob('*/tools/bin/arm-none-eabi-objcopy'))
   subprocess.run([str(objcopy),'-O','binary',str(src.with_suffix('.elf')),str(src)],check=True)
  assert src.is_file(),src
  dst=(a.export_dir.resolve() if a.export_dir else R/'firmware/stm32_controller')/name/src.name;dst.parent.mkdir(parents=True,exist_ok=True)
  assert not dst.exists() or dst.read_bytes()==src.read_bytes(),'Never overwrite a different reviewed artifact'
  if not dst.exists():shutil.copy2(src,dst)
  artifacts.append({'path':str(dst.relative_to(R)),'bytes':dst.stat().st_size,'sha256':hashlib.sha256(dst.read_bytes()).hexdigest()})
result={'exit_code':r.returncode,'profiles':names,'errors':0,'warnings':0,'artifacts':artifacts,'work':str(w),'build_log':str(w/'build.log')}
(w/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
