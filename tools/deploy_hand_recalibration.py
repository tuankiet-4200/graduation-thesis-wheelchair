"""Operator-only Hand candidate, read-first sector deployment + plain VM-OFF RX/RAM.

Uses retained ESP32 ROM/no-compress writer and supported stub read_flash unchanged.
plan is file/API only. No Bridge/STM32 flash, mode command, ARM, START or retries.
"""
import argparse
import contextlib
import hashlib
import io
from pathlib import Path
import signal
import sys
import tempfile
import time
import traceback
import recover_hand_rom as rom_helper
import hand_final_acceptance as accepted

d=rom_helper.d;R=d.R
BUILD=R/'docs/testing/evidence/M10_HAND_RECAL/build_20261222_01'
MANIFEST=BUILD/'deployment_manifest.json'
ROOT=accepted.SESSION.parent/'hand_recalibration_20261222_01'
BASE=0x10000;SECTOR=4096
APP_BYTES=783168
APP_SHA256='3e8efccb416ac3da8e8026c6e5e3bb1d74bcc0ec48e949b843bdb2e8b0301ac9'
ROLLBACK_SHA256='56f487f3eaeb4a6e5269da16d2c342df7d044b6436c6b5736c6bf59751ba7666'


def inputs():
    m=d.load(MANIFEST)
    d.need(m['affected_boards']==['hand'] and m['status']=='BUILT_NOT_DEPLOYED','Wrong candidate scope')
    for name,item in m['files'].items():
        q=R/name;d.need(q.stat().st_size==item['bytes'] and d.sha(q)==item['sha256'],'Changed reviewed input: '+name)
    for name,expected in m['installed_tool_SHA256'].items():
        d.need(d.sha(name)==expected,'Installed esptool changed: '+name)
    accepted.validate() # Preserve original mixed-method identities and rollback, file-only.
    image=m['image'];d.need(image['offset']=='0x10000' and 0<image['bytes']<=0x100000,'Application outside existing partition')
    d.need((image['bytes'],image['sha256'])==(APP_BYTES,APP_SHA256) and
           (m['rollback']['bytes'],m['rollback']['sha256'])==(780592,ROLLBACK_SHA256),'Unexpected candidate/rollback identity')
    return m,image


def sdk():
    # Reuse supported API/config verification, not the old one-off recovery's
    # historical helper pin (that receipt predates consolidated acceptance).
    rom_helper.old.sdk(True) # Existing esptool4.13 / retry1 / timeout25.
    _,cmds,_,chip=d.modules()
    d.need(chip.CHIP_NAME=='ESP32' and chip.FLASH_WRITE_SIZE==1024,'Reviewed ESP32 ROM writer required')
    return dict(esptool='4.13.0',baud=19200,method='ROM no-compress4KiB files /1024byte blocks',
                readback='supported RAM-stub read_flash; full bytes/SHA256 +preserved neighbors')


def plan_sectors(before,candidate):
    end=(BASE+len(candidate)+SECTOR-1)//SECTOR*SECTOR
    d.need(0<len(candidate)<=0x100000 and len(before)==end+SECTOR,'Complete preservation span required before planning')
    desired=bytearray(before);desired[BASE:BASE+len(candidate)]=candidate
    rows=[dict(address=address,bytes=SECTOR,matches=before[address:address+SECTOR]==desired[address:address+SECTOR])
          for address in range(BASE,end,SECTOR)]
    return bytes(desired),rows


class Hardware(rom_helper.Hardware):
    def write_sector(self,chip,image,end):
        address=int(image['offset'],16);data=(R/image['path']).read_bytes()
        d.need(BASE<=address<end and address%SECTOR==0 and len(data)==image['bytes']==SECTOR,'Exact app sector required')
        d.need(not chip.IS_STUB and chip.FLASH_WRITE_SIZE==1024 and chip.get_erase_size(address,SECTOR)==SECTOR,
               'ESP32 ROM exact-sector erase contract required')
        _,cmds,_,_=d.modules()
        with contextlib.redirect_stdout(io.StringIO()):actual=cmds._update_image_flash_params(chip,address,d.args_for([],[]),data)
        d.need(actual==data and d.sha(R/image['path'])==image['sha256'],'Sector payload/transform mismatch')
        return self.write(chip,image) # Supported SDK ROM erase/write/MD5, retries1.


