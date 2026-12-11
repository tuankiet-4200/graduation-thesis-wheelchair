from pathlib import Path
import json,re,subprocess,hashlib
r=Path(__file__).resolve().parents[7];e=Path(__file__).resolve().parent.parent
m=json.loads((r/'docs/testing/evidence/B1_ICR/software/final_manifest_v2.json').read_text());elf=r/next(a['path'] for a in m['records']['stm32']['artifacts'] if a['path'].endswith('.elf'))
gdb=next(Path('/opt/st/stm32cubeide_2.2.0/plugins').glob('com.st.stm32cube.ide.mcu.externaltools.gnu-tools-for-stm32.*/tools/bin/arm-none-eabi-gdb'))
types=('icr_stm32_status_t','icr_runtime_t','icr_packet_t','momentary_button_t','icr_parser_t');symbols=('g_icr_stm32','g_icr_build','runtime','recovery','parser','head','tail','rx_error','tx_busy')
argv=[str(gdb),'-nx','-batch',str(elf)]
for n in types: argv+=['-ex','echo ICR_TYPE_'+n+'\\n','-ex','ptype /o '+n]
for n in symbols: argv+=['-ex','echo ICR_SYMBOL_'+n+'\\n','-ex','p/x &'+n]
argv+=['-ex','echo ICR_LENGTH\\n','-ex','p sizeof(g_icr_build)']
p=subprocess.run(argv,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);log=e/'logs/elf_layout_02.txt';assert not log.exists();log.write_text(p.stdout);assert p.returncode==0,p.stdout
v={'types':{},'symbols':{}}
for n in types:
 block=p.stdout.split('ICR_TYPE_'+n+'\n')[1].split('ICR_')[0];fields={}
 for a,b,t,f in re.findall(r'/\*\s*(\d+)\s*\|\s*(\d+)\s*\*/\s+(.+?)\s+(\w+);',block):fields[f]={'offset':int(a),'size':int(b),'type':t}
 size=int(re.search(r'total size \(bytes\):\s*(\d+)',block)[1]);v['types'][n]={'size':size,'fields':fields}
for n in symbols:v['symbols'][n]=int(re.search(r'ICR_SYMBOL_'+n+r'\n\$\d+ = .*?(0x[0-9a-f]+)',p.stdout)[1],16)
v['build_length']=int(re.search(r'ICR_LENGTH\n\$\d+ = (\d+)',p.stdout)[1]);v['elf_sha256']=hashlib.sha256(elf.read_bytes()).hexdigest();(e/'elf_layout.json').write_text(json.dumps(v,indent=2)+'\n');(e/'logs/elf_layout_02.command.json').write_text(json.dumps({'argv':argv,'exit_code':p.returncode,'log_sha256':hashlib.sha256(log.read_bytes()).hexdigest()},indent=2)+'\n');print(json.dumps(v))
