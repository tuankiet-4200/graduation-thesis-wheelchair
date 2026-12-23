"""Hand-only phase-aware continuation.16new4KiB reads per fresh ROM connection.
PRE: reuse read-first cache, existing selective writer. POST: verification ONLY,
no writer, reuse post-write cache +original protected-byte baseline. SDK unchanged.
"""
import argparse,contextlib,hashlib,json,os,signal,sys,traceback
from pathlib import Path
import resume_m11_mode_hand as prior
old=prior.old;d=old.d;R=old.R
BASE=old.Hardware
SOURCE=R/'docs/testing/evidence/B_LITE/hardware/m11/mode_release_hand_resume_20261223_05'
DEFAULT=SOURCE.with_name('mode_release_hand_resume_20261223_06')
PREP=R/'docs/testing/evidence/M11/mode_hand_phase_resume_20261223_06'
HISTORY_SHA='4e57049614e546cb3bd3b7ee3deed2b5ec3ed6b6215ac063df46ea55c7d41eb4'
ORIGINAL_SHA='761b7775e30ac88c0dc5710540ed88c0355df51e2438538e3f6e495075568d00'
PRIOR_SHA='df86c0d2f0a4bf564a22169d3552b733cf30458954b126dbb9e65e8dbf0814ab'
GROUP=16;MAX_GROUPS=32

def history():
    d.need(d.sha(old.__file__)==ORIGINAL_SHA and d.sha(prior.__file__)==PRIOR_SHA,'Original producer changed')
    d.need(d.sha(PREP/'history_inventory.json')==HISTORY_SHA,'History inventory changed')
    for n,v in d.load(PREP/'history_inventory.json').items():
        p=R/n;d.need(p.stat().st_size==v['bytes'] and d.sha(p)==v['sha256'],'History changed: '+n)

def header(p,image,mock):
    p=p.resolve();d.need(R in p.parents,'Source outside project')
    pin=d.load(p/'pins.json');h=d.load(p/'hand_stage/hand/result.json')
    d.need(pin['helper_sha256']==ORIGINAL_SHA and pin['manifest_sha256']==old.mode.MANIFEST_SHA and pin['image']==image and
           pin['paired_inventory_sha256']==old.INVENTORY_SHA and pin.get('no_intervening_Hand_flash_attested') is True and
           (pin['mock_only'] is False or mock),'Source provenance mismatch')
    d.need((p/'ABORT.json').exists() and d.load(p/'exit.json')['actual_exit']!=0,'Closed interrupted source required')
    wrapper=pin.get('read_wrapper_sha256')
    d.need(wrapper in (None,PRIOR_SHA,d.sha(__file__)),'Unknown source read producer')
    if wrapper:
        n,limit=(64,8) if wrapper==PRIOR_SHA else (GROUP,MAX_GROUPS)
        d.need(pin['read_group_regions']==n and pin['read_group_maximum_reconnects']==limit,'Source group policy mismatch')
    d.need(h.get('MAC')==d.MAC['hand'] and h.get('chip',{}).get('chip')=='ESP32','Source Hand identity missing')
    rows=[json.loads(s) for s in (p/'hand_stage/hand/connections.jsonl').read_text().splitlines()]
    g=p/'hand_stage/hand/read_group_connections.jsonl'
    rows += [json.loads(s) for s in g.read_text().splitlines()] if g.exists() else []
    d.need(bool(rows) and all(s['MAC']==d.MAC['hand'] and s['settings']['baudrate']==19200 for s in rows),'Source connection identity/baud mismatch')
    if not mock:
        c=d.load(p/'hand_stage/hand/rom_connect_1.json')
        d.need(c['status']=='ROM115200_TO19200_IDENTITY_PASS' and c['MAC_115200']==c['MAC_19200']==d.MAC['hand'],'Source ROM identity missing')
    return pin,h

def regions(p,phase,image,span):
    out={};folder=p/'hand_stage/hand/regions'/phase
    for q in sorted(folder.glob('*.json')):
        v=d.load(q);f=q.with_suffix('.bin');a=v['address'];n=v['bytes']
        d.need(v['phase']==phase and v['image_sha256']==image['sha256'] and v['span']==span and
               v['MAC']==d.MAC['hand'] and v['verified_by']=='SDK_read_flash_digest' and
               isinstance(a,int) and a%4096==0 and 0<=a<span and n==4096 and f.name==f'{a:08x}.bin' and
               f.resolve().is_relative_to(folder.resolve()) and f.stat().st_size==n and d.sha(f)==v['sha256'],'Invalid durable region')
        d.need(a not in out,'Duplicate region');out[a]=(f,v)
    return out

