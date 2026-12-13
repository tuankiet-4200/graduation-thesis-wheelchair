"""Isolated ESP-IDF builds, no serial/flash APIs. Both use changed common ICR component."""
from pathlib import Path
import subprocess,sys,json,hashlib,tempfile,shutil,datetime
R=Path(__file__).resolve().parents[7];O=Path(__file__).resolve().parent.parent
board=sys.argv[1];assert board in ['hand','bridge'];folder=Path(tempfile.mkdtemp(prefix=board+'_',dir=O))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
work=Path(tempfile.mkdtemp(prefix='icr_comm_policy_'+board+'_'))
for n in ['esp32_hand','esp32_bridge','esp32_components','common']:
 shutil.copytree(R/'firmware'/n,work/'firmware'/n,ignore=shutil.ignore_patterns('build','__pycache__','.git','sdkconfig.old'))
app=work/'firmware'/('esp32_'+board);out=work/'build';out.mkdir()
old=json.loads((R/'docs/testing/evidence/B1_ICR/FRESHNESS_INTENT/software_20261211_01/final_manifest.json').read_text());prior=json.loads((R/old['selected_builds'][board]).read_text());cfg=R/next(x['path'] for x in prior['artifacts'] if x['path'].endswith('/sdkconfig'))
shutil.copyfile(cfg,out/'sdkconfig')
v={'status':'IN PROGRESS','hardware_access':False,'board':board,'dependency_reason':'common/icr.c and icr.h used by actual Hand decoder and Bridge parser changed; own app/config/RF policy unchanged','source_sha256':{str(p.relative_to(work)):sha(p) for p in (work/'firmware').rglob('*') if p.is_file()},'input_config_sha256':sha(cfg),'commands':[]}
def save():(folder/'verification.json').write_text(json.dumps(v,indent=2)+'\n')
save()
def run(name,args):
 p=folder/(name+'.txt');at=datetime.datetime.now(datetime.timezone.utc).isoformat()
 with p.open('w') as f:c=subprocess.run(list(map(str,args)),cwd=R,stdout=f,stderr=subprocess.STDOUT)
 v['commands'].append({'argv':list(map(str,args)),'started_utc':at,'exit_code':c.returncode,'log':str(p.relative_to(R)),'sha256':sha(p)});save()
 if c.returncode:raise RuntimeError(name+' failed')
 return p
try:
 log=run('build',['bash','-c','source "$1/export.sh" >/dev/null && shift && exec "$@"','icr-policy-idf',Path.home()/'esp/esp-idf','idf.py','-C',app,'-B',out,'-DSDKCONFIG='+str(out/'sdkconfig'),'-DSDKCONFIG_DEFAULTS='+str(app/'sdkconfig.defaults')+';'+str(app/'sdkconfig.icr_b1'),'-DIDF_TARGET=esp32','build'])
 assert sha(out/'sdkconfig')==v['input_config_sha256'],'SDK config changed'
 elf=next(out.glob('*.elf'));v['warnings']=[x for x in log.read_text().splitlines() if 'warning:'in x or 'error:'in x]
 v['known_SDK_warnings']=[x for x in v['warnings'] if 'warning: config BTDM_CTRL_CONTROLLER_DEBUG_MODE_1' in x and 'visible if' in x]
 assert len(v['warnings'])==len(v['known_SDK_warnings']),v['warnings']
 v['warning_disposition']='Pre-existing ESP-IDF5.4.1 Bluetooth Kconfig visible-if warnings also present in accepted B1; no application compiler warning; config unchanged.'
 v['build_directory']=str(out);dest=folder/'artifacts';dest.mkdir();v['artifacts']=[]
 for f in [elf,elf.with_suffix('.bin'),elf.with_suffix('.map'),out/'sdkconfig',out/'config/sdkconfig.h',out/'flasher_args.json',out/'bootloader/bootloader.bin',out/'partition_table/partition-table.bin']:
  d=dest/str(f.relative_to(out)).replace('/','__');shutil.copyfile(f,d);v['artifacts'].append({'path':str(d.relative_to(R)),'bytes':d.stat().st_size,'sha256':sha(d)})
 assert all(sha(R/p)==h for p,h in v['source_sha256'].items())
 v['status']='PASS';save();print(board,folder.relative_to(R),'PASS',flush=True)
except BaseException as ex:v['status']='FAIL';v['error']=str(ex);save();raise
