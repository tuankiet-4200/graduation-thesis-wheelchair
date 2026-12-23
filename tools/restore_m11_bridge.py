"""Approved operator M11 application restore on Bridge only; no firmware build.
Reuse manual ESP32 ROM115200->38400 and app-only write/full byte/SHA256 readback.
Hand must stay powered; no Hand/SWD IO, other rollback, UDP or mic in this tool.
"""
import argparse,contextlib,io,signal,sys,traceback
from pathlib import Path
from types import SimpleNamespace
import deploy_m11_softap_ab as base

d=base.d;f=base.f;R=base.R;Hardware=base.Hardware
MANIFEST=R/'docs/testing/evidence/M11/bridge_restore_hand_power_20261223_01/deployment_manifest.json'
MANIFEST_SHA='f368e52ebd29e81795cb658859e802cbe455370533ba39162ac440ce4400afa6'
SESSION=R/'docs/testing/evidence/B_LITE/hardware/m11/bridge_restore_m11_20261223_01'


def inputs():
    d.need(d.sha(MANIFEST)==MANIFEST_SHA,'M11 restore manifest changed')
    m=d.load(MANIFEST);base.inputs()  # Retained connector/API/configuration checks, file-only.
    d.need(m['roles']==['bridge'] and m['ROM_baud']==115200 and m['transfer_baud']==38400,'Wrong restore scope')
    for name,h in m['dependencies'].items():d.need(d.sha(R/name)==h,'Restore dependency changed: '+name)
    d.need(d.sha(R/m['operator_finding'])==m['operator_finding_sha256'],'Finding identity changed')
    for key in ('image','retained_M10','retained_STM32','untouched_Hand'):
        v=m[key];p=R/v['path']
        d.need(p.stat().st_size==v['bytes'] and d.sha(p)==v['sha256'],'Artifact changed: '+key)
    image=m['image']
    d.need((image['offset'],image['bytes'],image['sha256'])==('0x10000',818288,'72e4c6b770b184b885d8754cb32f4e77af9023395c2ffc12d6b2fabc593e5a9f'),'Only accepted M11 Bridge image permitted')
    source=R/m['source_M10_session']
    d.need(not (source/'ABORT.json').exists(),'Retained M10 deployment ABORT; review first')
    d.need({str(p.relative_to(source)) for p in source.rglob('*') if p.is_file()}==set(m['source_inventory']),'M10 evidence file set changed')
    for name,v in m['source_inventory'].items():
        p=source/name;d.need(p.stat().st_size==v['bytes'] and d.sha(p)==v['sha256'],'M10 retained receipt changed: '+name)
    root=d.load(source/'result.json');rec=d.load(source/'bridge/result.json')
    d.need(root['roles']==['bridge'] and root['mock_only'] is False and d.load(source/'exit.json')['actual_exit']==0,'Retained M10 deployment incomplete/mock')
    d.need(rec['status']=='FULL_APPLICATION_IDENTITY_PASS' and rec['write_verification_returned'] and rec['MAC']==m['MAC'],'Retained M10 identity not accepted')
    rb=Path(rec['readbacks']['0x10000']['path']);old=m['retained_M10']
    d.need(rb.resolve().is_relative_to(source.resolve()) and rb.stat().st_size==old['bytes'] and d.sha(rb)==old['sha256'],'Retained M10 readback changed')
    _,cmds,_,rom=d.modules()
    with contextlib.redirect_stdout(io.StringIO()):
        raw=(R/image['path']).read_bytes()
        transformed=cmds._update_image_flash_params(rom,0x10000,SimpleNamespace(chip='esp32',flash_mode='dio',flash_freq='40m',flash_size='2MB'),raw)
    d.need(transformed==raw,'Tool would alter M11 application bytes')
    return m,{'bridge':[image]}


def main(argv=None,hardware_factory=None,prompt=input):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=('plan','deploy'))
    parser.add_argument('--session',type=Path,default=SESSION);a=parser.parse_args(argv)
    m,images=inputs()
    if a.action=='plan':
        print('OFFLINE PASS — accepted M11 Bridge818288 +retained M10 fullreadback; ROM115200→38400, Bridge-only; no devices.')
        return 0
    p=a.session.resolve();d.need(R in p.parents and not p.exists(),'Restore session exists/consumed; no retry or other rollback')
    print('VM RỜI/cutoff OFF. GIỮ HAND CÓ NGUỒN LIÊN TỤC, thả/Neutral.\n'
          'Đóng Android/PCVoice/serial/debugger. Chỉ Bridge M11; không rút USBBridge hay chạm Hand/STM32.',flush=True)
    d.need(prompt('Enter xác nhận VM rời, Hand đang có nguồn và cho phép restore Bridge M11: ')== '', 'No physical authorization; no devices')
    p.mkdir(parents=True);(p/'bridge').mkdir()
    d.save(p/'pins.json',dict(manifest_sha256=MANIFEST_SHA,launcher_sha256=d.sha(__file__),images=images,roles=['bridge'],scope=m['scope'],Hand_powered='operator attested; not a measured central proof'))
    code=1
    def expired(*_):raise TimeoutError('Bounded deployment budget expired; no retry')
    old_handler=signal.signal(signal.SIGALRM,expired)
    try:
        with (p/'deployment.log').open('x') as log,contextlib.redirect_stdout(base.retained.Tee(sys.stdout,log)),contextlib.redirect_stderr(base.retained.Tee(sys.stderr,log)):
            try:
                hw=Hardware(p,'manual',prompt,38400) if hardware_factory is None else hardware_factory(p)
                f.run(p,images,hw,roles=('bridge',))
                result=d.load(p/'result.json');result.update(scope=m['scope'],Hand_must_remain_powered=True,
                    STM32_Hand_changed=False,next_action='Normal Android1.2 VM-OFF readiness/mode/STOP then speech; no powered admission from deployment PASS')
                d.save(p/'result.json',result);code=0
            except BaseException as e:
                code=130 if isinstance(e,KeyboardInterrupt) else 1
                d.latch(p,'M11_BRIDGE_RESTORE',type(e).__name__+': '+str(e));traceback.print_exc();raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,old_handler)
        d.save(p/'exit.json',dict(actual_exit=code));print('Evidence: '+str(p),flush=True)
    print('PASS — M11 BRIDGE FULL APPLICATION IDENTITY. Hand giữ nguồn, VM vẫn RỜI.\n'
          'Không mở serial/reset thêm; nối phone vào AP rồi kiểm actual central readiness trong APK1.2.',flush=True)
    return 0

if __name__=='__main__':raise SystemExit(main())
