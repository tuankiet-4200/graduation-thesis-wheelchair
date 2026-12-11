from pathlib import Path
import hashlib,json,os,re,subprocess,sys
R=Path(__file__).resolve().parents[7];E=Path(__file__).resolve().parent.parent
prep=json.loads((E/'preparation.json').read_text());assert prep['physical_confirmation']
action,board=sys.argv[1:];assert board in ('hand','bridge') and action in ('inspect','flash')
rec=prep['records'][board];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for a in rec['artifacts']:assert sha(R/a['path'])==a['sha256']
mac,num={'hand':('38:18:2b:2e:e9:d4',4),'bridge':('38:3e:51:cb:11:dc',2)}[board]
port=f'/dev/serial/by-path/pci-0000:00:14.0-usb-0:{num}:1.0-port0'
py=Path.home()/'.espressif/python_env/idf5.4_py3.14_env/bin/python';tool=Path.home()/'esp/esp-idf/components/esptool_py/esptool/esptool.py'
base=[py,tool,'--chip','esp32','--port',port,'--baud','115200','--before','default_reset','--after','hard_reset']
def run(label,args):
 subprocess.run([sys.executable,E/'reproduction/run.py',label,*map(str,args)],cwd=R,check=True)
 text=(E/'logs'/(label+'.txt')).read_text();found=re.search(r'MAC: ([0-9a-f:]+)',text)[1].lower();assert found==mac,(found,mac)
 ids_path=E/('identity_'+board+'.json');ids={'mac':mac,'port':port,'resolved':os.path.realpath(port)};ids_path.write_text(json.dumps(ids,indent=2)+'\n')
archive=(R/rec['artifacts'][0]['path']).parent;cfg=json.loads((archive/'flasher_args.json').read_text())
if action=='inspect':
 assert board=='bridge'
 end=max(int(offset,0)+(archive/name.replace('/','__')).stat().st_size for offset,name in cfg['flash_files'].items())
 start=0x1000;out=E/'raw/bridge_identity_readback.bin'
 run('readback_bridge_before',[*base,'read_flash',hex(start),str(end-start),out])
 data=out.read_bytes();parts=[]
 for offset,name in cfg['flash_files'].items():
  f=archive/name.replace('/','__');a=int(offset,0)-start;raw=data[a:a+f.stat().st_size];h=hashlib.sha256(raw).hexdigest()
  parts.append({'offset':offset,'name':name,'bytes':len(raw),'sha256':h,'expected_sha256':sha(f),'match':raw==f.read_bytes()})
 result={'parts':parts,'all_selected_images_match':all(p['match'] for p in parts),'flashed':False,'readback_sha256':sha(out)}
 (E/'bridge_retention_check.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
else:
 if board=='bridge':assert not json.loads((E/'bridge_retention_check.json').read_text())['all_selected_images_match'],'Matching Bridge must be retained'
 if board=='hand':run('identify_hand',[*base,'read_mac'])
 else:assert json.loads((E/'identity_bridge.json').read_text())['mac']==mac
 args=[*base,'write_flash',*cfg['write_flash_args']]
 for offset,name in sorted(cfg['flash_files'].items(),key=lambda x:int(x[0],0)):args += [offset,archive/name.replace('/','__')]
 run('flash_'+board,args);assert (E/'logs'/('flash_'+board+'.txt')).read_text().count('Hash of data verified.')==3
 print('FLASH/VERIFY',board,'PASS',flush=True)
