from pathlib import Path
import subprocess,shutil,json,xml.etree.ElementTree as ET,sys
R=Path.cwd();W=Path(Path('/tmp/m73d_work_path').read_text());(W/'logs').mkdir(exist_ok=True)
paths=subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z']).decode().split('\0')
for name in paths:
 if not name.startswith(('firmware/stm32_controller/','firmware/common/')):continue
 src=R/name
 if not src.is_file():continue
 dst=W/'source'/name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
p=W/'source/firmware/stm32_controller';names=[c.find('storageModule').get('name')for c in ET.parse(p/'.cproject').findall('./storageModule/cconfiguration')];assert len(names)==21
if len(sys.argv)>1:names=sys.argv[1:]
cmd=['/opt/st/stm32cubeide_2.2.0/headless-build.sh','-no-indexer','-configuration',str(W/'ide_config'),'-data',str(W/'workspace'),'-import',str(p)]
for name in names:cmd+=['-cleanBuild','STM32_GPIO_Register/'+name]
attempt=1
while (W/'logs'/f'build_{attempt}.log').exists():attempt+=1
(W/f'build_command_{attempt}.json').write_text(json.dumps(cmd,indent=2)+'\n')
with (W/'logs'/f'build_{attempt}.log').open('w')as log:r=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
(W/f'build_exit_{attempt}.json').write_text(json.dumps({'exit_code':r.returncode,'profiles':names,'log':f'logs/build_{attempt}.log'})+'\n');print('Headless attempt',attempt,'profiles',len(names),'exit',r.returncode,flush=True)
