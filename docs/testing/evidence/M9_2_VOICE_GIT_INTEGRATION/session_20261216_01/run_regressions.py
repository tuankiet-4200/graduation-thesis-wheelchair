"""Imported Python + retained host engines. Loopback/fake audio only; no builds/devices."""
from pathlib import Path
import datetime,hashlib,json,os,re,subprocess,sys,time
O=Path(__file__).resolve().parent;R=O.parents[4]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 permitted=sys.argv[1:]==['--network-permitted'];adapted=sys.argv[1:]==['--process-harness-v3'];assert not sys.argv[1:] or permitted or adapted
 suffix='_harness_v3' if adapted else '_loopback_permitted' if permitted else ''
 output=O/('regressions'+suffix)
 env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':str(R/'tools/voice'),'M92_VOICE_ROOT':str(R),'M92_HOST_SERVER':str(R/'tests/icr_lite/build/voice_host_server'),'M92_SESSION_FIXTURE_DIR':str(R/'docs/testing/evidence/B_LITE/M9_2_VOICE/laptop_20261214_01/host'),'M92_PROCESS_EVIDENCE':str(output/'process'),'ASAN_OPTIONS':'detect_leaks=0:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1'}
 (output/'process').mkdir(parents=True,exist_ok=False)
 deps=json.loads((O/'host_dependencies.json').read_text())
 for n,v in deps['files'].items():assert sha(R/n)==v['sha256'],n
 assert len(subprocess.check_output(['git','-C',str(R),'ls-tree','-r','--name-only','854c032c','--','tools/voice']).splitlines())==62
 py=[('voice_v3',[sys.executable,'-B','-m','unittest','discover','-s','tools/voice/tests','-v'],R,150),('python_C_compatibility',[sys.executable,'-B','-m','unittest','-v','test_voice_session','test_interactive_voice','test_voice_laptop'],R/'tests/icr_lite',60),('persistent_loopback',[sys.executable,'-B','-m','unittest','-v','test_voice_laptop_process'],R/'tests/icr_lite',60),('retained_tool_classification',[sys.executable,'-B',str(R/'docs/testing/evidence/B_LITE/M9_2_VOICE/powered_turns_closeout_20261216_01/test_host_classification.py')],R,15)]
 commands=list(py);rf=R/'docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01'
 groups=[('RF4_lease',['lease','lease_san'],[None]),('RF4_Hand',['hand_app','hand_app_san'],'normal callbacks pressure loss lost_stop challenge_loss duplicate reorder sample_before reset transition long'.split()),('RF4_Bridge',['bridge_app','bridge_app_san'],'normal callbacks rf_pressure loss lost_stop uart_loss uart_queue queued_rf stale_session replay release stop mode_voice mode_voice_held fault_recover'.split()),('RF4_Voice',['voice','voice_san'],'arm run results wrap loss uart replay future'.split())]
 for group,binaries,cases in groups:
  for binary in binaries:
   for case in cases:commands.append((group+'_'+binary+'_'+str(case),[str(rf/binary)]+([case] if case else []),R,15))
 for n in ['tests/protocol/build/test_protocol','tests/protocol/build/test_protocol_sanitize','tests/protocol/build/test_observation','tests/protocol/build/test_observation_sanitize','tests/voice_udp/build/test','tests/voice_udp/build/test_sanitize','tests/motion_monitor/build/test','tests/motion_monitor/build/sanitize','tests/motion_controller/build/test','tests/motion_controller/build/sanitize','tests/pi_speed/build/test','tests/pi_speed/build/sanitize','tests/icr_lite/build/backend','tests/icr_lite/build/backend_san']:
  commands.append((n.replace('/','_'),[str(R/n)],R,15))
 legacy=R/'docs/testing/evidence/B_LITE/M9_2_VOICE/laptop_20261214_01/host'
 for profile in (0,1):
  for case in 'arm run results wrap loss uart replay future'.split():commands.append((f'legacy_native_{profile}_{case}',[str(legacy/f'session_san_{profile}'),case],R,15))
 if permitted:commands=[py[0],py[2]] # Only the two sandbox-blocked loopback groups.
 if adapted:commands=[py[2]] # New required V3 logging arguments in the test harness only.
 results=[]
 for name,argv,cwd,limit in commands:
  begin=time.monotonic()
  try:
   r=subprocess.run(argv,cwd=cwd,env=env,capture_output=True,text=True,timeout=limit);out=r.stdout;err=r.stderr;code=r.returncode;timed_out=False
  except subprocess.TimeoutExpired as e:
   out=(e.stdout or b'').decode() if isinstance(e.stdout,bytes) else (e.stdout or '');err=(e.stderr or b'').decode() if isinstance(e.stderr,bytes) else (e.stderr or '');code=None;timed_out=True
  text=out+err;match=re.search(r'Ran (\d+) tests? in',text)
  item=dict(name=name,argv=argv,cwd=str(cwd),actual_exit=code,timed_out=timed_out,elapsed_s=time.monotonic()-begin,unittest_count=int(match[1]) if match else None,stdout=out,stderr=err)
  with (output/f'{name}.json').open('x') as f:json.dump(item,f,indent=2);f.write('\n')
  results.append({k:v for k,v in item.items() if k not in ('stdout','stderr')})
  print(name,code,'tests='+str(item['unittest_count']),flush=True)
 summary=dict(host_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scope='Imported Python; retained cached native host programs; fake PCM/ASR and loopback UDP; no recording/device endpoint/compiler/build/flash/reset',environment={k:env[k] for k in ('PYTHONPATH','M92_VOICE_ROOT','M92_HOST_SERVER','M92_SESSION_FIXTURE_DIR')},python_import_identity='All Python subprocesses point to this integration checkout, never sibling Voice worktree',results=results,all_pass=all(x['actual_exit']==0 and not x['timed_out'] for x in results),unittest_total=sum(x['unittest_count'] or 0 for x in results),native_executions=sum(x['unittest_count'] is None for x in results),legacy_C_provenance_limit=deps['limitations'])
 with (O/('regression_summary'+suffix+'.json')).open('x') as f:json.dump(summary,f,indent=2);f.write('\n')
 print(json.dumps({k:summary[k] for k in ('all_pass','unittest_total','native_executions')},indent=2))
 return 0 if summary['all_pass'] else 1
if __name__=='__main__':sys.exit(main())
