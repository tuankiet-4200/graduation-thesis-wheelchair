#!/usr/bin/env python3
"""Read-only M7.3BC source/log/result/preservation checks; no build or hardware calls."""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
def read(name):return json.loads((HERE/name).read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check_files(items,root):
    for item in items:
        p=root/item['path']
        assert p.is_file() and sha(p)==item['sha256'],p
        if 'bytes'in item:assert p.stat().st_size==item['bytes'],p
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--artifacts',action='store_true');p.add_argument('--preservation',action='store_true')
    args=p.parse_args()
    check_files(read('logs_manifest.json')['files'],HERE)
    source=read('source_manifest.json');check_files(source['files'],ROOT)
    tests=read('test_results.json');assert tests['all_final_exit_zero']
    new=tests['new_suites'];reg=tests['regression_suites'];assert len(new)==3 and len(reg)==13
    expected={'differential_drive':[30107],'wheel_odometry':[200182],'motion_controller':[1100]}
    for name in new+reg:
        for target in ('test','sanitize'):
            r=tests['latest'][name][target]
            assert r['exit_code']==0 and sha(HERE/r['archive_log'])==r['log_sha256']
            assert r['command']==['make','-B','-C','tests/'+name,target]
            if target=='sanitize':
                assert any('address,undefined'in f for f in r['sanitizer_compile_flags'])
                if name in new+['pi_speed','pi_bench']:assert any('float-cast-overflow'in f for f in r['sanitizer_compile_flags'])
            if name in expected:assert r['printed_checks']==expected[name]
    for r in tests['all_recorded_attempts']:assert sha(HERE/r['archive_log'])==r['log_sha256'] and r['exit_code']==0
    cortex=read('cortex_report.json');assert len(cortex['results'])==4 and cortex['all_exit_zero'] and cortex['all_compiler_diagnostics_empty']
    for r in cortex['results']:
        assert r['exit_code']==0 and not r['compiler_stdout_stderr']
        assert '-mcpu=cortex-m4'in r['command'] and '-mfpu=fpv4-sp-d16'in r['command'] and '-mfloat-abi=hard'in r['command']
    assert '__aeabi_dmul'in cortex['double_arithmetic_helpers'] and '__aeabi_ddiv'in cortex['double_arithmetic_helpers']
    policy=read('verification.json')['evidence_whitespace_policy']
    assert sha(ROOT/policy['attribute_file'])==policy['attribute_file_sha256']
    rules=[s for s in (ROOT/policy['attribute_file']).read_text().splitlines()if s and not s.startswith('#')]
    assert len(rules)==len(policy['rules'])==2 and rules==[r['exact_rule']for r in policy['rules']]
    for rule in policy['rules']:assert sha(HERE/rule['raw_log'])==rule['raw_log_sha256']
    controls=[str((HERE/r['raw_log']).relative_to(ROOT))for r in policy['rules']]+[
              'firmware/stm32_controller/MotionControl/Src/motion_controller.c',
              'tests/motion_controller/test_motion.c']
    attrs=subprocess.check_output(['git','check-attr','--stdin','-z','whitespace'],cwd=ROOT,input=b'\0'.join(s.encode()for s in controls)+b'\0').split(b'\0')
    assert attrs[2]==b'-blank-at-eol' and attrs[5]==b'-blank-at-eof' and attrs[8]==attrs[11]==b'unspecified'
    preservation=read('preservation.json')
    assert sha(HERE/preservation['original_design_copy'])==preservation['approved_design_original_sha256']
    assert (HERE/preservation['original_design_copy']).read_text() in (ROOT/'docs/design/M7_3_DIFFERENTIAL_DRIVE_ODOMETRY_DESIGN.md').read_text()
    if args.artifacts:
        artifacts=read('artifact_manifest.json');assert len(artifacts)==173;check_files(artifacts,ROOT)
    if args.preservation:
        assert len(preservation['preserved_entry_files'])==preservation['file_count']==3158
        check_files(preservation['preserved_entry_files'],ROOT)
    subprocess.run([sys.executable,str(ROOT/'tests/motion_controller/check_isolation.py')],cwd=ROOT,check=True)
    subprocess.run(['git','diff','--check'],cwd=ROOT,check=True)
    print('PASS M7.3BC archive:3 new+13 regression suites,latest normal/sanitizer logs and source hashes,4 Cortex-M4F compile records;requested artifacts/preservation verified')
    print('Host/compile only;no hardware/firmware integration or ground-motion acceptance.')
if __name__=='__main__':main()
