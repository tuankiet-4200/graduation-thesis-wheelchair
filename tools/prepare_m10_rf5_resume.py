"""New VM-OFF session from retained deployed identities; no deployment API.
prepare/plan are offline. preflight invokes only the existing operator C0.
"""
from pathlib import Path
import argparse,json,shlex,subprocess,sys,os
import m10_rf5_deploy as d
import m10_rf5_operator as op
from prepare_m10_rf5_vmoff import prepare as assemble
R=d.R;OLD=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_01'
E=R/'docs/testing/evidence/M10_RF5/vmoff_resume_20261217_02';INVENTORY=E/'aborted_session_inventory.json'
SECOND=OLD.parent/'m10_rf5_vmoff_20261217_02'
SECOND_INVENTORY=R/'docs/testing/evidence/M10_RF5/vmoff_order_20261217_03/session02_inventory.json'
THIRD=OLD.parent/'m10_rf5_vmoff_20261217_03'
THIRD_INVENTORY=R/'docs/testing/evidence/M10_RF5/serial_rx_20261217_04/session03_inventory.json'
FOURTH=OLD.parent/'m10_rf5_vmoff_20261217_04'
FOURTH_INVENTORY=R/'docs/testing/evidence/M10_RF5/console_view_20261217_05/session04_inventory.json'
FIFTH=OLD.parent/'m10_rf5_vmoff_20261217_05'
FIFTH_INVENTORY=R/'docs/testing/evidence/M10_RF5/nm_powersave_20261217_06/session05_inventory.json'
SIXTH=OLD.parent/'m10_rf5_vmoff_20261217_06'
SIXTH_INVENTORY=R/'docs/testing/evidence/M10_RF5/remaining_20261218_07/session06_inventory.json'
ACCEPTANCE=R/'docs/testing/evidence/M10_RF5/remaining_20261218_07/independent_acceptance.json'
SERIAL_DIAGNOSTIC=OLD.parent/'serial_rx_20261218_07'
RECORDS={role:OLD.parent/root/role for role,root in [('hand','deploy_20261217_01'),('bridge','readback_bridge_fresh_rom_20261217_01'),('stm32','stm32_serial_resume_20261217_01')]}

def history():
 for root,index in [(OLD,INVENTORY),(SECOND,SECOND_INVENTORY),(THIRD,THIRD_INVENTORY),(FOURTH,FOURTH_INVENTORY),(FIFTH,FIFTH_INVENTORY),(SIXTH,SIXTH_INVENTORY)]:
  inventory=d.load(index)
  for name,v in inventory.items():
   file=R/name;d.need(file.is_file() and file.stat().st_size==v['bytes'] and d.sha(file)==v['sha256'],'Original aborted evidence changed: '+name)
  d.need({str(f.relative_to(R)) for f in root.rglob('*') if f.is_file()}==set(inventory),'Original aborted file set changed')

def identities():
 history();m=d.inputs();references=d.load(OLD/'preflight.json')['readback_references'];receipts=[]
 d.need(len(references)==7,'Need all7 retained readbacks')
 for role,root in RECORDS.items():
  record=d.load(root/'result.json');worker=d.load(root/'worker_exit.json')
  status='ALL_LIVE_BRIDGE_IDENTITY_PASS_APP_START_REQUESTED' if role=='bridge' else 'FLASH_VERIFY_FULL_READBACK_IDENTITY_PASS'
  d.need(record['status']==status and worker['actual_exit']==0,'Deployed identity not PASS: '+role)
  if role in d.MAC:d.need(record['MAC']==d.MAC[role],'Wrong deployed MAC')
  if role=='bridge':d.need(record['application_reset_completed'],'Bridge application reset not recorded')
  for name in ['result.json','worker_exit.json']:receipts.append(root/name)
  for image in m['images'][role]:
   file=Path(record['readbacks'][image['offset']]['path'])
   d.need(file.resolve().is_relative_to(root.resolve()) and file.stat().st_size==image['bytes'] and d.sha(file)==image['sha256'] and file.read_bytes()==(R/image['path']).read_bytes(),'Retained readback identity/provenance mismatch')
   matches=[v for v in references if v['name'].startswith(role+'/') and v['sha256']==image['sha256']]
   d.need(len(matches)==1 and Path(matches[0]['path']).resolve()==file.resolve(),'Prior C0 differs from actual identity')
   receipts.append(file)
 return references,receipts

