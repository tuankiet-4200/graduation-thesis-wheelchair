"""Hand-only continuation of M11 mode-release. Never programs Bridge/STM32.
Reuse their scoped PASS receipts despite the parent's Hand ABORT. Existing Hand
sector algorithm/ROM connector unchanged; supported SDK read_flash in4KiB regions,
with durable verified progress. No parser suppression or automatic retry.
"""
import argparse,contextlib,hashlib,json,os,signal,sys,tempfile,traceback
from pathlib import Path
from types import SimpleNamespace
import deploy_m11_mode_release as mode
from continue_bridge_readback import durable_save,durable_file

d=mode.d;R=mode.R
SOURCE=R/'docs/testing/evidence/B_LITE/hardware/m11/mode_release_deploy_20261223_03'
PREP=R/'docs/testing/evidence/M11/mode_hand_continuation_20261223_04'
DEFAULT=SOURCE.with_name('mode_release_hand_continue_20261223_04')
INVENTORY_SHA='86d6b4f449d6cd871c7e3e23df81b4be8cc77bf7acc17b417e80d756d401de6d'
REGION=4096

def inputs():
    m=mode.inputs();d.need(d.sha(PREP/'retained_inventory.json')==INVENTORY_SHA,'Retained history inventory changed')
    for n,v in d.load(PREP/'retained_inventory.json').items():
        p=R/n;d.need(p.stat().st_size==v['bytes'] and d.sha(p)==v['sha256'],'Historical evidence changed: '+n)
    pins=d.load(SOURCE/'pins.json');status=d.load(SOURCE/'result.json');h=d.load(SOURCE/'hand_stage/hand/result.json')
    d.need(pins['manifest_sha256']==mode.MANIFEST_SHA and pins['helper_sha256']==d.sha(mode.__file__) and
           pins['cap']==30 and pins['mock_only'] is False and pins['boards']=='paired','Wrong retained paired provenance')
    d.need(status['roles']==['stm32','bridge'] and status['mock_only'] is False and
           status['status']=='SELECTED_APPLICATION_IDENTITIES_PASS' and (SOURCE/'ABORT.json').exists() and
           d.load(SOURCE/'exit.json')['actual_exit']!=0,'Prior scoped PASS/overall ABORT changed')
    mode.receipt(SOURCE,'stm32',m['stm32']['30']);mode.receipt(SOURCE,'bridge',m['bridge'])
    uid=d.load(SOURCE/'stm32/result.json')['MCU_UID_words']
    d.need(tuple(int(v,16) for v in uid)==mode.f.STM_UID,'Retained STM32 UID mismatch')
    d.need(h['stage']=='FULL_PRESERVATION_SPAN_BEFORE' and h['write_may_have_occurred'] is False and
           h['written_sectors']==[] and h['MAC']==d.MAC['hand'],'Original Hand pre-write failure not proven')
    return m

def cache_records(source,image,span,allow_mock=False):
    """Only closed PRE-WRITE progress may be reused. Never replay a write phase."""
    p=source.resolve();d.need(R in p.parents,'Cache outside project')
    pin=d.load(p/'pins.json');h=d.load(p/'hand_stage/hand/result.json')
    d.need(pin['helper_sha256']==d.sha(__file__) and pin['manifest_sha256']==mode.MANIFEST_SHA and
           pin['image']==image and pin['paired_inventory_sha256']==INVENTORY_SHA and pin.get('no_intervening_Hand_flash_attested') is True and
           (pin.get('mock_only') is False or allow_mock),'Cache provenance mismatch')
    d.need((p/'ABORT.json').exists() and d.load(p/'exit.json')['actual_exit']!=0 and
           h.get('write_may_have_occurred') is False and h.get('written_sectors')==[],
           'Only interrupted pre-write cache can be reused; preserve post-write progress for review')
    d.need(h.get('MAC')==d.MAC['hand'] and h.get('chip',{}).get('chip')=='ESP32','Cached Hand identity missing')
    connections=[json.loads(row) for row in (p/'hand_stage/hand/connections.jsonl').read_text().splitlines()]
    d.need(len(connections)==1 and all(c['MAC']==d.MAC['hand'] and c['settings']['baudrate']==19200 for c in connections),'Cache connection/baud provenance changed')
    if not allow_mock:
        c=d.load(p/'hand_stage/hand/rom_connect_1.json')
        d.need(c['status']=='ROM115200_TO19200_IDENTITY_PASS' and c['MAC_115200']==c['MAC_19200']==d.MAC['hand'],'Cached ROM identity not proven')
    out={}
    for receipt in sorted((p/'hand_stage/hand/regions/before_span').glob('*.json')):
        v=d.load(receipt);q=receipt.with_suffix('.bin');a=v['address'];n=v['bytes']
        d.need(v['phase']=='before_span' and v['verified_by']=='SDK_read_flash_digest' and v['MAC']==d.MAC['hand'] and
               v['image_sha256']==image['sha256'] and v['span']==span and a%REGION==0 and
               0<=a<span and q.name==f'{a:08x}.bin' and q.resolve().is_relative_to((p/'hand_stage/hand/regions/before_span').resolve()) and n==min(REGION,span-a) and q.stat().st_size==n and d.sha(q)==v['sha256'],
               'Cache geometry/file/hash mismatch')
        d.need(a not in out,'Overlapping cache');out[a]=(q,v)
    d.need(bool(out),'No durable completed read regions; failed whole-span output cannot be salvaged')
    return out

