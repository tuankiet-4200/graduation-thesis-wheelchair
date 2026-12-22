"""Operator Hand recovery: verified read first, write only differing aligned4KiB sectors.
Uses installed esptool4.13 ROM no-compress writer; no full rewrite or erase-all fallback.
"""
import argparse
import contextlib
import hashlib
import io
from pathlib import Path
import signal
import sys
import traceback
import recover_hand_rom as previous

d=previous.d;R=previous.R
PREP=R/'docs/testing/evidence/M10_HAND_FINAL/hand_sector_preparation_20261221_01'
INVENTORY=PREP/'failed_attempts_inventory.json'
INVENTORY_SHA='f5aa4c136e9c76c4c206288481d014ea3e98b1fe2766d549998e787b6d6c3ee5'
SESSION=previous.SESSION.parent/'hand_final_sector_recover_20261221_01'
BASE=0x10000;SIZE=780592;SECTOR=4096
END=(BASE+SIZE+SECTOR-1)//SECTOR*SECTOR
# Existing partition table: NVS9000..EFFF, PHYF000..FFFF, app10000..10FFFF.
# One contiguous read also preserves boot/partition/NVS and a sector beyond app footprint.
SPAN_END=END+SECTOR


def inputs():
    image=previous.inputs()
    d.need(d.sha(INVENTORY)==INVENTORY_SHA,'Three-attempt inventory changed')
    saved=d.load(INVENTORY)
    roots=(previous.old.OLD,previous.old.RECOVERY,previous.SESSION)
    d.need({str(q.relative_to(R)) for root in roots for q in root.rglob('*') if q.is_file()}==set(saved),'Failed attempts file set changed')
    for name,item in saved.items():
        q=R/name;d.need(q.stat().st_size==item['bytes'] and d.sha(q)==item['sha256'],'Historical attempt changed: '+name)
    d.need((previous.SESSION/'ABORT.json').exists() and d.load(previous.SESSION/'exit.json')['actual_exit']==1,'Third ABORT missing')
    d.need(image['offset']=='0x10000' and image['bytes']==SIZE,'Wrong candidate bounds')
    return image


def plan_sectors(before,candidate):
    d.need(len(before)==SPAN_END and len(candidate)==SIZE,'Complete initial read required; missing bytes cannot authorize erase')
    desired=bytearray(before);desired[BASE:BASE+SIZE]=candidate
    records=[]
    for address in range(BASE,END,SECTOR):
        actual=before[address:address+SECTOR];wanted=bytes(desired[address:address+SECTOR])
        records.append(dict(address=address,bytes=SECTOR,matches=actual==wanted,
            differing_bytes=sum(a!=b for a,b in zip(actual,wanted))))
    return bytes(desired),records


class Hardware(previous.Hardware):
    def write_sector(self,chip,image):
        address=int(image['offset'],16);data=(R/image['path']).read_bytes()
        d.need(BASE<=address<END and address%SECTOR==0 and image['bytes']==len(data)==SECTOR,
               'Sector write out of bounds/alignment')
        d.need(not chip.IS_STUB and chip.CHIP_NAME=='ESP32' and chip.FLASH_WRITE_SIZE==1024 and
               chip.get_erase_size(address,SECTOR)==SECTOR,'ESP32 ROM exact-sector erase contract required')
        d.need(d.sha(R/image['path'])==image['sha256'],'Sector payload changed')
        _,cmds,_,_=d.modules()
        with contextlib.redirect_stdout(io.StringIO()):
            transformed=cmds._update_image_flash_params(chip,address,d.args_for([],[]),data)
        d.need(transformed==data,'write_flash would alter sector data')
        # All payloads4KiB, hence exactly four1KiB blocks, no padding outside sector.
        return super().write(chip,image)