def deploy(p,image,hw,prompt):
    out=p/'hand';out.mkdir();chip=None
    end=(BASE+image['bytes']+SECTOR-1)//SECTOR*SECTOR;span=end+SECTOR
    candidate=(R/image['path']).read_bytes()
    state=dict(status='INCOMPLETE',written_sectors=[],write_may_have_occurred=False)
    def event(name,**fields):
        state['stage']=name;d.save(out/'result.json',state)
        d.append(out/'operations.jsonl',dict(utc=d.UTC(),event=name,**fields))
    def connect():
        device=hw.connect()
        try:
            mac=':'.join(f'{v:02x}' for v in device.read_mac())
            d.need(mac==d.MAC['hand'],'Wrong Hand MAC; no flash access')
            state['MAC']=mac;state['chip']=hw.chip_identity(device,image)
            settings=hw.settings(device);hw.attach(device)
            d.append(out/'connections.jsonl',dict(utc=d.UTC(),MAC=mac,settings=settings,chip=state['chip']))
            return device
        except BaseException:device._port.close();raise
    def read_span(name):
        file=out/(name+'.bin');hw.read_image(chip,dict(offset='0x0',bytes=span),file)
        d.need(file.stat().st_size==span,'Incomplete span; no write/missing-sector assumptions')
        d.save(out/(name+'.json'),dict(offset=0,bytes=span,sha256=d.sha(file),settings=hw.settings(chip)))
        return file.read_bytes()
    try:
        d.save(out/'usb.json',hw.preflight());d.once(p/'attempt.once',dict(utc=d.UTC()))
        event('READ_FIRST_ROM_MAC');chip=connect();chip=chip.run_stub();d.need(chip.IS_STUB,'Read-only stub missing')
        chip.flash_set_parameters(2*1024*1024)
        event('FULL_PRESERVATION_SPAN_BEFORE',bytes=span);before=read_span('before_span')
        desired,rows=plan_sectors(before,candidate);dirty=[x for x in rows if not x['matches']]
        d.save(out/'sector_plan.json',dict(rows=rows,mismatch_count=len(dirty),match_count=len(rows)-len(dirty),image=image))
        print(f'VERIFIED — {len(rows)-len(dirty)}/{len(rows)} sector đã đúng; chỉ ghi {len(dirty)} sector khác. NVS/boot/partition/tail giữ nguyên.',flush=True)
        if dirty:
            folder=out/'sectors';folder.mkdir();images=[]
            for row in dirty:
                address=row['address'];file=folder/f'{address:08x}.bin';file.write_bytes(desired[address:address+SECTOR])
                images.append(dict(offset=hex(address),path=str(file.relative_to(R)),bytes=SECTOR,sha256=d.sha(file)))
            d.save(out/'write_plan.json',images)
            d.need(prompt(f'VM RỜI. Enter cho phép ghi đúng {len(dirty)} sector khác; input khác hủy: ')== '', 'No sector write authorization')
            d.save(out/'write_authorization.json',dict(utc=d.UTC(),sector_count=len(dirty),plan_SHA256=d.sha(out/'write_plan.json')))
            # Planned handoff: ROM writer1024 avoids stub16KiB write padding.
            event('PLANNED_STUB_READ_TO_ROM_WRITE_HANDOFF');chip._port.close();chip=None
            hw.preflight();chip=connect()
            for item in images:
                d.once(folder/(item['offset']+'.once'),dict(utc=d.UTC()))
                state['write_may_have_occurred']=True;event('WRITE_MISMATCHED_SECTOR',offset=item['offset'],settings=hw.settings(chip))
                proof=hw.write_sector(chip,item,end)
                state['written_sectors'].append(dict(offset=item['offset'],ROM_MD5=proof))
                event('SECTOR_MD5_PASS',offset=item['offset'])
            chip=chip.run_stub();d.need(chip.IS_STUB,'Final read stub unavailable; no retry')
            chip.flash_set_parameters(2*1024*1024);event('FULL_SPAN_AFTER');after=read_span('after_span')
        else:after=before
        d.need(after==desired,'App/preserved-neighbor mismatch; no application reset')
        file=out/'application_readback.bin';file.write_bytes(after[BASE:BASE+image['bytes']])
        d.need(file.stat().st_size==image['bytes'] and d.sha(file)==image['sha256'] and file.read_bytes()==candidate,'Full byte/SHA256 identity failed')
        state.update(readback=dict(path=str(file.relative_to(R)),bytes=file.stat().st_size,sha256=d.sha(file)),
                     preserved_neighbors=True,matched_before=len(rows)-len(dirty))
        event('FULL_APPLICATION_IDENTITY_AND_PRESERVATION_PASS');chip.hard_reset()
        state.update(status='HAND_RECAL_APPLICATION_IDENTITY_PASS',application_reset_requested=True)
    finally:
        if chip is not None:chip._port.close()
        d.save(out/'result.json',state)


