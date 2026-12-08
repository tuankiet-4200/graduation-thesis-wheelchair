#!/usr/bin/env python3
"""Offline final checkpoint proof. No build,probe,flash or motor operation.

Rechecks log hashes,pass results,baseline comparisons,protected artifact identities,
historical originals and source preservation. --staged additionally checks exact
index allowlist,blob bytes and whitespace without changing the index.
"""
import argparse,hashlib,json,re,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
def read(name):return json.loads((HERE/name).read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def audit(staged=False,protected=False):
 logs=read('logs_manifest.json');assert len(logs['files'])==logs['file_count']==128
 for item in logs['files']:
  p=HERE/item['archive_path'];assert p.stat().st_size==item['bytes'] and sha(p)==item['sha256'],p
 host=read('host_results.json');assert host['suite_count']==30 and len(host['suites'])==30 and host['all_exit_zero']
 for name,targets in host['suites'].items():
  assert set(targets)=={'test','sanitize'}
  for target,r in targets.items():
   assert r['exit_code']==0 and sha(HERE/r['archived_log'])==r['log_sha256']
   if target=='sanitize':assert any('-fsanitize=address,undefined' in f for f in r['sanitizer_flags_in_compile_log']),name
 for name in ('pi_speed','pi_bench'):
  assert '-fsanitize=address,undefined,float-cast-overflow' in host['suites'][name]['sanitize']['sanitizer_flags_in_compile_log']
 for target in ('test','sanitize'):
  assert host['suites']['pi_speed'][target]['printed_check_counts']==[1956944]
  assert host['suites']['pi_bench'][target]['printed_check_counts']==[21611,17319]
 assert host['totals']['test']['explicit_printed_checks_sum']==5546500
 assert host['totals']['sanitize']['explicit_printed_checks_sum']==5546646
 A=json.loads((ROOT/'docs/testing/evidence/M7_2A_PI/verification.json').read_text())
 references=read('A_accepted_log_provenance.json');assert len(references)==58
 for r in references:assert sha(HERE/r['archive_path'])==r['declared_sha256']==A['host_suites'][r['suite']][r['target']]['log_sha256']
 B=json.loads((ROOT/'docs/testing/evidence/M7_2B_PI/verification.json').read_text())
 for p,h in B['saved_text_logs_sha256'].items():assert sha(ROOT/'docs/testing/evidence/M7_2B_PI'/p)==h
 for group in ('new_source_sha256','accepted_PI_source_sha256'):
  for p,h in B[group].items():assert sha(ROOT/p)==h
 b=read('build_report.json');assert b['profile_count']==len(b['results'])==19 and b['build_batch_exit']==0 and b['compiler_errors']==b['compiler_warnings']==0
 for name,r in b['results'].items():
  assert r['headless_batch_exit']==r['build_finished_errors']==r['build_finished_warnings']==0
  assert r['loadable_image_matches_baseline'] and r['rebuilt_loadable_BIN_sha256']==B['build_results'][name]['bin_sha256']
  assert r['PI_bench_symbols_present']==name.startswith('M72_')
  if not name.startswith('M72_'):assert r['old_profile_PI_symbols_absent']
 for item in read('protected_artifact_manifest.json'):
  assert sha(ROOT/item['source_path'])==item['sha256']
  if protected:assert sha(Path(item['protected_copy']))==item['sha256']
 for item in read('preservation.json')['preserved_entry_files']:assert sha(ROOT/item['path'])==item['sha256'],item['path']
 for item in read('historical_reports_manifest.json'):assert sha(ROOT/item['path'])==item['sha256']
 evidence=read('evidence_integrity.json');assert evidence['archive_integrity_gates_pass']
 official_originals=set()
 assert evidence['legacy_M7_1A_originals_availability']['archive_verifier_exit']==0
 assert evidence['legacy_M7_1A_originals_availability']['current_tmp_missing']==862
 for name,counts in [('M7_2C_A_VM_OFF',(7,522,470)),('M7_2C_B_POWERED_SINGLE',(7,1054,865)),('M7_2C_C_POWERED_DUAL',(8,754,1052))]:
  folder=ROOT/'docs/testing/evidence'/name;m=json.loads((folder/'manifest.json').read_text());a=json.loads((folder/'audit.json').read_text())
  for item in m['original_files']:
   official_originals.add(str((folder/item['archive_path']).relative_to(ROOT)))
   p=folder/item['archive_path'];assert p.stat().st_size==item['bytes'] and sha(p)==item['sha256']
  if name.endswith('VM_OFF'):actual=(a['unique_trials'],a['unique_records'],a['active_wheel_PI_updates'])
  elif name.endswith('SINGLE'):actual=(a['unique_trials'],a['unique_records'],a['active_PI_updates'])
  else:
   actual=(a['C_C_unique_trials'],a['C_C_unique_records'],a['PI_updates'])
   assert a['startup_failure_generations']==[9] and a['firmware_fault_flags_during_startup_failure']==0
   discrepancy=a['scope_discrepancies'][0];assert (discrepancy['trace_end_position'],discrepancy['later_position'],discrepancy['delta_counts'])==(672,670,-2)
   assert (a['accepted_integral_steps'],a['blocked_integral_steps'])==(1037,15)
  assert actual==counts
 policy=read('ignore_policy.json');paths=policy['official_evidence_paths'];assert len(paths)==668
 for item in policy['policies']:assert sha(ROOT/item['path'])==item['sha256']
 cmd=['git','check-ignore','--no-index','--stdin','-z'];r=subprocess.run(cmd,cwd=ROOT,input=b'\0'.join(p.encode()for p in paths)+b'\0',capture_output=True)
 assert r.returncode==1 and not r.stdout
 r=subprocess.run(cmd,cwd=ROOT,input=b'\0'.join(p.encode()for p in policy['negative_controls'])+b'\0',capture_output=True)
 assert set(r.stdout.decode().strip('\0').split('\0'))==set(policy['negative_controls'])
 whitespace=read('whitespace_policy.json')
 assert whitespace['initial_exit_code']==2 and whitespace['initial_issue_count']==1434
 assert sha(ROOT/whitespace['attribute_file'])==whitespace['attribute_file_sha256']
 assert sha(HERE/whitespace['initial_output'])==whitespace['initial_output_sha256']
 assert len(whitespace['exact_evidence_files'])==whitespace['exact_evidence_exception_count']==1084
 for item in whitespace['exact_evidence_files']:
  assert item['path'].startswith('docs/testing/evidence/') and sha(ROOT/item['path'])==item['sha256']
 controls=['firmware/stm32_controller/SpeedControl/Src/pi_speed.c','tests/pi_speed/test_pi_speed.c','PROJECT_STATUS.md']
 attr_paths=[r['path']for r in whitespace['exact_evidence_files']]+controls
 attrs=subprocess.check_output(['git','check-attr','-z','--stdin','whitespace'],cwd=ROOT,input=b'\0'.join(p.encode()for p in attr_paths)+b'\0').split(b'\0')
 assert all(attrs[i*3+2]==b'-blank-at-eol,-blank-at-eof'for i in range(1084))
 assert all(attrs[i*3+2]==b'unspecified'for i in range(1084,1087))
 if (HERE/'checkpoint_include_paths.txt').exists():
  allow=(HERE/'checkpoint_include_paths.txt').read_text().splitlines();assert len(allow)==len(set(allow))
  assert official_originals<=set(allow),'Manifest original missing from allowlist'
  assert 'firmware/stm32_controller/.settings/language.settings.xml' not in allow
  for p in allow:
   assert (ROOT/p).is_file() and not (ROOT/p).is_symlink() and not p.startswith('/') and '..'not in Path(p).parts
   assert not {'build','__pycache__','.settings','.metadata'}&set(Path(p).parts) and not p.endswith(('.elf','.map','.o','.pyc'))
   if p.endswith('.bin'):assert p in official_originals,p
  if staged:
   actual=[p.decode()for p in subprocess.check_output(['git','diff','--cached','--name-only','-z'],cwd=ROOT).split(b'\0')if p]
   assert sorted(actual)==sorted(allow),'Staged paths differ from final allowlist'
   # Hash the exact index blobs,not only names or worktree bytes.
   index=subprocess.check_output(['git','ls-files','--stage','-z','--'],cwd=ROOT)
   objects={}
   for row in index.split(b'\0'):
    if not row:continue
    head,p=row.split(b'\t',1);mode,oid,stage=head.split();assert stage==b'0'
    if p.decode()in set(allow):objects[p.decode()]=oid.decode()
   assert set(objects)==set(allow)
   process=subprocess.Popen(['git','cat-file','--batch'],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
   total=0
   for p in allow:
    process.stdin.write((objects[p]+'\n').encode());process.stdin.flush();header=process.stdout.readline().split();size=int(header[2]);blob=process.stdout.read(size);assert process.stdout.read(1)==b'\n'
    assert blob==(ROOT/p).read_bytes(),p;total+=size
   process.stdin.close();assert process.wait()==0
   subprocess.run(['git','diff','--cached','--check'],cwd=ROOT,check=True)
   subprocess.run(['git','diff','--check'],cwd=ROOT,check=True)
   print('PASS staged allowlist and index blob bytes:',len(allow),'files,',total,'bytes')
 print('PASS M7.2D:30 normal+san suites,19 builds/loadable baselines,22 hardware trials/2330records,3174 preserved files,668 scoped BIN exceptions')
 print('Conditional unloaded scope only;startup failure,late count discrepancy and ground-motion gates remain. No hardware/commit/push.')
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--staged',action='store_true');p.add_argument('--protected',action='store_true');a=p.parse_args();audit(a.staged,a.protected)
if __name__=='__main__':main()
