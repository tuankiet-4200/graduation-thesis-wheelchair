"""Hand flash READBACK only. Serial allowlist: read_mac/read_flash; never write/erase.
Original write evidence is inspected offline; all output uses a new session.
"""
from pathlib import Path
import datetime,hashlib,json,os,re,subprocess,tempfile,time
R=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
utc=lambda:datetime.datetime.now(datetime.timezone.utc).isoformat()

def save(path,value):
    temp=path.with_suffix(path.suffix+'.tmp')
    with temp.open('w') as f:
        f.write(json.dumps(value,indent=2)+'\n');f.flush();os.fsync(f.fileno())
    temp.replace(path)

def parts(v):
    files={Path(a['path']).name:a for a in v['esp_builds']['hand']['artifacts']}
    args=json.loads((R/files['flasher_args.json']['path']).read_text())
    assert {int(x,0) for x in args['flash_files']}=={0x1000,0x8000,0x10000},'Unexpected flash offsets'
    result=[]
    for offset,name in sorted(args['flash_files'].items(),key=lambda x:int(x[0],0)):
        a=files[name.replace('/','__')];p=R/a['path']
        assert p.stat().st_size==a['bytes'] and sha(p)==a['sha256'],'Candidate artifact changed'
        result.append({'address':int(offset,0),'artifact':a,'path':p,'data':p.read_bytes()})
    return result,args

def mac_check(text,mac):
    seen=re.findall(r'MAC:\s*([0-9a-fA-F:]{17})',text)
    assert seen and all(x.lower()==mac.lower() for x in seen),'Hand MAC mismatch/missing'

def inside(directory,name):
    p=(directory/name).resolve()
    assert directory==p.parent or directory in p.parents,'Evidence path escapes source directory'
    return p

def verify_write(v,manifest,directory,mac):
    directory=directory.resolve();result=directory/'result.json';metadata=directory/'hand_flash.json'
    s=json.loads(result.read_text());records=json.loads(metadata.read_text());pp,args=parts(v)
    assert s['mode']=='flash-hand-only' and s['VM']=='OFF' and s['manifest_sha256']==sha(manifest),'Prior Hand write manifest/mode mismatch'
    writes=[(i,c) for i,c in enumerate(records) if 'write_flash' in c['argv']]
    assert len(writes)==1 and writes[0][1]['exit_code']==0,'No unique successful prior Hand write'
    wi,w=writes[0];port=None
    for i,c in enumerate(records):
        log=inside(directory,c['log']);assert sha(log)==c['sha256'],'Prior command log changed'
        a=c['argv'];assert a[a.index('--chip')+1]=='esp32'
        this_port=a[a.index('--port')+1];port=this_port if port is None else port
        assert this_port==port,'Mixed peer ports in Hand evidence'
        if c['exit_code']==0:mac_check(log.read_text(errors='replace'),mac)
    assert any('read_mac' in c['argv'] and c['exit_code']==0 for c in records[:wi]),'No preceding successful MAC check'
    expected=['write_flash',*args['write_flash_args']]
    for p in pp:expected += [hex(p['address']),str(p['path'])]
    assert w['argv'][w['argv'].index('write_flash'):]==expected,'Prior write offsets/arguments/artifacts differ'
    text=inside(directory,w['log']).read_text(errors='replace')
    assert text.count('Hash of data verified.')==len(pp),'Prior write hash verification incomplete'
    for p in pp:
        assert re.search(r'Wrote '+str(len(p['data']))+r' bytes(?: \([^)]*\))? at 0x'+format(p['address'],'08x')+r'\b',text),'Prior write byte count/address mismatch'
    return {'directory':str(directory),'result_sha256':sha(result),'hand_flash_sha256':sha(metadata),'write_log_sha256':w['sha256'],'write_record_index':wi,'port_at_write':port,'mac':mac,'status':'WRITE PASS; prior exit0 and all esptool hashes verified'},records

def validate_chunk(pp,address,length,file):
    p=next((p for p in pp if p['address']<=address and address+length<=p['address']+len(p['data'])),None)
    assert p is not None and length>0,'Chunk outside required artifacts'
    data=file.read_bytes();offset=address-p['address']
    assert len(data)==length,'Chunk length mismatch; no trimming permitted'
    assert data==p['data'][offset:offset+length],'Chunk differs from candidate artifact bytes'
    return p,{'address':address,'bytes':length,'sha256':sha(file),'part_address':p['address']}

