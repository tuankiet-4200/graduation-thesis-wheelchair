"""One approved operator Bridge application B=M10, no paired rollback/restore.
plan and mocks never open a device. Reuse the retained known ESP32 ROM115200->38400
connector and app-only write/full-byte-readback implementation unchanged.
"""
import argparse,contextlib,io,os,signal,sys,traceback
from pathlib import Path
from types import SimpleNamespace
import deploy_m11_candidate as retained

d=retained.d;f=retained.f;R=retained.R
MANIFEST=R/'docs/testing/evidence/M11/softap_ab_preparation_20261223_01/deployment_manifest.json'
MANIFEST_SHA='d5f0f09487ac739a5a6e5d2d8604bd9c945a65ea696a2693ab1279a499ad8f4a'
SESSION=R/'docs/testing/evidence/B_LITE/hardware/m11/softap_ab_m10_deploy_20261223_01'


def inputs():
    d.need(d.sha(MANIFEST)==MANIFEST_SHA,'Approved A/B manifest changed')
    m=d.load(MANIFEST)
    d.need(m['roles']==['bridge'] and m['ROM_baud']==115200 and m['transfer_baud']==38400,'Wrong A/B scope')
    d.need(d.sha(R/m['proposal'])==m['proposal_sha256'],'Proposal identity changed')
    for name,digest in m['dependencies'].items():d.need(d.sha(R/name)==digest,'Dependency changed: '+name)
    for key in ('approved_image','retained_M11','retained_STM32','untouched_Hand'):
        image=m[key];p=R/image['path']
        d.need(p.stat().st_size==image['bytes'] and d.sha(p)==image['sha256'],'Retained artifact changed: '+key)
    a=m['approved_image']
    d.need((a['offset'],a['bytes'],a['sha256'])==('0x10000',816880,'9885f88142926d362188123d69a996db16786d651da1ef976a00ef0eb688efb7'),'Only approved M10 Bridge application allowed')
    d.need((int(a['offset'],16)+a['bytes']+4095)//4096*4096==0xd8000,'App erase footprint changed')
    # File/API checks only: no CubeProgrammer, sysfs, serial or network access.
    os.environ['ESPTOOL_CFGFILE']=str(f.CFG)
    d.verify_api_arguments();f.fresh.read_api_contract()
    _,cmds,loader,rom=d.modules()
    d.need(loader.DEFAULT_TIMEOUT==cmds.DEFAULT_TIMEOUT==loader.DEFAULT_SERIAL_WRITE_TIMEOUT==10,'Reviewed tool timeouts not active')
    d.need(loader.WRITE_BLOCK_ATTEMPTS==loader.DEFAULT_CONNECT_ATTEMPTS==loader.DEFAULT_OPEN_PORT_ATTEMPTS==1,'No retries allowed')
    with contextlib.redirect_stdout(io.StringIO()):
        raw=(R/a['path']).read_bytes()
        transformed=cmds._update_image_flash_params(rom,0x10000,SimpleNamespace(chip='esp32',flash_mode='dio',flash_freq='40m',flash_size='2MB'),raw)
    d.need(transformed==raw,'esptool would alter the approved image')
    return m,{'bridge':[a]}


class Hardware(retained.Hardware):
    def preflight(self,role):
        d.need(role=='bridge','A/B is Bridge-only: no Hand/STM32 device access')
        return super().preflight(role)
    def cli(self,*args,**kwargs):raise RuntimeError('SWD/STM32 access forbidden in Bridge A/B')


def main(argv=None,hardware_factory=None,prompt=input):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('plan','deploy'))
    parser.add_argument('--session',type=Path,default=SESSION)
    a=parser.parse_args(argv);m,images=inputs()
    if a.action=='plan':
        print('OFFLINE PASS — M10 Bridge816880 pin +M11 restore artifact; ROM115200→38400, app-only/full readback; no devices.')
        return 0
    p=a.session.resolve()
    d.need(R in p.parents and not p.exists(),'Session exists/consumed: no retry or restore; preserve evidence')
    print('VM RỜI/cutoff OFF. Đóng Android/PCVoice, serial và debugger. Hand thả/Neutral.\n'
          'CHỈ application Bridge M10; giữ STM32/Hand và nguồn logic. Không rút USB Bridge.',flush=True)
    d.need(prompt('Enter xác nhận VM rời và cho phép nạp Bridge M10 đã duyệt: ')== '', 'No physical VM-OFF authorization; no device access')
    p.mkdir(parents=True);(p/'bridge').mkdir()
    d.save(p/'pins.json',dict(manifest_sha256=MANIFEST_SHA,launcher_sha256=d.sha(__file__),images=images,
                            roles=['bridge'],scope=m['scope']))
    code=1
    def expired(*_):raise TimeoutError('Bounded deployment budget expired; stop, no retry')
    old_handler=signal.signal(signal.SIGALRM,expired)
    try:
        with (p/'deployment.log').open('x') as log,contextlib.redirect_stdout(retained.Tee(sys.stdout,log)),contextlib.redirect_stderr(retained.Tee(sys.stderr,log)):
            try:
                hw=Hardware(p,'manual',prompt,38400) if hardware_factory is None else hardware_factory(p)
                f.run(p,images,hw,roles=('bridge',))
                result=d.load(p/'result.json')
                result.update(scope=m['scope'],temporary_mixed_pair=True,M11_restore_automatic=False,
                              next_action='Phone Wi-Fi settings only: one association/DHCP. No Android control app/PCVoice/motion.')
                d.save(p/'result.json',result);code=0
            except BaseException as e:
                code=130 if isinstance(e,KeyboardInterrupt) else 1
                d.latch(p,'M11_SOFTAP_AB_B',type(e).__name__+': '+str(e))
                traceback.print_exc();raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,old_handler)
        d.save(p/'exit.json',dict(actual_exit=code))
        print('Evidence: '+str(p),flush=True)
    print('PASS — BRIDGE M10 FULL APPLICATION IDENTITY ONLY. VM vẫn RỜI.\n'
          'Không mở serial/appVoice. Dùng Wi-Fi settings phone kiểmSSID và một lần DHCP.\n'
          'Không tự restoreM11 hoặc nạp board khác; báo kết quả để review.',flush=True)
    return 0

if __name__=='__main__':raise SystemExit(main())