def origin(p,image,span,mock):
    pin,h=header(p,image,mock);out=p/'hand_stage/hand'
    d.need(h.get('write_may_have_occurred') is True and h['stage']=='FULL_SPAN_AFTER','Post-write source must have completed ALL writes')
    before=out/'before_span.bin';info=d.load(out/'before_span.json')
    d.need(info['offset']==0 and info['bytes']==span and before.stat().st_size==span and d.sha(before)==info['sha256'],'Original preservation span missing/changed')
    desired,rows=old.mode.hand_sector.plan_sectors(before.read_bytes(),(R/image['path']).read_bytes())
    dirty={x['address'] for x in rows if not x['matches']};plan=d.load(out/'write_plan.json');auth=d.load(out/'write_authorization.json')
    d.need(auth['plan_SHA256']==d.sha(out/'write_plan.json') and auth['sector_count']==len(plan)==len(dirty),'Original write authorization changed')
    written={int(x['offset'],16):x['ROM_MD5'] for x in h['written_sectors']}
    d.need(len(written)==len(h['written_sectors'])==len(dirty) and set(written)==dirty,'Incomplete/duplicate prior writes; no automatic replay')
    d.need({int(x['offset'],16) for x in plan}==dirty and len(plan)==len(dirty),'Prior sector plan changed')
    for x in plan:
        a=int(x['offset'],16);f=R/x['path'];want=desired[a:a+4096];v=written[a]
        d.need(f.resolve().is_relative_to(out.resolve()) and x['bytes']==4096 and f.read_bytes()==want and d.sha(f)==x['sha256'] and
               v==dict(address=a,bytes=4096,md5=hashlib.md5(want).hexdigest()),'Prior sector payload/ROM digest verification changed')
    return {'source':p,'before':before,'before_sha256':info['sha256'],'desired':desired}

def load_resume(p,image,span,mock=False,seen=None):
    p=p.resolve();seen=set() if seen is None else set(seen);d.need(p not in seen,'Cyclic cache chain');seen.add(p)
    pin,h=header(p,image,mock)
    post=pin.get('verification_only') is True or h.get('write_may_have_occurred') is True
    if post:
        d.need(h['stage']=='FULL_SPAN_AFTER','Only interrupted post-write verification may resume without writes')
        op=Path(pin['original_write_source']).resolve() if pin.get('verification_only') else p
        o=origin(op,image,span,mock);phase='after_span'
        if pin.get('verification_only'):
            d.need(h.get('write_may_have_occurred') is False and h['written_sectors']==[] and
                   pin['preservation_reference_sha256']==o['before_sha256'],'Verification-only provenance changed')
    else:
        d.need(h.get('write_may_have_occurred') is False and h['written_sectors']==[],'Pre-write source required')
        phase='before_span';o=None
    current=regions(p,phase,image,span);merged={}
    parent_pin=pin.get('resume_from')
    if parent_pin:
        parent=load_resume(Path(parent_pin),image,span,mock,seen)
        if parent['phase']==phase:
            if post:d.need(parent['origin']['source']==o['source'],'Different write generation; cannot combine post-write cache')
            merged.update(parent['records'])
            for a,(f,v) in current.items():
                if v.get('reused_from'):
                    d.need(a in merged and (R/v['reused_from']).resolve()==merged[a][0].resolve(),'Broken inherited cache link')
    for a,(f,v) in current.items():
        if a in merged:d.need(v['bytes']==merged[a][1]['bytes'] and v['sha256']==merged[a][1]['sha256'] and f.read_bytes()==merged[a][0].read_bytes(),'Conflicting cache bytes')
        if post:d.need(f.read_bytes()==o['desired'][a:a+4096],'Actual post-write byte mismatch; review, no rewrite')
        merged[a]=(f,v)
    d.need(bool(merged) or post,'No verified read-first progress')
    return dict(phase=phase,origin=o,records=merged)