class Hardware(mode.hand_connection.Hardware):
    def __init__(self,stage,image,resume=None):
        super().__init__(d.PORT['hand']);self.session=stage;self.image=image;self.resume=resume or {}
    def read_region(self,chip,address,size,path):
        _,cmds,_,_=d.modules()
        cmds.read_flash(chip,SimpleNamespace(address=address,size=size,filename=str(path),no_progress=True))
    def read_image(self,chip,image,dest):
        d.need(chip.IS_STUB and int(image['offset'],16)==0 and image['bytes']%REGION==0,'Exact supported preservation span only')
        phase=dest.stem;d.need(phase in ('before_span','after_span'),'Unknown read phase')
        folder=dest.parent/'regions'/phase;folder.mkdir(parents=True,exist_ok=False)
        span=image['bytes'];records=[]
        with dest.open('xb') as joined:
            for address in range(0,span,REGION):
                path=folder/f'{address:08x}.bin';receipt=path.with_suffix('.json');n=min(REGION,span-address)
                if phase=='before_span' and address in self.resume:
                    old,v=self.resume[address];data=old.read_bytes();d.need(len(data)==n and hashlib.sha256(data).hexdigest()==v['sha256'],'Reused cache changed')
                    path.write_bytes(data);reused_from=str(old.relative_to(R))
                else:
                    self.read_region(chip,address,n,path) # SDK validates every packet and region digest; exception stops.
                    data=path.read_bytes();d.need(len(data)==n,'Short read; no receipt/no write authorization');reused_from=None
                durable_file(path)
                record=dict(address=address,bytes=n,sha256=hashlib.sha256(data).hexdigest(),phase=phase,span=span,
                            image_sha256=self.image['sha256'],MAC=d.MAC['hand'],verified_by='SDK_read_flash_digest',reused_from=reused_from)
                durable_save(receipt,record);records.append(record);joined.write(data);joined.flush();os.fsync(joined.fileno())
                if (address+n)%(8*REGION)==0 or address+n==span:
                    print(f'VERIFIED — {phase}: {address+n}/{span} bytes; durable4KiB regions.',flush=True)
        d.need(dest.stat().st_size==span,'Complete span required before sector planning/acceptance')


def acceptance(p,m,allow_mock=False):
    pin=d.load(p/'pins.json');a=d.load(p/'acceptance.json')
    d.need(not (p/'ABORT.json').exists() and d.load(p/'exit.json')['actual_exit']==0 and
           pin['helper_sha256']==d.sha(__file__) and pin['manifest_sha256']==mode.MANIFEST_SHA and
           (pin['mock_only'] is False or allow_mock),'Continuation incomplete/changed/mock')
    h=d.load(p/'hand_stage/hand/result.json');q=R/h['readback']['path'];image=m['hand']
    d.need(h['status']=='HAND_RECAL_APPLICATION_IDENTITY_PASS' and h['MAC']==d.MAC['hand'] and
           h['preserved_neighbors'] and q.resolve().is_relative_to(p.resolve()) and
           q.stat().st_size==image['bytes'] and d.sha(q)==image['sha256'] and q.read_bytes()==(R/image['path']).read_bytes(),'Hand full identity missing')
    d.need(a['paired_source']==str(SOURCE.relative_to(R)) and a['image']==image,'Acceptance reference changed')
    return a

