#!/usr/bin/env python3
"""One Bridge readback-only recovery. --verify-local is strictly device-free.
No flash-write/erase/reset/stub-upload or baud-change operation. Requires the
existing flasher stub still reachable at38400; otherwise stop without fallback.
"""
from pathlib import Path
import argparse
import contextlib
import datetime
import hashlib
import io
import json
import re
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace

R=Path(__file__).resolve().parents[1]
MAC='38:3e:51:cb:11:dc'
APP_SHA='ce99b123914aad4f6b8e1d2db81851a69dfd384523ad4add61c40f01fc69dce2'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
digest=lambda data:hashlib.sha256(data).hexdigest()
utc=lambda:datetime.datetime.now(datetime.timezone.utc).isoformat()

def save(path,value):
    temp=path.with_suffix('.tmp');temp.write_text(json.dumps(value,indent=2)+'\n');temp.replace(path)

def esp_modules():
    import esptool
    from esptool.targets.esp32 import ESP32ROM
    from esptool.cmds import _update_image_flash_params
    assert esptool.__version__=='4.13.0','Use installed pinned IDF esptool4.13.0'
    return ESP32ROM,_update_image_flash_params

def parts(manifest):
    v=json.loads(manifest.read_text())
    for rec in [*v['profiles'].values(),*v['esp_builds'].values()]:
        for a in rec['artifacts']:
            p=R/a['path'];assert p.stat().st_size==a['bytes'] and sha(p)==a['sha256'],'Artifact changed: '+a['path']
    files={Path(a['path']).name:a for a in v['esp_builds']['bridge']['artifacts']}
    args=json.loads((R/files['flasher_args.json']['path']).read_text())
    assert args['write_flash_args']==['--flash_mode','dio','--flash_size','2MB','--flash_freq','40m']
    assert {int(x,0) for x in args['flash_files']}=={0x1000,0x8000,0x10000}
    rom,transform=esp_modules();result=[]
    for offset,name in sorted(args['flash_files'].items(),key=lambda x:int(x[0],0)):
        a=files[name.replace('/','__')];raw=(R/a['path']).read_bytes()
        with contextlib.redirect_stdout(io.StringIO()):
            data=transform(rom,int(offset,0),SimpleNamespace(chip='esp32',flash_mode='dio',flash_freq='40m',flash_size='2MB'),raw)
        changed=[i for i,(x,y) in enumerate(zip(raw,data)) if x!=y]
        assert len(data)==len(raw)
        result.append({'address':int(offset,0),'artifact':a,'expected_sha256':digest(data),'header_changed_offsets':changed,'data':data})
    app=next(p for p in result if p['address']==0x10000)
    assert len(app['data'])==808832 and app['artifact']['sha256']==APP_SHA
    return result,args

def local_path(directory,name):
    p=(directory/name).resolve();assert p.is_relative_to(directory),'Source path escape'
    return p

def mac_check(text):
    values=re.findall(r'MAC:\s*([0-9a-fA-F:]{17})',text)
    assert values and all(v.lower()==MAC for v in values),'Missing/wrong Bridge MAC'

