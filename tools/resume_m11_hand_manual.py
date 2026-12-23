"""Hand-only manual BOOT/EN continuation; frozen phase/sector readers unchanged.
Every fresh ROM connection requires operator BOOT/EN, including group16 handoffs.
No automatic reset fallback, retry, STM32/Bridge IO or parser changes.
"""
import argparse
from pathlib import Path
import resume_m11_hand_phase as phase

d=phase.d;R=phase.R
SOURCE=phase.SOURCE
DEFAULT=SOURCE.with_name('mode_release_hand_manual_20261223_08')
PREP=R/'docs/testing/evidence/M11/mode_hand_manual_20261223_08'
PHASE_SHA='8152258ba471aa3b0fd456d552d667155247cb08e6b25232315b6652a6e094ad'
METHOD='MANUAL_ONLY_ROM115200_TO19200'
original_header=phase.header


def header(p,image,mock):
    pin,h=original_header(p,image,mock)
    records=sorted((p/'hand_stage/hand').glob('rom_connect_*.json'))
    manual=pin.get('manual_connector_sha256') or pin.get('connection_method')==METHOD or any(d.load(q).get('method')==METHOD for q in records)
    if manual:
        d.need(pin['manual_connector_sha256']==d.sha(__file__) and pin.get('connection_method')==METHOD,
               'Manual connector provenance changed')
        d.need(bool(records) or mock,'Manual ROM receipts missing')
        for q in records:
            v=d.load(q)
            d.need(v['connector_sha256']==d.sha(__file__) and v['method']==METHOD and
                   v['automatic_fallback'] is False and v['reset_sequences']==0 and
                   v['connect_attempts']==1 and v['sync_mode']=='no_reset','Manual-only policy changed')
            if v.get('status')=='ROM115200_TO19200_IDENTITY_PASS':
                d.need(v['manual_boot_attested'] is True and v['chip_magic']=='0xf01d83' and
                       v['MAC_115200']==v['MAC_19200']==d.MAC['hand'] and
                       v['opened_settings']['baudrate']==115200 and v['bulk_settings']['baudrate']==19200,
                       'Manual ROM identity/settings changed')
    return pin,h


class Hardware(phase.Hardware):
    operator_prompt=staticmethod(input)

    def __init__(self,stage,image,resume=None):
        super().__init__(stage,image,resume)
        pin=d.load(stage.parent/'pins.json')
        pin.update(manual_connector_sha256=d.sha(__file__),connection_method=METHOD)
        phase.old.durable_save(stage.parent/'pins.json',pin)

    def fresh_rom(self):
        import serial
        _,_,loader,rom=d.modules()
        folder=self.session/'hand'
        count=len(list(folder.glob('rom_connect_*.json')))+1
        file=folder/f'rom_connect_{count}.json'
        record=dict(utc=d.UTC(),method=METHOD,connector_sha256=d.sha(__file__),
                    by_path=d.PORT['hand'],start_baud=115200,bulk_baud=19200,
                    connect_attempts=1,sync_mode='no_reset',automatic_fallback=False,
                    reset_sequences=0,flash_IO=False,status='INCOMPLETE')
        port=serial.Serial(port=None,baudrate=115200,timeout=3,exclusive=True,
                           bytesize=8,parity='N',stopbits=1,xonxoff=False,rtscts=False,dsrdtr=False)
        port.dtr=False;port.rts=False;port.port=d.PORT['hand']
        try:
            # Open BEFORE manual boot: any electrical open transient precedes
            # the operator-controlled ROM entry. No reset strategy is invoked.
            port.open();record['opened_settings']=port.get_settings();d.save(file,record)
            d.need(port.baudrate==115200,'Initial115200 not configured')
            print(f'ACTION — HAND ROM #{count}: giữ BOOT, nhấn/thả EN, chờ1giây, thả BOOT. VM RỜI. Không chạm STM32/Bridge.',flush=True)
            d.need(self.operator_prompt('Enter chỉ sau khi đã thả BOOT và EN: ')== '',
                   'Manual Hand boot authorization missing')
            record.update(manual_boot_attested=True,status='ROM_SYNC_115200');d.save(file,record)
            chip=rom(port,115200)
            chip.connect(mode='no_reset',attempts=1,detecting=True)
            d.need(not chip.sync_stub_detected,'Fresh ROM required; no stale stub')
            d.need(chip.CHIP_NAME=='ESP32' and chip.USES_MAGIC_VALUE and chip.MAGIC_VALUE==0x00f01d83,
                   'Unexpected ESP32 ROM loader')
            magic=chip.read_reg(loader.ESPLoader.CHIP_DETECT_MAGIC_REG_ADDR)
            record['chip_magic']=hex(magic)
            d.need(magic==chip.MAGIC_VALUE,'Wrong ESP32 magic; no baud change/stub/write')
            chip._post_connect()
            mac=':'.join(f'{b:02x}' for b in chip.read_mac());record['MAC_115200']=mac
            d.need(mac==d.MAC['hand'],'Wrong Hand MAC at115200; no flash access')
            record['status']='ROM_IDENTITY_115200_PASS';d.save(file,record)
            chip.change_baud(19200)
            record['bulk_settings']=self.settings(chip)
            mac=':'.join(f'{b:02x}' for b in chip.read_mac());record['MAC_19200']=mac
            d.need(mac==d.MAC['hand'],'Wrong Hand MAC after19200; no flash access')
            record['status']='ROM115200_TO19200_IDENTITY_PASS';d.save(file,record)
            print('VERIFIED — manual ESP32 ROM magic/Hand MAC115200→19200; không auto-reset/retry.',flush=True)
            return chip
        except BaseException as exc:
            record['error']=type(exc).__name__+': '+str(exc);d.save(file,record);port.close();raise


