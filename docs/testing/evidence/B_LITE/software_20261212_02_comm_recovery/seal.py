"""Offline policy-candidate manifest. New paths only; no hardware/build actions."""
from pathlib import Path
import hashlib,json,datetime,subprocess
S=Path(__file__).resolve().parent;R=S.parents[4];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def rec(p):return {'path':str(p.relative_to(R)),'bytes':p.stat().st_size,'sha256':sha(p)}
out=S/'final_manifest.json';assert not out.exists()
old=R/'docs/testing/evidence/B_LITE/software_20261212_01/final_manifest.json';previous=json.loads(old.read_text());retained=json.loads((S/'retained_esp.json').read_text())
assert retained['status'].startswith('PASS')
profiles={};sources={}
for name in ['vmoff','powered']:
 p=S/name/'verification.json';v=json.loads(p.read_text());assert v['status']=='PASS' and v['parallelism']==1 and not v['warnings']
 for n,h in v['source_sha256'].items():assert sha(R/n)==h;sources[n]=h
 for a in v['artifacts']:assert sha(R/a['path'])==a['sha256'] and (R/a['path']).stat().st_size==a['bytes']
 for c in v['commands']:assert not c['exit_code'] and sha(R/c['log'])==c['sha256']
 assert v['snapshot']['version']==0xB2000003 and v['snapshot']['words']==88
 profiles[name]={'verification':str(p.relative_to(R)),'profile':v['profile'],'snapshot':v['snapshot'],'artifacts':v['artifacts'],'ICR_LITE':1,'B2_ALLOW_VM':int(name=='powered'),'isolated_cproject_sha256':v['isolated_cproject_sha256']}
t=S/'tests/verification.json';tests=json.loads(t.read_text());assert tests['status']=='PASS'
for n,h in tests['source_sha256'].items():assert sha(R/n)==h
for c in tests['commands']:
 assert c['exit_code'] is not None
 if not c['exit_code']:assert sha(R/c['log'])==c['sha256']
tool=S/'host/tooling_02.json';assert json.loads(tool.read_text())['status']=='PASS'
for n,h in json.loads(tool.read_text())['source_sha256'].items():assert sha(R/n)==h
ore=R/json.loads((S/'srdr/selected.json').read_text())['verification'];assert json.loads(ore.read_text())['status']=='PASS'
hardware=S/'hardware_verification.json';assert json.loads(hardware.read_text())['status'].startswith('PASS offline')
esp=previous['esp_builds']
for board,b in esp.items():
 for x in b['artifacts']:assert sha(R/x['path'])==x['sha256']
v={'status':'IMPLEMENTED / HOST-TESTED / STM32 TARGET-BUILT; ESP RETAINED; NEW POLICY NOT FLASHED / NOT HARDWARE-VERIFIED','classification':{'Implemented':True,'Host-tested':True,'Target-built':True,'Hardware-verified':False},'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'branch':subprocess.check_output(['git','branch','--show-current'],cwd=R).decode().strip(),'head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip(),'hardware_access':False,'wire_version':3,'communication_policy':'B-Lite automatic fresh-source resynchronization; communication recovery never restores movement authority','snapshot_schema':'0xB2000003 /88 words /352 bytes; unchanged','profiles':profiles,'esp_builds':esp,'esp_disposition':'Retained exact already-full-readback-verified Hand/Bridge; changed central functions absent from ESP application ELF dependencies','retained_esp_proof':rec(S/'retained_esp.json'),'previous_manifest':rec(old),'existing_flash_evidence':'docs/testing/evidence/B_LITE/hardware/flash_xd5hjzyn/','hardware_evidence_verification':rec(hardware),'tests':rec(t),'tooling_tests':rec(tool),'ore_model':rec(ore),'source_sha256':sources,'safety':{**previous['safety'],'ore_repair_identical_to_pre_task':False,'ore_sr_dr_order_preserved':True,'recoverable_uart':'Known PE/NE/FE/ORE only after successful abort/SRDR/discard/rearm; one failed repair hard-latches and stops retrying','hard_faults':'Capacity, schema/version/internal, unknown/DMA/driver failures, abort/rearm failures, LINK_FAULT, motor/PI/encoder/monitor remain latched','timeouts':'Deadlines unchanged; expiry inhibits/revokes and requires fresh proof, released VALID Neutral/new press; no K0 solely for communication interruption'},'runbook':'docs/testing/B_LITE_COMM_RECOVERY_RETEST_RUNBOOK.md','remaining_blockers':['New policy hardware acceptance pending','Earlier TRANSPORT2 exact origin remains unrecorded','No claim of physical communication fault repair','Full B2/active safety/powered acceptance incomplete','MOTOR-STARTUP-01 OPEN']}
assert v['branch']=='develop'
with out.open('x') as f:json.dump(v,f,indent=2);f.write('\n')
print(str(out.relative_to(R)),sha(out))
for name,b in profiles.items():print(name,next(a for a in b['artifacts'] if a['path'].endswith('.bin')))
