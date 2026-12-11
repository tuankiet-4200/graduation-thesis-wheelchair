from pathlib import Path
import json,subprocess,re,struct,time,datetime
r=Path('/home/kietnt/Projects/graduation-thesis-wheelchair');e=r/'docs/testing/evidence/M9_V5_FUNCTIONAL_RETEST/session_20261211_01';folder=e/'observer';base=json.loads((e/'baseline_02.json').read_text())
sy={p[3]:int(p[0],16) for l in (e/'V5_symbols.txt').read_text().splitlines() if len(p:=l.split())==4};ctx=sy['control_context'];ut=sy['transport'];rt=sy['g_stm32_runtime_status'];app=sy['g_stm32_app_status'];ack=sy['g_m9_ack_status'];grant=sy['g_stm32_grant_status']
cli='/opt/st/stm32cubeide_2.2.0/plugins/com.st.stm32cube.ide.mcu.externaltools.cubeprogrammer.linux64_2.2.500.202603051304/tools/bin/STM32_Programmer_CLI';cmd=[cli,'-c','port=SWD','sn=37FF71064E57343643E71443','mode=HOTPLUG','freq=4000'];reads=[(app,64),(ctx+288,80),(ctx+368+288,80),(ctx+1944,112),(ack,28),(grant,88),(ut+2640,72),(ut+2736,88),(rt,456)]
for a,n in reads:cmd+=['-r32',hex(a),str(n)]
(folder/'meta.json').write_text(json.dumps({'command':cmd,'period_s':.5,'scope':'HOTPLUG live non-atomic read-only; no halt/reset/write; logical selected bank may race publish; require sustained/corroborating samples','started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()},indent=2)+'\n')
last=None;start=time.monotonic();i=0;records=folder/'samples.jsonl';assert not records.exists()
with records.open('w',buffering=1) as f:
 while time.monotonic()-start<3600 and not (folder/'STOP').exists():
  t=time.monotonic();utc=datetime.datetime.now(datetime.timezone.utc).isoformat();p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(folder/f'{i:05d}.txt').write_bytes(p.stdout)
  if p.returncode:print('READ FAILED',i,flush=True);break
  mem={}
  for l in re.sub(r'\x1b\[[0-9;]*[A-Za-z]','',p.stdout.decode()).splitlines():
   m=re.match(r'0x([0-9A-Fa-f]+)\s*:\s*((?:[0-9A-Fa-f]{8}\s*)+)$',l.strip())
   if m:
    for j,w in enumerate(m[2].split()):
     for k,b in enumerate(struct.pack('<I',int(w,16))):mem[int(m[1],16)+4*j+k]=b
  def b(a,n):return bytes(mem[a+j] for j in range(n))
  def w(a,n=1):return struct.unpack('<'+'I'*n,b(a,n*4))
  ab=b(app,64);bank=w(ctx+2028)[0];cb=b(ctx+min(bank,1)*368+288,80);u=w(ut+2640,18);g=w(grant,22);a=w(ack,6);run=w(rt+48,40);service=w(rt+412,11);causes=list(w(ut+2736+52,9));meta=b(ctx+1944,112)
  d={'i':i,'host_utc':utc,'elapsed_s':time.monotonic()-t,'tick_ms':struct.unpack_from('<I',ab,12)[0],'state':ab[17],'reason':ab[18],'active_faults':struct.unpack_from('<I',ab,20)[0],'epoch':hex(struct.unpack_from('<Q',ab,24)[0]),'armed':struct.unpack_from('<I',ab,36)[0],'motor_enabled':struct.unpack_from('<I',ab,40)[0],'left':struct.unpack_from('<i',ab,44)[0],'right':struct.unpack_from('<i',ab,48)[0],'inhibited':struct.unpack_from('<I',ab,56)[0],'permit':struct.unpack_from('<I',ab,60)[0],'selected_bank':bank,'core_state':cb[72],'core_reason':cb[73],'command':cb[74],'grant_phase':cb[0],'have_neutral':bool(cb[69]),'have_armed':bool(cb[70]),'ack_pending':bool(meta[53]),'blocked':bool(meta[51]),'committed':w(ctx+2020)[0],'rollbacks':w(ctx+2024)[0],'ack':dict(zip(['polls','presses','releases','delivered','rejected_context','state'],a)),'grant':{'completions':g[5],'cancelled':g[10],'recovery_sessions':g[11],'rx_hello':g[12],'rx_stop':g[13],'reports_staged':g[14],'reports_rejected':g[15],'backlog_events':g[21]},'uart':{'hal_errors':u[5],'recoveries':u[13],'recovery_failures':u[14],'overflow':u[3],'last_hal_error':u[6],'tx_busy':u[11],'high_water':u[17],'causes':causes},'runtime':{'time_faults':run[15],'missed_deadlines':run[17],'max_safety_ms':run[14],'first_deadline':list(run[24:40]),'max_service_cycles':service[6],'DWT_over_max':service[7]}}
  f.write(json.dumps(d)+'\n');sig=(d['state'],d['reason'],d['epoch'],d['armed'],d['command'],d['grant_phase'],d['ack']['presses'],u[13],run[15],g[21])
  if sig!=last:print('STATE',i,d['tick_ms'],'state/reason',d['state'],d['reason'],'phase/cmd',d['grant_phase'],d['command'],'armed',d['armed'],'ACK',d['ack']['presses'],d['ack']['delivered'],'rec/HAL',u[13],u[5],'TIME',run[15],flush=True);last=sig
  reason=None
  if d['inhibited']!=1 or d['motor_enabled'] or d['left'] or d['right']:reason='OUTPUT_INHIBIT'
  elif run[15] or g[21]>base['grant']['backlog_events']:reason='TIMEBASE_OR_RX_BACKLOG'
  elif u[5]>base['uart']['hal_errors'] or u[3]>base['uart']['rx_overflow']:reason='NEW_UART_RX_HW_OR_OVERFLOW'
  elif u[13]>base['uart']['recoveries']:reason='RECOVERY_CHANGE_REQUIRES_REVIEW'
  if reason:(folder/'alert.json').write_text(json.dumps({'reason':reason,'sample':d},indent=2)+'\n');print('ALERT',reason,flush=True);break
  i+=1;time.sleep(max(0,.5-(time.monotonic()-t)))
(folder/'ended.json').write_text(json.dumps({'ended_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'last_i':i,'reason':'alert' if (folder/'alert.json').exists() else 'stop_or_limit'},indent=2)+'\n')