class ReadOnlyHardware(Hardware):
    def write_sector(self,*a,**k):raise RuntimeError('POST verification-only: writing forbidden')
    def write(self,*a,**k):raise RuntimeError('POST verification-only: writing forbidden')


def history():
    d.need(d.sha(phase.__file__)==PHASE_SHA,'Frozen phase helper changed')
    # Inventory both failed connections; no firmware access is needed.
    pin=d.load(PREP/'pins.json')
    d.need(pin['manual_connector_sha256']==d.sha(__file__) and
           pin['phase_helper_sha256']==PHASE_SHA and
           d.sha(PREP/'failed_connections_inventory.json')==pin['history_sha256'],'Manual preparation changed')
    for name,v in d.load(PREP/'failed_connections_inventory.json').items():
        p=R/name;d.need(p.stat().st_size==v['bytes'] and d.sha(p)==v['sha256'],'Failed connection evidence changed: '+name)


def main(argv=None,hw_factory=None,prompt=input):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=('plan','deploy','idle'))
    ap.add_argument('--session',type=Path,default=DEFAULT)
    ap.add_argument('--resume-from',type=Path,default=SOURCE)
    a=ap.parse_args(argv);history()
    saved=(phase.Hardware,phase.ReadOnlyHardware,phase.header,Hardware.__dict__['operator_prompt'])
    had_print='print' in phase.old.__dict__;old_print=phase.old.__dict__.get('print')
    def manual_print(*args,**kw):
        args=tuple(x.replace('BOOT/EN không cần tiếp cận.','Chỉ thao tác BOOT/EN Hand khi có ACTION.')
                   if isinstance(x,str) else x for x in args)
        print(*args,**kw)
    phase.Hardware=Hardware;phase.ReadOnlyHardware=ReadOnlyHardware;phase.header=header
    Hardware.operator_prompt=staticmethod(prompt);phase.old.print=manual_print
    try:
        return phase.main([a.action,'--session',str(a.session),'--resume-from',str(a.resume_from)],
                          hw_factory=hw_factory,prompt=prompt)
    finally:
        phase.Hardware,phase.ReadOnlyHardware,phase.header,Hardware.operator_prompt=saved
        if had_print:phase.old.print=old_print
        else:del phase.old.print


if __name__=='__main__':raise SystemExit(main())
