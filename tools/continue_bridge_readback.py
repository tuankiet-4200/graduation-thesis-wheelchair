"""Resumable manual Bridge readback-only verification, then STM32; no Hand IO.
Validated old regions reused; fresh reads16KiB, durable receipt after each PASS.
"""
import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import sys
import traceback
from types import SimpleNamespace
import recover_hand_final as x

d=x.d;f=x.f;R=x.R
SOURCE=x.OLD.parent/'hand_final_continue_20261221_03'
RESUME_SOURCE=x.OLD.parent/'hand_final_readback_continue_20261221_04'
SESSION=x.OLD.parent/'hand_final_readback_resume_20261221_05'
PREP=R/'docs/testing/evidence/M10_HAND_FINAL/bridge_readback_preparation_20261221_04'
INVENTORY=PREP/'write_verified_abort_inventory.json'
INVENTORY_SHA='0259b02a1e5bdd66a9261c707298225f33610ea7be474e58b31a1128a50c73fd'
REGION=65536
NEW_REGION=16384
LEGACY_PRODUCER='74cf4360cca85112018d3adfbb21bf88f759200fde1d3056a98d445b3da7e7e4'


def durable_save(path,value):
    temp=Path(str(path)+'.tmp')
    with temp.open('w') as stream:
        json.dump(value,stream,indent=2);stream.write('\n');stream.flush();os.fsync(stream.fileno())
    os.replace(temp,path)
    fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)


def durable_file(path):
    with path.open('rb') as stream:os.fsync(stream.fileno())


def load_resume(source,image,allow_mock=False,seen=None):
    """Local validation only. Never trust display progress or the partial aggregate."""
    source=source.resolve();seen=set() if seen is None else set(seen)
    d.need(R in source.parents and source not in seen,'Invalid/cyclic resume source')
    seen.add(source)
    pin=d.load(source/'pins.json');state=d.load(source/'bridge/result.json')
    d.need(pin.get('mock_only') is False or allow_mock,'Mock progress cannot authorize hardware')
    d.need(pin['readback_helper_sha256'] in (LEGACY_PRODUCER,d.sha(__file__)) and
           pin['helper_sha256']==d.sha(f.__file__)==x.PARENT_SHA and
           pin['manifest_sha256']==f.MANIFEST_SHA and pin['images']['bridge']==[image] and
           pin['source03_inventory_sha256']==INVENTORY_SHA and pin['Bridge_baud']==19200 and
           pin['Bridge_method']=='manual/readback-only','Resume producer/candidate provenance mismatch')
    d.need((source/'ABORT.json').exists() and d.load(source/'exit.json')['actual_exit'] in (1,130) and
           not (source/'stm32/write.once').exists(),'Resume requires closed interrupted session before STM32')
    d.need(not (source/'bridge/mismatch_regions.json').exists(),'Known flash mismatch requires review, not transport resume')
    connection=d.load(source/'bridge/connection.json')
    d.need(state.get('write_performed') is False and state.get('erase_performed') is False and
           state['verified_write_retained_from']==str(SOURCE) and state['MAC']==d.MAC['bridge'] and
           state['settings_ROM']['baudrate']==state['settings_stub']['baudrate']==19200 and
           connection['method']=='manual' and connection['sync']=='FRESH_ROM_PASS' and
           connection['settings']['baudrate']==19200,'Resume device/read-only provenance mismatch')
    expected=(R/image['path']).read_bytes();position=0;records=[]
    for record in state['regions']:
        n=record['bytes'];path=Path(record['path']).resolve();address=record['address']
        d.need(isinstance(n,int) and 0<n<=REGION and address==0x10000+position and
               position+n<=len(expected) and path.is_relative_to((source/'bridge').resolve()),
               'Resume address/gap/overlap/bounds mismatch')
        raw=path.read_bytes();digest=hashlib.sha256(raw).hexdigest()
        d.need(len(raw)==n==record['actual_bytes'] and record['byte_identity'] is True and
               digest==record['sha256']==record['expected_sha256'] and raw==expected[position:position+n],
               'Resume file/size/hash/byte identity mismatch')
        records.append(dict(record));position+=n
    if pin.get('resume_from'):
        d.need(d.load(source/'operator_authorization.json').get('Bridge_no_intervening_flash_or_erase') is True,
               'No unchanged-flash attestation for cached progress')
        parent=load_resume(Path(pin['resume_from']),image,allow_mock,seen)
        d.need(parent['pins_sha256']==pin['resume_source_pins_sha256'] and
               parent['receipt_sha256']==pin['resume_source_receipt_sha256'] and
               len(records)>=len(parent['records']),'Resume parent changed or inherited proof missing')
        for record,prior in zip(records,parent['records']):
            link=record.get('reused_from',{})
            d.need(all(record[k]==prior[k] for k in ('address','bytes','sha256')) and
                   link.get('session')==str(parent['source']) and link.get('path')==prior['path'],
                   'Reused region provenance chain mismatch')
        for record in records[len(parent['records']):]:
            d.need(record['bytes']<=NEW_REGION and not record.get('reused_from'),'Fresh region contract changed')
    else:
        d.need(pin['readback_helper_sha256']==LEGACY_PRODUCER,'New producer requires parent provenance')
    d.need(position>0,'No durable verified regions; use prior resume source')
    return dict(source=source,records=records,verified_bytes=position,
        pins_sha256=d.sha(source/'pins.json'),receipt_sha256=d.sha(source/'bridge/result.json'))


