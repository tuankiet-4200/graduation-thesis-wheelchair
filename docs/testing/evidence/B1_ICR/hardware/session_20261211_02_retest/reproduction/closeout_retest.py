"""Offline retest closeout; no serial, USB or target access."""
from pathlib import Path
import json,hashlib,subprocess,datetime
R=Path(__file__).resolve().parents[7];E=Path(__file__).resolve().parent.parent;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=json.loads((E/'preparation.json').read_text());m=json.loads((R/p['manifest']).read_text());assert sha(R/p['manifest'])==p['manifest_sha256']
assert all(sha(R/n)==h for n,h in m['source_after'].items())
for rec in p['records'].values():
 for a in rec['artifacts']:assert sha(R/a['path'])==a['sha256']
readback=json.loads((E/'stm32_retained_identity.json').read_text());assert readback['bytes']==9824 and readback['reset'] is False and readback['flashed'] is False and sha(E/'raw/stm32_identity_readback.bin')==readback['sha256']
flash={}
for b in ('hand','bridge'):
 rec=json.loads((E/f'logs/flash_{b}.command.json').read_text());assert rec['exit_code']==0 and sha(R/rec['log'])==rec['sha256']
 text=(R/rec['log']).read_text();assert text.count('Hash of data verified.')==3
 meta=json.loads((E/f'raw/{b}_console.meta.json').read_text());assert 'ended_utc' in meta and sha(E/f'raw/{b}_console.raw')==meta['sha256']
 elf=next(a for a in p['records'][b]['artifacts'] if a['path'].endswith('.elf'));console=(E/f'raw/{b}_console.txt').read_text(errors='replace');assert elf['sha256'][:9] in console
 flash[b]={'exit_code':0,'write_hash_checks':3,'boot_elf_prefix_verified':elf['sha256'][:9],'app_bin':next(a for a in p['records'][b]['artifacts'] if a['path'].endswith('.bin') and 'bootloader' not in a['path'] and 'partition' not in a['path'])}
samples={}
for f in (E/'raw').glob('*.json'):
 v=json.loads(f.read_text())
 if 'second' in v:
  assert v['exit_code']==0 and v['output_invariant_observed'] and sha(f.with_suffix('.txt'))==v['raw_sha256'];samples[f.stem]=v
assert len(samples)==4
pre=samples['stm32_retained_preflash']['second'];boot=samples['corrected_boot_consoles_01']['second'];last=samples['corrected_fault_final']['second']
assert last['runtime']['starts']==0 and last['runtime']['stops']==0 and last['recoveries']==pre['recoveries']==1
assert last['last_packet']['type']==5 and last['last_packet']['source']==2
assert last['last_packet']['bridge']==int('3591fa6c2fd23da4',16)
ff=json.loads((E/'first_fault_extract.json').read_text());assert ff['fault']['reason']==9 and ff['timeout']['ticket']==26 and ff['timeout']['last_callback_ticket']==25 and ff['timeout']['waiting']==1 and ff['timeout']['queue_depth']==0 and ff['elapsed_from_start_ms']==50
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=R)
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();branch=subprocess.check_output(['git','branch','--show-current'],cwd=R,text=True).strip();assert head==p['head'] and branch=='develop'
# Current PROJECT_STATUS is an intentional live update; original copy matches software closeout seal.
software=R/'docs/testing/evidence/B1_ICR/LINK_FAULT_RESOLUTION/software_20261211_01';seal=json.loads((software/'closeout_integrity.json').read_text());assert sha(E/'documents/PROJECT_STATUS_before_retest.md')==seal['documents']['PROJECT_STATUS.md']
assert all(sha(R/n)==a['sha256'] for n,a in seal['files'].items())
verify={'verdict':'FAIL / BLOCKED before B1 functional acceptance','closed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'mode':'HARDWARE-ONLY, operator VM-OFF confirmed','flash':flash,'retained_STM32':readback,'STM32_reset_or_flash':False,'source_inputs_unchanged':len(m['source_after']),'corrected_software_evidence_files_unchanged':len(seal['files']),'first_fault':ff,'confirmed_fault_condition':'RF TX26 callback was not present/published by unchanged50ms deadline; FIFO0, waiting1, previous callback25. Different from timely49ms callback queued before owner50ms. Underlying missing/late callback cause unknown.','original_hardware_cause_still_unconfirmed':True,'snapshot_count':len(samples),'all_observed_outputs_inhibited':True,'runtime_two_read_agreement_samples':sum(v['runtime_two_reads_equal'] for v in samples.values()),'initial_controller':pre,'after_captured_console_boot':boot,'final_controller':last,'final_hardware':samples['corrected_fault_final']['hardware'],'preparation_counter_delta':{n:boot[n]-pre[n] for n in ('tick','rx_bytes','uart_errors','parse_errors','overflows','recoveries')},'post_captured_boot_delta':{n:last[n]-boot[n] for n in ('tick','rx_bytes','uart_errors','parse_errors','overflows','recoveries')},'baseline_pass':False,'hand_calibration_observed':True,'new_K0_actions':0,'functional_instructions_sent':False,'not_run':['four gesture directions','Hand fresh press','release/Neutral STOP','Hand loss timeout','held-at-boot','reconnect/fresh action','independent Hand/Bridge/STM32 reset safety','new local recovery'],'no_source_edit_rebuild_candidate':True,'git':{'branch':branch,'head':head,'index_empty':True,'stage_commit_push':False},'next_single_step':'Separate SOFTWARE-ONLY investigation of RF TX26 callback deadline/reason9 using frozen retest evidence; no B2'}
(E/'verification.json').write_text(json.dumps(verify,ensure_ascii=False,indent=2)+'\n')
(E/'git_status_after.txt').write_text(subprocess.check_output(['git','status','--short','--branch'],cwd=R,text=True));subprocess.run(['git','diff','--check'],cwd=R,check=True)
print(json.dumps({'verdict':verify['verdict'],'corrected_ESP_flashes_verified':2,'STM32_retained_no_reset':True,'first_fault_reason':9,'TX_ticket':26,'deadline_ms':50,'new_K0':0,'snapshots':len(samples),'source_unchanged':len(m['source_after']),'git':verify['git']},indent=2))