class Hardware(prior.Hardware):
    def __init__(self,stage,image,resume=None):
        BASE.__init__(self,stage,image,resume);self.group_reads=0;self.group_reconnects=0;self.phase='';self.cache_phase='before_span'
        p=stage.parent;pin=d.load(p/'pins.json');pin.update(read_wrapper_sha256=d.sha(__file__),read_group_regions=GROUP,read_group_maximum_reconnects=MAX_GROUPS)
        old.durable_save(p/'pins.json',pin)
    def reconnect_read_only(self,chip):
        d.need(isinstance(chip,prior.LiveChip) and chip.IS_STUB and self.group_reconnects<MAX_GROUPS,'Read reconnect bound/handle invalid')
        chip._port.close();self.preflight();new=None
        try:
            new=self.fresh_rom();mac=':'.join(f'{b:02x}' for b in new.read_mac());d.need(mac==d.MAC['hand'],'Wrong Hand MAC at read boundary')
            identity=self.chip_identity(new,self.image);settings=self.settings(new);self.attach(new);new=new.run_stub()
            d.need(new.IS_STUB,'Read-only stub required');new.flash_set_parameters(2*1024*1024)
            chip.target=new;self.group_reconnects+=1;self.group_reads=0
            d.append(self.session/'hand/read_group_connections.jsonl',dict(phase=self.phase,group=self.group_reconnects,MAC=mac,chip=identity,settings=settings,write_performed=False))
            print('VERIFIED — fresh Hand ROM/MAC/stub sau16chunk; tiếp vùng còn thiếu.',flush=True)
        except BaseException:
            if new is not None:new._port.close()
            raise
    def read_region(self,chip,address,size,path):
        if self.group_reads>=GROUP:self.reconnect_read_only(chip)
        BASE.read_region(self,chip,address,size,path);self.group_reads+=1
    def read_image(self,chip,image,dest):
        d.need(chip.IS_STUB and int(image['offset'],16)==0 and image['bytes']%4096==0,'Preservation geometry changed')
        self.group_reads=0;self.phase=dest.stem;span=image['bytes'];folder=dest.parent/'regions'/self.phase;folder.mkdir(parents=True,exist_ok=False)
        with dest.open('xb') as joined:
            for a in range(0,span,4096):
                f=folder/f'{a:08x}.bin';reused=None
                if self.phase==self.cache_phase and a in self.resume:
                    previous,v=self.resume[a];data=previous.read_bytes();d.need(len(data)==4096 and hashlib.sha256(data).hexdigest()==v['sha256'],'Cache changed after admission')
                    f.write_bytes(data);reused=str(previous.relative_to(R))
                else:self.read_region(chip,a,4096,f);data=f.read_bytes();d.need(len(data)==4096,'Short SDK read; no acceptance')
                old.durable_file(f);old.durable_save(f.with_suffix('.json'),dict(address=a,bytes=4096,sha256=hashlib.sha256(data).hexdigest(),phase=self.phase,span=span,image_sha256=self.image['sha256'],MAC=d.MAC['hand'],verified_by='SDK_read_flash_digest',reused_from=reused))
                joined.write(data);joined.flush();os.fsync(joined.fileno())
                if (a+4096)%65536==0 or a+4096==span:print(f'VERIFIED — {self.phase}: {a+4096}/{span} bytes.',flush=True)
        d.need(dest.stat().st_size==span,'Full preservation span required')

class ReadOnlyHardware(Hardware):
    def write_sector(self,*a,**k):raise RuntimeError('POST verification-only: writing forbidden')
    def write(self,*a,**k):raise RuntimeError('POST verification-only: writing forbidden')

def verify_only(stage,image,hw,o):
    out=stage/'hand';out.mkdir();chip=None;state=dict(status='INCOMPLETE',stage='FULL_SPAN_AFTER',verification_only=True,write_may_have_occurred=False,written_sectors=[])
    try:
        d.save(out/'usb.json',hw.preflight());d.once(stage/'attempt.once',dict(utc=d.UTC(),verification_only=True));chip=hw.connect()
        mac=':'.join(f'{b:02x}' for b in chip.read_mac());d.need(mac==d.MAC['hand'],'Wrong Hand MAC; no read')
        identity=hw.chip_identity(chip,image);state.update(MAC=mac,chip=identity);d.save(out/'result.json',state)
        d.append(out/'connections.jsonl',dict(MAC=mac,chip=identity,settings=hw.settings(chip)))
        hw.attach(chip);chip=chip.run_stub();chip.flash_set_parameters(2*1024*1024)
        hw.cache_phase='after_span';f=out/'after_span.bin';hw.read_image(chip,dict(offset='0x0',bytes=len(o['desired'])),f)
        d.need(f.read_bytes()==o['desired'],'Full post-write bytes/neighbors mismatch; no write/reset')
        app=out/'application_readback.bin';app.write_bytes(f.read_bytes()[0x10000:0x10000+image['bytes']])
        d.need(app.stat().st_size==image['bytes'] and d.sha(app)==image['sha256'] and app.read_bytes()==(R/image['path']).read_bytes(),'Full application SHA/bytes mismatch')
        state.update(readback=dict(path=str(app.relative_to(R)),bytes=image['bytes'],sha256=d.sha(app)),preserved_neighbors=True,status='HAND_RECAL_APPLICATION_IDENTITY_PASS')
        chip.hard_reset();state['application_reset_requested']=True
    finally:
        if chip is not None:chip._port.close()
        d.save(out/'result.json',state)

