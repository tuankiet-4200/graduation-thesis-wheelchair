from pathlib import Path
import sys,subprocess,json,datetime,time,re,struct
r=Path('/home/kietnt/Projects/graduation-thesis-wheelchair');e=r/'docs/testing/evidence/M9_V5_FUNCTIONAL_RETEST/session_20261211_01';label=sys.argv[1];phase='V5';j=json.loads((r/'docs/testing/evidence/M9_TIMEBASE/software_20261210_01/verification.json').read_text());elf=r/j['build']['artifacts'][0]['path'];nm=subprocess.check_output([next(c['argv'][0] for c in j['commands'] if c['label']=='symbols'),str(elf)],text=True);sy={v[2]:int(v[0],16) for l in nm.splitlines() if len(v:=l.split())==3}
sized={parts[3]:(int(parts[0],16),int(parts[1],16)) for line in (e/'V5_symbols.txt').read_text().splitlines() if len(parts:=line.split())==4}
tag_start=sy['g_stm32_runtime_build_tag']&~3;tag_length=sized['g_stm32_runtime_build_tag'][1];tag_read=(sy['g_stm32_runtime_build_tag']-tag_start+tag_length+3)&~3
cli='/opt/st/stm32cubeide_2.2.0/plugins/com.st.stm32cube.ide.mcu.externaltools.cubeprogrammer.linux64_2.2.500.202603051304/tools/bin/STM32_Programmer_CLI'
cmd=[cli,'-c','port=SWD','sn=37FF71064E57343643E71443','mode=HOTPLUG','freq=4000']
reads=[(sy['g_stm32_app_status'],64),(sy['g_m9_rx_diag'],192),(sy['g_stm32_grant_status'],256),(sy['g_m9_ack_status'],28),(sy['transport']+2640,72),(sy['transport']+2736,88),(sy['g_stm32_runtime_status'],456),(tag_start,tag_read),(sy['transport']+2208,12),(0x40021010,4)]
for a,n in reads:cmd+=['-r32',hex(a),str(n)]
p=e/(label+'.txt');assert not p.exists();t=time.monotonic();utc=datetime.datetime.now(datetime.timezone.utc).isoformat();a=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);p.write_bytes(a.stdout);assert a.returncode==0
mem={}
for l in re.sub(r'\x1b\[[0-9;]*[A-Za-z]','',a.stdout.decode()).splitlines():
 m=re.match(r'0x([0-9A-Fa-f]+)\s*:\s*((?:[0-9A-Fa-f]{8}\s*)+)$',l.strip())
 if m:
  for i,w in enumerate(m[2].split()):
   for k,b in enumerate(struct.pack('<I',int(w,16))):mem[int(m[1],16)+4*i+k]=b
b=lambda a,n:bytes(mem[a+i] for i in range(n))
def w(a,n):return struct.unpack('<'+'I'*n,b(a,4*n))
app=b(sy['g_stm32_app_status'],64);u=lambda o:struct.unpack_from('<I',app,o)[0]
out={'host_utc':utc,'phase':phase,'observation':'HOTPLUG live non-atomic reads; no halt/reset/write','app':{'tick_ms':u(12),'state':app[17],'reason':app[18],'faults':u(20),'epoch':hex(struct.unpack_from('<Q',app,24)[0]),'armed':u(36),'motor_enabled':u(40),'left':struct.unpack_from('<i',app,44)[0],'right':struct.unpack_from('<i',app,48)[0],'inhibited':u(56),'permit':u(60)}}
out['diag']=dict(zip(['version','polls','last_ms','last_cycles','max_gap_ms','max_gap_cycles','max_poll_cycles','max_pending','closure_ok','closure_retry'],w(sy['g_m9_rx_diag'],10)))
for name,off in [('physical',40),('m2',104)]:
 a=sy['g_m9_rx_diag']+off;d=dict(zip(['valid','at_ms','backlog_since_ms','blocked_at_ms','polls','head','tail','parser_used','state','reason','faults'],w(a,11)));cut=b(a+44,20);d['cut']={'generation':struct.unpack_from('<I',cut,0)[0],'cursor':struct.unpack_from('<I',cut,4)[0],'flags':list(cut[8:15]),'recoveries':struct.unpack_from('<I',cut,16)[0]};out['diag'][name]=d
