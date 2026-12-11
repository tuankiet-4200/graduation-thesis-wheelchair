from pathlib import Path
import json,re,hashlib,subprocess,sys,os
r=Path(__file__).resolve().parents[7];e=Path(__file__).resolve().parent.parent
m=json.loads((r/'docs/testing/evidence/B1_ICR/software/final_manifest_v2.json').read_text());prep=json.loads((e/'preparation.json').read_text());assert isinstance(prep['operator_physical_confirmation'],dict)
ports={}
for port in (2,4):
 text=(e/f'logs/identify_usb_port{port}.txt').read_text();mac=re.search(r'MAC: ([0-9a-f:]+)',text)[1].lower()
 if mac=='38:18:2b:2e:e9:d4': board='hand'
 elif mac=='38:3e:51:cb:11:dc':board='bridge'
 else:raise AssertionError(mac)
 ports[board]={'port':f'/dev/serial/by-path/pci-0000:00:14.0-usb-0:{port}:1.0-port0','resolved':os.path.realpath(f'/dev/serial/by-path/pci-0000:00:14.0-usb-0:{port}:1.0-port0'),'mac':mac}
assert len(ports)==2
assert '37FF71064E57343643E71443' in (e/'logs/identify_stlink.txt').read_text()
if not (e/'board_identities.json').exists():(e/'board_identities.json').write_text(json.dumps({'esp32':ports,'stlink_serial':'37FF71064E57343643E71443'},indent=2)+'\n')
def run(label,argv): subprocess.run([sys.executable,str(e/'reproduction/run.py'),label,*map(str,argv)],cwd=r,check=True)
board=sys.argv[1]
rec=m['records'][board]
for a in rec['artifacts']: assert hashlib.sha256((r/a['path']).read_bytes()).hexdigest()==a['sha256'],a['path']
if board in ports:
 archive=(r/rec['path']).parent/'artifacts';cfg=json.loads((archive/'flasher_args.json').read_text());py=Path.home()/'.espressif/python_env/idf5.4_py3.14_env/bin/python';esptool=Path.home()/'esp/esp-idf/components/esptool_py/esptool/esptool.py'
 argv=[str(py),str(esptool),'--chip','esp32','--port',ports[board]['port'],'--baud','115200','--before','default_reset','--after','hard_reset','write_flash',*cfg['write_flash_args']]
 for offset,name in sorted(cfg['flash_files'].items(),key=lambda a:int(a[0],0)):argv += [offset,str(archive/name.replace('/','__'))]
 run('flash_'+board,argv)
else:
 assert board=='stm32';elf=r/next(a['path'] for a in rec['artifacts'] if a['path'].endswith('.elf'));binary=next(a for a in rec['artifacts'] if a['path'].endswith('.bin'));out=e/'raw/stm32_icr_readback.bin';assert not out.exists()
 cli=next(Path('/opt/st/stm32cubeide_2.2.0/plugins').glob('com.st.stm32cube.ide.mcu.externaltools.cubeprogrammer.*/tools/bin/STM32_Programmer_CLI'))
 run('flash_stm32',[cli,'-c','port=SWD','sn=37FF71064E57343643E71443','mode=NORMAL','reset=SWrst','freq=4000','-d',elf,'-v','-u','0x08000000',binary['bytes'],out,'-rst'])
 assert out.read_bytes()==(r/binary['path']).read_bytes();(e/'stm32_readback_verification.json').write_text(json.dumps({'bytes':binary['bytes'],'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'matches_selected_bin':True},indent=2)+'\n')
print('Flash completed',board,flush=True)
