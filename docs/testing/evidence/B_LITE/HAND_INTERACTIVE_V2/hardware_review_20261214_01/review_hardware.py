#!/usr/bin/env python3
"""Offline existing evidence review only. Never calls hardware CLI."""
from pathlib import Path
import hashlib,importlib.util,json,re
R=Path(__file__).resolve().parents[6];O=Path(__file__).resolve().parent;B=R/'docs/testing/evidence/B_LITE/hardware/hand_interactive_v2'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
records={str(p.relative_to(R)):{'bytes':p.stat().st_size,'sha256':sha(p)} for p in B.rglob('*') if p.is_file()}
assert not (O/'originals_before.json').exists(),'Preserve original inventory'
(O/'originals_before.json').write_text(json.dumps(records,indent=2)+'\n')
spec=importlib.util.spec_from_file_location('decoder',R/'tools/b2_hardware.py');hw=importlib.util.module_from_spec(spec);spec.loader.exec_module(hw)
manifest_path=R/'docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/software_20261214_01/final_manifest.json';manifest=json.loads(manifest_path.read_text());layout=manifest['profiles']['powered']['snapshot'];captures=[]
for p in sorted((B/'interactive_once').glob('*/manifest.json')):
 d=json.loads(p.read_text());rows=[json.loads(l) for l in (p.parent/'snapshots.jsonl').read_text().splitlines()];s=[x['snapshot'] for x in rows];decoded=[]
 for n,r in d['files'].items():assert (p.parent/n).stat().st_size==r['bytes'] and sha(p.parent/n)==r['sha256']
 for c in d['commands']:
  assert c['exit_code']==0 and sha(p.parent/c['log'])==c['sha256']
  if '-r32' in c['argv'] and int(c['argv'][c['argv'].index('-r32')+1],0)==layout['addresses']['g_b2_snapshot']:
   vals=hw.decode((p.parent/c['log']).read_text(),layout['addresses']['g_b2_snapshot'],layout['words'])
   decoded.append({n:(v if t=='uint32_t' or v<0x80000000 else v-0x100000000) for (t,n),v in zip(layout['fields'],vals)})
 assert decoded==s and len(s)==d['samples']
 assert sha(p.parent/'stm32_readback.bin')==d['firmware_identity']['sha256']=='858589ebef985d290510c9c7be19abeb829fe9381bac1c466689f1bde7ffdb0d'
 assert all(hw.safe_snapshot(x,'powered',layout['version']) is None for x in s)
 keys=('icr_state','icr_fault','command','authorized','output_inhibited','motion_state','motion_reason','starts','icr_starts','icr_stops','rx_bytes','sequence','uart_errors','parse_errors','overflows','feedback_valid','comm_hold','comm_soft','comm_resyncs','comm_hard','stby','ccr1','ccr2','monitor_reason','first_valid','first_origin','first_stage','first_monitor_reason','intent','session_lo','session_hi')
 stats={k:{'first':s[0][k],'last':s[-1][k],'min':min(x[k] for x in s),'max':max(x[k] for x in s)} for k in keys}
 events=[];prev=None
 for i,x in enumerate(s):
  key=(bool(x['sequence']),x['session_lo'],x['session_hi'],x['comm_soft'],x['comm_resyncs'])
  if key!=prev:events.append({'host_utc':rows[i]['host_utc'],**{k:x[k] for k in ('tick','sequence','session_lo','session_hi','icr_stops','comm_soft','comm_resyncs','comm_hold')}});prev=key
 captures.append({'path':str(p.relative_to(R)),'original_status':d['status'],'classification':'Unsuccessful powered rehearsal: operator observed no motion; interrupted capture status preserved; specific interruption timing not inferred','samples':len(s),'raw_CLI_commands_exit0':len(d['commands']),'all_raw_dumps_equal_saved_JSONL':True,'first_last_UTC':[rows[0]['host_utc'],rows[-1]['host_utc']],'host_span_seconds':rows[-1]['host_elapsed_s']-rows[0]['host_elapsed_s'],'STM_span_ms':s[-1]['tick']-s[0]['tick'],'stats':stats,'events':events,'all_sample_outputs_inhibited':True,'selected_mode_not_in_snapshot_schema':True,'no_motor_START_or_output_enabled':True})
