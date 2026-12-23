"""Operator STM32-only candidate; capture existing latched RAM fault before flash.
No ESP UART, mode/ARM/START/K0, automatic retry or rollback. Plan is file-only.
"""
import argparse,contextlib,signal,sys,traceback
from pathlib import Path
import continue_stm32_final as retained
import deploy_m11_candidate as logtools
from b2_hardware import decode

d=retained.d;f=retained.f;R=retained.R
MANIFEST=R/'docs/testing/evidence/M11/final_android_pwm_20261223_01/stm32_deployment_manifest.json'
MANIFEST_SHA='071959da30ee041d63de8b6b06ae069e474371d7409f34e77703409e42871cd5'

def inputs():
    d.need(d.sha(MANIFEST)==MANIFEST_SHA,'PWM deployment manifest changed')
    m=d.load(MANIFEST)
    for name,h in m['dependencies'].items():d.need(d.sha(R/name)==h,'Retained tool changed: '+name)
    d.need(d.sha(R/m['source_deployed_layout'])==m['source_deployed_layout_sha256'],'Latched fault layout changed')
    d.need(d.sha(R/m['retained_Bridge_receipt'])==m['retained_Bridge_receipt_sha256'],'Retained M11Bridge receipt changed')
    for cap,v in m['images'].items():
        p=R/v['path'];d.need(cap in ('20','30','40','50') and v['offset']=='0x08000000' and p.stat().st_size==v['bytes'] and d.sha(p)==v['sha256'],'Candidate identity changed: '+cap)
    return m

class Hardware(retained.Hardware):
    def connect(self,*a):raise RuntimeError('No ESP access')
    def cli(self,args,out,index,timeout):
        text=super().cli(args,out,index,timeout)
        if args[:2]==['-r32','0x1FFF7A10']:
            d.stm_identity(text)
            d.need(tuple(decode(text,0x1FFF7A10,3))==f.STM_UID,'Wrong STM32 UID; no RAM/write')
            layout=d.load(R/inputs()['source_deployed_layout']);address=int(layout['address'],16)
            saved=super().cli(['-r32',hex(address),str(layout['bytes'])],out,90,5)
            d.stm_identity(saved);words=decode(saved,address,layout['bytes']//4)
            state={name:(v-2**32 if typ=='int32_t' and v>=2**31 else v) for (typ,name),v in zip(layout['fields'],words)}
            d.need(state.get('version')==layout['version'],'Current status layout unavailable; preserve and review before flash')
            d.save(out/'before_flash_status.json',dict(kind='One live RAM read; first-fault latched; non-atomic tick fields',status=state))
            print('SAVED — RAM first fault before flash: valid=%s origin=%s monitor_reason=%s at=%s' %
                  tuple(state.get(k) for k in ('first_valid','first_origin','first_monitor_reason','first_tick')),flush=True)
        return text

def main(argv=None,hardware_factory=None,prompt=input):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('action',choices=('plan','deploy'))
    ap.add_argument('--cap',type=int,choices=(20,30,40,50),default=30);ap.add_argument('--session',type=Path);a=ap.parse_args(argv);m=inputs()
    image=m['images'][str(a.cap)]
    if a.action=='plan':print('OFFLINE PASS — STM32 cap%d%% %s; RAMfirstfault beforewrite; no device access.'%(a.cap,image['sha256']));return 0
    p=a.session.resolve() if a.session else R/('docs/testing/evidence/B_LITE/hardware/m11/pwm%d_deploy_20261223_01'%a.cap)
    d.need(R in p.parents,'Session must stay inside project')
    d.need(not p.exists(),'Session exists/consumed; no retry or automatic rollback')
    print('VM RỜI/cutoffOFF; Hand có nguồn/thả. Đóng Android/PCVoice/debugger.\n'
          'CHỈ STM32 cap%d%%; giữ Bridge/Hand, không thêm target power. Đây chưa phải phê duyệt powered.'%a.cap,flush=True)
    d.need(prompt('Enter xác nhận các điều kiện trên và cho phép STM32 deployment cap%d%%: '%a.cap)=='','No hardware authorization')
    p.mkdir(parents=True);(p/'stm32').mkdir();d.save(p/'pins.json',dict(manifest_sha256=MANIFEST_SHA,helper_sha256=d.sha(__file__),image=image))
    code=1
    def expired(*_):raise TimeoutError('Deployment budget expired; no retry')
    old=signal.signal(signal.SIGALRM,expired)
    try:
        with (p/'deployment.log').open('x') as log,contextlib.redirect_stdout(logtools.Tee(sys.stdout,log)),contextlib.redirect_stderr(logtools.Tee(sys.stderr,log)):
            try:
                hw=Hardware(p) if hardware_factory is None else hardware_factory(p)
                f.run(p,{'stm32':[image]},hw,roles=('stm32',));code=0
            except BaseException as e:
                code=130 if isinstance(e,KeyboardInterrupt) else 1
                d.latch(p,'M11_PWM',type(e).__name__+': '+str(e));traceback.print_exc();raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,old);d.save(p/'exit.json',dict(actual_exit=code));print('Evidence: '+str(p),flush=True)
    print('PASS — STM32 application identity only. VM vẫn RỜI; no automatic motion/recovery. Review saved firstfault before powered.',flush=True)
    return 0
if __name__=='__main__':raise SystemExit(main())
