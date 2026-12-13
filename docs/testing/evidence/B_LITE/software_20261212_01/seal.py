"""Offline B-Lite candidate seal. Never builds, opens boards or replaces a manifest."""
from pathlib import Path
import datetime,hashlib,json,re,subprocess
S=Path(__file__).resolve().parent;R=S.parents[4]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return str(p.relative_to(R))
def rec(p):return dict(path=rel(p),bytes=p.stat().st_size,sha256=sha(p))
def read(p):return json.loads(p.read_text())
out=S/'final_manifest.json';assert not out.exists(),'Preserve existing manifest; use a new session'
builds={n:read(S/n/'verification.json') for n in ['vmoff','powered','hand','bridge']}
source={}
for name,v in builds.items():
 assert v['status']=='PASS' and v['parallelism']==1 and not v['hardware_access']
 for n,h in v['source_sha256'].items():
  assert sha(R/n)==h,n
  if n in source:assert source[n]==h,n
  source[n]=h
 for item in v['artifacts']:
  p=R/item['path'];assert p.stat().st_size==item['bytes'] and sha(p)==item['sha256']
 for command in v['commands']:
  assert command['exit_code']==0 and sha(R/command['log'])==command['sha256']
 if name in ['vmoff','powered']:
  log=(R/v['commands'][0]['log']).read_text();assert '-DICR_LITE=1' in log and 'icr_lite.o' in log
  assert ('-DB2_ALLOW_VM='+('0' if name=='vmoff' else '1')) in log
  cfg=S/'work'/name/'firmware/stm32_controller/.cproject';assert sha(cfg)==v['isolated_cproject_sha256']
 else:
  cfg=S/'work'/name/'build/sdkconfig';assert sha(cfg)==v['effective_config_sha256']
  compiled=read(S/'work'/name/'build/compile_commands.json')
  entries=[x for x in compiled if x['file'].endswith(('/icr.c','/icr_lite.c','/app_icr.c','/app_b_lite.c'))]
  assert len(entries)>=3 and all('-DICR_LITE=1' in x['command'] for x in entries)
  assert any(x['file'].endswith('/'+('app_icr.c' if name=='hand' else 'app_b_lite.c')) for x in entries)
tests=read(S/'tests/verification.json');assert tests['status']=='PASS'
for n,h in tests['source_sha256'].items():assert sha(R/n)==h
for c in tests['commands']:assert not c['exit_code'] and sha(R/c['log'])==c['sha256']
tool=read(S/'host/07_tooling.json');assert tool['status']=='PASS' and sha(R/tool['log'])==tool['sha256']
for n,h in tool['source_sha256'].items():assert sha(R/n)==h
ore=R/read(S/'srdr/selected.json')['verification'];assert read(ore)['status']=='PASS'
def repair(text):return text[text.index('static void repair(void)'):text.index('static void frame_error')]
adapter=Path('firmware/stm32_controller/ICR/Src/icr_stm32.c')
assert repair((R/adapter).read_text())==repair((S/'before'/adapter).read_text())
invocations=[json.loads(l) for l in (S/'job_invocations.jsonl').read_text().splitlines()]
assert invocations and all(x['argv'][0]=='-j1' for x in invocations)
profiles={n:{'verification':rel(S/n/'verification.json'),'profile':v['profile'],'artifacts':v['artifacts'],'snapshot':v['snapshot'],'ICR_LITE':1,'B2_ALLOW_VM':int(n=='powered'),'isolated_cproject_sha256':v['isolated_cproject_sha256']} for n,v in builds.items() if n in ['vmoff','powered']}
esp={n:{'verification':rel(S/n/'verification.json'),'artifacts':v['artifacts'],'effective_config_sha256':v['effective_config_sha256'],'input_accepted_config_sha256':v['input_config_sha256'],'config_delta':'CONFIG_ICR_LITE=y only; all previously enabled/disabled SDK values checked','ICR_LITE':1,'warnings':v['warnings']} for n,v in builds.items() if n in ['hand','bridge']}
previous=R/'docs/testing/evidence/B2_ICR/ORE_RECOVERY/software_20261212_01/final_manifest.json'
v=dict(status='IMPLEMENTED / HOST-TESTED / TARGET-BUILT; NOT FLASHED / NOT HARDWARE-VERIFIED',classification={'Implemented':True,'Host-tested':True,'Target-built':True,'Hardware-verified':False},created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),branch=subprocess.check_output(['git','branch','--show-current'],cwd=R).decode().strip(),head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip(),hardware_access=False,wire_version=3,raw_bytes=46,uart_frame_max_bytes=49,snapshot_schema='0xB2000003 /88 words /352 bytes; unchanged',profiles=profiles,esp_builds=esp,previous_manifest=rec(previous),tests=rec(S/'tests/verification.json'),tooling_tests=rec(S/'host/07_tooling.json'),ore_model=rec(ore),source_sha256=source,build_tools={'STM32':'CubeIDE2.2.0 bundled ARM GNU, STM32F407VETx/HAL','ESP32':'ESP-IDF5.4.1 ESP32 target','parallelism':1,'invocation_log':rec(S/'job_invocations.jsonl')},safety={'source_period_ms':20,'status_period_ms':40,'source_sample_ms':40,'queue_ms':20,'partial_frame_ms':10,'beacon_admission_ms':120,'beacon_expiry_ms':160,'receive_expiry_ms':200,'rf_callback_ms':50,'startup_protection_ms':440,'pi_kp':4,'pi_ki':10,'duty_cap_permille':200,'pins_clocks_encoder_mapping_unchanged':True,'ore_repair_identical_to_pre_task':True},runbook='docs/testing/B_LITE_HARDWARE_RUNBOOK.md',limitations=['Original physical UART/RF cause unresolved; stop hardware phase if RX is absent','No new hardware runtime acceptance; old PASS scope does not transfer','Full B2/powered/active reset safety acceptance pending','MOTOR-STARTUP-01 OPEN','Voice/obstacle integration deferred, existing source preserved'])
assert v['branch']=='develop'
with out.open('x') as f:json.dump(v,f,indent=2);f.write('\n')
print(rel(out),sha(out))
for n,b in builds.items():
 image=next(x for x in b['artifacts'] if x['path'].endswith('.bin'));print(n,image['bytes'],image['sha256'])