def perform(p,image,hw,authorize):
    out=p/'hand';chip=None
    state=dict(role='hand',status='INCOMPLETE',readbacks={},written_sectors=[],write_may_have_occurred=False)
    candidate=(R/image['path']).read_bytes()
    d.need(len(candidate)==SIZE and hashlib.sha256(candidate).hexdigest()==image['sha256'],'Loaded candidate identity mismatch')
    def event(name,**kw):
        state['stage']=name;d.save(out/'result.json',state)
        d.append(out/'operations.jsonl',dict(utc=d.UTC(),event=name,**kw))
    def connect_identity():
        device=hw.connect()
        try:
            mac=':'.join(f'{v:02x}' for v in device.read_mac())
            d.need(mac==d.MAC['hand'],'Wrong Hand MAC; no flash access')
            state['MAC']=mac;state['actual_chip']=hw.chip_identity(device,image)
            hw.settings(device);hw.attach(device)
            return device
        except BaseException:
            device._port.close();raise
    def read_span(name):
        dest=out/(name+'.bin')
        hw.read_image(chip,dict(offset='0x0',bytes=SPAN_END),dest)
        d.need(dest.is_file() and dest.stat().st_size==SPAN_END,'Incomplete read; no missing-sector assumptions')
        d.save(out/(name+'.json'),dict(offset=0,bytes=SPAN_END,sha256=d.sha(dest),settings=hw.settings(chip),
            SDK='esptool.cmds.read_flash, stub transfer digest checked'))
        return dest.read_bytes()
    try:
        d.save(out/'usb_preflight.json',hw.preflight())
        d.once(p/'attempt.once',dict(utc=d.UTC()))
        event('READ_ONLY_ROM_IDENTITY');chip=connect_identity()
        state['settings_ROM_initial']=hw.settings(chip)
        chip=chip.run_stub();d.need(chip.IS_STUB,'Initial read stub unavailable')
        chip.flash_set_parameters(2*1024*1024)
        event('READ_ONLY_FULL_SPAN_BEFORE',bytes=SPAN_END);before=read_span('before_span')
        desired,records=plan_sectors(before,candidate);dirty=[q for q in records if not q['matches']]
        plan=dict(application_offset=BASE,application_bytes=SIZE,sector_bytes=SECTOR,
            sectors=records,mismatch_count=len(dirty),match_count=len(records)-len(dirty),
            final_sector_application_bytes=SIZE%SECTOR,final_sector_preserved_tail_bytes=END-(BASE+SIZE),
            outside_write_preservation='Full0..D0000 read; all bytes except actual application must remain identical')
        d.save(out/'sector_plan.json',plan)
        print(f'VERIFIED — readback đủ; {plan["match_count"]}/191 sector khớp, {len(dirty)} sector cần sửa. Không dùng mốc81%.',flush=True)
        d.need(len(dirty)<len(records),'All191 sectors differ; stop for review instead of silently rewriting whole app')
        if dirty:
            sector_dir=out/'sectors';sector_dir.mkdir()
            images=[]
            for q in dirty:
                address=q['address'];file=sector_dir/f'{address:08x}.bin';file.write_bytes(desired[address:address+SECTOR])
                images.append(dict(offset=hex(address),path=str(file.relative_to(R)),bytes=SECTOR,sha256=d.sha(file)))
            d.save(out/'write_plan.json',images)
            d.need(authorize(f'VM RỜI. Enter cho phép ghi đúng {len(dirty)} sector sai; mọi input khác dừng: ')== '',
                   'No exact-sector write authorization; flash unchanged')
            d.save(out/'sector_write_authorization.json',dict(utc=d.UTC(),count=len(dirty),write_plan_sha256=d.sha(out/'write_plan.json')))
            # Planned handoff, not a retry: standard ROM writer cannot safely be substituted
            # with the16KiB stub writer for4KiB files (stub pads beyond file boundaries).
            event('PLANNED_STUB_READ_TO_ROM_WRITE_HANDOFF')
            chip._port.close();chip=None
            hw.preflight();chip=connect_identity();state['settings_ROM_write']=hw.settings(chip)
            for sector in images:
                address=int(sector['offset'],16)
                d.once(sector_dir/f'{address:08x}.once',dict(utc=d.UTC()))
                state['write_may_have_occurred']=True
                event('WRITE_ONE_MISMATCHED_SECTOR',offset=sector['offset'],bytes=SECTOR)
                proof=hw.write_sector(chip,sector)
                state['written_sectors'].append(dict(offset=sector['offset'],ROM_MD5=proof))
                event('SECTOR_MD5_PASS',offset=sector['offset'])
            chip=chip.run_stub();d.need(chip.IS_STUB,'Final read stub unavailable; no reconnect')
            chip.flash_set_parameters(2*1024*1024)
            event('FULL_SPAN_AFTER_PARTIAL_WRITE');after=read_span('after_span')
        else:
            after=before
            state['zero_write_identity']=True
        # Check full app AND every unchanged sector, boot/partition/NVS, final tail and guard.
        if after!=desired:
            d.save(out/'final_mismatches.json',dict(application_diff=sum(a!=b for a,b in zip(after[BASE:BASE+SIZE],candidate)),
                outside_application_diff=sum(a!=b for a,b in zip(after[:BASE]+after[BASE+SIZE:],before[:BASE]+before[BASE+SIZE:]))))
        d.need(after==desired,'Final identity/preserved-neighbor mismatch; no application reset')
        final=out/'application_readback.bin';final.write_bytes(after[BASE:BASE+SIZE])
        d.need(final.stat().st_size==SIZE and d.sha(final)==image['sha256'] and final.read_bytes()==candidate,'Final application byte/SHA256 mismatch')
        state['readbacks'][image['offset']]=dict(path=str(final),bytes=SIZE,sha256=d.sha(final),
            source_span='after_span.bin' if dirty else 'before_span.bin',scope='Exact slice of full SDK flash read')
        state['preserved_neighbors_verified']=True;state['mismatched_sectors']=len(dirty)
        event('FULL_IDENTITY_AND_PRESERVATION_PASS');chip.hard_reset();state['application_reset_requested']=True
        state['status']='FULL_APPLICATION_IDENTITY_PASS'
    finally:
        if chip is not None:chip._port.close()
        d.save(out/'result.json',state)