def inspect_source(v,manifest,directory,mac):
    """Offline validation; no serial commands. A failed read is never reusable."""
    directory=directory.resolve();pp,_=parts(v);state_file=directory/'readback_state.json';chunks=[];excluded=[]
    if state_file.exists():
        s=json.loads(state_file.read_text());assert s['mode']=='hand-readback-resume' and s['manifest_sha256']==sha(manifest) and s['mac']==mac and s['source_validation_pass'],'Resume source not validated for this candidate/Hand'
        origin,records=verify_write(v,manifest,Path(s['write_evidence']['directory']),mac)
        assert origin==s['write_evidence'],'Original write evidence changed since resume'
        inventory=json.loads((directory/'operator_manifest.json').read_text());assert inventory['manifest_sha256']==sha(manifest)
        for name,a in inventory['files'].items():
            p=inside(directory,name);assert p.stat().st_size==a['bytes'] and sha(p)==a['sha256'],'Resume evidence changed: '+name
        for c in s['chunks']:
            assert c['verified'] and c['exit_code']==0,'Unverified chunk in resume state'
            file=inside(directory,c['file']);_,verified=validate_chunk(pp,c['address'],c['bytes'],file)
            assert verified['sha256']==c['sha256'],'Cached chunk hash changed'
            chunks.append((verified,file))
    else:
        origin,records=verify_write(v,manifest,directory,mac)
        for i,c in enumerate(records):
            a=c['argv']
            if 'read_flash' not in a:continue
            at=a.index('read_flash');address=int(a[at+1],0);length=int(a[at+2],0)
            if c['exit_code']!=0:
                excluded.append({'address':address,'requested_bytes':length,'exit_code':c['exit_code'],'reason':'Failed read; entire payload excluded, never trimmed'})
                continue
            file=inside(directory,a[at+3]);_,verified=validate_chunk(pp,address,length,file)
            chunks.append((verified,file))
    chunks.sort(key=lambda x:x[0]['address'])
    assert all(a[0]['address']+a[0]['bytes']<=b[0]['address'] for a,b in zip(chunks,chunks[1:])),'Overlapping cached chunks'
    return origin,chunks,excluded

