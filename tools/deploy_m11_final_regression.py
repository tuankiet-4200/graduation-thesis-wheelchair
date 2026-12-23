"""Operator STM32-only then Hand-only corrective deployment. Bridge/APK retained.
Reuse exact STM32 UID/write/full readback and manual Hand sector/phase algorithms.
No automatic hardware execution, retry, rollback, NVS erase or runtime stimulus.
"""
import argparse,contextlib,json,signal,tempfile,time,traceback
from pathlib import Path
import read_m11_deployed_current as deployed
import resume_m11_hand_manual as manual
import continue_stm32_final as stm
from b2_hardware import decode
d=manual.d;R=manual.R;phase=manual.phase
ROOT=R/'docs/testing/evidence/M11/final_regression_20261223_01'
MANIFEST=ROOT/'deployment_manifest.json'
MANIFEST_SHA='aa42c9ad6dbc78919f7d587aef964f5e7aaaff441ce02d4199480ed333465b53'
DEFAULT=R/'docs/testing/evidence/B_LITE/hardware/m11/final_regression_deploy_20261223_01'

def inputs():
    d.need(d.sha(MANIFEST)==MANIFEST_SHA,'Reviewed corrective manifest changed')
    m=d.load(MANIFEST)
    for n,h in m['source_sha256'].items():d.need(d.sha(R/n)==h,'Corrective source changed: '+n)
    for image in (m['hand'],m['retained_bridge'],m['retained_apk'],*m['stm32'].values(),*m['rollback'].values()):
        p=R/image['path'];d.need(p.stat().st_size==image['bytes'] and d.sha(p)==image['sha256'],'Candidate/rollback identity changed')
    for n,h in m['dependencies'].items():d.need(d.sha(R/n)==h,'Corrective dependency changed: '+n)
    for build in m['builds'].values():d.need(d.sha(R/build['path'])==build['sha256'],'Build receipt changed')
    return m

def stm_receipt(p,m,allow_mock=False):
    pin=d.load(p/'pins.json');s=d.load(p/'stm32/result.json');image=m['stm32']['30']
    d.need(pin['manifest_sha256']==MANIFEST_SHA and (not pin['mock_only'] or allow_mock) and not (p/'ABORT.json').exists() and d.load(p/'exit.json')['actual_exit']==0 and
           s['status']=='FULL_APPLICATION_IDENTITY_PASS' and tuple(int(x,16) for x in s['MCU_UID_words'])==stm.f.STM_UID,'Corrective STM32 identity incomplete')
    q=Path(s['readbacks']['0x08000000']['path']);q=q if q.is_absolute() else R/q
    d.need(q.resolve().is_relative_to((p/'stm32').resolve()) and q.stat().st_size==image['bytes'] and
           d.sha(q)==image['sha256'] and q.read_bytes()==(R/image['path']).read_bytes(),'Corrective STM32 full bytes changed')

class STMHardware(stm.Hardware):
    def cli(self,args,out,index,timeout):
        text=super().cli(args,out,index,timeout)
        if args[:2]==['-r32','0x1FFF7A10']:
            d.need(tuple(decode(text,0x1fff7a10,3))==stm.f.STM_UID,'Wrong STM32 UID; no write')
            v,_=deployed.deployed_inputs()
            reader=deployed.read.Reader(out,v['snapshot'],v['hand_diagnostics'])
            s,h=reader.sample();d.save(out/'before_flash_snapshot.json',dict(snapshot=s,diagnostics=h))
            print('SAVED — before flash: fault/Monitor/first=%s/%s/%s; START=%s/%s'%(
                s['icr_fault'],s['monitor_reason'],s['first_valid'],s['starts'],s['icr_starts']),flush=True)
            d.need(not s['icr_fault'] and not s['faults'] and s['output_inhibited']==1 and
                   s['feedback_valid']==1 and s['stationary_ms']>=200 and s['speed_left_millirpm']==s['speed_right_millirpm']==0 and
                   all(s[k]==0 for k in ('authorized','stby','ccr1','ccr2','pi_enabled_mask','drive_permit')),
                   'Current fault/output needs review before flashing; evidence preserved')
        return text