def main(argv=None,hw_factory=None,prompt=input):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=('plan','recover'));ap.add_argument('--session',type=Path,default=SESSION)
    ap.add_argument('--port',default=d.PORT['hand']);a=ap.parse_args(argv)
    image=inputs();contract=previous.sdk()
    if a.action=='plan':
        print('OFFLINE API PASS — initial read required; sector4096/ROMblock1024, final tail preserved; no hardware.');return 0
    p=a.session.resolve();d.need(R in p.parents and not p.exists(),'Fresh project session required; no retry/overwrite')
    print('CHỜ PHÊ DUYỆT. VM RỜI/cutoffOFF; Hand thả/yên; đóng Voice/serial/debugger.\n'
          'Chỉ Hand MAC38:18:2b:2e:e9:d4, by-path '+a.port+'.\n'
          'Đọc trước → hiện số sector sai → Enter cho phép ghi; không tự full rewrite.',flush=True)
    d.need(prompt('Gõ SECTOR HAND VM OFF để cho phép lượt này: ')=='SECTOR HAND VM OFF','No operator authorization; no IO')
    p.mkdir(parents=True,exist_ok=False);(p/'hand').mkdir()
    d.save(p/'pins.json',dict(helper_sha256=d.sha(__file__),ROM_helper_sha256=d.sha(previous.__file__),
        manifest_sha256=previous.f.MANIFEST_SHA,history_inventory_sha256=INVENTORY_SHA,
        mock_only=hw_factory is not None,image=image,method='ROM/no-compress4096byte files, standard1024byte blocks',
        baud=19200,control_deadlines='UNCHANGED',bootloader_budget_s=2400,port=a.port))
    d.save(p/'operator_authorization.json',dict(utc=d.UTC(),typed='SECTOR HAND VM OFF',VM='PHYSICALLY DISCONNECTED'))
    prior=signal.signal(signal.SIGALRM,lambda *_:(_ for _ in ()).throw(TimeoutError('Sector recovery2400s bootloader budget; no retry')))
    code=0
    class Tee:
        def __init__(self,file):self.file=file
        def write(self,text):self.file.write(text);self.file.flush();sys.__stdout__.write(text);sys.__stdout__.flush();return len(text)
        def flush(self):self.file.flush();sys.__stdout__.flush()
    try:
        with (p/'deployment.log').open('x') as log,contextlib.redirect_stdout(Tee(log)),contextlib.redirect_stderr(Tee(log)):
            try:
                signal.alarm(2400)
                perform(p,image,hw_factory() if hw_factory else Hardware(a.port),prompt)
                d.save(p/'result.json',dict(status='HAND_SECTOR_APPLICATION_IDENTITY_PASS',roles=['hand'],
                    mock_only=hw_factory is not None,bridge_stm32_deployed=False,functional_verdict='NOT TESTED'))
            except BaseException as exc:
                code=130 if isinstance(exc,KeyboardInterrupt) else 1
                d.latch(p,'Hand_sector_recovery',type(exc).__name__+': '+str(exc));traceback.print_exc()
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,prior);d.save(p/'exit.json',dict(actual_exit=code,utc=d.UTC()))
    print('PASS — HAND SECTOR APPLICATION IDENTITY PASS; giữ VM rời, chưa Bridge/STM32.' if not code else
          'ABORT — VM rời; không retry/rollback.', 'Evidence:',p,flush=True)
    return code


if __name__=='__main__':raise SystemExit(main())
