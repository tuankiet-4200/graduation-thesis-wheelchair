"""M11 app-only paired deployment preparation. Hardware action needs separate approval.
Reuse reviewed manual-BOOT Bridge connection and RF5 write/full-readback implementation.
No Hand access, whole erase, auto retry, rollback or runtime stimulus.
"""
import argparse,contextlib,json,os,sys,traceback
from pathlib import Path
import deploy_m10_hand_final as f
import recover_hand_final as x
import continue_stm32_final as stm

d=f.d;R=f.R
MANIFEST=R/'docs/testing/evidence/M11/software_20261222_01/candidate_manifest.json'
MANIFEST_SHA='acfb34fcd62bdc22f035172ce8665edd5522bee06ff11e39044a3af0bc3c9112'
# Reviewed host-only error classification; original candidate manifest stays immutable.
PREFLIGHT_ORIGINAL_SHA='2ff057a865e2ad2009f908d6374978e0a9690400f4649c531478d1ad3cb32a2f'
PREFLIGHT_REVIEWED_SHA='dd637a211d3c61e68cc7118a6629514673688ee6918d7452cff7cc8f2268a218'
SESSION=R/'docs/testing/evidence/B_LITE/hardware/m11/deploy_20261222_03'

def inputs():
    d.need(d.sha(MANIFEST)==MANIFEST_SHA,'Reviewed M11 manifest changed')
    m=d.load(MANIFEST)
    for role,image in m['images'].items():
        d.need(role in ('bridge','stm32'),'Only affected boards')
        p=R/image['path'];d.need(p.stat().st_size==image['bytes'] and d.sha(p)==image['sha256'],'Candidate identity: '+role)
        d.need(image['offset']==('0x10000' if role=='bridge' else '0x08000000'),'Wrong app address')
    for item in m['rollback_applications'].values():d.need(d.sha(R/item['path'])==item['sha256'],'Rollback identity changed')
    for path,h in m['deployment_dependencies'].items():
        if path=='tools/continue_stm32_final.py':
            d.need(h==PREFLIGHT_ORIGINAL_SHA,'Original preflight dependency pin changed')
            h=PREFLIGHT_REVIEWED_SHA
        d.need(d.sha(R/path)==h,'Deployment dependency changed: '+path)
    return m,{role:[image] for role,image in m['images'].items()}

