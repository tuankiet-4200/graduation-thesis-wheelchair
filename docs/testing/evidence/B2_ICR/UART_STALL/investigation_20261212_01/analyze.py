#!/usr/bin/env python3
"""Offline only: validate recorded v3 evidence and compare exact v2/v3 inputs."""
from pathlib import Path
import difflib, hashlib, json, re, struct, sys
R=Path(__file__).resolve().parents[6]
O=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'tools'))
import b2_hardware as hw
sha=hw.sha
def read(p):return json.loads(p.read_text())
def check(p,rec):
 assert p.is_file() and p.stat().st_size==rec['bytes'] and sha(p)==rec['sha256'],str(p)
B=R/'docs/testing/evidence/B2_ICR'
v2=read(B/'MOTION_FAULT/software_20261212_01/final_manifest.json')
v3=read(B/'COMM_POLICY/software_20261212_01/final_manifest.json')
mh=sha(B/'COMM_POLICY/software_20261212_01/final_manifest.json')
for v in [v2,v3]:
 for rec in [*v['profiles'].values(),*v.get('esp_builds',{}).values()]:
  for f in rec['artifacts']:check(R/f['path'],f)
for f in v2['retained_esp'].values():check(R/f['path'],f)
old=read(R/v2['profiles']['vmoff']['verification'])['source_sha256']
new=read(R/v3['profiles']['vmoff']['verification'])['source_sha256']
names=['Core/Src/main.c','Core/Src/stm32f4xx_hal_msp.c','Core/Src/stm32f4xx_it.c','Core/Src/system_stm32f4xx.c','Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_uart.c','Drivers/STM32F4xx_HAL_Driver/Inc/stm32f4xx_hal_uart.h']
unchanged={n:old['firmware/stm32_controller/'+n]==new['firmware/stm32_controller/'+n]==sha(R/'firmware/stm32_controller'/n) for n in names}
assert all(unchanged.values())
adapter='firmware/stm32_controller/ICR/Src/icr_stm32.c'
pre=B/'COMM_POLICY/software_20261212_01/before'/adapter
assert sha(pre)==old[adapter] and sha(R/adapter)==new[adapter]
(O/'v2_v3_uart_adapter.diff').write_text(''.join(difflib.unified_diff(pre.read_text().splitlines(True),(R/adapter).read_text().splitlines(True),fromfile='known-working-v2',tofile='flashed-v3')))
flash=B/'hardware/comm_policy_retest'
stm=flash/'flash_7p9a8k1u/flash_qfdz19rl';sm=read(stm/'manifest.json')
assert sm['status']=='FLASH/VERIFY/READBACK PASS' and sm['started_manifest_sha256']==mh
for name,rec in sm['files'].items():check(stm/name,rec)
esp=flash/'flash_esp_yvv4layi';em=read(esp/'result.json');assert em['manifest_sha256']==mh and em['completed_esp']==['hand'] and em['status'].startswith('FAIL: ESP bridge')
for board in ['hand','bridge']:
 for cmd in read(esp/(board+'_flash.json')):assert sha(esp/cmd['log'])==cmd['sha256']
 files={Path(p['path']).name:p for p in v3['esp_builds'][board]['artifacts']}
 args=read(R/files['flasher_args.json']['path'])
 for offset,file in args['flash_files'].items():
  if board=='hand' or offset=='0x1000':check(esp/(board+'_'+offset+'_readback.bin'),files[file.replace('/','__')])