def cache_header(p,image,mock):
    pin=d.load(p/'pins.json');h=d.load(p/'hand_stage/hand/result.json')
    d.need(pin['manifest_sha256']==MANIFEST_SHA and pin['helper_sha256']==d.sha(__file__) and pin['image']==image and
           pin['no_intervening_Hand_flash_attested'] is True and (not pin['mock_only'] or mock),'Wrong corrective cache provenance')
    d.need((p/'ABORT.json').exists() and d.load(p/'exit.json')['actual_exit']!=0,'Closed interrupted cache required')
    stm_receipt(Path(pin['STM32_source']),inputs(),allow_mock=mock)
    d.need(h.get('MAC')==d.MAC['hand'] and h['chip']['chip']=='ESP32' and
           pin['read_wrapper_sha256']==d.sha(phase.__file__) and pin['read_group_regions']==16 and
           pin['read_group_maximum_reconnects']==32 and pin['manual_connector_sha256']==d.sha(manual.__file__),
           'Corrective cache identity/group/connector mismatch')
    receipts=list((p/'hand_stage/hand').glob('rom_connect_*.json'));d.need(bool(receipts) or mock,'No ROM provenance')
    for q in receipts:
        c=d.load(q);d.need(c['connector_sha256']==d.sha(manual.__file__) and c['automatic_fallback'] is False and c['reset_sequences']==0,'Wrong manual connector provenance')
        if c['status']=='ROM115200_TO19200_IDENTITY_PASS':
            d.need(c['MAC_115200']==c['MAC_19200']==d.MAC['hand'] and c['bulk_settings']['baudrate']==19200,'Wrong Hand identity/baud')
    return pin,h

def idle(p,stm_source,m,mock=False):
    stm_receipt(stm_source,m,allow_mock=mock)
    pin=d.load(p/'pins.json');h=d.load(p/'hand_stage/hand/result.json');q=R/h['readback']['path']
    d.need(not (p/'ABORT.json').exists() and d.load(p/'exit.json')['actual_exit']==0 and
           pin['manifest_sha256']==MANIFEST_SHA and (not pin['mock_only'] or mock) and
           h['status']=='HAND_RECAL_APPLICATION_IDENTITY_PASS' and h['MAC']==d.MAC['hand'] and h['preserved_neighbors'] and
           q.resolve().is_relative_to((p/'hand_stage').resolve()) and q.stat().st_size==m['hand']['bytes'] and
           d.sha(q)==m['hand']['sha256'],'Corrective Hand identity incomplete')
    out=Path(tempfile.mkdtemp(prefix='idle_',dir=p));v=d.load(R/m['builds']['cap30']['path'])
    reader=deployed.read.Reader(out,v['snapshot'],v['hand_diagnostics']);code=1
    prior=signal.signal(signal.SIGALRM,lambda *_:(_ for _ in ()).throw(TimeoutError('Idle RAM25s budget')));signal.alarm(25)
    try:
        d.save(out/'usb.json',d.Hardware().preflight('stm32'))
        uid=tuple(decode(reader.cli(['-r32','0x1FFF7A10',12]),0x1fff7a10,3));d.need(uid==stm.f.STM_UID,'Wrong STM32 UID')
        first=None
        for _ in range(2):
            s,h=reader.sample();d.append(out/'snapshots.jsonl',dict(utc=d.UTC(),snapshot=s,diagnostics=h))
            d.need(s['version']==v['snapshot']['version'] and s['profile']==2 and s['initialized']==1 and
                   s['icr_state'] in (0,1) and not s['icr_fault'] and not s['faults'] and s['output_inhibited']==1 and
                   all(s[k]==0 for k in ('authorized','stby','ccr1','ccr2','pi_enabled_mask','drive_permit','starts','icr_starts')) and
                   s['feedback_valid']==1 and s['stationary_ms']>=200 and s['speed_left_millirpm']==s['speed_right_millirpm']==0,
                   'Idle/output-off/stationary/zero START gate failed; keep VM disconnected')
            if first:
                d.need(0<((s['tick']-first['tick'])&0xffffffff)<0x80000000 and
                       all(s[k]==first[k] for k in ('uart_errors','parse_errors','overflows','comm_hard','recoveries')),
                       'Central tick/communication/recovery changed during idle; preserve evidence')
            else:first=s.copy()
            time.sleep(.2)
        code=0;print('PASS — current central idle/output-off/stationary/zero START; mode='+str(h['selected'])+'. VM stays RỜI.',flush=True)
    except BaseException as e:d.latch(out,'IDLE',str(e));raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,prior);d.save(out/'result.json',dict(actual_exit=code,mock_only=mock,hardware_function='IDLE_SCOPE_ONLY'));print('Evidence:',out,flush=True)
    return code