def deployed(p):
    m,image=inputs();pin=d.load(p/'pins.json')
    d.need(not pin.get('rollback') and not (p/'ABORT.json').exists() and pin['mock_only'] is False and d.load(p/'exit.json')['actual_exit']==0,'Candidate deployment not accepted; no observation')
    d.need(pin['manifest_sha256']==d.sha(MANIFEST) and pin['helper_sha256']==d.sha(__file__),'Deployment pins changed')
    result=d.load(p/'hand/result.json');file=R/result['readback']['path']
    d.need(result['status']=='HAND_RECAL_APPLICATION_IDENTITY_PASS' and result['MAC']==d.MAC['hand'] and
           result['preserved_neighbors'] and result['application_reset_requested'] and file.resolve().is_relative_to(p.resolve()) and
           file.stat().st_size==image['bytes'] and d.sha(file)==image['sha256'],'Hand application identity receipt incomplete')
    return m


def observe(p,seconds):
    deployed(p)
    import observe_hand_final_powered as obs
    from m10_rf5_console_init import open_console
    from m10_rf5_serial_rx import clean
    v=obs.inputs();d.need(30<=seconds<=600,'RX/RAM budget30..600s')
    d.need(input('VM RÚT/cutoff OFF, Voice/UDP apps đóng. Enter cho phép Hand RX +RAM observer: ')== '', 'No observation authorization')
    out=Path(tempfile.mkdtemp(prefix='vmoff_',dir=p));port=None;initial=None;code=0;status='OBSERVATION_BUDGET_ONLY';buffer=b'';last_print=0
    reader=obs.Reader(out,v['snapshot'],v['hand_diagnostics']);monitor=obs.Observe(v['snapshot']['version']);started=time.monotonic()
    try:
        io=d.Hardware();d.save(out/'usb.json',{role:io.preflight(role) for role in ('hand','stm32')})
        port=open_console('hand');d.save(out/'serial_settings.json',dict(settings=port.get_settings(),setup=port.m10_connection_setup))
        print('WAIT — Hand RX +central RAM; VM phải RỜI. Không START/ARM. Chỉ thao tác gesture khi thấy OUTPUT-OFF BASELINE PASS.',flush=True)
        while time.monotonic()-started<seconds:
            raw=port.read(16384)
            if raw:
                with (out/'hand.bin').open('ab') as f:f.write(raw)
                d.append(out/'rx.jsonl',dict(utc=d.UTC(),monotonic_s=time.monotonic(),hex=raw.hex()));buffer+=raw
                while b'\n' in buffer:
                    line,buffer=buffer.split(b'\n',1);line=clean(line)
                    if any(x in line for x in ('manual_cal','hand_mode','panic','Brownout','Guru Meditation')):print(line,flush=True)
                    elif 'CONTROL_INPUT' in line and time.monotonic()-last_print>=5:
                        print(line,flush=True);last_print=time.monotonic()
                if len(buffer)>65536:buffer=b'' # Incomplete startup bytes retained, not strict serial admission.
            s,h=reader.sample();d.append(out/'snapshots.jsonl',dict(utc=d.UTC(),snapshot=s,diagnostics=h))
            d.need(obs.off(s) and s['command']==s['intent']==0 and s['stationary_ms']>=200 and
                   s['speed_left_millirpm']==s['speed_right_millirpm']==0,'Not stationary/output-off; keep VM disconnected')
            for line in monitor.feed(s,h):print(line,flush=True)
            if initial is None:
                initial=s.copy();d.save(out/'initial.json',dict(snapshot=s,diagnostics=h))
                baseline=p/'vmoff_baseline.json'
                if baseline.exists():
                    old=d.load(baseline)
                    d.need(all(s[k]==old[k] for k in ('starts','icr_starts','comm_hard','uart_errors','parse_errors','overflows')) and
                           0<((s['tick']-old['tick'])&0xffffffff)<0x80000000,
                           'Central reset/new START/error since first VM-OFF baseline; preserve evidence')
                else:d.save(baseline,s)
                print('OUTPUT-OFF BASELINE PASS — ghi START cumulative; cần delta0. Có thể làm calibration/mode gestures theo runbook, không nghiêng để chạy.',flush=True)
            d.need(all(s[k]==initial[k] for k in ('starts','icr_starts')),'Unexpected new START during VM-OFF validation')
            time.sleep(.2)
    except KeyboardInterrupt:code=130;status='INTENTIONAL_OPERATOR_CLOSURE'
    except BaseException as exc:
        code=1;status=type(exc).__name__+': '+str(exc);d.latch(out,'VM_OFF_observer',status);print('ABORT — VM vẫn phải rút. '+status,flush=True)
    finally:
        if port is not None:port.close()
        d.save(out/'result.json',dict(status=status,actual_exit=code,host_serial_TX=0,hardware_functional_verdict='OFFLINE_REVIEW_REQUIRED',initial=initial,ended_utc=d.UTC()))
        print('Evidence:',out,flush=True)
    return code