def inputs():
    x.preserved();x.failed_bridge_connection_preserved()
    d.need(d.sha(INVENTORY)==INVENTORY_SHA,'Write-verified failure inventory changed')
    inventory=d.load(INVENTORY)
    d.need({str(q.relative_to(R)) for q in SOURCE.rglob('*') if q.is_file()}==set(inventory),'Source03 file set changed')
    for name,item in inventory.items():
        q=R/name;d.need(q.stat().st_size==item['bytes'] and d.sha(q)==item['sha256'],'Source03 evidence changed')
    _,images=f.checks();image=images['bridge'][0];state=d.load(SOURCE/'bridge/result.json')
    d.need((SOURCE/'ABORT.json').exists() and d.load(SOURCE/'exit.json')['actual_exit']==1 and
           state['MAC']==d.MAC['bridge'] and state.get('write_verification_returned') is True and
           state['stage']=='SUPPORTED_FULL_READBACK_ONCE' and not (SOURCE/'stm32/write.once').exists(),
           'Bridge write verification/prior scope not proven')
    pin=d.load(SOURCE/'pins.json')
    d.need(pin.get('mock_only') is False and pin['helper_sha256']==x.PARENT_SHA and
           d.sha(PREP/'before_recover_hand_final.py')==pin['recovery_helper_sha256'] and
           pin['images']['bridge']==[image] and
           'Wrote 816880 bytes' in (SOURCE/'deployment.log').read_text() and
           'Hash of data verified.' in (SOURCE/'deployment.log').read_text(),'Wrong source write/artifact')
    return images


class ReadOnlyBridge(x.BridgeBootHardware):
    def __init__(self,session,prompt=input):super().__init__(session,'manual',prompt,baud=19200)
    def preflight(self,role):
        d.need(role=='bridge','Read-only adapter is Bridge-only')
        return super().preflight(role)
    def flash(self,*args):raise RuntimeError('Bridge flash writing forbidden in readback continuation')
    def read_region(self,chip,address,size,dest):
        _,cmds,_,_=d.modules()
        d.need(0<size<=REGION and 0x10000<=address and address+size<=0x10000+816880,'Read out of application bounds')
        cmds.read_flash(chip,SimpleNamespace(address=address,size=size,filename=str(dest),no_progress=True))


