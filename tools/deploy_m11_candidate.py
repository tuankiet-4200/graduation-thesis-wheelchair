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
SESSION=R/'docs/testing/evidence/B_LITE/hardware/m11/deploy_20261222_01'

def inputs():
    d.need(d.sha(MANIFEST)==MANIFEST_SHA,'Reviewed M11 manifest changed')
    m=d.load(MANIFEST)
    for role,image in m['images'].items():
        d.need(role in ('bridge','stm32'),'Only affected boards')
        p=R/image['path'];d.need(p.stat().st_size==image['bytes'] and d.sha(p)==image['sha256'],'Candidate identity: '+role)
        d.need(image['offset']==('0x10000' if role=='bridge' else '0x08000000'),'Wrong app address')
    for item in m['rollback_applications'].values():d.need(d.sha(R/item['path'])==item['sha256'],'Rollback identity changed')
    for path,h in m['deployment_dependencies'].items():d.need(d.sha(R/path)==h,'Deployment dependency changed: '+path)
    return m,{role:[image] for role,image in m['images'].items()}

class Hardware(x.BridgeBootHardware):
    deployment_budget_s=1200
    def preflight(self,role):
        if role=='stm32':return stm.Hardware(self.session).preflight(role)
        d.need(role=='bridge','No Hand access');return super().preflight(role)

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('action',choices=('plan','deploy'));ap.add_argument('--session',type=Path,default=SESSION);a=ap.parse_args()
    m,images=inputs()
    os.environ['ESPTOOL_CFGFILE']=str(f.CFG);d.verify_api_arguments();f.fresh.read_api_contract()
    _,cmds,loader,rom=d.modules();d.need(loader.WRITE_BLOCK_ATTEMPTS==1,'No write retries')
    from types import SimpleNamespace
    with contextlib.redirect_stdout(__import__('io').StringIO()):
        b=images['bridge'][0];raw=(R/b['path']).read_bytes()
        same=cmds._update_image_flash_params(rom,0x10000,SimpleNamespace(chip='esp32',flash_mode='dio',flash_freq='40m',flash_size='2MB'),raw)
    d.need(same==raw,'Tool would transform candidate')
    if a.action=='plan':print('OFFLINE PASS — pinned Bridge/STM32 applications +rollback; no device access.');return
    p=a.session.resolve();d.need(R in p.parents and not p.exists(),'Fresh session only; no retry')
    print('VM RỜI/cutoff OFF. Đóng PC/Android/serial/debugger. Giữ nguồn logic STM32 qua USB Bridge; không thêm nguồn.',flush=True)
    d.need(input('Chỉ khi được phê duyệt deployment: gõ DEPLOY M11: ')=='DEPLOY M11','No deployment approval')
    p.mkdir(parents=True);[(p/role).mkdir() for role in images];d.save(p/'pins.json',dict(manifest_sha256=d.sha(MANIFEST),images=images))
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
