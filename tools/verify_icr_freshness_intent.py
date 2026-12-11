#!/usr/bin/env python3
"""Focused ICR freshness/Hand intent verification; no device/serial/flash APIs.
Each invocation writes a new attempt; ESP builds use fresh isolated directories.
"""
from pathlib import Path
import argparse,datetime,hashlib,json,os,shutil,subprocess,tempfile
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'docs/testing/evidence/B1_ICR/FRESHNESS_INTENT/software_20261211_01'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check():
    v=json.loads((BASE/'final_manifest.json').read_text())
    assert v['status']=='PASS SOFTWARE / NOT HARDWARE VERIFIED'
    saved=json.loads((BASE/'preservation_before.json').read_text())
    assert sha(BASE/'preservation_before.json')==v['preservation_record_sha256']
    for n,h in saved['protected_sha256'].items():assert sha(ROOT/n)==h,n
    for n,h in saved['source_before'].items():assert sha(BASE/'before'/n)==h,n
    for n,h in v['source_after'].items():
        assert sha(ROOT/n)==h,n
        assert sha(BASE/'after'/n)==h,n
    for n,h in v['evidence_sha256'].items():assert sha(BASE/n)==h,n
    for record in v['attempt_records']:
        r=json.loads((ROOT/record['path']).read_text());assert sha(ROOT/record['path'])==record['sha256']
        assert r['status']=='PASS'
        for c in r['commands']:assert c['exit_code']==0 and sha(ROOT/c['log'])==c['sha256']
        for a in r.get('artifacts',[]):assert sha(ROOT/a['path'])==a['sha256']
    for board,path in v['selected_builds'].items():
        r=json.loads((ROOT/path).read_text())
        prefixes=('firmware/common/','firmware/stm32_controller/') if board=='stm32' else ('firmware/common/','firmware/esp32_components/','firmware/esp32_'+board+'/')
        for n,h in r['source_before_build'].items():
            if n.startswith(prefixes):assert sha(ROOT/n)==h,n
    for board,path in v['selected_builds'].items():
        r=json.loads((ROOT/path).read_text())
        if board!='stm32':
            cfg=next(a for a in r['artifacts'] if a['path'].endswith('/sdkconfig'))
            assert cfg['sha256']==r['input_config_sha256']
        else:
            build_log=next(c for c in r['commands'] if Path(c['log']).name=='build.txt')
            assert '-DSTM32_ICR_RUNTIME=1' in (ROOT/build_log['log']).read_text()
    focused=json.loads((BASE/'focused_checks/verification.json').read_text())
    for c in focused['commands']:assert c['exit_code']==0 and sha(ROOT/c['log'])==c['sha256']
    baseline=json.loads((BASE/'baseline/verification.json').read_text())
    assert [c['exit_code'] for c in baseline['commands']]==[0,1,1]
    for c in baseline['commands']:assert sha(ROOT/c['log'])==c['sha256']
    assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=ROOT)
    assert subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()=='develop'
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==v['head']
    subprocess.run(['git','diff','--check'],cwd=ROOT,check=True)
    print('PASS: immutable historical evidence, before/after inputs, expected baseline failures, focused normal+sanitized tests, isolated firmware/config identities, unchanged Git HEAD/index. No hardware accessed.')
