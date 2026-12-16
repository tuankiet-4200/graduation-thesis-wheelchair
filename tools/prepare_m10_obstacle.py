"""Prepare an isolated VM-OFF candidate source/config only; never build/run hardware.
No numeric physical thresholds are selected here. All live values are required.
"""
from pathlib import Path
import argparse, copy, hashlib, json, shutil, xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
MODULES = ['Core','Drivers','ICR','ICRMotion','M6Bench','M6EncoderBench','M6DualBench',
           'EncoderSpeed','SpeedControl','MotionControl','MotionMonitor',
           'SensorMeasurement','ObstacleMonitor','ObstacleAcquisition','ObstacleIntegration']
EXTRA = ['SensorMeasurement','ObstacleMonitor','ObstacleAcquisition','ObstacleIntegration']

def prepare(destination, *, policy, front, rear, margin, stale, io_2v8):
    destination = Path(destination).resolve()
    if destination.exists():
        raise ValueError('Destination exists; preserve it and choose a fresh namespace')
    if policy not in ('FAIL_CLOSED', 'DEMO_DEGRADED'):
        raise ValueError('Policy must be explicitly selected')
    if min(front,rear,margin,stale)<=0 or max(front,rear)+margin>8190 or stale>=2**31:
        raise ValueError('Invalid operating configuration')
    tree=ET.parse(ROOT/'firmware/stm32_controller/.cproject')
    storage=tree.getroot().find("./storageModule[@moduleId='org.eclipse.cdt.core.settings']")
    chosen=None
    for item in list(storage):
        cfg=item.find("./storageModule[@moduleId='cdtBuildSystem']/configuration")
        if cfg is not None and cfg.get('name')=='ICR_Motion_VMOff':chosen=copy.deepcopy(item)
        storage.remove(item)
    if chosen is None:raise ValueError('Expected reviewed VM-OFF profile missing')
    storage.append(chosen)
    cfg=chosen.find("./storageModule[@moduleId='cdtBuildSystem']/configuration")
    cfg.set('name','M10_Obstacle_VMOff')
    cfg.set('artifactName','${ProjName}_M10_Obstacle_VMOff')
    cfg.set('description','UNBUILT obstacle candidate; VM output inhibited; electrical/physical gates pending')
    definitions={'ICR_LITE':1,'ICR_HAND_INTERACTIVE_V2':1,'B2_HAND_DEMO_MS':30000,
                 'STM32_OBSTACLE':1,'OBSTACLE_POLICY':int(policy=='DEMO_DEGRADED'),
                 'OBSTACLE_FRONT_BLOCK_MM':front,'OBSTACLE_REAR_BLOCK_MM':rear,
                 'OBSTACLE_CLEAR_MARGIN_MM':margin,'OBSTACLE_STALE_MS':stale,'OBSTACLE_IO_2V8':int(io_2v8)}
    for option in cfg.findall('.//option'):
        if option.get('valueType')=='definedSymbols':
            for key,value in definitions.items():ET.SubElement(option,'listOptionValue',builtIn='false',value=f'{key}={value}')
        if option.get('valueType')=='includePath':
            for module in EXTRA:ET.SubElement(option,'listOptionValue',builtIn='false',value=f'../{module}/Inc')
    for entry in cfg.findall('.//builder'):
        entry.set('buildPath','${workspace_loc:/STM32_GPIO_Register}/M10_Obstacle_VMOff')
        entry.set('parallelizationNumber','1')
    sources=cfg.find('sourceEntries')
    for module in EXTRA:ET.SubElement(sources,'entry',flags='VALUE_WORKSPACE_PATH|RESOLVED',kind='sourcePath',name=module)
    destination.mkdir(parents=True,exist_ok=False)
    firmware=destination/'firmware';target=firmware/'stm32_controller';target.mkdir(parents=True)
    for module in MODULES:shutil.copytree(ROOT/'firmware/stm32_controller'/module,target/module)
    shutil.copytree(ROOT/'firmware/common',firmware/'common')
    for path in [ROOT/'firmware/stm32_controller/.project',*sorted((ROOT/'firmware/stm32_controller').glob('*.ld'))]:
        shutil.copyfile(path,target/path.name)
    tree.write(target/'.cproject',encoding='utf-8',xml_declaration=True)
    manifest={'scope':'source/configuration preparation ONLY; NOT BUILT/DEPLOYED',
              'policy':policy,'definitions':definitions,'B2_ALLOW_VM':0,
              'electrical_and_operating_values':'caller-supplied; not physically certified by this tool',
              'files':{str(p.relative_to(destination)):hashlib.sha256(p.read_bytes()).hexdigest()
                       for p in sorted(destination.rglob('*')) if p.is_file()}}
    (destination/'preparation.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--policy',choices=['FAIL_CLOSED','DEMO_DEGRADED'],required=True)
    for field in ['front','rear','margin','stale']:p.add_argument('--'+field,type=int,required=True)
    p.add_argument('--io-mode',choices=['1v8','2v8'],required=True)
    a=p.parse_args()
    result=prepare(a.out,policy=a.policy,front=a.front,rear=a.rear,margin=a.margin,stale=a.stale,io_2v8=a.io_mode=='2v8')
    print(json.dumps({k:v for k,v in result.items() if k!='files'},indent=2))
if __name__=='__main__':main()