out['uart']=dict(zip(['rx_bytes','rx_packets','rx_rejected','rx_overflow','rx_arm_errors','hal_errors','last_hal_error','tx_queued','tx_start','tx_tc','tx_fail','tx_busy','stale_callbacks','recoveries','recovery_failures','tx_event_overflow','faults_latched','rx_high_water'],w(sy['transport']+2640,18)))
out['slice']=dict(zip(['slices','yields','defers','faults','bytes','frames','last_bytes','last_frames','max_bytes','start_failures','queue_timeouts','active_timeouts','late_tc_timeouts'],w(sy['transport']+2736,13)));out['slice']['recovery_causes']=list(w(sy['transport']+2736+52,9))
ack=b(sy['g_m9_ack_status'],28);out['ack']=dict(zip(['polls','presses','releases','delivered','rejected_context','state'],struct.unpack_from('<6I',ack)));out['ack'].update(held=bool(ack[25]))
out['grant']=dict(zip(['polls','safety_ticks','offers','queued','starts','completions','failures','busy','stale_events','dispatch_errors','cancelled','recovery_sessions','rx_hello','rx_stop','reports_staged','reports_rejected','rx_dropped','rx_at_ms','decision_at_ms','max_rx_age_ms','batches_discarded','backlog_events'],w(sy['g_stm32_grant_status'],22)))
a=sy['g_stm32_runtime_status']+48;out['runtime']={n:w(a+o,1)[0] for n,o in [('time_faults',60),('missed_deadlines',68),('max_safety_ms',56)]}
out['runtime']['first_deadline']=dict(zip(['valid','fault_bits','safety_interval_ms','last_safety_tick_ms','now_ms','poll_delta_ms','poll_delta_cycles','safety_delta_cycles','now_cycles','last_safety_cycles','period_ms','deadline_ms','poll_number','safety_runs_before','words_read','debug_attached'],w(sy['g_stm32_runtime_status']+48+96,16)))
out['runtime']['work']=dict(zip(['last_poll_cycles','max_poll_cycles','last_uart_ms','max_uart_ms','last_uart_cycles','max_uart_cycles'],w(sy['g_stm32_runtime_status']+208,6)))
out['runtime']['first_deadline_work']=list(w(sy['g_stm32_runtime_status']+232,6))
out['runtime']['clock']=dict(zip(['core_hz','systick_reload','rng_clock_hz','clock_config_valid'],w(sy['g_stm32_runtime_status']+16,4)))
out['runtime']['service']=dict(zip(['starts','entry_ms','entry_cycles','last_interval_ms','max_interval_ms','last_interval_cycles','max_interval_cycles','over_max_cycles','last_duration_cycles','max_duration_cycles','invalid_samples'],w(sy['g_stm32_runtime_status']+412,11)))
out['diag']['checkpoints']=dict(zip(['phase','byte_offset','count','first_deadline_phase','first_deadline_byte_offset','first_deadline_count'],w(sy['g_m9_rx_diag']+168,6)))
head,tail,generation=w(sy['transport']+2208,3);out['ring']={'head':head,'tail':tail,'generation':generation,'occupancy':(head-tail)&0xffffffff}
out['build_tag']=b(sy['g_stm32_runtime_build_tag'],tag_length).split(bytes([0]))[0].decode()
out['PE4_high']=bool(w(0x40021010,1)[0]&16)
out['command']=cmd;out['elapsed_s']=time.monotonic()-t;(e/(label+'.json')).write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({k:v for k,v in out.items() if k not in ['command','elapsed_s']},indent=2))
assert out['app']['inhibited']==1 and out['app']['motor_enabled']==0 and out['app']['left']==0 and out['app']['right']==0,'OUTPUT INVARIANT FAILED'