def inspect(manifest,source):
    manifest=manifest.resolve();source=source.resolve();pp,args=parts(manifest)
    s=json.loads((source/'result.json').read_text());records=json.loads((source/'bridge_flash.json').read_text())
    assert s['VM']=='OFF' and s['mode']=='flash-bridge-only' and s['manifest_sha256']==sha(manifest)
    writes=[(i,c) for i,c in enumerate(records) if 'write_flash' in c['argv']]
    assert len(writes)==1 and writes[0][1]['exit_code']==0,'No unique completed write; cannot resume identity'
    wi,w=writes[0];expected=['write_flash',*args['write_flash_args']]
    for p in pp:expected += [hex(p['address']),str(R/p['artifact']['path'])]
    assert w['argv'][w['argv'].index('write_flash'):]==expected,'Write provenance mismatch'
    old_port=w['argv'][w['argv'].index('--port')+1]
    for c in records:
        assert sha(local_path(source,c['log']))==c['sha256'],'Prior log changed'
        assert c['argv'][c['argv'].index('--port')+1]==old_port
        assert c['argv'][c['argv'].index('--baud')+1]=='38400'
        assert c['argv'][c['argv'].index('--chip')+1]=='esp32'
        if c['exit_code']==0:mac_check(local_path(source,c['log']).read_text(errors='replace'))
    assert any('read_mac' in c['argv'] and c['exit_code']==0 for c in records[:wi])
    text=local_path(source,w['log']).read_text(errors='replace')
    assert text.count('Hash of data verified.')==3 and 'esptool.py v4.13.0' in text
    for p in pp:assert re.search(r'Wrote '+str(len(p['data']))+r' bytes(?: \([^)]*\))? at 0x'+format(p['address'],'08x')+r'\b',text)
    chunks=[];excluded=[]
    for i,c in enumerate(records):
        a=c['argv']
        if 'read_flash' not in a:continue
        j=a.index('read_flash');address=int(a[j+1],0);length=int(a[j+2],0)
        part=next((p for p in pp if p['address']<=address and address+length<=p['address']+len(p['data'])),None)
        assert part is not None and length>0,'Read outside required regions'
        if c['exit_code']!=0:
            excluded.append({'address':address,'requested_bytes':length,'log':c['log'],'exit_code':c['exit_code'],'reason':'Entire failed read excluded; no salvaging/trimming partial bytes'})
            continue
        file=local_path(source,a[j+3]);data=file.read_bytes();offset=address-part['address']
        assert len(data)==length and data==part['data'][offset:offset+length],'Complete chunk identity mismatch'
        assert re.search(r'Read '+str(length)+r' bytes at 0x'+format(address,'08x'),local_path(source,c['log']).read_text(errors='replace'))
        chunks.append({'address':address,'bytes':length,'sha256':sha(file),'source_file':str(file),'source_command':i,'region':part['address']})
    chunks.sort(key=lambda x:x['address'])
    assert all(a['address']+a['bytes']<=b['address'] for a,b in zip(chunks,chunks[1:])),'Overlapping reused chunks'
    for p in pp:
        file=source/f'bridge_{hex(p["address"])}_readback.bin'
        if file.exists():
            prefix=b''.join(local_path(source,c['source_file']).read_bytes() for c in chunks if c['region']==p['address'])
            assert file.read_bytes()==prefix==p['data'][:len(prefix)],'Joined readback prefix mismatch'
    missing=[]
    for p in pp:
        at=p['address'];end=at+len(p['data'])
        for c in [c for c in chunks if c['region']==p['address']]:
            if at<c['address']:missing.append({'address':at,'bytes':c['address']-at,'region':p['address']})
            at=c['address']+c['bytes']
        if at<end:missing.append({'address':at,'bytes':end-at,'region':p['address']})
    requests=[]
    for interval in missing:
        at=interval['address'];end=at+interval['bytes']
        while at<end:
            length=min(4096,end-at);requests.append({'address':at,'bytes':length,'region':interval['region']});at+=length
    return {'manifest':str(manifest),'manifest_sha256':sha(manifest),'source':str(source),'source_result_sha256':sha(source/'result.json'),
        'source_metadata_sha256':sha(source/'bridge_flash.json'),'write_status':'PASS: prior exit0/all3 hashes/address+length verified','write_log_sha256':w['sha256'],
        'MAC':MAC,'port':old_port,'esptool_version':'4.13.0','baud':38400,'before':'no_reset','after':'close only; no reset','connect_attempts':1,
        'regions':[{k:v for k,v in p.items() if k!='data'} for p in pp],'reused_chunks':chunks,'excluded_reads':excluded,'missing':missing,'requests':requests,
        'scope':'Existing complete chunks reused after byte comparison. Historical prefix + present missing reads; assumes no intervening flash writes. Not an all-live readback or runtime acceptance.'},pp

def connect_existing(plan):
    rom,_=esp_modules();import serial
    port=serial.Serial(port=None,baudrate=38400,timeout=3,exclusive=True)
    port.dtr=False;port.rts=False;port.port=plan['port'];port.open()
    try:
        esp=rom(port,38400);esp.connect(mode='no_reset',attempts=1)
        assert esp.sync_stub_detected,'Existing flasher stub unavailable; stop. No reset/upload/reflash fallback.'
        return rom.STUB_CLASS(esp)
    except BaseException:port.close();raise

