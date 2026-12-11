from pathlib import Path
import datetime,hashlib,json,re,struct,subprocess,sys,time
R=Path(__file__).resolve().parents[7];E=Path(__file__).resolve().parent.parent
L=json.loads((E/'elf_layout.json').read_text());S=L['symbols'];T=L['types'];label=sys.argv[1]
cli=next(Path('/opt/st/stm32cubeide_2.2.0/plugins').glob('com.st.stm32cube.ide.mcu.externaltools.cubeprogrammer.*/tools/bin/STM32_Programmer_CLI'))
control=min(S[n] for n in ('head','tail','rx_error','tx_busy'))&~3
reads=[('g_first',S['g_icr_stm32'],168),('private_runtime',S['runtime'],72),('gpioD',0x40020c00,40),('gpioE_IDR',0x40021010,4),('rcc',0x40023830,24),('button',S['recovery'],12),('parser_tail',S['parser']+48,20),('transport',control,8),('build',S['g_icr_build'],40),('g_second',S['g_icr_stm32'],168)]
cmd=[str(cli),'-c','port=SWD','sn=37FF71064E57343643E71443','mode=HOTPLUG','freq=4000']
for name,a,n in reads:cmd+=['-r32',hex(a),str(n)]
log=E/'raw'/(label+'.txt');out=E/'raw'/(label+'.json');assert not log.exists() and not out.exists()
start=time.monotonic();utc=datetime.datetime.now(datetime.timezone.utc).isoformat();p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=15);log.write_bytes(p.stdout)
v={'host_utc':utc,'host_monotonic_s':start,'elapsed_s':time.monotonic()-start,'argv':cmd,'exit_code':p.returncode,'observation':'HOTPLUG live reads, no halt/reset/write; publication counter covers runtime copy only; ISR counters independent','raw_sha256':hashlib.sha256(p.stdout).hexdigest()}
if p.returncode:out.write_text(json.dumps(v,indent=2)+'\n');raise SystemExit(p.returncode)
text=re.sub(r'\x1b\[[0-9;]*[A-Za-z]','',p.stdout.decode(errors='replace'));sections={};idx=0;buf=bytearray()
for line in text.splitlines():
 m=re.match(r'0x([0-9A-Fa-f]+)\s*:\s*((?:[0-9A-Fa-f]{8}\s*)+)$',line.strip())
 if not m or idx>=len(reads):continue
 name,a,n=reads[idx];address=int(m[1],16)
 assert address==a+len(buf),(label,name,hex(address),hex(a+len(buf)))
 for word in m[2].split():buf.extend(struct.pack('<I',int(word,16)))
 if len(buf)>=n:sections[name]=bytes(buf[:n]);idx+=1;buf=bytearray()
assert len(sections)==len(reads),(label,sections.keys(),text)
def decode(type_name,raw):
 return {name:int.from_bytes(raw[f['offset']:f['offset']+f['size']],'little') for name,f in T[type_name]['fields'].items() if f['size']<=8}
def status(raw):
 d=decode('icr_stm32_status_t',raw);d['runtime']=decode('icr_runtime_t',raw[40:112]);d['last_packet']=decode('icr_packet_t',raw[112:160]);return d
v['first']=status(sections['g_first']);v['second']=status(sections['g_second']);v['private_runtime']=decode('icr_runtime_t',sections['private_runtime']);v['runtime_two_reads_equal']=sections['g_first'][40:112]==sections['g_second'][40:112]
v['publication_same_even']=v['first']['publication']==v['second']['publication'] and not(v['first']['publication']&1)
v['button']=decode('momentary_button_t',sections['button']);v['parser']=dict(zip(('used','last_ms','rejected','packets','collecting_word'),struct.unpack('<5I',sections['parser_tail'])))
v['transport']={n:int.from_bytes(sections['transport'][S[n]-control:S[n]-control+(2 if n in ('head','tail') else 1)],'little') for n in ('head','tail','rx_error','tx_busy')};v['transport']['occupancy']=(v['transport']['head']-v['transport']['tail'])&255
words=struct.unpack('<10I',sections['gpioD']);rcc=struct.unpack('<6I',sections['rcc']);v['hardware']={'GPIOD_MODER':words[0],'GPIOD_IDR':words[4],'GPIOD_ODR':words[5],'GPIOD_AFRH':words[9],'PE4_high':bool(struct.unpack('<I',sections['gpioE_IDR'])[0]&16),'STBY_latch_high':bool(words[5]&4),'STBY_input_high':bool(words[4]&4),'STBY_mode':(words[0]>>4)&3,'RCC_AHB1ENR':rcc[0],'RCC_APB1ENR':rcc[4],'TIM4_clock_enabled':bool(rcc[4]&4),'PD12_mode':(words[0]>>24)&3,'PD13_mode':(words[0]>>26)&3}
v['build_tag']=sections['build'].split(b'\0')[0].decode(errors='replace')
v['output_invariant_observed']=all(d['output_inhibited']==1 for d in (v['first']['runtime'],v['second']['runtime'],v['private_runtime'])) and not v['hardware']['STBY_latch_high'] and not v['hardware']['TIM4_clock_enabled']
out.write_text(json.dumps(v,indent=2)+'\n')
print(json.dumps({'label':label,'tick':v['second']['tick'],'runtime':v['second']['runtime'],'counters':{k:v['second'][k] for k in ('rx_bytes','max_slice','overflows','uart_errors','parse_errors','recoveries')},'hardware':v['hardware'],'runtime_two_reads_equal':v['runtime_two_reads_equal'],'output_invariant_observed':v['output_invariant_observed']},indent=2),flush=True)
assert v['build_tag']=='ICR_B1_COMMUNICATION_OUTPUT_INHIBITED'
assert v['output_invariant_observed'],'OUTPUT INHIBIT VIOLATION'
