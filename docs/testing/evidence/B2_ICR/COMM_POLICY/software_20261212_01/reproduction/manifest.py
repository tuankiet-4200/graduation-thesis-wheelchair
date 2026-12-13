"""Assemble new explicit candidate identities; no device operations."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[7];O=Path(__file__).resolve().parent.parent
profiles={};esp={}
for p in O.glob('*/verification.json'):
 v=json.loads(p.read_text())
 if v.get('status')!='PASS':continue
 if v.get('profile') in ['ICR_Motion_VMOff','ICR_Motion_Powered']:
  key='vmoff' if v['profile'].endswith('VMOff') else 'powered';profiles[key]={'verification':str(p.relative_to(R)),'profile':v['profile'],'artifacts':v['artifacts'],'snapshot':v['snapshot'],'build_configuration_sha256':v['source_sha256']['firmware/stm32_controller/.cproject'],'warnings':v['warnings']}
 if v.get('board') and '_selected_' in p.parent.name:esp[v['board']]={'verification':str(p.relative_to(R)),'artifacts':v['artifacts'],'input_config_sha256':v['input_config_sha256'],'warning_disposition':v['warning_disposition']}
assert set(profiles)=={'vmoff','powered'} and set(esp)=={'hand','bridge'}
associated={b:next(x for x in v['artifacts'] if x['path'].endswith('.bin') and 'bootloader'not in x['path'] and 'partition'not in x['path']) for b,v in esp.items()}
v={'status':'IMPLEMENTED / HOST-TESTED / TARGET-BUILT; NOT FLASHED / NOT HARDWARE VERIFIED','hardware_access':False,'profiles':profiles,'esp_builds':esp,'associated_esp':associated,'scope':'Policy C at STM32 UART; shared parser classification changes require ESP rebuild; RF and Bridge hard-fault policy unchanged','snapshot_version':0xB2000003,'snapshot_words':88,'wire_format_version':2,'timing_ms':{'partial':10,'queue':20,'sample':40,'publication':20,'STATUS':40,'beacon_admission':120,'beacon_expiry':160,'receive':200,'startup':440},'recovery':'Soft incidents never clear existing latches. Retained original deadlines across session changes; release/VALID Neutral/new press required.','physical_error_cause_fixed':False,'hardware_acceptance':False,'powered_validation':'BLOCKED','MOTOR-STARTUP-01':'OPEN','tests':{'existing':'docs/testing/evidence/B2_ICR/COMM_POLICY/software_20261212_01/host_rpyhmf7k/verification.json','policy_and_fault':'docs/testing/evidence/B2_ICR/COMM_POLICY/software_20261212_01/extra_tests.json'}}
(O/'working_manifest.json').write_text(json.dumps(v,indent=2)+'\n')
for name,rec in [(k,next(x for x in v['profiles'][k]['artifacts'] if x['path'].endswith('.bin'))) for k in profiles]+list(associated.items()):print(name,rec['bytes'],rec['sha256'])
