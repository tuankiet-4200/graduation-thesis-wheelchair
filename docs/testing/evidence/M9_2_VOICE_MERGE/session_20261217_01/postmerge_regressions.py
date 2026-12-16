"""Reuse the reviewed host method in merged develop, with NEW exclusive receipts."""
from pathlib import Path
import hashlib,importlib.util,json,shutil,subprocess,sys
O=Path(__file__).resolve().parent;R=O.parents[4]
def main():
 assert not sys.argv[1:]
 assert subprocess.check_output(['git','-C',str(R),'branch','--show-current'],text=True).strip()=='develop'
 reviewed=R/'docs/testing/evidence/M9_2_VOICE_GIT_INTEGRATION/session_20261216_01'
 merge=json.loads((O/'merge.json').read_text());assert subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()==merge['merge_commit']
 assert subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD:tools/voice'])==subprocess.check_output(['git','-C',str(R),'rev-parse','854c032c:tools/voice'])
 p=O/'host_dependencies.json'
 assert not p.exists();shutil.copy2(reviewed/'host_dependencies.json',p)
 script=reviewed/'run_regressions.py'
 with (O/'test_method.json').open('x') as f:json.dump(dict(method=str(script.relative_to(R)),method_sha256=hashlib.sha256(script.read_bytes()).hexdigest(),reused_exact_method=True,only_output_directory_rebound=str(O),Python_imports_from=str(R/'tools/voice'),mode='Full260 Python tests and102 retained native executions; existing binaries/no rebuild; fake PCM/ASR/loopback only',legacy_fixture_limit=json.loads(p.read_text())['limitations']),f,indent=2);f.write('\n')
 spec=importlib.util.spec_from_file_location('reviewed_host_method',script);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 module.O=O;module.R=R
 return module.main()
if __name__=='__main__':sys.exit(main())
