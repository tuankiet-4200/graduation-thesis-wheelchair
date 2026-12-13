#!/usr/bin/env python3
"""B2 software-only evidence runner. No USB/serial/debug-server/flash APIs."""
from pathlib import Path
import argparse,datetime,hashlib,json,os,re,shutil,subprocess,tempfile
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'docs/testing/evidence/B2_ICR/software_20261211_01'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--build',choices=['vmoff','powered','communication']);ap.add_argument('--host',action='store_true');ap.add_argument('--core',action='store_true');ap.add_argument('--evidence-dir',type=Path,default=BASE);a=ap.parse_args()
    assert sum(map(bool,[a.build,a.host,a.core]))==1
    a.evidence_dir.mkdir(parents=True,exist_ok=True)
    folder=Path(tempfile.mkdtemp(prefix=(a.build or 'host')+'_',dir=a.evidence_dir));v={'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'hardware_access':False,'status':'IN PROGRESS','commands':[]}
    def save():(folder/'verification.json').write_text(json.dumps(v,indent=2)+'\n')
    def run(name,args):
        args=list(map(str,args));p=folder/(name+'.txt');started=datetime.datetime.now(datetime.timezone.utc).isoformat()
        with p.open('w') as f:r=subprocess.run(args,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
        v['commands'].append({'argv':args,'cwd':str(ROOT),'started_utc':started,'exit_code':r.returncode,'log':str(p.relative_to(ROOT)),'sha256':sha(p)});save();print(name,r.returncode,p.relative_to(ROOT),flush=True)
        if r.returncode:raise RuntimeError(f'{name} failed: {r.returncode}')
        return p
    save()
    try:
        if a.host or a.core:
            run('gcc',['gcc','--version'])
            if a.host:
                run('b2',['make','-C','tests/icr_motion','test','platform','sanitize','platform_sanitize'])
                for suite in ['icr','icr_hand','icr_bridge']:
                    run(suite,['make','-C','tests/'+suite,'test','sanitize'])
            core={'motion_controller':['test','sanitize'],'motion_monitor':['test','sanitize'],'pi_speed':['test','sanitize'],'encoder_speed':['core','core_san'],'dual_motor_encoder':['off','powered_mock','off_san','powered_mock_san']}
            for suite,targets in core.items():
                run(suite+'_build',['make','-B','-C','tests/'+suite,'SANFLAGS=-O1 -g -fsanitize=address,undefined,float-cast-overflow -fno-sanitize-recover=all -fno-omit-frame-pointer -fno-pie -no-pie',*['build/'+t for t in targets]])
                for t in targets:
                    run(suite+'_'+t,['env','ASAN_OPTIONS=detect_leaks=0:halt_on_error=1','UBSAN_OPTIONS=halt_on_error=1',ROOT/'tests'/suite/'build'/t])
        else:
            ide=Path('/opt/st/stm32cubeide_2.2.0');work=Path(tempfile.mkdtemp(prefix='b2_stm32_'));project=work/'firmware/stm32_controller';project.mkdir(parents=True)
            original=ROOT/'firmware/stm32_controller';directories=['Core','Drivers','ICR','ICRMotion','M6Bench','M6EncoderBench','M6DualBench','EncoderSpeed','SpeedControl','MotionControl','MotionMonitor']
            for name in directories:shutil.copytree(original/name,project/name)
            shutil.copytree(ROOT/'firmware/common',project.parent/'common')
            for p in [original/'.cproject',original/'.project',*original.glob('*.ld')]:shutil.copy2(p,project/p.name)
            v['source_sha256']={str(p.relative_to(work)):sha(p) for p in work.rglob('*') if p.is_file()};save()
            profile={'vmoff':'ICR_Motion_VMOff','powered':'ICR_Motion_Powered','communication':'ICR_Communication'}[a.build];v['profile']=profile
            tool=next((ide/'plugins').glob('com.st.stm32cube.ide.mcu.externaltools.gnu-tools-for-stm32.*/tools/bin'))
            run('compiler',[tool/'arm-none-eabi-gcc','--version'])
            log=run('build',[ide/'headless-build.sh','-no-indexer','-configuration',work/'ide_config','-data',work/'workspace','-import',project,'-cleanBuild','STM32_GPIO_Register/'+profile])
            out=project/profile;elf=out/('STM32_GPIO_Register_'+profile+'.elf');assert elf.is_file(),log
            run('objcopy',[tool/'arm-none-eabi-objcopy','-O','binary',elf,elf.with_suffix('.bin')])
            symbols=run('symbols',[tool/'arm-none-eabi-nm',elf]).read_text();defined={x.split()[-1] for x in symbols.splitlines() if len(x.split())>=3}
            forbidden=[s for s in defined if s.startswith(('ge_','gl_','wb_','stm32_runtime_','demo_runtime_','sf_','om_','m74_'))]
            assert not forbidden,forbidden
            if a.build!='communication':
                for n in ['b2_step','motion_step','mm_update','pi_speed_update','stm32_encoder_init','dual_motor_init','g_b2_snapshot']:assert n in defined,n
                fields=re.findall(r'X\((uint32_t|int32_t),(\w+)\)',(original/'ICRMotion/Inc/icr_motion_hw.h').read_text())
                addresses={x.split()[-1]:int(x.split()[0],16) for x in symbols.splitlines() if len(x.split())>=3 and x.split()[-1]in ['g_b2_snapshot','g_b2_snapshot_request']}
                header=(original/'ICRMotion/Inc/icr_motion_hw.h').read_text()
                version=int(re.search(r'B2_SNAPSHOT_VERSION\s+UINT32_C\((0x[0-9a-fA-F]+)\)',header)[1],16)
                v['snapshot']={'version':version,'words':len(fields),'fields':fields,'addresses':addresses}
            else:assert 'g_b2_snapshot'not in defined
            dest=folder/'artifacts';dest.mkdir();v['artifacts']=[]
            for p in [elf,elf.with_suffix('.bin'),elf.with_suffix('.map')]:
                q=dest/p.name;shutil.copy2(p,q);v['artifacts'].append({'path':str(q.relative_to(ROOT)),'bytes':q.stat().st_size,'sha256':sha(q)})
            v['build_directory']=str(out);v['forbidden_symbols']=forbidden
            v['warnings']=[l for l in log.read_text().splitlines() if 'warning:'in l or 'error:'in l]
            assert all(sha(ROOT/n)==h for n,h in v['source_sha256'].items())
        v['status']='PASS';save();print('RESULT',folder.relative_to(ROOT),'PASS',flush=True)
    except BaseException as ex:
        v['status']='FAIL';v['error']=str(ex);save();raise
if __name__=='__main__':main()