def verify_bridge(p,image,hw,resume=None):
    out=p/'bridge';chip=None;expected=(R/image['path']).read_bytes()
    d.need(len(expected)==image['bytes'] and hashlib.sha256(expected).hexdigest()==image['sha256'],'Loaded candidate changed')
    state=dict(role='bridge',status='INCOMPLETE',readbacks={},regions=[],write_performed=False,erase_performed=False,
        verified_write_retained_from=str(SOURCE),application_reset_requested=False)
    def event(name,**kw):
        state['stage']=name;durable_save(out/'result.json',state)
        d.append(out/'operations.jsonl',dict(utc=d.UTC(),event=name,**kw))
    try:
        d.save(out/'usb_preflight.json',hw.preflight('bridge'))
        d.once(out/'readback.once',dict(utc=d.UTC(),baud=19200,maximum_region_bytes=NEW_REGION if resume else REGION))
        event('MANUAL_ROM_CONNECT_ONCE');chip=hw.connect('bridge')
        mac=':'.join(f'{n:02x}' for n in chip.read_mac());state['MAC']=mac
        d.need(mac==d.MAC['bridge'],'Wrong Bridge ROM MAC; no stub or read')
        state['settings_ROM']=hw.settings(chip);event('ACTUAL_ROM_MAC_PASS',MAC=mac)
        chip=chip.run_stub();d.need(chip.IS_STUB,'Readback stub unavailable; no reconnect')
        chip.flash_set_parameters(2*1024*1024);state['settings_stub']=hw.settings(chip)
        dest=out/'application_readback.bin'
        with dest.open('xb') as full:
            start=0
            if resume:
                for old in resume['records']:
                    region=out/f'read_{old["address"]:08x}.bin';shutil.copyfile(old['path'],region);durable_file(region)
                    record=dict(old);record['path']=str(region)
                    record['reused_from']=dict(session=str(resume['source']),path=old['path'])
                    state['regions'].append(record);full.write(region.read_bytes());start+=old['bytes']
                full.flush();os.fsync(full.fileno());event('VALIDATED_REGIONS_REUSED',bytes=start,next_address=hex(0x10000+start))
                print(f'REUSED — {start} byte đã xác minh; đọc tiếp từ {hex(0x10000+start)}, không đọc lại prefix.',flush=True)
            limit=NEW_REGION if resume else REGION
            for offset in range(start,len(expected),limit):
                address=int(image['offset'],16)+offset;wanted=expected[offset:offset+limit]
                region=out/f'read_{address:08x}.bin'
                event('READ_REGION_ONCE',address=hex(address),bytes=len(wanted))
                hw.read_region(chip,address,len(wanted),region)
                actual=region.read_bytes() if region.exists() else b''
                record=dict(address=address,bytes=len(wanted),actual_bytes=len(actual),path=str(region),
                    sha256=hashlib.sha256(actual).hexdigest(),expected_sha256=hashlib.sha256(wanted).hexdigest(),
                    byte_identity=actual==wanted)
                state['last_read_attempt']=record;durable_save(out/'result.json',state)
                d.need(len(actual)==len(wanted),'Short/missing Bridge read region; stop, no retry')
                if actual!=wanted:
                    bad={}
                    for i,(a,b) in enumerate(zip(actual,wanted)):
                        if a!=b:
                            pos=address+i;sector=pos//4096*4096
                            item=bad.setdefault(sector,dict(sector=hex(sector),differing_bytes=0,first_address=hex(pos)))
                            item['differing_bytes']+=1;item['last_address']=hex(pos)
                    d.save(out/'mismatch_regions.json',dict(read_address=hex(address),read_bytes=len(wanted),
                        affected_sectors=list(bad.values()),actual_file=str(region),recovery_write_performed=False))
                    print('MISMATCH — vùng',hex(address),'có',len(bad),'sector khác; dừng trước STM32.',flush=True)
                    raise RuntimeError('Actual Bridge byte mismatch; no recovery write authorized')
                durable_file(region)
                state['regions'].append(record);durable_save(out/'result.json',state)
                full.write(actual);full.flush();os.fsync(full.fileno())
                print(f'VERIFIED — {hex(address)}, {len(actual)} byte PASS; tiến độ đã lưu.',flush=True)
        d.need(dest.stat().st_size==image['bytes'] and d.sha(dest)==image['sha256'] and dest.read_bytes()==expected,
               'Complete Bridge application byte/SHA256 mismatch')
        state['readbacks'][image['offset']]=dict(path=str(dest),bytes=dest.stat().st_size,sha256=d.sha(dest),
            scope='Validated inherited regions +fresh nonoverlapping SDK reads; full application; no retry')
        if resume:load_resume(resume['source'],image,allow_mock=getattr(hw,'mock_only',False))
        event('FULL_APPLICATION_BYTE_SHA256_PASS')
        chip.hard_reset();state['application_reset_requested']=True
        state['status']='FULL_APPLICATION_IDENTITY_PASS';event('BRIDGE_READBACK_IDENTITY_PASS')
    finally:
        if chip is not None:chip._port.close()
        durable_save(out/'result.json',state)


