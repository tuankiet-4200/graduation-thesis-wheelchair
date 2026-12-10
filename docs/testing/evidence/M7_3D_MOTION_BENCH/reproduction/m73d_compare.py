from pathlib import Path
import json,hashlib,subprocess,re,xml.etree.ElementTree as ET
R=Path.cwd();W=Path(Path('/tmp/m73d_work_path').read_text());P=W/'source/firmware/stm32_controller'
T=next(Path('/opt/st/stm32cubeide_2.2.0/plugins').glob('*/tools/bin/arm-none-eabi-gcc')).parent
base=json.loads((R/'docs/testing/evidence/M7_2B_PI/verification.json').read_text())['build_results']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
names=[c.find('storageModule').get('name')for c in ET.parse(P/'.cproject').findall('./storageModule/cconfiguration')];assert len(names)==21
results={}
for name in names:
 elf=next((P/name).glob('*.elf'));binary=W/(name+'.bin')
 subprocess.run([str(T/'arm-none-eabi-objcopy'),'-O','binary',str(elf),str(binary)],check=True)
 nm=subprocess.check_output([str(T/'arm-none-eabi-nm'),'-S','--defined-only',str(elf)],text=True)
 size=subprocess.check_output([str(T/'arm-none-eabi-size'),str(elf)],text=True).splitlines()[1].split()[:3]
 new=name.startswith('M73_');bad=[l for l in nm.splitlines()if re.search(r'\b(g_m73_|m73_|motion_(?:init|arm|start|step|get|stop|fault)|wheel_odometry_|wheel_feedback_|dd_(?:from_twist|demo_targets|geometry_valid))',l)]
 if not new:
  assert not bad,(name,bad);assert sha(binary)==base[name]['bin_sha256'],('ACCEPTED IMAGE CHANGED',name,sha(binary),base[name]['bin_sha256'])
 else:assert all(any(l.endswith(' '+n)for l in nm.splitlines())for n in ['g_m73_status','g_m73_trace','m73_bench_step','motion_step','pi_speed_update'])
 r={'text_data_bss_bytes':[int(x)for x in size],'rebuilt_elf':str(elf),'elf_sha256':sha(elf),'bin_sha256':sha(binary),'accepted_bin_sha256':base[name]['bin_sha256']if not new else None,'old_loadable_MATCH':not new,'M73_symbols_isolated':True}
 if new:
  r['public_symbols']={}
  for line in nm.splitlines():
   p=line.split()
   if len(p)==4 and p[3].startswith('g_m73_'):r['public_symbols'][p[3]]={'address':'0x'+p[0],'bytes':int(p[1],16)}
  r['double_helpers']=[line for line in nm.splitlines()if '__aeabi_d'in line or '__aeabi_l2d'in line]
  r['sections']=subprocess.check_output([str(T/'arm-none-eabi-size'),'-A',str(elf)],text=True)
  r['memory_symbols']=[l for l in nm.splitlines()if any(l.endswith(' '+v)for v in ('_estack','_ebss','_end','end','_Min_Stack_Size','_Min_Heap_Size'))]
  frames=[]
  for p in (P/name).rglob('*.su'):
   for l in p.read_text().splitlines():
    cols=l.split('\t')
    if len(cols)>=3 and cols[1].isdigit():frames.append({'source':str(p.relative_to(P/name)),'function':cols[0],'bytes':int(cols[1]),'kind':cols[2]})
  r['compiler_frames']=sorted(frames,key=lambda x:-x['bytes'])
 results[name]=r
for r in json.loads((W/'protected.json').read_text()):assert sha(R/r['path'])==sha(Path(r['protected_copy']))==r['sha256']
report={'profiles':results,'profile_count':21,'existing19_loadable_MATCH':True,'hardware_artifacts_preserved':True,'old_ELF_debug_identity_note':'Working hardware-tested ELF/BIN originals and protected copies unchanged;isolated rebuilt ELFs may differ in debug paths. Compare loadable BIN separately.'}
(W/'build_report.json').write_text(json.dumps(report,indent=2)+'\n')
print('PASS all19 accepted BINs exact and M73 symbol exclusion;21 linked profiles. Protected copies unchanged.')
for n,r in results.items():
 if n.startswith('M73_'):print(n,r['text_data_bss_bytes'],'frames_max',r['compiler_frames'][:2])
