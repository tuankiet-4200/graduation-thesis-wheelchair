from pathlib import Path
import json,re,hashlib,subprocess,sys,os
R=Path(__file__).resolve().parents[7];E=Path(__file__).resolve().parent.parent
prep=json.loads((E/'preparation.json').read_text());assert isinstance(prep['physical_confirmation'],dict)
board=sys.argv[1];assert board in ('hand','bridge'),'STM32 must be retained'
record=prep['records'][board];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for a in record['artifacts']:assert sha(R/a['path'])==a['sha256']
expected={'hand':('38:18:2b:2e:e9:d4',4),'bridge':('38:3e:51:cb:11:dc',2)};mac,number=expected[board];port=f'/dev/serial/by-path/pci-0000:00:14.0-usb-0:{number}:1.0-port0'
py=Path.home()/'.espressif/python_env/idf5.4_py3.14_env/bin/python';tool=Path.home()/'esp/esp-idf/components/esptool_py/esptool/esptool.py'
def run(label,argv):subprocess.run([sys.executable,str(E/'reproduction/run.py'),label,*map(str,argv)],cwd=R,check=True)
base=[py,tool,'--chip','esp32','--port',port,'--baud','115200','--before','default_reset','--after','hard_reset']
run('identify_'+board,[*base,'read_mac']);text=(E/f'logs/identify_{board}.txt').read_text();found=re.search(r'MAC: ([0-9a-f:]+)',text)[1].lower();assert found==mac,(found,mac)
p=E/'board_identities.json';ids=json.loads(p.read_text()) if p.exists() else {'esp32':{},'stlink_serial':'37FF71064E57343643E71443'};ids['esp32'][board]={'mac':mac,'port':port,'resolved':os.path.realpath(port)};p.write_text(json.dumps(ids,indent=2)+'\n')
archive=R/record['artifacts'][0]['path'];archive=archive.parent;cfg=json.loads((archive/'flasher_args.json').read_text());args=[*base,'write_flash',*cfg['write_flash_args']]
for offset,name in sorted(cfg['flash_files'].items(),key=lambda x:int(x[0],0)):args += [offset,archive/name.replace('/','__')]
run('flash_'+board,args);print('Corrected flash/verify completed',board,flush=True)