def main(argv=None,bridge_factory=None,stm_factory=None,prompt=input):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--session',type=Path,default=SESSION)
    ap.add_argument('--resume-from',type=Path,default=RESUME_SOURCE)
    ap.add_argument('--plan',action='store_true');a=ap.parse_args(argv)
    d.need((bridge_factory is None)==(stm_factory is None),'Both test adapters required; no partial mock/real fallback')
    images=inputs();x.sdk(True)  # Existing supported read API/config25s; no Hand hardware action.
    mock=bridge_factory is not None
    hand,path=x.retained_hand(x.SECTOR_HAND,allow_mock=mock)
    resume=load_resume(a.resume_from,images['bridge'][0],allow_mock=mock)
    if a.plan:
        print('OFFLINE PASS —',resume['verified_bytes'],'verified cached bytes; next',hex(0x10000+resume['verified_bytes']),'; fresh16KiB regions. No hardware.');return 0
    p=a.session.resolve();d.need(R in p.parents and not p.exists(),'Fresh project session required; no retry/overwrite')
    print('VM RỜI/cutoff OFF. Đóng Voice/serial/debugger. Hand giữ nguyên. Chỉ Bridge BOOT/EN khi hiện ACTION.\n'
          'Bridge chỉ đọc ở19200; sau full identity PASS mới nạp STM32. Không erase/write Bridge.\n'
          'Xác nhận Bridge chưa bị nạp/xóa từ source03 và các readback đã lưu.',flush=True)
    d.need(prompt('Gõ READ BRIDGE THEN STM32 VM OFF để cho phép một lượt: ')=='READ BRIDGE THEN STM32 VM OFF',
           'No operator authorization; no IO')
    p.mkdir(parents=True,exist_ok=False)
    for role in ('hand','bridge','stm32'):(p/role).mkdir()
    d.save(p/'pins.json',dict(helper_sha256=d.sha(f.__file__),readback_helper_sha256=d.sha(__file__),
        manifest_sha256=f.MANIFEST_SHA,source03_inventory_sha256=INVENTORY_SHA,mock_only=mock,
        Bridge_baud=19200,Bridge_method='manual/readback-only',Bridge_region_bytes=NEW_REGION,images=images,
        resume_from=str(resume['source']),resume_source_pins_sha256=resume['pins_sha256'],
        resume_source_receipt_sha256=resume['receipt_sha256']))
    d.save(p/'operator_authorization.json',dict(utc=d.UTC(),typed='READ BRIDGE THEN STM32 VM OFF',
        VM='PHYSICALLY DISCONNECTED',Bridge_no_intervening_flash_or_erase=True))
    copied=p/'hand/application_readback.bin';shutil.copyfile(path,copied)
    d.need(d.sha(copied)==images['hand'][0]['sha256'],'Retained Hand copy mismatch')
    hand['readbacks']['0x10000']['path']=str(copied);hand.update(retained_from=str(x.SECTOR_HAND),retained_receipt_only=True)
    d.save(p/'hand/result.json',hand)
    d.save(p/'retained_hand_identity.json',dict(source=str(x.SECTOR_HAND),new_hand_IO=False,
        source_application_sha256=d.sha(path)))
    code=0
    prior=signal.signal(signal.SIGALRM,lambda *_:(_ for _ in ()).throw(TimeoutError('Readback/deployment bootloader budget exceeded; no retry')))
    class Tee:
        def __init__(self,file):self.file=file
        def write(self,text):self.file.write(text);self.file.flush();sys.__stdout__.write(text);sys.__stdout__.flush();return len(text)
        def flush(self):self.file.flush();sys.__stdout__.flush()
    try:
        with (p/'deployment.log').open('x') as log,contextlib.redirect_stdout(Tee(log)),contextlib.redirect_stderr(Tee(log)):
            try:
                signal.alarm(1200)
                verify_bridge(p,images['bridge'][0],bridge_factory(p) if mock else ReadOnlyBridge(p,prompt),resume)
                signal.alarm(0)
                d.need(d.load(p/'bridge/result.json')['status']=='FULL_APPLICATION_IDENTITY_PASS','Bridge not PASS; no STM32')
                print('VERIFIED — Bridge full816880-byte identity PASS. Tiếp STM32; không ghi lại Bridge.',flush=True)
                f.run(p,images,stm_factory(p) if mock else f.Hardware(),roles=('stm32',))
                x.retained_hand(x.SECTOR_HAND,allow_mock=mock);inputs()
                result=d.load(p/'result.json');result.update(status='THREE_APPLICATION_IDENTITIES_PASS',
                    roles=['hand','bridge','stm32'],programmed_this_session=['stm32'],Bridge_action='READBACK_ONLY',
                    retained_hand=str(x.SECTOR_HAND),retained_Bridge_write=str(SOURCE))
                d.save(p/'result.json',result)
            except BaseException as exc:
                code=130 if isinstance(exc,KeyboardInterrupt) else 1
                d.latch(p,'Bridge_readback_then_STM32',type(exc).__name__+': '+str(exc));traceback.print_exc()
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,prior);d.save(p/'exit.json',dict(actual_exit=code,utc=d.UTC()))
    print('PASS — THREE_APPLICATION_IDENTITIES_PASS; Hand retained, Bridge read-only, STM32 deployed.' if not code else
          'ABORT — giữ VM rời; không retry/rollback/recovery write.', 'Evidence:',p,flush=True)
    return code


if __name__=='__main__':raise SystemExit(main())