def main(argv=None,hw_factory=None,prompt=input):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('action',choices=['plan','deploy','idle']);ap.add_argument('--session',type=Path,default=DEFAULT);ap.add_argument('--resume-from',type=Path,default=SOURCE)
    a=ap.parse_args(argv);history();m=old.inputs();image=m['hand'];span=(0x10000+image['bytes']+4095)//4096*4096+4096;mock=hw_factory is not None
    source=a.resume_from.resolve();ctx=load_resume(source,image,span,mock);records=ctx['records'];p=a.session.resolve()
    first=next((x for x in range(0,span,4096) if x not in records),span)
    print(f'REUSED — {len(records)} chunks/{len(records)*4096} bytes; phase={ctx["phase"]}; first unread={hex(first)}; group16.',flush=True)
    old.mode.hand_sector.sdk()
    if a.action=='plan':print('OFFLINE PASS — full byte/SHA, phase-aware cache and16chunk groups; no IO');return 0
    if a.action=='idle':return old.main(['idle','--session',str(p)],prompt=prompt)
    d.need(R in p.parents and not p.exists(),'Fresh continuation only; no retry')
    if ctx['phase']=='before_span':
        saved_hw,saved_cache=old.Hardware,old.cache_records
        def checked_cache(q,i,n,allow_mock=False):
            d.need(q.resolve()==source and i==image and n==span,'Resume context changed');return records
        old.Hardware=Hardware;old.cache_records=checked_cache
        try:return old.main(['deploy','--session',str(p),'--resume-from',str(source)],hw_factory=hw_factory,prompt=prompt)
        finally:old.Hardware,old.cache_records=saved_hw,saved_cache
    d.need(prompt('VM RÚT/cutoff OFF; Hand không ghi/erase/calibration kể từ source. Enter cho POST READ-ONLY, không ghi sector: ')== '', 'No verification authorization')
    p.mkdir();stage=p/'hand_stage';stage.mkdir();o=ctx['origin'];code=1
    old.durable_save(p/'pins.json',dict(helper_sha256=ORIGINAL_SHA,manifest_sha256=old.mode.MANIFEST_SHA,image=image,paired_source=str(old.SOURCE.relative_to(R)),paired_inventory_sha256=old.INVENTORY_SHA,mock_only=mock,no_intervening_Hand_flash_attested=True,resume_from=str(source),verification_only=True,original_write_source=str(o['source']),preservation_reference_sha256=o['before_sha256']))
    def expired(*_):raise TimeoutError('Retained2400s bootloader budget; no retry')
    saved=signal.signal(signal.SIGALRM,expired);signal.alarm(2400)
    try:
        with (p/'deployment.log').open('x') as log,contextlib.redirect_stdout(old.mode.paired.Tee(sys.stdout,log)),contextlib.redirect_stderr(old.mode.paired.Tee(sys.stderr,log)):
            hw=ReadOnlyHardware(stage,image,records) if hw_factory is None else hw_factory(stage,image,records)
            verify_only(stage,image,hw,o)
            d.save(p/'acceptance.json',dict(status='MATCHED3_APPLICATION_IDENTITIES_PASS',paired_source=str(old.SOURCE.relative_to(R)),image=image,verification_only=True,mock_only=mock,readback='FULL_BYTE_SHA256_VERIFIED_POST_WRITE_CACHE_AND_FRESH_READS',original_write_source=str(o['source'])))
            code=0
    except BaseException as e:
        code=130 if isinstance(e,KeyboardInterrupt) else 1;d.latch(p,'HAND_POST_VERIFY',type(e).__name__+': '+str(e));traceback.print_exc();raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,saved);d.save(p/'exit.json',dict(actual_exit=code));print('Evidence:',p,flush=True)
    print('PASS — full Hand byte/SHA +NVS/boot/partition; POST READ-ONLY, no rewrite. VM vẫn RỜI.',flush=True);return 0
if __name__=='__main__':raise SystemExit(main())
