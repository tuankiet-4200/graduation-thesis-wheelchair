#!/usr/bin/env python3
"""Bounded operator-only VM-OFF diagnostics. Codex uses --verify-local/tests only.
--capture: HOTPLUG reads + existing frozen-snapshot request word only; NO reset,
flash, halt, motion or fault-clear command. Optional sigrok is input-only capture.
"""
from pathlib import Path
import argparse,datetime,hashlib,json,re,struct,subprocess,time,sys
import b2_hardware as base
ROOT=Path(__file__).resolve().parents[1]
MANIFEST=ROOT/'docs/testing/evidence/B2_ICR/MOTION_FAULT/software_20261212_01/final_manifest.json'
PREP=ROOT/'docs/testing/evidence/B2_ICR/COMM_DIAG/preparation_20261212_01'
EXPECTED='b7b106c03fe62e54371dd1c10a3bca8d1cd222d7d6b8488ee81e81adc9802639'
LAYOUT_HASH='7f11688ea9bfb8fd732baccf98a303ea55cb801d34a3ede50a16fd029d3a7de3'
DURATION=90
sha=base.sha

def load_local():
 if sha(MANIFEST)!=EXPECTED:raise ValueError('Corrected manifest mismatch')
 v=json.loads(MANIFEST.read_text());layout=json.loads((PREP/'layout.json').read_text())
 if sha(PREP/'layout.json')!=LAYOUT_HASH:raise ValueError('ELF-derived layout mismatch')
 for p in v['profiles'].values():
  for a in p['artifacts']:
   if (ROOT/a['path']).stat().st_size!=a['bytes'] or sha(ROOT/a['path'])!=a['sha256']:raise ValueError('Artifact mismatch: '+a['path'])
 for a in v['retained_esp'].values():
  if sha(ROOT/a['path'])!=a['sha256']:raise ValueError('Retained ESP artifact mismatch')
 elf=next(a for a in v['profiles']['vmoff']['artifacts'] if a['path'].endswith('.elf'))
 if layout['elf_sha256']!=elf['sha256'] or layout['manifest_sha256']!=EXPECTED:raise ValueError('Wrong ELF layout identity')
 return v['profiles']['vmoff'],layout

def unpack_live(words,layout):
 data=struct.pack('<'+'I'*len(words),*words);out={}
 if len(data)!=layout['size']:raise ValueError('Live block length mismatch')
 for name,f in layout['fields'].items():
  if f['size'] not in [1,2,4,8] or f['offset']+f['size']>len(data):raise ValueError('Bad field layout')
  out[name]=int.from_bytes(data[f['offset']:f['offset']+f['size']],'little')
 return out

def first(s):return {k:v for k,v in s.items() if k.startswith('first_')}

def transition(previous,event):
 s=event['snapshot'];why=base.safe_snapshot(s,'vmoff',0xB2000002)
 if why:return 'SAFETY: '+why
 if s['authorized'] or s['starts']!=previous['snapshot']['starts']:return 'Unexpected START/authority during idle campaign'
 if first(s)!=first(previous['snapshot']):return 'Original first_* changed; possible MCU reset/new downstream event'
 for k in ['uart_errors','parse_errors','overflows']:
  if s[k]!=previous['snapshot'][k]:return 'New '+k
 if s['icr_fault'] and s['icr_fault']!=previous['snapshot']['icr_fault']:return 'New ICR fault '+str(s['icr_fault'])
 if s['tick']<=previous['snapshot']['tick']:return 'Target tick discontinuity; possible reset'
 return None