def main(argv=None,hw_factory=None,prompt=input):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('action',choices=('plan','deploy','rollback','observe'))
    ap.add_argument('--session',type=Path,default=ROOT);ap.add_argument('--seconds',type=float,default=300)
    a=ap.parse_args(argv);m,image=inputs();p=a.session.resolve()
    if a.action=='observe':return observe(p,a.seconds)
    rollback=a.action=='rollback'
    if rollback:
        image=m['rollback']
        if a.session==ROOT:p=ROOT.with_name(ROOT.name+'_rollback')
    sdk()
    if a.action=='plan':print('OFFLINE PASS — Hand-only pinned app, ROM19200/4KiB sectors, rollback retained; no device IO.');return 0
    d.need(R in p.parents and not p.exists(),'Fresh project session required; no retry/overwrite')
    print('VM RỜI/cutoffOFF. Chỉ Hand MAC38:18:2b:2e:e9:d4 by-path0:4. Đóng apps/console, giữ cáp cố định.\n'
          'Đọc trước → ghi sector khác bằng ROM19200 → full readback. Có planned Hand-only ROM handoff; không Bridge/STM.',flush=True)
    authorization='ROLLBACK HAND VM OFF' if rollback else 'HAND RECAL VM OFF'
    if rollback:print('ROLLBACK chỉ sau review/approval riêng: giữ NVS, reference hiện có; không tự quay lui.',flush=True)
    d.need(prompt('Gõ '+authorization+' để cho phép đúng một lượt: ')==authorization,'No deployment authorization; no IO')
    p.mkdir(parents=True);d.save(p/'pins.json',dict(helper_sha256=d.sha(__file__),manifest_sha256=d.sha(MANIFEST),mock_only=hw_factory is not None,image=image,rollback=rollback))
    old=signal.signal(signal.SIGALRM,lambda *_:(_ for _ in ()).throw(TimeoutError('Bootloader2400s budget; no retry')));code=0
    class Tee:
        def __init__(self,f):self.f=f
        def write(self,s):self.f.write(s);self.f.flush();sys.__stdout__.write(s);sys.__stdout__.flush();return len(s)
        def flush(self):self.f.flush();sys.__stdout__.flush()
    try:
        with (p/'deployment.log').open('x') as f,contextlib.redirect_stdout(Tee(f)),contextlib.redirect_stderr(Tee(f)):
            try:
                signal.alarm(2400);deploy(p,image,hw_factory() if hw_factory else Hardware(d.PORT['hand']),prompt)
            except BaseException as exc:
                code=130 if isinstance(exc,KeyboardInterrupt) else 1;d.latch(p,'Hand_recal_deploy',type(exc).__name__+': '+str(exc));traceback.print_exc()
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,old);d.save(p/'exit.json',dict(actual_exit=code,utc=d.UTC()))
    print('PASS — HAND_RECAL_APPLICATION_IDENTITY_PASS; VM giữ rời.' if not code else 'ABORT — giữ VM rời; không retry/rollback.', 'Evidence:',p,flush=True)
    return code


if __name__=='__main__':raise SystemExit(main())
