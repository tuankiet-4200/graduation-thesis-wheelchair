#!/usr/bin/env python3
"""B1 software verification only: no serial, target access, reset or flashing.
Use --build hand|bridge|stm32; every invocation creates a fresh attempt record.
"""
from pathlib import Path
import argparse, datetime, hashlib, json, os, re, shutil, subprocess, tempfile
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'docs/testing/evidence/B1_ICR/software'
IDE=Path('/opt/st/stm32cubeide_2.2.0')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--build',choices=('hand','bridge','stm32'));ap.add_argument('--host',action='store_true');args=ap.parse_args()
    BASE.mkdir(parents=True,exist_ok=True)
    label=args.build or 'host';folder=Path(tempfile.mkdtemp(prefix=label+'_',dir=BASE))
    result={'software_only':True,'hardware_access':False,'checkpoint':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'commands':[]}
    def save(): (folder/'verification.json').write_text(json.dumps(result,indent=2)+'\n')
    def run(name,argv):
        log=folder/(name+'.txt');argv=list(map(str,argv))
        with log.open('w') as f: p=subprocess.run(argv,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
        result['commands'].append({'argv':argv,'cwd':str(ROOT),'exit_code':p.returncode,'log':str(log.relative_to(ROOT)),'sha256':sha(log)})
        save();print(name,'exit',p.returncode,'log',log.relative_to(ROOT),flush=True)
        if p.returncode:
            result['status']='FAIL';save();raise SystemExit(p.returncode)
        return log
    save()
    if args.host:
        run('compiler',['gcc','--version'])
        run('legacy_shared_exclusion',['gcc','-std=c11','-Wall','-Wextra','-Wpedantic','-Werror','-DSTM32F407xx','-fsyntax-only','firmware/common/icr/icr.c'])
        for suite in ('icr','protocol','hand','gesture','mpu6050'):
            run(suite,['make','-C','tests/'+suite,'test','sanitize'])
    if args.build:
        tools=next((IDE/'plugins').glob('com.st.stm32cube.ide.mcu.externaltools.gnu-tools-for-stm32.*/tools/bin'))
        if args.build=='stm32':
            work=Path(tempfile.mkdtemp(prefix='icr_b1_stm32_'));project=work/'firmware/stm32_controller';project.mkdir(parents=True)
            original=ROOT/'firmware/stm32_controller'
            for name in ('Core','Drivers','ICR'): shutil.copytree(original/name,project/name)
            shutil.copytree(ROOT/'firmware/common',project.parent/'common')
            for p in [original/'.cproject',original/'.project',*original.glob('*.ld')]: shutil.copy2(p,project/p.name)
            result['build_source_sha256']={str(p.relative_to(work)):sha(p) for p in sorted(work.rglob('*')) if p.is_file()};save()
            run('build',[IDE/'headless-build.sh','-no-indexer','-configuration',work/'ide_config','-data',work/'workspace','-import',project,'-cleanBuild','STM32_GPIO_Register/ICR_Communication'])
            out=project/'ICR_Communication';elf=out/'STM32_GPIO_Register_ICR_Communication.elf'
            run('objcopy',[tools/'arm-none-eabi-objcopy','-O','binary',elf,elf.with_suffix('.bin')])
            files=[elf,elf.with_suffix('.bin'),elf.with_suffix('.map')]
            nm=tools/'arm-none-eabi-nm'
        else:
            app=ROOT/('firmware/esp32_'+args.build);out=app/'build/icr_b1';out.mkdir(parents=True,exist_ok=True)
            config=out/'sdkconfig';defaults=';'.join(map(str,[app/'sdkconfig.defaults',app/'sdkconfig.icr_b1']))
            idf=Path.home()/'esp/esp-idf'
            log=run('build',['bash','-c','source "$1/export.sh" >/dev/null && shift && exec "$@"','icr-idf',idf,'idf.py','-C',app,'-B',out,'-DSDKCONFIG='+str(config),'-DSDKCONFIG_DEFAULTS='+defaults,'-DIDF_TARGET=esp32','build'])
            elf=next(out.glob('*.elf'));files=[elf,elf.with_suffix('.bin'),elf.with_suffix('.map'),out/'sdkconfig',out/'config/sdkconfig.h',out/'flasher_args.json',out/'bootloader/bootloader.bin',out/'partition_table/partition-table.bin']
            nm=next((Path.home()/'.espressif/tools/xtensa-esp-elf').glob('*/xtensa-esp-elf/bin/xtensa-esp32-elf-nm'))
            result['actual_config']={line.split('=',1)[0]:line.split('=',1)[1] for line in config.read_text().splitlines() if line.startswith('CONFIG_') and '=' in line and line.startswith(('CONFIG_ICR','CONFIG_RF_','CONFIG_HAND_','CONFIG_BRIDGE_','CONFIG_IDF_TARGET=','CONFIG_FREERTOS_HZ='))}
        symbols=run('symbols',[nm,elf]).read_text();defined={line.split()[-1] for line in symbols.splitlines() if line.split()}
        forbidden=[s for s in defined if s.startswith(('hp_','gl_','ge_','sf_','wb_','stm32_runtime_','br_poll','hc_step','demo_runtime_'))]
        forbidden += sorted(defined & {'rc_init','rc_receive','rc_prepare','rc_commit'})
        result['forbidden_linked_symbols']=forbidden
        artifacts=folder/'artifacts';artifacts.mkdir()
        result['artifacts']=[]
        for p in files:
            name=str(p.relative_to(out)).replace('/','__');dest=artifacts/name;shutil.copy2(p,dest)
            result['artifacts'].append({'path':str(dest.relative_to(ROOT)),'bytes':dest.stat().st_size,'sha256':sha(dest)})
        result['build_work']=str(out);result['status']='PASS' if not forbidden else 'FAIL_LINKAGE';save()
        assert not forbidden,forbidden
    else: result['status']='PASS';save()
    print('RESULT',folder.relative_to(ROOT),result['status'],flush=True)
if __name__=='__main__': main()
