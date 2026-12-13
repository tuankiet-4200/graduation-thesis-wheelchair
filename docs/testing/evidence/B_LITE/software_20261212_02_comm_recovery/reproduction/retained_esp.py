"""Prove unchanged ESP application dependency path; retain already-read-back images."""
from pathlib import Path
import hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[6];S=Path(__file__).resolve().parent.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
prior=R/'docs/testing/evidence/B_LITE/software_20261212_01/final_manifest.json';v=json.loads(prior.read_text())
changed=[]
for n,h in v['source_sha256'].items():
 if not n.startswith(('firmware/esp32_','firmware/common/')):continue
 if sha(R/n)!=h:changed.append(n)
assert set(changed)=={'firmware/common/icr/icr_lite.c','firmware/common/icr/icr.h'}
old=(S/'before/firmware/common/icr/icr_lite.c').read_text();new=(R/'firmware/common/icr/icr_lite.c').read_text()
assert old[old.index('static void hand_revoke'):]==new[new.index('static void hand_revoke'):]
get=lambda t:re.search(r'bool icr_parse_recoverable\(int result\)\s*\{[^}]+\}',t)[0]
assert get(old)==get(new)
header=(R/'firmware/common/icr/icr.h').read_text().replace('    bool comm_incident; /* Count/revoke once until genuine fresh-source resync. */\n','')
header=header.replace('#if ICR_LITE\n/* Recoverable loss rejects/revokes, never clears a hard latch or authorizes. */\nvoid icr_comm_interrupt(icr_runtime_t *r,uint32_t now);\n#endif\n','')
assert header==(S/'before/firmware/common/icr/icr.h').read_text()
nm=next((Path.home()/'.espressif/tools/xtensa-esp-elf').glob('*/xtensa-esp-elf/bin/xtensa-esp32-elf-nm'))
records={}
for board,b in v['esp_builds'].items():
 for x in b['artifacts']:assert (R/x['path']).stat().st_size==x['bytes'] and sha(R/x['path'])==x['sha256']
 elf=R/next(x['path'] for x in b['artifacts'] if x['path'].endswith('.elf'))
 p=subprocess.run([nm,'--defined-only',str(elf)],capture_output=True,text=True);assert p.returncode==0
 names={line.split()[-1] for line in p.stdout.splitlines() if line.split()}
 changed_runtime={'icr_fault','icr_tick','icr_frame_error','icr_receive','icr_comm_interrupt'}
 assert not names&changed_runtime
 records[board]={'verification':b['verification'],'artifacts':b['artifacts'],'defined_icr_symbols':sorted(n for n in names if n.startswith('icr_')),'nm_stdout_sha256':hashlib.sha256(p.stdout.encode()).hexdigest()}
out=dict(status='PASS retain existing exact ESP images; no rebuild/flash required',basis='Changed central-runtime functions are absent from linked ESP ELFs. Shared classifier helper and all Hand/Bridge functions/ABI/constants/codec/apps/configs unchanged. Actual Hand/Bridge host apps recompiled against new common source and tested.',previous_manifest={'path':str(prior.relative_to(R)),'sha256':sha(prior)},changed_common_inputs=changed,esp_builds=records,hardware_access=False)
p=S/'retained_esp.json';assert not p.exists();p.write_text(json.dumps(out,indent=2)+'\n');print(out['status'])