def main(argv=None,hw_factory=None,prompt=input):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('action',choices=['plan','deploy','idle'])
    ap.add_argument('--session',type=Path,default=DEFAULT);ap.add_argument('--resume-from',type=Path)
    a=ap.parse_args(argv);m=inputs();image=m['hand'];p=a.session.resolve();mock=hw_factory is not None
    d.need(R in p.parents,'Session outside project');end=(0x10000+image['bytes']+4095)//4096*4096;span=end+4096
    mode.hand_sector.sdk() # Installed4.13,19200 config, retry1; no device IO.
    resume=cache_records(a.resume_from,image,span,mock) if a.resume_from else {}
    if a.action=='plan':print('OFFLINE PASS — scoped STM32/Bridge PASS reused; Hand-only4KiB SDK reads/sector writes/full bytes/SHA; no IO');return 0
    if a.action=='idle':
        from observe_hand_final_powered import Reader,off
        acceptance(p,m,allow_mock=mock);v=d.load(R/m['builds']['stm32']['30'])
        d.need(prompt('VM RỜI/bánh đứng yên; Enter cho một snapshot không reset/START: ')== '', 'No idle authorization')
        out=Path(tempfile.mkdtemp(prefix='idle_',dir=p));d.save(out/'usb.json',mode.paired.stm.Hardware(p).preflight('stm32'))
        s,h=Reader(out,v['snapshot'],v['hand_diagnostics']).sample();d.save(out/'snapshot.json',s);d.save(out/'hand.json',h)
        d.need(s['version']==v['snapshot']['version'] and s['profile']==2 and s['initialized']==1 and off(s) and
               s['starts']==s['icr_starts']==0 and s['feedback_valid']==1 and s['stationary_ms']>=200 and
               s['speed_right_millirpm']==s['speed_left_millirpm']==0,'Output-off/stationary/zero START gate failed')
        base=p/'idle_baseline.json'
        if base.exists():d.need(0<((s['tick']-d.load(base)['tick'])&0xffffffff)<0x80000000,'Central boot changed')
        else:d.save(base,s)
        d.save(out/'result.json',dict(status='OUTPUT_OFF_STATIONARY_ZERO_START_PASS',mock_only=mock));print('PASS — output-off/stationary/zero START',out);return 0
    d.need(not p.exists(),'Fresh continuation session required; no retry')
    print('CHỈ HAND; VM RÚT/cutoff OFF. Đóng apps/serial/debugger. Giữ STM32/Bridge có nguồn, không chạm nút.\n'
          'Giữ cùng Hand USB0:4; BOOT/EN không cần tiếp cận. Không có flash/reset/readback STM32/Bridge.',flush=True)
    d.need(prompt('Enter xác nhận VM rời, STM32/Bridge giữ nguyên; nếu reuse cache, Hand chưa bị ghi/erase từ đó: ')== '', 'No continuation authorization')
    p.mkdir();stage=p/'hand_stage';stage.mkdir()
    durable_save(p/'pins.json',dict(helper_sha256=d.sha(__file__),manifest_sha256=mode.MANIFEST_SHA,image=image,
        paired_source=str(SOURCE.relative_to(R)),paired_inventory_sha256=INVENTORY_SHA,mock_only=mock,
        resume_from=str(a.resume_from.resolve()) if a.resume_from else None,no_intervening_Hand_flash_attested=True))
    code=1
    def expired(*_):raise TimeoutError('Retained2400s bootloader budget; no retry')
    saved=signal.signal(signal.SIGALRM,expired);signal.alarm(2400)
    try:
        with (p/'deployment.log').open('x') as log,contextlib.redirect_stdout(mode.paired.Tee(sys.stdout,log)),contextlib.redirect_stderr(mode.paired.Tee(sys.stderr,log)):
            hw=Hardware(stage,image,resume) if hw_factory is None else hw_factory(stage,image,resume)
            mode.hand_sector.deploy(stage,image,hw,prompt)
            d.save(p/'acceptance.json',dict(status='MATCHED3_APPLICATION_IDENTITIES_PASS',paired_source=str(SOURCE.relative_to(R)),
                retained_parent_ABORT='PRESERVED',image=image,Hand='FULL_BYTE_SHA256_AND_NEIGHBOR_PRESERVATION_PASS',
                Bridge='RETAINED_FULL_BYTE_SHA256_PASS',STM32='RETAINED_FULL_BYTE_SHA256_PASS',mock_only=mock,hardware_function='NOT TESTED'))
            code=0
    except BaseException as e:
        code=130 if isinstance(e,KeyboardInterrupt) else 1;d.latch(p,'HAND_CONTINUATION',type(e).__name__+': '+str(e));traceback.print_exc();raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,saved);d.save(p/'exit.json',dict(actual_exit=code));print('Evidence:',p,flush=True)
    print('PASS — HAND FULL BYTE/SHA256; STM32/Bridge PASS receipts reused. VM vẫn RỜI.',flush=True)
    return 0
if __name__=='__main__':raise SystemExit(main())