def summarize(rows,status):
 result={'status':status,'samples':len(rows),'root_cause':'UNRESOLVED unless independently corroborated','hardware_acceptance':False}
 if not rows:return result
 a,b=rows[0]['snapshot'],rows[-1]['snapshot']
 result['original_first_record']=first(a)
 result['first_record_preserved']=all(first(x['snapshot'])==first(a) for x in rows)
 result['delta']={k:b[k]-a[k] for k in ['tick','rx_bytes','uart_errors','parse_errors','overflows','recoveries','starts','generation']}
 result['final']={k:b[k] for k in ['tick','icr_fault','faults','session_hi','session_lo','sequence','authorized','drive_permit','pi_enabled_mask','duty_right','duty_left','stby','ccr1','ccr2']}
 result['new_events']=[{'index':i,'reason':transition(rows[i-1],e),'snapshot':e['snapshot'],'live':e['live'],'parser':e['parser']} for i,e in enumerate(rows) if i and transition(rows[i-1],e)]
 result['policy_events']=[{'index':i,'session_lo':e['snapshot']['session_lo'],'icr_stops':e['snapshot']['icr_stops']} for i,e in enumerate(rows) if i and (e['snapshot']['icr_stops']!=rows[i-1]['snapshot']['icr_stops'])]
 span=longest=0.0
 for previous,current in zip(rows,rows[1:]):
  p,c=previous['snapshot'],current['snapshot']
  if p['icr_state']==c['icr_state']==1 and not p['icr_fault'] and not c['icr_fault'] and (p['session_hi'],p['session_lo'])==(c['session_hi'],c['session_lo']):span+=(c['tick']-p['tick'])/1000;longest=max(longest,span)
  else:span=0.0
 result['READY_observed_seconds']=longest
 result['availability_window_observed']=status.startswith('BOUNDED WINDOW COMPLETE') and not result['new_events'] and result['READY_observed_seconds']>=30 and result['delta']['rx_bytes']>0
 result['limitations']=['Frozen v2 output checks are coherent; added status/parser blocks are LIVE, not atomic event records.','Live freshness ages are context only; post-fault reception may overwrite the timestamp that expired.','Do not equate increasing RX with fresh admitted source proof or infer a unique RF cause.','No detailed UART error subtype or persistent first communication reason in this firmware.','SWD access and attached probes may perturb timing/loading; no no-observer control is claimed.']
 return result

def validate_operation(args,profile,layout,out):
 op=args[0]
 if op=='-u':
  image=next(x for x in profile['artifacts'] if x['path'].endswith('.bin'))
  ok=len(args)==4 and int(args[1],16)==0x08000000 and int(args[2])==image['bytes'] and Path(args[3])==out/'stm32_readback.bin'
 elif op=='-w32':
  ok=len(args)==3 and int(args[1],16)==profile['snapshot']['addresses']['g_b2_snapshot_request'] and 0<int(args[2],16)<=0xffffffff
 elif op=='-r32':
  allowed={(profile['snapshot']['addresses']['g_b2_snapshot_request'],4),(profile['snapshot']['addresses']['g_b2_snapshot'],312),*( (layout[n]['address'],layout[n]['size']) for n in ['g_icr_stm32','parser'])}
  ok=len(args)==3 and (int(args[1],16),int(args[2])) in allowed
 else:ok=False
 if not ok:raise ValueError('Forbidden device operation/address/size')

