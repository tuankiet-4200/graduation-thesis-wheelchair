from pathlib import Path
import subprocess,tempfile,shutil,json,hashlib,sys,time,datetime
r=Path('/home/kietnt/Projects/graduation-thesis-wheelchair');label=sys.argv[1];e=r/'docs/testing/evidence/M9_RX_BACKLOG/session_20261210_01';log=e/(label+'_build.txt');assert not log.exists()
w=Path(tempfile.mkdtemp(prefix='m9_rx_'+label+'_'));p=w/'source/firmware/stm32_controller';p.mkdir(parents=True);o=r/'firmware/stm32_controller'
for f in ['Core','Drivers','M9Input']:shutil.copytree(o/f,p/f)
shutil.copytree(r/'firmware/common',p.parent/'common')
for f in [o/'.cproject',o/'.project',*o.glob('*.ld')]:shutil.copy2(f,p/f.name)
sources={str(f.relative_to(w/'source')):hashlib.sha256(f.read_bytes()).hexdigest() for f in (w/'source').rglob('*') if f.is_file()}
cmd=['/opt/st/stm32cubeide_2.2.0/headless-build.sh','-no-indexer','-configuration',str(w/'ide_config'),'-data',str(w/'workspace'),'-import',str(p),'-cleanBuild','STM32_GPIO_Register/M9_Comm_Physical']
t=time.monotonic();utc=datetime.datetime.now(datetime.timezone.utc).isoformat()
with log.open('w') as f: a=subprocess.run(cmd,cwd=r,stdout=f,stderr=subprocess.STDOUT)
assert a.returncode==0 and '0 errors, 0 warnings' in log.read_text(),str(log)
elf=p/'M9_Comm_Physical/STM32_GPIO_Register_M9_Comm_Physical.elf';tools=next(Path('/opt/st/stm32cubeide_2.2.0/plugins').glob('com.st.stm32cube.ide.mcu.externaltools.gnu-tools-for-stm32.*/tools/bin'));binfile=elf.with_suffix('.bin')
if not binfile.exists():subprocess.run([str(tools/'arm-none-eabi-objcopy'),'-O','binary',str(elf),str(binfile)],check=True)
dest=o/'build/m9_rx_backlog'/label;dest.mkdir(parents=True,exist_ok=False);art=[]
for f in [elf,binfile,elf.with_suffix('.map')]:
 d=dest/f.name;shutil.copy2(f,d);art.append({'path':str(d.relative_to(r)),'bytes':d.stat().st_size,'sha256':hashlib.sha256(d.read_bytes()).hexdigest()})
nm=subprocess.check_output([str(tools/'arm-none-eabi-nm'),str(elf)],text=True);(e/(label+'_symbols.txt')).write_text(nm);sy={l.split()[-1] for l in nm.splitlines() if l.split()}
assert all(s in sy for s in ['gl_demo_poll','m9_local_ack_poll','g_m9_rx_diag']) and all(s not in sy for s in ['wb_begin','wb_end','gl_poll'])
data={'profile':'M9_Comm_Physical','label':label,'started_utc':utc,'command':cmd,'work':str(w),'tools':str(tools),'exit_code':a.returncode,'elapsed_s':time.monotonic()-t,'source_sha256':sources,'artifacts':art,'hardware_access':False}
(e/(label+'_build.json')).write_text(json.dumps(data,indent=2)+'\n');print(json.dumps({k:v for k,v in data.items() if k not in ['source_sha256','command']},indent=2),flush=True)
