#!/usr/bin/env python3
"""Focused ICR LINK_FAULT software verification; no device/serial/flash APIs.
Each invocation writes a new attempt; ESP builds use fresh isolated directories.
"""
from pathlib import Path
import argparse,datetime,hashlib,json,os,shutil,subprocess,tempfile
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'docs/testing/evidence/B1_ICR/LINK_FAULT_RESOLUTION/software_20261211_01'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check():
    manifest=BASE/'final_manifest.json';v=json.loads(manifest.read_text())
    assert v['status']=='PASS SOFTWARE / HARDWARE CAUSE UNCONFIRMED'
    before=BASE/'preservation_before.json';assert sha(before)==v['preservation_record_sha256']
    preserved=json.loads(before.read_text())
    for n,h in preserved['protected_sha256'].items():
        path=BASE/'before'/n if n in v['intentional_live_document_updates'] else ROOT/n
        assert sha(path)==h,n
    for n,h in preserved['source_before'].items(): assert sha(BASE/'before'/n)==h,n
    for n,h in v['source_after'].items():
        assert sha(ROOT/n)==h,n
        assert sha(BASE/'after'/n)==h,n
    for record in v['attempt_records']:
        p=ROOT/record['path'];assert sha(p)==record['sha256']
        r=json.loads(p.read_text())
        for c in r['commands']: assert c['exit_code']==0 and sha(ROOT/c['log'])==c['sha256']
        for a in r.get('artifacts',[]):assert sha(ROOT/a['path'])==a['sha256']
    for board,record in v['selected_builds'].items():
        r=json.loads((ROOT/record).read_text())
        for n,h in r['source_before_build'].items():assert sha(ROOT/n)==h,n
    baseline=json.loads((BASE/'baseline_reproduction.json').read_text())
    assert [c['exit_code'] for c in baseline['commands']]==[0,1]
    for c in baseline['commands']:assert sha(ROOT/c['log'])==c['sha256']
    trace=json.loads((BASE/'final_bridge_trace_tests.json').read_text())
    assert trace['exit_code']==0 and sha(ROOT/trace['log'])==trace['sha256']
    assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=ROOT)
    assert subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()=='develop'
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==v['head']
    subprocess.run(['git','diff','--check'],cwd=ROOT,check=True)
    print('PASS: before/after inputs, original hardware/software/M9 hashes, selected host/build results, expected baseline failure, final artifacts/config hashes, unchanged Git checkpoint/index. No hardware accessed.')
def main():
    ap=argparse.ArgumentParser();mode=ap.add_mutually_exclusive_group(required=True)
    mode.add_argument('--host',action='store_true');mode.add_argument('--build',choices=('hand','bridge'));mode.add_argument('--check',action='store_true');args=ap.parse_args()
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
        for suite in ('icr','icr_bridge','hand'):run(suite,['make','-C','tests/'+suite,'test','sanitize'])
    else:
        board=args.build;app=ROOT/('firmware/esp32_'+board);out=app/'build'/('icr_link_fault_fix_'+folder.name);out.mkdir(exist_ok=False)
        prior=json.loads((ROOT/'docs/testing/evidence/B1_ICR/software/final_manifest_v2.json').read_text())['records'][board]
        old_config=ROOT/next(a['path'] for a in prior['artifacts'] if a['path'].endswith('/sdkconfig'));config=out/'sdkconfig';shutil.copy2(old_config,config)
        result['input_config_sha256']=sha(config);result['source_before_build']={str(p.relative_to(ROOT)):sha(p) for p in [ROOT/'firmware/esp32_components/espnow_link/espnow_link.c',app/'main/app_icr.c',app/'main/CMakeLists.txt',app/'CMakeLists.txt',app/'sdkconfig.icr_b1']};save()
        idf=Path.home()/'esp/esp-idf';defaults=';'.join(map(str,[app/'sdkconfig.defaults',app/'sdkconfig.icr_b1']))
        log=run('build',['bash','-c','source "$1/export.sh" >/dev/null && shift && exec "$@"','icr-fix-idf',idf,'idf.py','-C',app,'-B',out,'-DSDKCONFIG='+str(config),'-DSDKCONFIG_DEFAULTS='+defaults,'-DIDF_TARGET=esp32','build'])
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