chunk=flash/'bridge_chunked_readback_slsal78g';cr=read(chunk/'result.json');assert cr['status']=='PASS' and cr['mac']=='38:3e:51:cb:11:dc'
parts=sorted(chunk.glob('app_chunk_*.bin'));joined=b''.join(p.read_bytes() for p in parts)
assert len(parts)==6 and joined==(chunk/'bridge_application_readback.bin').read_bytes()
assert hashlib.sha256(joined).hexdigest()==cr['application_sha256']==v3['associated_esp']['bridge']['sha256']
assert sha(chunk/'bridge_partition_readback.bin')==cr['partition_sha256']
assert (chunk/'bridge_partition_readback.bin').read_bytes()==(R/files['partition_table__partition-table.bin']['path']).read_bytes()
summaries={}
layout=v3['profiles']['vmoff']['snapshot'];address=layout['addresses']['g_b2_snapshot'];words=layout['words']
for name in ['baseline_44pv6hdz','baseline_rv8u7sy2']:
 outer=flash/name;c=next(outer.glob('capture_*'));m=read(c/'manifest.json');om=read(outer/'operator_manifest.json')
 assert m['started_manifest_sha256']==om['manifest_sha256']==mh
 for file,rec in m['files'].items():check(c/file,rec)
 for file,rec in om['files'].items():check(outer/file,rec)
 rows=[json.loads(x) for x in (c/'snapshots.jsonl').read_text().splitlines()]
 raw=[]
 for cmd in m['commands']:
  assert cmd['exit_code']==0 and sha(c/cmd['log'])==cmd['sha256']
  if '-r32' in cmd['argv'] and int(cmd['argv'][-2],16)==address:
   values=hw.decode((c/cmd['log']).read_text(),address,words)
   decoded={n:struct.unpack('<i' if typ=='int32_t' else '<I',struct.pack('<I',value))[0] for (typ,n),value in zip(layout['fields'],values)}
   raw.append(decoded)
 assert raw==[e['snapshot'] for e in rows] and len(rows)==m['samples']
 a,z=raw[0],raw[-1];elapsed=z['tick']-a['tick'];errors=z['uart_errors']-a['uart_errors']
 constant={k:a[k] for k in a if all(s[k]==a[k] for s in raw)}
 assert all(hw.safe_snapshot(s,'vmoff',0xB2000003) is None and not any(s[k] for k in ['authorized','drive_permit','starts','generation','pi_enabled_mask','duty_right','duty_left','stby','ccr1','ccr2']) for s in raw)
 assert all(raw[i]['uart_errors']>raw[i-1]['uart_errors'] and raw[i]['tick']>raw[i-1]['tick'] for i in range(1,len(raw)))
 summaries[name]={'samples':len(rows),'raw_commands':len(m['commands']),'first_tick':a['tick'],'last_tick':z['tick'],'elapsed_ms':elapsed,'uart_first':a['uart_errors'],'uart_last':z['uart_errors'],'uart_delta':errors,'uart_per_s':errors*1000/elapsed,'constant':constant,'readback_identity':m['firmware_identity'],'safe_all_samples':True,'no_usart_register_observations':not any('-r32' in cmd['argv'] and 0x40004400<=int(cmd['argv'][-2],16)<0x4000441c for cmd in m['commands'])}
 assert m['firmware_identity']==sm['firmware_identity']
# Derive offsets from this candidate's DWARF, not host enum/pointer sizes.
dwarf=(O/'candidate_dwarf.txt').read_text();members={}
for typ in ['__UART_HandleTypeDef','icr_stm32_status_t']:
 blocks=re.split(r'(?= <1><)',dwarf)
 for block in blocks:
  if 'DW_TAG_structure_type' not in block.split('\n',1)[0]:continue
  if not re.search(r'DW_AT_name\s*:[^\n]*\b'+re.escape(typ)+r'\s*\n',block):continue
  fields={}
  for member in block.split('DW_TAG_member')[1:]:
   n=re.search(r'DW_AT_name\s*:[^\n]*?\b(\w+)\s*\n',member);off=re.search(r'DW_AT_data_member_location:\s*(\d+)',member)
   if n and off:fields[n[1]]=int(off[1])
  members[typ]={'size':int(re.search(r'DW_AT_byte_size\s*:\s*(\d+)',block)[1]),'offsets':fields};break
assert members['__UART_HandleTypeDef']['size']==72 and members['__UART_HandleTypeDef']['offsets']['ErrorCode']==68
old_bridge=read(R/'docs/testing/evidence/B1_ICR/FRESHNESS_INTENT/software_20261211_01/bridge_zrem02f3/verification.json')
new_bridge=read(R/v3['esp_builds']['bridge']['verification'])
bridge_unchanged={k:old_bridge['source_before_build'][k]==new_bridge['source_sha256'][k]==sha(R/k) for k in ['firmware/esp32_bridge/main/app_icr.c','firmware/esp32_bridge/main/CMakeLists.txt','firmware/esp32_bridge/CMakeLists.txt']}
assert all(bridge_unchanged.values())
sdk=R/'docs/testing/evidence/B2_ICR/COMM_POLICY/software_20261212_01/recovery_01/bridge/artifacts/sdkconfig'
assert sha(sdk)==old_bridge['input_config_sha256']==v3['esp_builds']['bridge']['input_config_sha256']
result={'status':'OFFLINE VERIFICATION PASS','manifest_sha256':mh,'baseline':summaries,'uart_sources_unchanged_v2_v3':unchanged,'bridge_sources_unchanged_v2_v3':bridge_unchanged,'bridge_sdkconfig_sha256':sha(sdk),'uart_handle_candidate_dwarf':members,'image_identities':{'stm32':sm['firmware_identity'],'hand':v3['associated_esp']['hand'],'bridge':v3['associated_esp']['bridge']},'verdict':'Strong software hypothesis: persistent ORE/RXNE0 + abort/rearm without SR/DR clear. Conditional source mechanism only; hardware subtype and onset unobserved. Not proven v3 regression.','hardware_access':False}
(O/'verification.json').write_text(json.dumps(result,indent=2)+'\n')
for name,s in summaries.items():print(name,s['samples'],s['elapsed_ms'],'ms',s['uart_per_s'],'UART callbacks/s; raw/hash/readback/output PASS')
print('PASS exact v2/v3 source comparison, four flash/readback components, all raw frozen snapshots; USART subtype missing')