flash=json.loads((B/'deploy_stm32/flash_lfx8sf5b/manifest.json').read_text());assert flash['status']=='FLASH/VERIFY/READBACK PASS' and flash['started_manifest_sha256']==sha(manifest_path)
console=(B/'console/hand_v2_ldprwtvx.log').read_text();assert 'outcome=10 selected=1 state=0 session=8f3fde2f57ce5e31' in console
hand= B/'deploy_hand/flash_hand_ds3q9lvy';commands=json.loads((hand/'hand_flash.json').read_text());assert commands[1]['exit_code']==0 and 'Hash of data verified' in (hand/'hand_1.txt').read_text()
image=R/next(a['path'] for a in manifest['esp_builds']['hand']['artifacts'] if a['path'].endswith('/wheelchair_hand_m4_2a.bin'));data=image.read_bytes();chunks=[]
for c in commands:
 if c['exit_code']==0 and 'read_flash' in c['argv']:
  i=c['argv'].index('read_flash');address=int(c['argv'][i+1],0);size=int(c['argv'][i+2]);p=Path(c['argv'][i+3])
  if address>=0x10000:
   assert p.read_bytes()==data[address-0x10000:address-0x10000+size];chunks.append({'address':hex(address),'bytes':size,'sha256':sha(p)})
result={'status':'V2 HARDWARE REHEARSAL FAIL ZERO AUTHORIZATION; UNIQUE ROOT CAUSE UNRESOLVED; NO SPECULATIVE FIRMWARE FIX','captures':captures,'STM32_deployment':'Exact36588-byte858589eb… full readback PASS','Hand_deployment':{'operator_reports_subsequent_MAC_flash_full_readback_PASS':True,'successful_receipt_not_located_in_supplied_tree':True,'saved_first_attempt_status':json.loads((hand/'result.json').read_text())['status'],'first_write_full_flash_digest_verified':True,'saved_MAC':'38:18:2b:2e:e9:d4','saved_successful_application_readback_prefix_bytes':sum(x['bytes'] for x in chunks),'prefix_chunks':chunks,'do_not_infer_wrong_image_or_failed_second_deployment':True},'mode_ack':'Central accepted HAND; missing MODE_RESULT is not primary cause','counter_semantics':'icr_stops counts icr_stop_local calls including received global STOP while already idle; repeated STOPs need not rotate an already retired idle session and do not mean motor sessions','diagnosis':'No effective released valid Neutral/initial Hand authorization established. Early zero sequence and repeated STOP point before motion/PI; later sequence progress shows intermittent admitted Hand command-header delivery. No flags/raw Hand readiness/STOP source are present to distinguish cause.','late_UART_warning':{'Bridge_tick':439389,'incident_tick':438907,'mode_ack_Bridge_tick':44500,'ordering':'Late in console; no new UART error/parse delta in stored rehearsal captures. Operator intentional power-down is plausible; not classified as spontaneous V2 regression or uniquely attributed.','UTC_estimate_from_single_mode_anchor':'~06:15:30.700UTC assuming equal rate; not an exact clock correlation or measured event timestamp'},'host_gap':'Previous V2 platform modeled valid/precalibrated inputs and direct healthy radio delivery; Bridge core was compiled with V2 too. It did not validate actual retained Bridge app/RF callbacks/Hand boot/calibration/transport readiness. New separate retained-codec/core mixed-flag5 cases PASS, which still does not prove physical radio behavior.','decision':'No firmware source change/target build. One bounded released-Neutral serial diagnostic using existing Hand telemetry; prioritize exact V1 pair rollback for16:00 if readiness unavailable.','no_hardware_access':True}
(O/'hardware_review.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS offline raw review',sum(x['samples'] for x in captures),'snapshots; no new firmware/target builds')