def execute(plan,pp,out,connector=connect_existing):
    state={'status':'INCOMPLETE','VM':'OFF','write_performed':False,'erase_performed':False,'reset_performed':False,
           'live_mac_verified':False,'chunks':[],'full_readbacks':{},'operations':[]}
    device=None
    def checkpoint():save(out/'readback_state.json',state)
    try:
        cache={}
        for c in plan['reused_chunks']:
            file=Path(c['source_file']);data=file.read_bytes();assert digest(data)==c['sha256']
            dest=out/f'chunk_{c["address"]:08x}.bin';dest.write_bytes(data)
            item={**c,'file':dest.name,'reused':True};cache[c['address']]=item;state['chunks'].append(item)
        checkpoint();device=connector(plan)
        observed=':'.join(f'{x:02x}' for x in device.read_mac());state['observed_mac']=observed
        assert observed==MAC,'Live Bridge MAC mismatch; no flash reads performed'
        state['live_mac_verified']=True;checkpoint()
        for request in plan['requests']:
            item={**request,'at_utc':utc(),'status':'IN PROGRESS'};state['operations'].append(item);checkpoint()
            data=device.read_flash(request['address'],request['bytes'])
            part=next(p for p in pp if p['address']==request['region']);offset=request['address']-part['address']
            assert len(data)==request['bytes'] and data==part['data'][offset:offset+len(data)],'Readback mismatch/short read; stop'
            dest=out/f'chunk_{request["address"]:08x}.bin';dest.write_bytes(data)
            item.update(status='VERIFIED',file=dest.name,sha256=digest(data));cache[request['address']]=item
            state['chunks'].append({**item,'reused':False});checkpoint();print(f'Verified missing read {hex(request["address"])} +{len(data)}',flush=True)
        for part in pp:
            at=part['address'];end=at+len(part['data']);dest=out/f'bridge_{hex(at)}_readback.bin'
            with dest.open('xb') as joined:
                while at<end:
                    c=cache[at];joined.write((out/c['file']).read_bytes());at+=c['bytes']
            assert dest.stat().st_size==len(part['data']) and sha(dest)==part['expected_sha256']
            state['full_readbacks'][hex(part['address'])]={'bytes':dest.stat().st_size,'sha256':sha(dest),'file':dest.name,'status':'FULL BYTE IDENTITY PASS (verified cache + missing reads)'}
        assert len(state['full_readbacks'])==3
        state['status']='BRIDGE MAC / PRIOR WRITE / COMPLETE BYTE IDENTITY PASS'
    except BaseException as e:
        state['error']=f'{type(e).__name__}: {e}'
        if state['operations'] and state['operations'][-1]['status']=='IN PROGRESS':
            state['operations'][-1]['status']='FAILED/UNCERTAIN; not reusable'
        raise
    finally:
        if device is not None:device._port.close() # Never reset/run application after read.
        checkpoint()
    return state

def main():
    p=argparse.ArgumentParser(description=__doc__);mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--verify-local',action='store_true');mode.add_argument('--readback-only',action='store_true');mode.add_argument('--worker',type=Path,help=argparse.SUPPRESS)
    p.add_argument('--manifest',type=Path);p.add_argument('--readback-from',type=Path);p.add_argument('--session',type=Path)
    p.add_argument('--vm-off-confirmed',action='store_true');a=p.parse_args()
    if a.worker:
        out=a.worker.resolve();saved=json.loads((out/'plan.json').read_text());plan,pp=inspect(Path(saved['manifest']),Path(saved['source']))
        assert plan==saved,'Inputs changed after preparation';execute(plan,pp,out);return
    if not a.manifest or not a.readback_from:p.error('--manifest and --readback-from required')
    plan,pp=inspect(a.manifest,a.readback_from)
    if a.verify_local:print(json.dumps(plan,indent=2));return
    if not a.vm_off_confirmed or not a.session:p.error('--readback-only requires --vm-off-confirmed and --session')
    session=a.session.resolve();assert not session.is_relative_to(a.readback_from.resolve()),'Recovery must be separate'
    assert not any(session.glob('readback_bridge_*')),'Controlled attempt already exists; stop, no automatic second attempt'
    session.mkdir(parents=True,exist_ok=True);out=Path(tempfile.mkdtemp(prefix='readback_bridge_',dir=session));save(out/'plan.json',plan)
    cmd=[sys.executable,'-B',str(Path(__file__).resolve()),'--worker',str(out)]
    started=time.monotonic();code=None
    try:
        proc=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=180);data=proc.stdout;code=proc.returncode
    except subprocess.TimeoutExpired as e:data=e.output or b'';code=124
    except KeyboardInterrupt:data=b'Operator interruption\n';code=130
    (out/'worker.log').write_bytes(data)
    state=json.loads((out/'readback_state.json').read_text()) if (out/'readback_state.json').exists() else {}
    complete=code==0 and state.get('live_mac_verified') and len(state.get('full_readbacks',{}))==3
    result={'status':'BRIDGE MAC / PRIOR WRITE / COMPLETE BYTE IDENTITY PASS' if complete else 'READBACK INCOMPLETE; STOP, no retry',
        'manifest_sha256':plan['manifest_sha256'],'source_directory':plan['source'],'source_metadata_sha256':plan['source_metadata_sha256'],
        'source_result_sha256':plan['source_result_sha256'],'prior_write':plan['write_status'],'write_performed':False,'erase_performed':False,'reset_performed':False,
        'VM':'OFF','live_mac_verified':state.get('live_mac_verified',False),'full_readbacks':state.get('full_readbacks',{}),
        'error':state.get('error'),
        'worker':{'argv':cmd,'exit_code':code,'timeout_s':180,'elapsed_s':time.monotonic()-started},'limits':plan['scope']}
    save(out/'result.json',result)
    save(out/'operator_manifest.json',{'manifest_sha256':plan['manifest_sha256'],'files':{f.name:{'bytes':f.stat().st_size,'sha256':sha(f)} for f in out.iterdir() if f.is_file() and f.name!='operator_manifest.json'}})
    print(data.decode(errors='replace'));print(result['status'],'Evidence:',out)
    print('VM stays OFF. Stub left running; no application reset/start, no powered operation.')
    if not complete:raise SystemExit(1)

if __name__=='__main__':main()
