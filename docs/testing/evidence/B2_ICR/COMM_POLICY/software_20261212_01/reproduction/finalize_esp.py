"""Collect successful existing IDF builds; retain strict-check failures separately.
No rebuild or device invocation. SDK Kconfig warnings also occur in accepted B1.
"""
from pathlib import Path
import json,shutil,hashlib,tempfile
R=Path(__file__).resolve().parents[7];O=Path(__file__).resolve().parent.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for board in ['hand','bridge']:
 old=next(p for p in O.glob(board+'_*/verification.json') if json.loads(p.read_text()).get('status')=='FAIL')
 v=json.loads(old.read_text());assert all(c['exit_code']==0 for c in v['commands'])
 assert len(v['warnings'])==2 and all('warning: config BTDM_CTRL_CONTROLLER_DEBUG_MODE_1' in x and 'visible if' in x for x in v['warnings'])
 selected=json.loads((R/'docs/testing/evidence/B1_ICR/FRESHNESS_INTENT/software_20261211_01/final_manifest.json').read_text())['selected_builds'][board]
 prior=R/selected;prior_log=prior.parent/'build.txt';assert all(x in prior_log.read_text() for x in v['warnings'])
 args=v['commands'][0]['argv'];out=Path(args[args.index('-B')+1]);elf=next(out.glob('*.elf'))
 assert sha(out/'sdkconfig')==v['input_config_sha256']
 assert all(sha(R/n)==h for n,h in v['source_sha256'].items())
 folder=Path(tempfile.mkdtemp(prefix=board+'_selected_',dir=O));dest=folder/'artifacts';dest.mkdir();artifacts=[]
 for f in [elf,elf.with_suffix('.bin'),elf.with_suffix('.map'),out/'sdkconfig',out/'config/sdkconfig.h',out/'flasher_args.json',out/'bootloader/bootloader.bin',out/'partition_table/partition-table.bin']:
  q=dest/str(f.relative_to(out)).replace('/','__');shutil.copyfile(f,q);artifacts.append({'path':str(q.relative_to(R)),'bytes':q.stat().st_size,'sha256':sha(q)})
 result={**v,'status':'PASS','error':None,'artifacts':artifacts,'build_directory':str(out),'strict_warning_checker_record':str(old.relative_to(R)),'warning_disposition':'Two pre-existing ESP-IDF5.4.1 Bluetooth Kconfig visible-if warnings, also in accepted B1. No application compiler errors/warnings; SDK config byte-identical.','warning_provenance':str(prior_log.relative_to(R))}
 (folder/'verification.json').write_text(json.dumps(result,indent=2)+'\n');print(board,folder.relative_to(R),[(a['bytes'],a['sha256']) for a in artifacts if a['path'].endswith('.bin')])
