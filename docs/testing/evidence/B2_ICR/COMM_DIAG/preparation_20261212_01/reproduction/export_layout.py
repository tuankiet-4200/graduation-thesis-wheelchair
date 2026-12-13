"""Local ELF type queries only; this GDB build has no Python support."""
from pathlib import Path
import subprocess,json,re,hashlib
R=Path(__file__).resolve().parents[7];O=Path(__file__).resolve().parent.parent
m=R/'docs/testing/evidence/B2_ICR/MOTION_FAULT/software_20261212_01/final_manifest.json';v=json.loads(m.read_text());elf=next(x for x in v['profiles']['vmoff']['artifacts'] if x['path'].endswith('.elf'))
gdb=next(Path('/opt/st/stm32cubeide_2.2.0/plugins').glob('com.st.stm32cube.ide.mcu.externaltools.gnu-tools-for-stm32.*/tools/bin/arm-none-eabi-gdb'))
status='publication tick loops rx_bytes max_slice overflows uart_errors parse_errors recoveries'.split()
status+=['runtime.'+x for x in 'session bridge hand seq intent floor last_rx beacon accepted rejected stops starts state fault selected command have_seq have_rx released authorized output_inhibited'.split()]
status+=['last_packet.'+x for x in 'session bridge hand seq intent beacon age type source flags command state'.split()]
queries=[];spec=[]
for symbol,typ,fields in [('g_icr_stm32','icr_stm32_status_t',status),('parser','icr_parser_t','used last_ms rejected packets collecting'.split())]:
 queries+=['(unsigned long)&'+symbol,'sizeof('+symbol+')'];spec.append((symbol,fields))
 for field in fields:queries+=['(unsigned long)&(('+typ+'*)0)->'+field,'sizeof((('+typ+'*)0)->'+field+')']
cmd=[str(gdb),'-nx','-q','-batch',str(R/elf['path'])]
for query in queries:cmd+=['-ex','p/u '+query]
p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,check=True)
(O/'local_gdb_layout.txt').write_text(p.stdout)
values=iter(int(x) for x in re.findall(r'^\$\d+ = (\d+)\s*$',p.stdout,re.M));layout={}
for symbol,fields in spec:
 address,size=next(values),next(values);layout[symbol]={'address':address,'size':size,'fields':{f:{'offset':next(values),'size':next(values)} for f in fields}}
assert next(values,None) is None
layout.update(elf_sha256=elf['sha256'],manifest_sha256=hashlib.sha256(m.read_bytes()).hexdigest())
(O/'layout.json').write_text(json.dumps(layout,indent=2)+'\n')
print('PASS local ELF layout',[(s,hex(layout[s]['address']),layout[s]['size']) for s,_ in spec])