class Hardware(x.BridgeBootHardware):
    deployment_budget_s=1200
    def __init__(self,session,method='manual',prompt=input,baud=38400):
        d.need(method=='manual' and baud==38400,'One reviewed manual115200→38400 method only')
        super().__init__(session,method,prompt,baud)
        self.baud=115200  # Parent operation receipt now records the real initial baud.
    def connect(self,role):
        d.need(role=='bridge','M11 connector is Bridge-only; no Hand IO')
        import serial
        _,_,loader,rom=d.modules()
        port=serial.Serial(port=None,baudrate=115200,timeout=3,exclusive=True,
                           bytesize=8,parity='N',stopbits=1,xonxoff=False,rtscts=False,dsrdtr=False)
        port.dtr=False;port.rts=False;port.port=d.PORT['bridge']
        record=dict(utc=d.UTC(),method='MANUAL_KNOWN_ESP32_ROM115200_TO38400',
                    by_path=d.PORT['bridge'],start_baud=115200,bulk_baud=38400,
                    connect_attempts=1,automatic_fallback=False,reset_sequences=0,flash_IO=False)
        file=self.session/'bridge/connection.json'
        try:
            port.open();record['opened_settings']=port.get_settings();d.save(file,record)
            print('ACTION — chỉ Bridge: giữ BOOT, nhấn/thả EN, chờ1giây rồi thả BOOT. Không chạm Hand/STM32.',flush=True)
            d.need(self.prompt('Enter khi nút đã thả và Bridge ở ROM: ')== '', 'Manual boot authorization missing')
            record['manual_boot_attested']=True;record['stage']='ROM_SYNC_115200';d.save(file,record)
            device=rom(port,115200)
            # Supported esptool sync API; explicit legacy-ROM identity below replaces
            # the generic GET_SECURITY_INFO probe, NOT any write/security checks.
            device.connect(mode='no_reset',attempts=1,detecting=True)
            d.need(not device.sync_stub_detected,'Fresh ROM required; no stale-stub reuse')
            d.need(device.CHIP_NAME=='ESP32' and device.USES_MAGIC_VALUE and
                   device.MAGIC_VALUE==0x00F01D83,'Unexpected chip-specific loader')
            magic=device.read_reg(loader.ESPLoader.CHIP_DETECT_MAGIC_REG_ADDR)
            record['chip_magic']=hex(magic)
            d.need(magic==device.MAGIC_VALUE,'Wrong chip ROM magic; no baud change/stub/write')
            device._post_connect()  # ESP32 inherits the SDK no-op hook; normal initialization retained.
            self.settings(device)
            mac=':'.join(f'{b:02x}' for b in device.read_mac());record['MAC_115200']=mac
            d.need(mac==d.MAC['bridge'],'Wrong Bridge MAC at115200; no baud change/stub/write')
            record['stage']='ROM_IDENTITY_115200_PASS';d.save(file,record)
            device.change_baud(38400)  # ESP32 SDK clock-corrected command + host change/flush.
            self.baud=38400;record['bulk_settings']=self.settings(device)
            mac=':'.join(f'{b:02x}' for b in device.read_mac());record['MAC_38400']=mac
            d.need(mac==d.MAC['bridge'],'Bridge identity after baud change failed; no stub/write')
            record.update(stage='ROM_IDENTITY_PASS',sync='FRESH_ROM_PASS');d.save(file,record)
            print('VERIFIED — ESP32 ROM magic +Bridge MAC115200→38400 PASS; tiếp app-only write/full readback.',flush=True)
            return device
        except BaseException as exc:
            record['error']=type(exc).__name__+': '+str(exc);d.save(file,record);port.close();raise
    def preflight(self,role):
        if role=='stm32':return stm.Hardware(self.session).preflight(role)
        d.need(role=='bridge','No Hand access');return super().preflight(role)

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('action',choices=('plan','deploy'));ap.add_argument('--session',type=Path,default=SESSION);a=ap.parse_args()
    m,images=inputs()
    os.environ['ESPTOOL_CFGFILE']=str(f.CFG);d.verify_api_arguments();f.fresh.read_api_contract()
    _,cmds,loader,rom=d.modules();d.need(loader.WRITE_BLOCK_ATTEMPTS==1,'No write retries')
    import inspect
    d.need('detecting' in inspect.signature(rom.connect).parameters and rom.CHIP_NAME=='ESP32' and
           rom.MAGIC_VALUE==0x00F01D83 and loader.ESPLoader.CHIP_DETECT_MAGIC_REG_ADDR==0x40001000,
           'Installed ESP32 ROM identity API differs')
    from types import SimpleNamespace
    with contextlib.redirect_stdout(__import__('io').StringIO()):
        b=images['bridge'][0];raw=(R/b['path']).read_bytes()
        same=cmds._update_image_flash_params(rom,0x10000,SimpleNamespace(chip='esp32',flash_mode='dio',flash_freq='40m',flash_size='2MB'),raw)
    d.need(same==raw,'Tool would transform candidate')
    if a.action=='plan':print('OFFLINE PASS — pinned Bridge/STM32 applications +rollback; no device access.');return
    p=a.session.resolve();d.need(R in p.parents and not p.exists(),'Fresh session only; no retry')
    print('VM RỜI/cutoff OFF. Đóng PC/Android/serial/debugger. Giữ nguồn logic STM32 qua USB Bridge; không thêm nguồn.',flush=True)
    d.need(input('Chỉ khi được phê duyệt deployment: gõ DEPLOY M11: ')=='DEPLOY M11','No deployment approval')
    p.mkdir(parents=True);[(p/role).mkdir() for role in images];d.save(p/'pins.json',dict(manifest_sha256=d.sha(MANIFEST),images=images,preflight_original_sha256=PREFLIGHT_ORIGINAL_SHA,preflight_reviewed_sha256=PREFLIGHT_REVIEWED_SHA,launcher_sha256=d.sha(Path(__file__))))
    # One manual Bridge BOOT/EN as prompted, then STM32 UID/write/full readback.
    # Proven reader persists original output/error; a failure stops both stages.
    hw=Hardware(p,'manual',input,38400)
    with (p/'deployment.log').open('x') as log,contextlib.redirect_stdout(Tee(sys.stdout,log)),contextlib.redirect_stderr(Tee(sys.stderr,log)):
        try:f.run(p,images,hw,roles=('bridge','stm32'))
        except BaseException as ex:d.latch(p,'M11',str(ex));traceback.print_exc();raise
    print('PASS — paired application identity only; VM stays OFF. Hardware app validation is separate.')
class Tee:
    def __init__(self,*s):self.streams=s
    def write(self,v):
        for f in self.streams:f.write(v);f.flush()
        return len(v)
    def flush(self):
        for f in self.streams:f.flush()
if __name__=='__main__':main()