def main(argv=None,prompt=input,hardware_factory=None):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('action',choices=('plan','stm32','hand','idle'))
    ap.add_argument('--session',type=Path,default=DEFAULT);ap.add_argument('--stm32-session',type=Path,default=DEFAULT)
    ap.add_argument('--resume-from',type=Path);a=ap.parse_args(argv);m=inputs();p=a.session.resolve()
    if a.action=='plan':
        phase.old.mode.hand_sector.sdk();deployed.deployed_inputs()
        print('OFFLINE PASS — corrected STM32cap30/Hand; retain Bridge/APK; manual group16/phase/full-byte/NVS checks unchanged; no IO');return 0
    d.need(R in p.parents,'Evidence must be inside project')
    mock=hardware_factory is not None
    if a.action=='idle':
        d.need(prompt('VM RỜI/bánh đứng yên; Enter cho RAM-only post-deploy check: ')== '', 'No idle authorization')
        return idle(p,a.stm32_session.resolve(),m,mock)
    if a.action=='hand':stm_receipt(a.stm32_session.resolve(),m,allow_mock=mock)
    d.need(not p.exists(),'Session consumed; no retry')
    print('VM RỜI/cutoff OFF; Hand thả; apps/console/debugger đóng. CHỈ '+a.action.upper()+', không Bridge/APK. Không ARM/START/mode/K0.',flush=True)
    if a.resume_from:print('Reuse chỉ khi cùng Hand chưa ghi/erase/calibration từ source; Enter dưới đây xác nhận điều này.',flush=True)
    d.need(prompt('Enter cho phép đúng stage '+a.action+' với candidate đã review: ')== '', 'No deployment authorization')
    records={};ctx=None
    if a.action=='hand':
        phase.old.mode.hand_sector.sdk();span=(0x10000+m['hand']['bytes']+4095)//4096*4096+4096
        if a.resume_from:
            saved=phase.header;phase.header=cache_header
            try:ctx=phase.load_resume(a.resume_from.resolve(),m['hand'],span,mock)
            finally:phase.header=saved
            records=ctx['records'];print('REUSED',len(records),'4KiB chunks; phase',ctx['phase'],'; no rewriting post-write cache.',flush=True)
    p.mkdir();code=1
    pin=dict(helper_sha256=d.sha(__file__),manifest_sha256=MANIFEST_SHA,action=a.action,mock_only=mock)
    if a.action=='hand':pin.update(image=m['hand'],STM32_source=str(a.stm32_session.resolve()),no_intervening_Hand_flash_attested=True,resume_from=str(a.resume_from.resolve()) if a.resume_from else None)
    if ctx and ctx['phase']=='after_span':pin.update(verification_only=True,original_write_source=str(ctx['origin']['source']),preservation_reference_sha256=ctx['origin']['before_sha256'])
    phase.old.durable_save(p/'pins.json',pin)
    prior=signal.signal(signal.SIGALRM,lambda *_:(_ for _ in ()).throw(TimeoutError('Deployment budget; no retry')))
    try:
        with (p/'deployment.log').open('x') as log,contextlib.redirect_stdout(phase.old.mode.paired.Tee(__import__('sys').stdout,log)),contextlib.redirect_stderr(phase.old.mode.paired.Tee(__import__('sys').stderr,log)):
            if a.action=='stm32':
                (p/'stm32').mkdir();stm.f.run(p,{'stm32':[m['stm32']['30']]},hardware_factory(p) if mock else STMHardware(p),roles=('stm32',))
            else:
                stage=p/'hand_stage';stage.mkdir();signal.alarm(2400)
                # Same proven operator connector at EVERY planned reconnect.
                original=manual.Hardware.__dict__['operator_prompt'];manual.Hardware.operator_prompt=staticmethod(prompt)
                try:
                    if ctx and ctx['phase']=='after_span':
                        hw=hardware_factory(stage,m['hand'],records) if mock else manual.ReadOnlyHardware(stage,m['hand'],records);phase.verify_only(stage,m['hand'],hw,ctx['origin'])
                    else:
                        hw=hardware_factory(stage,m['hand'],records) if mock else manual.Hardware(stage,m['hand'],records);phase.old.mode.hand_sector.deploy(stage,m['hand'],hw,prompt)
                finally:manual.Hardware.operator_prompt=original
                h=d.load(stage/'hand/result.json');q=R/h['readback']['path']
                d.need(h['status']=='HAND_RECAL_APPLICATION_IDENTITY_PASS' and h['preserved_neighbors'] and
                       q.stat().st_size==m['hand']['bytes'] and d.sha(q)==m['hand']['sha256'] and q.read_bytes()==(R/m['hand']['path']).read_bytes(),'Hand full identity failed')
            d.save(p/'acceptance.json',dict(status='CORRECTIVE_APPLICATION_IDENTITY_PASS',stage=a.action,mock_only=mock,
                Bridge='UNCHANGED_RETAINED_MODE_RELEASE',APK='NOT_ACCESSED; 1.4 artifact retained, Android update is separately verified',hardware_function='NOT TESTED'));code=0
    except BaseException as e:
        d.latch(p,'CORRECTIVE_DEPLOY',type(e).__name__+': '+str(e));traceback.print_exc();raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,prior);d.save(p/'exit.json',dict(actual_exit=code));print('Evidence:',p,flush=True)
    print('PASS — application identity only; VM stays RỜI. No automatic hardware test.',flush=True);return 0

if __name__=='__main__':raise SystemExit(main())