def prepare(session,mock_only=False,serial_diagnostic=None,remaining_only=False,single_console=False,phase=None):
 refs,receipts=identities();p=assemble(session,d.M.parent/'candidate_manifest.json',mock_only=mock_only)
 provenance=dict(scope='Retained actual deployment records; offline hash/byte checks only; no fresh flash readback',records={k:str(v/'result.json') for k,v in RECORDS.items()},readbacks=refs,previous_session=str(OLD))
 d.save(p/'identity_provenance.json',provenance)
 pin=d.load(p/'pins.json');pin['require_p0']=True
 for file in [Path(__file__),INVENTORY,SECOND_INVENTORY,THIRD_INVENTORY,FOURTH_INVENTORY,FIFTH_INVENTORY,SIXTH_INVENTORY,p/'identity_provenance.json',*receipts]:pin['files'][str(file.resolve().relative_to(R))]=d.sha(file)
 if remaining_only:
  proof=d.load(ACCEPTANCE);d.need(all(proof['accepted_cases'].get(k)=='SCOPED_PASS' for k in ['forward_pending_pause','single_no_mode','double_no_mode','hold_no_mode']),'Required retained cases not accepted')
  pin.update(remaining_only=True,retained_case_manifest=str(ACCEPTANCE));pin['files'][str(ACCEPTANCE.relative_to(R))]=d.sha(ACCEPTANCE)
 if single_console:
  d.need(phase in ('triple','fault'),'Select one independent phase')
  pin.update(single_console=True,standalone_phase=phase)
  for name in ['tools/m10_rf5_console_init.py','tools/m10_rf5_serial_rx.py','tools/m10_rf5_simple.py']:pin['files'][name]=d.sha(R/name)
 if not mock_only and serial_diagnostic is None and not single_console:serial_diagnostic=SERIAL_DIAGNOSTIC
 if serial_diagnostic is not None:
  import m10_rf5_serial_rx as rx
  root=Path(serial_diagnostic).resolve();rp=rx.checks(root);d.need(rp['mock_only']==mock_only,'Cannot mix actual/mock diagnostic')
  pin['serial_diagnostic']=dict(path=str(root),pins_sha256=d.sha(root/'pins.json'))
  pin['files'][str((R/'tools/m10_rf5_serial_rx.py').relative_to(R))]=d.sha(R/'tools/m10_rf5_serial_rx.py')
 for file,action in [('terminal_c0_retained_preflight.sh','preflight'),('terminal_p0_offline_plan.sh','plan')]:
  argv=[d.PYTHON,'-B','-u',str(Path(__file__).resolve()),'--session',str(p),action]
  (p/file).write_text('#!/usr/bin/env bash\nset -euo pipefail\ncd '+shlex.quote(str(R))+'\nexec '+shlex.join(argv)+'\n')
 argv=[d.PYTHON,'-B',str(R/'tools/m10_rf5_console_view.py'),'--session',str(p),'--last','20']
 (p/'terminal_status.sh').write_text('#!/usr/bin/env bash\nset -euo pipefail\ncd '+shlex.quote(str(R))+'\nexec '+shlex.join(argv)+'\n')
 pin['scripts']={f.name:d.sha(f) for f in p.glob('*.sh')};d.save(p/'pins.json',pin);d.save(p/'script_hashes.json',pin['scripts']);return p

def checks(p):
 op.verify_local(op.Session(p,op.IO()));refs,_=identities();provenance=d.load(p/'identity_provenance.json')
 d.need(provenance['readbacks']==refs,'Provenance changed');return refs

def preflight(p):
 refs=checks(p);op.require_order(op.Session(p,op.IO()),'preflight');pins=d.load(p/'pins.json');byname={x['name']:x for x in refs}
 off=input('Type VM OFF (motor VM physically disconnected): ');d.need(off=='VM OFF','VM attestation missing')
 deployed=input('Type DEPLOYED RF5 (same three verified boards, no intervening reprogramming): ');d.need(deployed=='DEPLOYED RF5','Deployment attestation missing')
 home=input('Exact Home NetworkManager connection for cleanup (previous: FPT Telecom): ');d.need(home and home!='wheelchair-b-lite','Home connection required')
 answers=[off,*[byname[x['name']]['path'] for x in pins['identity_images']],deployed,home]
 env={**os.environ,**({'M10_MOCK_USE_REAL_C0_INPUT':'1'} if pins['mock_only'] else {})}
 q=subprocess.run(['bash',str(p/'terminal_c0_preflight.sh')],input='\n'.join(answers)+'\n',text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env)
 (p/'retained_preflight.log').write_text(q.stdout);d.save(p/'retained_preflight_exit.json',dict(utc=d.UTC(),actual_exit=q.returncode));print(q.stdout,end='');d.need(q.returncode==0,'C0 failed; preserve ABORT')

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--session',type=Path,required=True);parser.add_argument('--remaining-only',action='store_true');parser.add_argument('action',choices=['prepare','plan','preflight']);args=parser.parse_args();p=args.session.resolve()
 if args.action=='prepare':prepare(p,remaining_only=args.remaining_only);return
 try:
  if args.action=='plan':
   checks(p);d.save(p/'p0_plan.json',dict(utc=d.UTC(),pins_sha256=d.sha(p/'pins.json'),scope='OFFLINE ONLY'))
   print('P0 OFFLINE PASS. Next: C0 -> B -> A -> C1 -> C2 -> A fault -> C3 -> C4 -> C5. C2 must start within40s of A idle; read all steps now.')
  else:preflight(p)
 except op.PrerequisiteNotReady as exc:op.report_not_started(p,'preflight',exc);raise SystemExit(3)
 except BaseException as exc:op.latch(p,'C0/retained',type(exc).__name__+': '+str(exc));raise
if __name__=='__main__':main()
