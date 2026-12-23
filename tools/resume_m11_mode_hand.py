"""Explicit fresh Hand-only resume. Retain session04; reuse exact durable regions.
At most64 new4KiB reads per ROM/stub connection. Planned read-only reconnects only
at successful region boundaries, never after an error. Original parser, sector
writer, full-byte/SHA and neighbor comparison unchanged. No STM32/Bridge IO.
"""
import argparse,json,sys
from pathlib import Path
import continue_m11_mode_hand as old

d=old.d;R=old.R;Base=old.Hardware
SOURCE=R/'docs/testing/evidence/B_LITE/hardware/m11/mode_release_hand_continue_20261223_04'
DEFAULT=SOURCE.with_name('mode_release_hand_resume_20261223_05')
PREP=R/'docs/testing/evidence/M11/mode_hand_resume_20261223_05'
OLD_SHA='761b7775e30ac88c0dc5710540ed88c0355df51e2438538e3f6e495075568d00'
INVENTORY_SHA='46eec79aa822248288a3909b688b8b81ac77683237711e215a4b593ee609c998'
GROUP=64;MAX_RECONNECTS=8

class LiveChip:
    """Keep the original sector driver's handle bound to the current connection."""
    def __init__(self,chip):object.__setattr__(self,'target',chip)
    def __getattr__(self,name):return getattr(self.target,name)
    def __setattr__(self,name,value):
        if name=='target':object.__setattr__(self,name,value)
        else:setattr(self.target,name,value)
    def run_stub(self):self.target=self.target.run_stub();return self

class Hardware(Base):
    def __init__(self,stage,image,resume=None):
        super().__init__(stage,image,resume);self.group_reads=0;self.group_reconnects=0;self.phase=''
        p=stage.parent;pin=d.load(p/'pins.json')
        pin.update(read_wrapper_sha256=d.sha(__file__),read_group_regions=GROUP,read_group_maximum_reconnects=MAX_RECONNECTS)
        old.durable_save(p/'pins.json',pin)
    def fresh_rom(self):return super().connect()
    def connect(self):return LiveChip(self.fresh_rom())
    def reconnect_read_only(self,chip):
        d.need(isinstance(chip,LiveChip) and chip.IS_STUB,'Read-only live stub required')
        d.need(self.group_reconnects<MAX_RECONNECTS,'Planned reconnect bound reached; no retry')
        chip._port.close();self.preflight();new=None
        try:
            new=self.fresh_rom()
            mac=':'.join(f'{b:02x}' for b in new.read_mac());d.need(mac==d.MAC['hand'],'Wrong Hand MAC after planned reconnect')
            identity=self.chip_identity(new,self.image);settings=self.settings(new);self.attach(new)
            new=new.run_stub();d.need(new.IS_STUB,'Read-only stub unavailable');new.flash_set_parameters(2*1024*1024)
            chip.target=new;self.group_reconnects+=1;self.group_reads=0
            d.append(self.session/'hand/read_group_connections.jsonl',dict(utc=d.UTC(),phase=self.phase,
                group=self.group_reconnects,MAC=mac,chip=identity,settings=settings,write_performed=False,
                method='PLANNED_CLASSIC_ROM115200_TO19200_AT_SUCCESSFUL_REGION_BOUNDARY'))
            print('VERIFIED — planned Hand-only ROM/MAC/stub reconnect; tiếp vùng chưa đọc.',flush=True)
        except BaseException:
            if new is not None:new._port.close()
            raise
    def read_image(self,chip,image,dest):
        self.group_reads=0;self.phase=dest.stem
        return super().read_image(chip,image,dest)
    def read_region(self,chip,address,size,path):
        if self.group_reads>=GROUP:self.reconnect_read_only(chip)
        super().read_region(chip,address,size,path)
        self.group_reads+=1 # Failed region never triggers a reconnect/retry.

def validate_resume(source,image,span,allow_mock=False):
    d.need(d.sha(old.__file__)==OLD_SHA,'Original cache producer changed; review required')
    d.need(d.sha(PREP/'session04_inventory.json')==INVENTORY_SHA,'Original session04 inventory changed')
    for name,v in d.load(PREP/'session04_inventory.json').items():
        p=R/name;d.need(p.stat().st_size==v['bytes'] and d.sha(p)==v['sha256'],'Session04 evidence changed: '+name)
    pin=d.load(source/'pins.json')
    if pin.get('read_wrapper_sha256'):
        d.need(pin['read_wrapper_sha256']==d.sha(__file__) and pin['read_group_regions']==GROUP and
               pin['read_group_maximum_reconnects']==MAX_RECONNECTS,'Grouped cache producer changed')
        group_log=source/'hand_stage/hand/read_group_connections.jsonl'
        for row in (group_log.read_text().splitlines() if group_log.exists() else []):
            v=json.loads(row);d.need(v['MAC']==d.MAC['hand'] and v['write_performed'] is False and
                    v['settings']['baudrate']==19200,'Grouped source identity changed')
    return old.cache_records(source,image,span,allow_mock)

def main(argv=None,hw_factory=None,prompt=input):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('action',choices=['plan','deploy','idle'])
    ap.add_argument('--session',type=Path,default=DEFAULT);ap.add_argument('--resume-from',type=Path,default=SOURCE)
    a=ap.parse_args(argv);m=old.inputs();image=m['hand'];span=(0x10000+image['bytes']+4095)//4096*4096+4096
    source=a.resume_from.resolve();records=validate_resume(source,image,span,hw_factory is not None)
    first=next((at for at in range(0,span,4096) if at not in records),span)
    print(f'REUSED — {len(records)} regions/{len(records)*4096} bytes verified locally; first unread={hex(first)}. No source files changed.',flush=True)
    args=[a.action,'--session',str(a.session)]
    if a.action!='idle':args+=['--resume-from',str(source)]
    saved=old.Hardware;old.Hardware=Hardware
    try:return old.main(args,hw_factory=hw_factory,prompt=prompt)
    finally:old.Hardware=saved
if __name__=='__main__':raise SystemExit(main())
