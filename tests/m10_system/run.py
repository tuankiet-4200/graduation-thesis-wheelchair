"""Compile missing host cases from exact deployed-source receipts, no target build."""
from pathlib import Path
import argparse,datetime,hashlib,io,json,os,shutil,subprocess,tarfile,tempfile
R=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--candidate',action='store_true');a=p.parse_args()
O=a.out.resolve();O.mkdir(parents=True,exist_ok=False)
BASE='58669631916e8823651fe96f563121804d02f39d'
sha=lambda data:hashlib.sha256(data).hexdigest()
M=R/'docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01/final_manifest.json'
m=json.loads(M.read_text());receipt=R/m['profiles']['powered']['verification'];expected=json.loads(receipt.read_text())['source_sha256']
results=[];cases=['hand_to_voice','voice_to_hand','voice_stop_hand','hand_stop_voice','stale_mode_and_recovery','hard_uart_recovery','voice_fault_recovery_blocked','voice_monitor_recovery_blocked']
with tempfile.TemporaryDirectory(prefix='m10_system_deployed_') as t:
    W=Path(t)
    data=subprocess.check_output(['git','archive',BASE,'firmware/stm32_controller','firmware/common','tests/icr_motion','tests/icr_lite','tests/dual_motor_encoder','tools/voice'],cwd=R)
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:tar.extractall(W,filter='data')
    verified={}
    for n,h in expected.items():
        path=W/n
        if path.is_file() and path.suffix in ('.c','.h'):
            assert sha(path.read_bytes())==h,n
            verified[n]=h
    # Every compiled production source/header is covered by the exact receipt;
    # do not compile the unbuilt obstacle candidate with a deployed label.
    (O/'deployed_source_identity.json').write_text(json.dumps({'git_source_base':BASE,'manifest_sha256':sha(M.read_bytes()),'powered_receipt_sha256':sha(receipt.read_bytes()),'verified_c_h':verified,'obstacle_candidate_used':False,'scope':'deployed source matched; native host executables are not target firmware'},indent=2)+'\n')
    if a.candidate:
        change=json.loads((R/'docs/testing/evidence/M10_F01/software_20261217_01/before.json').read_text())
        overlay={}
        for n in change['files']:
            shutil.copyfile(R/n,W/n);overlay[n]=sha((R/n).read_bytes())
        (O/'F01_candidate_overlay.json').write_text(json.dumps({'classification':'UNBUILT/UNDEPLOYED F-01 candidate; obstacles disabled','files':overlay,'parent_checkpoint':change['head'],'baseline_source_identity':'deployed_source_identity.json describes the original snapshot BEFORE overlay'},indent=2)+'\n')
    voice={}
    names=subprocess.check_output(['git','ls-tree','-r','--name-only','854c032c00259d170a1801d14dff66258f049f2e','--','tools/voice'],cwd=R,text=True).splitlines()
    assert len(names)==62
    for n in names:
        blob=subprocess.check_output(['git','show','854c032c00259d170a1801d14dff66258f049f2e:'+n],cwd=R)
        assert (W/n).read_bytes()==blob and (R/n).read_bytes()==blob,n
        voice[n]=sha(blob)
    (O/'voice_v3_identity.json').write_text(json.dumps(voice,indent=2)+'\n')
    shutil.copytree(R/'tests/m10_system',W/'tests/m10_system',ignore=shutil.ignore_patterns('build','__pycache__'))
    def run(name,argv,env=None):
        log=O/(name+'.log');at=datetime.datetime.now(datetime.timezone.utc).isoformat()
        with log.open('w') as f:proc=subprocess.run(argv,cwd=W,env=env,stdout=f,stderr=subprocess.STDOUT)
        item={'name':name,'argv':argv,'exit':proc.returncode,'utc':at,'sha256':sha(log.read_bytes()),'log':log.name,'fresh_native_host':True}
        results.append(item);(O/'results.json').write_text(json.dumps(results,indent=2)+'\n');print(name,proc.returncode,flush=True)
        if proc.returncode:raise SystemExit(proc.returncode)
    if a.candidate:cases.append('recovery_physical_gates')
    for kind in ['','san_']:
        for profile in [0,1]:
            exe=f'transition_{kind}{profile}'
            run('compile_'+exe,['make','-j1','-C','tests/m10_system','build/'+exe,*(['EXTRA_FLAGS=-DF01_CANDIDATE=1'] if a.candidate else [])])
            for case in cases:
                run(exe+'_'+case,['tests/m10_system/build/'+exe,case],{**os.environ,'ASAN_OPTIONS':'detect_leaks=0:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1'})
    if a.candidate:
        for name in ['recovery_proof','recovery_proof_san']:
            run('compile_'+name,['make','-j1','-C','tests/m10_system','build/'+name,'EXTRA_FLAGS=-DF01_CANDIDATE=1'])
            run(name,['tests/m10_system/build/'+name],{**os.environ,'ASAN_OPTIONS':'detect_leaks=0:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1'})
        run('existing_regression',['make','-j1','-C','tests/icr_lite','test','sanitize','backend','backend_sanitize','hand_v2','hand_v2_sanitize','hand_v2_faults','hand_v2_faults_sanitize','hand_v2_platform','hand_v2_platform_sanitize'])
    env={**os.environ,'PYTHONPATH' :str(W/'tools/voice')+os.pathsep+str(W/'tools/voice/tests'),'PYTHONDONTWRITEBYTECODE':'1'}
    run('pc_coordination',['python3','-B','tests/m10_system/test_pc_coordination.py'],env)
