"""Offline hardware-evidence closeout; never opens serial/USB or changes devices."""
from pathlib import Path
import hashlib,json,datetime,subprocess,re
R=Path(__file__).resolve().parents[7];E=Path(__file__).resolve().parent.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m_path=R/'docs/testing/evidence/B1_ICR/software/final_manifest_v2.json';m=json.loads(m_path.read_text());prep=json.loads((E/'preparation.json').read_text());assert sha(m_path)==prep['manifest_sha256']
for n,h in m['source_sha256'].items():assert sha(R/n)==h,n
artifacts=0
for attempt in m['attempts']:
 p=R/attempt['record'];assert sha(p)==attempt['sha256'];v=json.loads(p.read_text())
 for a in v.get('artifacts',[]):assert sha(R/a['path'])==a['sha256'];artifacts+=1
readback=json.loads((E/'stm32_readback_verification.json').read_text());assert sha(E/'raw/stm32_icr_readback.bin')==readback['sha256']
flash={}
for b in ('hand','bridge','stm32'):
 v=json.loads((E/f'logs/flash_{b}.command.json').read_text());assert v['exit_code']==0 and sha(R/v['log'])==v['sha256'];flash[b]={'record':f'logs/flash_{b}.command.json','exit_code':v['exit_code'],'artifacts':m['records'][b]['artifacts'],'verification':'STM32 verified download and byte-identical BIN readback' if b=='stm32' else 'esptool write data hash verification; boot ELF SHA prefix matches selected artifact; no full flash readback'}
samples=[]
for p in sorted((E/'raw').glob('*.json')):
 v=json.loads(p.read_text())
 if 'second' in v:
  assert v['exit_code']==0 and v['output_invariant_observed'];assert sha(p.with_suffix('.txt'))==v['raw_sha256'];samples.append((p,v))
last=json.loads((E/'raw/fault_closeout_final.json').read_text());baseline=json.loads((E/'stable_baseline.json').read_text());k0=json.loads((E/'operator_k0_correction.json').read_text());assert k0['physical_press_count_confirmed']==2
assert last['second']['runtime']['starts']==0 and last['second']['runtime']['command']==0 and last['second']['runtime']['authorized']==0
assert last['second']['last_packet']['type']==5 and last['second']['last_packet']['source']==2
for name in ('hand','bridge'):
 v=json.loads((E/f'raw/{name}_console.meta.json').read_text());assert 'ended_utc' in v and sha(E/f'raw/{name}_console.raw')==v['sha256']
state={'verdict':'FAIL — B1 hardware acceptance blocked before Hand functional trials','mode':'HARDWARE-ONLY, VM physically disconnected by operator confirmation','closed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'physical_operator_k0_presses':2,'successful_recoveries':last['second']['recoveries'],'k0_correction_record':'operator_k0_correction.json','snapshot_count':len(samples),'all_snapshot_output_invariants_pass':True,'max_observed_slice':max(v['second']['max_slice'] for p,v in samples),'baseline':baseline['delta'],'mean_accepted_command_interval_firmware_ms':baseline['delta']['tick']/baseline['delta']['accepted'],'fault_final':last['second'],'final_hardware_register_observation':last['hardware'],'last_validated_frame':'LINK_FAULT type5 source BRIDGE2; origin inside Bridge not observable in this firmware','root_cause':'NOT CONFIRMED; two K0 presses are a protocol deviation, not an established cause of later LINK_FAULT','flash':flash,'no_firmware_source_changes':True,'no_rebuild':True,'b1_attempt_artifacts_verified':artifacts,'no_extra_k0_or_reset_after_failure':True,'functional_instructions_sent':False,'not_run':['Hand fresh press and four directions','Physical release/Neutral STOP','Hand communication loss timeout','Held-at-boot/reconnect','Independent Hand/Bridge/STM32 resets','Previous-session replay hardware test','Duplicate/out-of-order/corrupt hardware injection'],'next_step':'Operator/ChatGPT review this LINK_FAULT evidence before any separate correction task; no B2','git':{'branch':subprocess.check_output(['git','branch','--show-current'],cwd=R,text=True).strip(),'head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),'index_empty':not bool(subprocess.check_output(['git','diff','--cached','--name-only'],cwd=R))}}
assert state['git']['branch']=='develop' and state['git']['index_empty'];(E/'verification.json').write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'verdict':state['verdict'],'snapshots':len(samples),'firmware_artifacts_preserved':artifacts,'K0_physical':2,'K0_recovery':last['second']['recoveries'],'git':state['git']},indent=2))