def main():
    ap=argparse.ArgumentParser();mode=ap.add_mutually_exclusive_group(required=True)
    mode.add_argument('--host',action='store_true');mode.add_argument('--build',choices=('hand','bridge','stm32'));mode.add_argument('--check',action='store_true');args=ap.parse_args()
    if args.check:check();return
    folder=Path(tempfile.mkdtemp(prefix=(args.build or 'host')+'_',dir=BASE));result={'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'hardware_access':False,'commands':[],'status':'IN PROGRESS','head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()}
    def save():(folder/'verification.json').write_text(json.dumps(result,indent=2)+'\n')
    def run(name,argv):
        argv=list(map(str,argv));log=folder/(name+'.txt');start=datetime.datetime.now(datetime.timezone.utc).isoformat()
        with log.open('w') as stream:p=subprocess.run(argv,cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
        result['commands'].append({'argv':argv,'cwd':str(ROOT),'started_utc':start,'exit_code':p.returncode,'log':str(log.relative_to(ROOT)),'sha256':sha(log)});save();print(name,'exit',p.returncode,'log',log.relative_to(ROOT),flush=True)
        if p.returncode:result['status']='FAIL';save();raise SystemExit(p.returncode)
        return log
    save()
    if args.host:
        run('compiler',['gcc','--version'])
        for suite in ('icr','icr_bridge','icr_hand','hand_control_input','hand'):run(suite,['make','-C','tests/'+suite,'test','sanitize'])
    elif args.build=='stm32':
        ide=Path('/opt/st/stm32cubeide_2.2.0')
        work=Path(tempfile.mkdtemp(prefix='icr_freshness_intent_stm32_'))
        project=work/'firmware/stm32_controller';project.mkdir(parents=True)
        original=ROOT/'firmware/stm32_controller'
        for name in ('Core','Drivers','ICR'):shutil.copytree(original/name,project/name)
        shutil.copytree(ROOT/'firmware/common',project.parent/'common')
        for p in [original/'.cproject',original/'.project',*original.glob('*.ld')]:shutil.copy2(p,project/p.name)
        result['source_before_build']={n:sha(ROOT/n) for n in json.loads((BASE/'preservation_before.json').read_text())['source_before'] if n.startswith('firmware/')}
        result['build_source_sha256']={str(p.relative_to(work)):sha(p) for p in sorted(work.rglob('*')) if p.is_file()};save()
        log=run('build',[ide/'headless-build.sh','-no-indexer','-configuration',work/'ide_config','-data',work/'workspace','-import',project,'-cleanBuild','STM32_GPIO_Register/ICR_Communication'])
        out=project/'ICR_Communication';elf=out/'STM32_GPIO_Register_ICR_Communication.elf'
        toolchain=next((ide/'plugins').glob('com.st.stm32cube.ide.mcu.externaltools.gnu-tools-for-stm32.*/tools/bin'))
        run('objcopy',[toolchain/'arm-none-eabi-objcopy','-O','binary',elf,elf.with_suffix('.bin')])
        symbols=run('symbols',[toolchain/'arm-none-eabi-nm',elf]).read_text()
        defined={x.split()[-1] for x in symbols.splitlines() if x.split()}
        forbidden=[s for s in defined if s.startswith(('hp_','gl_','ge_','sf_','wb_','stm32_runtime_','demo_runtime_')) or s in ('hc_step','HAL_TIM_PWM_Start','HAL_TIM_Encoder_Start')]
        assert not forbidden,forbidden
        assert 'g_icr_stm32' in defined and 'icr_receive' in defined
        result['forbidden_linked_symbols']=forbidden;result['artifacts']=[]
        artifacts=folder/'artifacts';artifacts.mkdir()
        for f in [elf,elf.with_suffix('.bin'),elf.with_suffix('.map')]:
            q=artifacts/f.name;shutil.copy2(f,q);result['artifacts'].append({'path':str(q.relative_to(ROOT)),'bytes':q.stat().st_size,'sha256':sha(q)})
        result['build_directory']=str(out)
        result['compiler_warnings']=[line for line in log.read_text().splitlines() if 'warning:' in line or 'error:' in line]
        assert all(sha(ROOT/n)==h for n,h in result['source_before_build'].items())
    else:
        board=args.build;app=ROOT/('firmware/esp32_'+board);out=app/'build'/('icr_freshness_intent_'+folder.name);out.mkdir(exist_ok=False)
        prior=json.loads((ROOT/'docs/testing/evidence/B1_ICR/software/final_manifest_v2.json').read_text())['records'][board]
        old_config=ROOT/next(a['path'] for a in prior['artifacts'] if a['path'].endswith('/sdkconfig'));config=out/'sdkconfig';shutil.copy2(old_config,config)
        result['input_config_sha256']=sha(config);result['source_before_build']={n:sha(ROOT/n) for n in json.loads((BASE/'preservation_before.json').read_text())['source_before'] if n.startswith('firmware/')};save()
        idf=Path.home()/'esp/esp-idf';defaults=';'.join(map(str,[app/'sdkconfig.defaults',app/'sdkconfig.icr_b1']))
        log=run('build',['bash','-c','source "$1/export.sh" >/dev/null && shift && exec "$@"','icr-freshness-intent-idf',idf,'idf.py','-C',app,'-B',out,'-DSDKCONFIG='+str(config),'-DSDKCONFIG_DEFAULTS='+defaults,'-DIDF_TARGET=esp32','build'])
        elf=next(out.glob('*.elf'));nm=next((Path.home()/'.espressif/tools/xtensa-esp-elf').glob('*/xtensa-esp-elf/bin/xtensa-esp32-elf-nm'))
        symbols=run('symbols',[nm,elf]).read_text();defined={x.split()[-1] for x in symbols.splitlines() if x.split()}
        forbidden=[s for s in defined if s.startswith(('hp_','gl_','ge_','sf_','wb_','stm32_runtime_','demo_runtime_')) or s in ('rc_init','rc_receive','rc_prepare','rc_commit','hc_step','br_poll')];result['forbidden_linked_symbols']=forbidden
        assert not forbidden,forbidden
        if board=='bridge':assert 'g_icr_bridge_fault' in defined
        text=config.read_text();assert 'CONFIG_ICR_ENABLED=y' in text and 'CONFIG_RF_POLICY_ENABLED=y' in text
        result['config_values']={line.split('=',1)[0]:line.split('=',1)[1] for line in text.splitlines() if line.startswith(('CONFIG_ICR','CONFIG_RF_','CONFIG_HAND_','CONFIG_BRIDGE_','CONFIG_IDF_TARGET=','CONFIG_FREERTOS_HZ=')) and '=' in line}
        files=[elf,elf.with_suffix('.bin'),elf.with_suffix('.map'),config,out/'config/sdkconfig.h',out/'flasher_args.json',out/'bootloader/bootloader.bin',out/'partition_table/partition-table.bin']
        artifacts=folder/'artifacts';artifacts.mkdir();result['artifacts']=[]
        for f in files:
            q=artifacts/str(f.relative_to(out)).replace('/','__');shutil.copy2(f,q);result['artifacts'].append({'path':str(q.relative_to(ROOT)),'bytes':q.stat().st_size,'sha256':sha(q)})
        result['build_directory']=str(out.relative_to(ROOT));result['compiler_warnings']=[line for line in log.read_text().splitlines() if 'warning:' in line or 'error:' in line]
        assert all(sha(ROOT/n)==h for n,h in result['source_before_build'].items())
    result['status']='PASS';save();print('RESULT',folder.relative_to(ROOT),'PASS',flush=True)
if __name__=='__main__':main()