class Capture:
 def __init__(self,out,serial,deadline,profile,layout):self.profile=profile;self.layout=layout;self.out=out;self.serial=serial;self.deadline=deadline;self.commands=[];self.cli=next(Path('/opt/st/stm32cubeide_2.2.0/plugins').glob('com.st.stm32cube.ide.mcu.externaltools.cubeprogrammer.*/tools/bin/STM32_Programmer_CLI'))
 def run(self,args):
  # No caller may expand the command surface beyond diagnostic access.
  validate_operation(args,self.profile,self.layout,self.out)
  remaining=self.deadline-time.monotonic()
  if remaining<=0:raise TimeoutError('Capture wall deadline')
  argv=[str(self.cli),'-c','port=SWD','sn='+self.serial,'mode=HOTPLUG','freq=4000',*map(str,args)]
  pth=self.out/f'cli_{len(self.commands):04d}.txt';start=time.monotonic();event={'argv':argv,'at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
  try:
   p=subprocess.run(argv,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=min(5,remaining));data=p.stdout;code=p.returncode
  except subprocess.TimeoutExpired as ex:data=ex.output or b'';code=124
  pth.write_bytes(data);event.update(elapsed_s=time.monotonic()-start,exit_code=code,log=pth.name,sha256=sha(pth));self.commands.append(event)
  if code:raise RuntimeError('SWD command failed/timed out; no retry/reset')
  return data.decode(errors='replace')
 def read(self,address,size):return base.decode(self.run(['-r32',hex(address),size]),address,size//4)

def main():
 ap=argparse.ArgumentParser(description=__doc__);mode=ap.add_mutually_exclusive_group(required=True);mode.add_argument('--verify-local',action='store_true');mode.add_argument('--capture',action='store_true')
 ap.add_argument('--stlink');ap.add_argument('--campaign',type=Path);ap.add_argument('--attempt',type=int,choices=[1,2]);ap.add_argument('--uart-driver');ap.add_argument('--stm-channel',default='D0');ap.add_argument('--bridge-channel',default='D1')
 a=ap.parse_args();profile,layout=load_local()
 if a.verify_local:print('PASS local corrected hashes + ELF-derived diagnostics layout; no device access. Optional UART hardware NOT verified.');return 0
 if not a.stlink or not a.campaign or not a.attempt:ap.error('Require --stlink, --campaign and --attempt')
 if a.uart_driver and not re.fullmatch(r'fx2lafw(?::conn=[\w.-]+)?',a.uart_driver):ap.error('Prepared UART support is confirmed FX2 only; otherwise use ST-LINK fallback')
 if a.stm_channel==a.bridge_channel or not all(re.fullmatch(r'D[0-7]',x) for x in [a.stm_channel,a.bridge_channel]):ap.error('Use two distinct confirmed FX2 D0..D7 inputs')
 a.campaign.mkdir(parents=True,exist_ok=True);out=a.campaign/f'attempt_{a.attempt}'
 if out.exists():ap.error('Attempt already exists; do not overwrite or reset campaign')
 if a.attempt==2:
  prior=a.campaign/'attempt_1/summary.json'
  if not prior.exists() or not json.loads(prior.read_text()).get('availability_window_observed'):ap.error('Attempt2 permitted only after clean READY attempt1; otherwise stop/review')
 if a.attempt==1 and (a.campaign/'attempt_2').exists():ap.error('Campaign already used')
 out.mkdir();rows=[];status='INCOMPLETE';uart=None;wire_log=None;wire_command=None;cli=None;prompt=False;ready_seen=False;new_at=None;initial_at=None;request=None;wire_status='NOT REQUESTED (ST-LINK fallback)'
 start=time.monotonic();deadline=start+DURATION
 print('VM OFF; Hand released/Neutral throughout. Do not reset/flash. Preparing capture...',flush=True)
 try:
  cli=Capture(out,a.stlink,deadline,profile,layout)
  image=next(x for x in profile['artifacts'] if x['path'].endswith('.bin'));dest=out/'stm32_readback.bin'
  cli.run(['-u','0x08000000',image['bytes'],dest])
  if sha(dest)!=image['sha256']:raise ValueError('Readback identity mismatch')
  if a.uart_driver:
   wire_log=(out/'sigrok.txt').open('wb')
   cmd=['sigrok-cli','--driver',a.uart_driver,'--config','samplerate=2m','--channels',a.stm_channel+'=STM_TX,'+a.bridge_channel+'=BR_TX','--time',str(max(1000,int((deadline-time.monotonic()-2)*1000))),'--output-format','srzip','--output-file',str(out/'uart.sr')]
   wire_command={'argv':cmd,'launched_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'sample_zero_UTC_known':False};uart=subprocess.Popen(cmd,stdout=wire_log,stderr=subprocess.STDOUT);wire_status='STARTED, stream not yet validated'
  request=cli.read(profile['snapshot']['addresses']['g_b2_snapshot_request'],4)[0]
  while time.monotonic()<deadline-3:
   if uart is not None and uart.poll() is not None:raise RuntimeError('UART observer ended unexpectedly; preserve and stop, no board reset')
   request=(request+1)&0xffffffff or 1
   cli.run(['-w32',hex(profile['snapshot']['addresses']['g_b2_snapshot_request']),hex(request)])
   words=cli.read(profile['snapshot']['addresses']['g_b2_snapshot'],312)
   s={name:(x if typ=='uint32_t' or x<0x80000000 else x-0x100000000) for (typ,name),x in zip(profile['snapshot']['fields'],words)}
   if s['ack']!=request:raise ValueError('Frozen ack mismatch; no retry')
   live=unpack_live(cli.read(layout['g_icr_stm32']['address'],layout['g_icr_stm32']['size']),layout['g_icr_stm32'])
   parser=unpack_live(cli.read(layout['parser']['address'],layout['parser']['size']),layout['parser'])
   elapsed=time.monotonic()-start
   context_ages={'receive_age_ms':(live['tick']-live['runtime.last_rx'])&0xffffffff,'beacon_age_ms':(live['tick']-live['runtime.beacon'])&0xffffffff,'have_rx':bool(live['runtime.have_rx']),'interpretation':'live/non-atomic context, not latched expiry proof'}
   event={'host_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'elapsed_s':elapsed,'snapshot':s,'live':live,'parser':parser,'live_atomic':False,'context_ages':context_ages,'tuple_matches_frozen':live['runtime.session']==(s['session_hi']<<32|s['session_lo'])}
   rows.append(event)
   with (out/'observations.jsonl').open('a') as f:f.write(json.dumps(event)+'\n')
   reason=base.safe_snapshot(s,'vmoff',0xB2000002)
   if s['authorized'] or s['intent'] or (rows and s['starts']!=rows[0]['snapshot']['starts']):reason=reason or 'Unexpected motion during idle diagnostic'
   if reason:raise ValueError(reason+'; release Hand; keep VM physically OFF')
   if initial_at is None:initial_at=time.monotonic();print('Capture ready. Keep Neutral/released; ONE recovery cue in10s.',flush=True)
   change=transition(rows[-2],event) if len(rows)>1 else None
   if change and new_at is None:status=change;new_at=time.monotonic();print('\aNEW EVENT — stay released/Neutral; no K0/reset. Saving tail.',flush=True)
   if new_at is not None:
    if time.monotonic()-new_at>=3:break
    continue
   if s['icr_state']==1 and not s['icr_fault']:ready_seen=True
   since=time.monotonic()-initial_at
   if since>=10 and not prompt:
    prompt=True
    if s['icr_fault']:
     if a.attempt==2:raise ValueError('Attempt2 started faulted; no additional recovery')
     print('\aACTION: K0 ONCE now (~0.5s), then release. Hand stays released/Neutral. Do it within10s; no other action.',flush=True)
    else:print('\aREADY: do NOT press K0. Keep Neutral/released until end.',flush=True)
   if since>=25 and not ready_seen:raise ValueError('No READY after one recovery window; stop without retry')
   time.sleep(.05)
  if new_at is None:status='BOUNDED WINDOW COMPLETE; root cause not established'
 except (Exception,KeyboardInterrupt) as ex:status='STOP: '+str(ex)
 finally:
  if uart is not None:
   natural=uart.poll() is not None
   if not natural:
    try:uart.send_signal(2)
    except ProcessLookupError:pass
   try:code=uart.wait(timeout=5)
   except subprocess.TimeoutExpired:uart.kill();uart.wait();code=-9
   wire_status='CLOSED exit='+str(code)+'; validation pending'
  if wire_log:wire_log.close()
  summary=summarize(rows,status);summary['passive_UART']=wire_status
  if (out/'uart.sr').exists():
   try:
    from b2_uart_observer import summarize_sr
    summary['wire']=summarize_sr(out/'uart.sr',out/'wire');summary['passive_UART']='DECODED; timestamps sample-relative'
   except (Exception,KeyboardInterrupt) as ex:summary['passive_UART']='UNUSABLE: '+str(ex)
  if a.uart_driver and summary['passive_UART'].startswith(('UNUSABLE','CLOSED')):summary['availability_window_observed']=False
  summary['attempt']=a.attempt;summary['next']='Stop for offline review if event/error; attempt2 only after clean attempt1. Never a third attempt.'
  (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
  brief=f"{status}\nSamples={len(rows)}; clean READY window={summary.get('READY_observed_seconds',0):.1f}s; UART={summary['passive_UART']}\nNo unique root cause is declared automatically. No board reset/flash was commanded.\n"
  (out/'SUMMARY.txt').write_text(brief)
  files={str(p.relative_to(out)):{'bytes':p.stat().st_size,'sha256':sha(p)} for p in out.rglob('*') if p.is_file()}
  (out/'manifest.json').write_text(json.dumps({'status':status,'manifest_sha256':EXPECTED,'layout_sha256':LAYOUT_HASH,'mode':'operator diagnostic only','duration_limit_s':DURATION,'elapsed_s':time.monotonic()-start,'commands':cli.commands if cli else [],'UART_command':wire_command,'passive_UART':summary['passive_UART'],'files':files},indent=2)+'\n')
  print('\aDONE — Hand released/Neutral, no K0/reset. '+brief+'Evidence: '+str(out),flush=True)
 return 0 if summary.get('availability_window_observed') else 2
if __name__=='__main__':sys.exit(main())
