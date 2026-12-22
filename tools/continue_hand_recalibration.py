"""One reviewed automatic ClassicReset/ROM115200 ->19200 continuation.

Only connection backend changes. Existing pinned sector algorithm/image stays intact.
No reset-strategy search/retry, new firmware build, Bridge/STM32 IO or auto rollback.
"""
from pathlib import Path
import argparse
import json
import time
import deploy_hand_recalibration as original

d=original.d;R=original.R
PREP=R/'docs/testing/evidence/M10_HAND_RECAL/rom115200_preparation_20261222_03'
SESSION=original.ROOT.with_name('hand_recalibration_20261222_03')


class Hardware(original.Hardware):
    session=SESSION
    def connect(self):
        import serial
        import esptool.reset as reset
        _,_,_,rom=d.modules()
        count=len(list((self.session/'hand').glob('rom_connect_*.json')))+1
        record_path=self.session/'hand'/f'rom_connect_{count}.json'
        trace_path=self.session/'hand'/f'rom_sync_{count}.jsonl'
        record=dict(utc=d.UTC(),method='ClassicReset.reset once; ROM115200 -> supported ESP32 change_baud19200',
                    start_baud=115200,bulk_baud=19200,flash_IO=False,status='INCOMPLETE',
                    connector_sha256=d.sha(__file__),sector_helper_sha256=d.sha(original.__file__))
        class TracePort(serial.Serial):
            active=True;trace_bytes=0
            def trace(self,kind,raw):
                if not self.active or not raw:return
                data=raw[:max(0,16384-self.trace_bytes)]
                if data:
                    d.append(trace_path,dict(utc=d.UTC(),monotonic_s=time.monotonic(),direction=kind,
                        baudrate=self.baudrate,hex=data.hex(),actual_bytes=len(raw)))
                    self.trace_bytes+=len(data)
            def read(self,*args,**kw):
                raw=super().read(*args,**kw);self.trace('RX',raw);return raw
            def write(self,raw):
                self.trace('TX',raw);return super().write(raw)
        port=TracePort(port=None,baudrate=115200,timeout=3,exclusive=True,
                       bytesize=8,parity='N',stopbits=1,xonxoff=False,rtscts=False,dsrdtr=False)
        port.dtr=False;port.rts=False;port.port=self.port
        try:
            port.open();record['opened_settings']=port.get_settings();d.save(record_path,record)
            d.need(port.baudrate==115200,'Initial115200 not configured')
            chip=rom(port,115200)
            # Use the installed supported electrical sequence; suppress its
            # port-reopen retry wrapper. Exactly one reset and bounded sync call.
            class ClassicOnce(reset.ClassicReset):
                def __call__(self):self.reset()
            strategy=ClassicOnce(port)
            chip._construct_reset_strategy_sequence=lambda mode:(strategy,)
            record['reset_delay_s']=strategy.reset_delay
            chip.connect(mode='default_reset',attempts=1)
            d.need(not chip.sync_stub_detected,'Fresh ROM required, not an old stub')
            mac=':'.join(f'{n:02x}' for n in chip.read_mac());record['MAC_115200']=mac
            d.need(mac==d.MAC['hand'],'Wrong Hand MAC at115200; no baud change/flash')
            record['status']='ROM_IDENTITY_115200_PASS';d.save(record_path,record)
            chip.change_baud(19200) # ROM's own clock-corrected baud command, not host-only termios.
            record['bulk_settings']=self.settings(chip)
            mac=':'.join(f'{n:02x}' for n in chip.read_mac());record['MAC_19200']=mac
            d.need(mac==d.MAC['hand'],'Identity/sync failed after baud change; no flash')
            record['status']='ROM115200_TO19200_IDENTITY_PASS'
            record['trace_bytes']=port.trace_bytes;record['trace_limit_bytes']=16384
            d.save(record_path,record);port.active=False
            print('VERIFIED — ClassicReset/ROM115200 MAC đúng →19200 MAC đúng; bắt đầu read-first, chưa erase/write.',flush=True)
            return chip
        except BaseException as exc:
            record['error']=type(exc).__name__+': '+str(exc)
            record['trace_bytes']=port.trace_bytes;d.save(record_path,record);port.close();raise


def inputs():
    pin=d.load(PREP/'pins.json')
    d.need(d.sha(__file__)==pin['connector_sha256'] and
           d.sha(original.__file__)==pin['sector_helper_sha256'] and
           d.sha(original.MANIFEST)==pin['manifest_sha256'],'Continuation/helper/manifest pin changed')
    d.need(d.sha(PREP/'failed_sessions_inventory.json')==pin['history_inventory_sha256'],'Failed-session inventory changed')
    for name,item in d.load(PREP/'failed_sessions_inventory.json').items():
        q=R/name;d.need(q.stat().st_size==item['bytes'] and d.sha(q)==item['sha256'],'Historical ABORT evidence changed: '+name)
    for name,expected in pin['installed_sources'].items():
        d.need(d.sha(name)==expected,'Installed reset/loader/ROM source changed')
    return original.inputs()


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('action',choices=('plan','deploy'),default='deploy',nargs='?')
    ap.add_argument('--session',type=Path,default=SESSION);a=ap.parse_args(argv)
    inputs();original.sdk()
    if a.action=='plan':print('OFFLINE PASS — ClassicReset once/ROM115200 identity/change_baud19200; no device IO.');return 0
    p=a.session.resolve();d.need(R in p.parents and not p.exists(),'Fresh continuation session required')
    Hardware.session=p
    print('Hand ONLY, VM RÚT. Không cần BOOT/EN hay USB power-cycle thêm. Đóng Hand console/Voice app, giữ cùng cáp/cổng.\n'
          'Một ClassicReset +ROM115200→19200, trace chỉ sync; sau identity PASS mới read-first/selective sectors.',flush=True)
    # The reviewed original entrypoint still owns authorization, once markers,
    # actual exit/ABORT, per-sector MD5 and full readback. This is a real backend,
    # NOT hw_factory mock injection (which correctly labels mock_only=true).
    saved=original.Hardware;original.Hardware=Hardware
    try:
        code=original.main(['deploy','--session',str(p)])
        pin=d.load(p/'pins.json');pin.update(connector_sha256=d.sha(__file__),
            continuation_pins_sha256=d.sha(PREP/'pins.json'),connection_method='CLASSIC_ROM115200_TO19200')
        d.save(p/'pins.json',pin);return code
    finally:original.Hardware=saved


if __name__=='__main__':raise SystemExit(main())