def resume(v,manifest,source,session,port,mac,baud=38400,timeout=300,chunk=32768):
    assert 0<chunk<=32768 and baud>0 and timeout>0,'Readback bounds invalid'
    source=source.resolve();session=session.resolve()
    assert not(session==source or source in session.parents),'Keep new output separate from original evidence'
    session.mkdir(parents=True,exist_ok=True)
    out=Path(tempfile.mkdtemp(prefix='readback_hand_',dir=session));pp,_=parts(v);cache={}
    state={'mode':'hand-readback-resume','manifest_sha256':sha(manifest),'mac':mac,'port':port,'VM':'OFF',
           'write_performed':False,'erase_performed':False,'source_validation_pass':False,'write_evidence':None,
           'source_directory':str(source),'chunks':[],'commands':[],'excluded_reads':[],'full_readbacks':{}}
    error=None;live_mac=False
    def checkpoint():save(out/'readback_state.json',state)
    def run(tail):
        assert tail and tail[0] in ['read_mac','read_flash'],'Read-only command allowlist violation'
        assert (tail[0]=='read_mac' and len(tail)==1) or (tail[0]=='read_flash' and len(tail)==4 and 0<int(tail[2])<=chunk),'Invalid bounded read command'
        cmd=['bash','-c','source "$1/export.sh" >/dev/null && shift && exec python -m esptool "$@"','hand-readback-operator',str(Path.home()/'esp/esp-idf'),'--chip','esp32','--port',port,'--baud',str(baud),*map(str,tail)]
        entry={'argv':cmd,'at_utc':utc(),'timeout_s':timeout,'exit_code':None};state['commands'].append(entry);checkpoint();start=time.monotonic()
        try:
            p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=timeout);data=p.stdout;code=p.returncode
        except subprocess.TimeoutExpired as ex:data=ex.output or b'';code=124
        except OSError as ex:data=str(ex).encode();code=127
        except KeyboardInterrupt:data=b'Interrupted by operator\n';code=130
        log=out/f'hand_read_{len(state["commands"])-1:03d}.txt';log.write_bytes(data)
        entry.update(log=log.name,sha256=sha(log),exit_code=code,elapsed_s=time.monotonic()-start);checkpoint()
        if code:raise RuntimeError(f'Hand read command failed ({code}); stop, no retry')
        text=data.decode(errors='replace');mac_check(text,mac);return text
    try:
        origin,chunks,excluded=inspect_source(v,manifest,source,mac)
        state['write_evidence']=origin;state['excluded_reads']=excluded
        for c,file in chunks:
            part=c['part_address'];dest=out/f'hand_{hex(part)}_chunk_{c["address"]-part:08x}.bin'
            with dest.open('xb') as f:f.write(file.read_bytes())
            entry={**c,'file':dest.name,'verified':True,'exit_code':0,'reused_from':str(file)}
            state['chunks'].append(entry);cache[c['address']]=entry
        state['source_validation_pass']=True;checkpoint()
        run(['read_mac']);live_mac=True
        for part in pp:
            at=part['address'];end=at+len(part['data'])
            while at<end:
                if at in cache:at+=cache[at]['bytes'];continue
                stop=min([c for c in cache if at<c<end]+[end]);length=min(chunk,stop-at)
                dest=out/f'hand_{hex(part["address"])}_chunk_{at-part["address"]:08x}.bin'
                run(['read_flash',hex(at),length,dest])
                _,c=validate_chunk(pp,at,length,dest)
                entry={**c,'file':dest.name,'verified':True,'exit_code':0,'read_command_index':len(state['commands'])-1}
                state['chunks'].append(entry);cache[at]=entry;checkpoint();print(f'Hand verified read {hex(at)} +{length} bytes',flush=True);at+=length
            dest=out/f'hand_{hex(part["address"])}_readback.bin';at=part['address']
            with dest.open('xb') as f:
                while at<end:
                    c=cache[at];f.write((out/c['file']).read_bytes());at+=c['bytes']
            assert dest.stat().st_size==part['artifact']['bytes'] and sha(dest)==part['artifact']['sha256'],'Full readback SHA256 mismatch'
            state['full_readbacks'][hex(part['address'])]={'file':dest.name,'bytes':dest.stat().st_size,'sha256':sha(dest),'status':'FULL READBACK PASS'};checkpoint()
    except (Exception,KeyboardInterrupt) as ex:error=str(ex) or 'Interrupted'
    finally:
        checkpoint();complete=error is None and len(state['full_readbacks'])==len(pp)
        result={'status':'HAND MAC/FLASH/FULL READBACK PASS' if complete else 'PRIOR WRITE PASS; READBACK INCOMPLETE' if state['write_evidence'] else 'WRITE EVIDENCE / SOURCE VALIDATION FAILED',
                'mode':'hand-readback-resume','manifest_sha256':sha(manifest),'VM':'OFF','write_performed':False,'erase_performed':False,
                'write_status':'PASS (verified prior write)' if state['write_evidence'] else 'NOT VERIFIED','readback_status':'FULL READBACK PASS' if complete else 'INCOMPLETE',
                'write_evidence':state['write_evidence'],'full_readbacks':state['full_readbacks'],'live_hand_mac_verified':live_mac,
                'esp_baud':baud,'esp_timeout_s':timeout,'esp_read_chunk':chunk,'completed_esp':['hand'] if complete else [],'error':error,
                'scope':'No flash/erase/STM32/Bridge operation in this session. Prior write and present full readback are distinct. Esptool connection/read may reset Hand; recalibrate Neutral8s after final read.'}
        save(out/'result.json',result)
        save(out/'operator_manifest.json',{'manifest_sha256':sha(manifest),'files':{p.name:{'bytes':p.stat().st_size,'sha256':sha(p)} for p in out.iterdir() if p.is_file() and p.name!='operator_manifest.json'}})
        print(('Prior WRITE PASS; all full readback SHA256 PASS.' if complete else 'STOP: '+str(error))+f' No write/erase performed. Evidence: {out}',flush=True)
    if error:raise RuntimeError(str(error)+f'; resume evidence: {out}')
    return out
