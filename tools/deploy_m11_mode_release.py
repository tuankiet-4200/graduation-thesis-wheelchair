"""Operator-only M11 released-button mode candidate. No START/ARM/mode commands.
Reuse retained STM32/Bridge deployment, Hand read-first sector algorithm and ROM
connector. Hand uses a separate process so SDK timeout configs cannot contaminate
Bridge. Every failure stops; no automatic retry, rollback, erase-all or NVS erase.
"""
import argparse,contextlib,os,signal,subprocess,sys,traceback
from pathlib import Path
import deploy_m11_candidate as paired
import deploy_m10_hand_final as f
import continue_hand_recalibration as hand_connection
import deploy_hand_recalibration as hand_sector

d=f.d;R=f.R
MANIFEST=R/'docs/testing/evidence/M11/mode_release_20261223_01/deployment_manifest.json'
MANIFEST_SHA='40c3e4f1f48243ad4d3d2a5507c8dae614c22f5a5868cb91ae75cbac800d3430'
DEFAULT=R/'docs/testing/evidence/B_LITE/hardware/m11/mode_release_deploy_20261223_01'

def inputs():
    d.need(d.sha(MANIFEST)==MANIFEST_SHA,'Mode-release manifest changed')
    m=d.load(MANIFEST)
    for n,h in {**m['build_verification_sha256'],**m['source_sha256']}.items():d.need(d.sha(R/n)==h,'Build/source identity changed: '+n)
    for n,h in m['dependencies'].items():d.need(d.sha(R/n)==h,'Reviewed dependency changed: '+n)
    for n,v in m['baseline_receipts'].items():d.need(d.sha(R/n)==v,'Retained deployment evidence changed: '+n)
    for v in [m['hand'],m['bridge'],*m['stm32'].values(),*m['rollback'].values(),m['apk']]:
        p=R/v['path'];d.need(p.stat().st_size==v['bytes'] and d.sha(p)==v['sha256'],'Artifact changed: '+str(p))
    return m

def receipt(p,role,image):
    r=d.load(p/role/'result.json');d.need(r['status']=='FULL_APPLICATION_IDENTITY_PASS','Incomplete '+role)
    if role=='bridge':d.need(r['MAC']==d.MAC['bridge'],'Wrong Bridge receipt')
    q=Path(r['readbacks'][image['offset']]['path']);q=q if q.is_absolute() else R/q
    d.need(q.resolve().is_relative_to((p/role).resolve()) and q.stat().st_size==image['bytes'] and
           d.sha(q)==image['sha256'] and q.read_bytes()==(R/image['path']).read_bytes(),'Readback/provenance changed: '+role)

def accepted(p,m,allow_mock=False):
    d.need(not (p/'ABORT.json').exists() and d.load(p/'exit.json')['actual_exit']==0,'Prior paired deployment failed')
    a=d.load(p/'acceptance.json');d.need(a['manifest_sha256']==MANIFEST_SHA and (allow_mock or not a['mock_only']),'Prior acceptance pin/provenance changed')
    receipt(p,'bridge',m['bridge']);receipt(p,'stm32',m['stm32'][str(a['cap'])])
    h=d.load(p/'hand_stage/hand/result.json');q=R/h['readback']['path']
    d.need(h['status']=='HAND_RECAL_APPLICATION_IDENTITY_PASS' and h['MAC']==d.MAC['hand'] and h['preserved_neighbors'] and
           q.resolve().is_relative_to((p/'hand_stage').resolve()) and d.sha(q)==m['hand']['sha256'],'Hand acceptance changed')
    return a

def main(argv=None,hw_factory=None,hand_runner=None,prompt=input):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('action',choices=['plan','deploy','hand','hand-plan','idle'])
    ap.add_argument('--cap',type=int,choices=[30,40,50],default=30);ap.add_argument('--boards',choices=['paired','stm32'],default='paired')
    ap.add_argument('--session',type=Path,default=DEFAULT);ap.add_argument('--prior-session',type=Path)
    a=ap.parse_args(argv);m=inputs();p=a.session.resolve();mock=hw_factory is not None
    d.need(R in p.parents,'Session outside project')
    image=m['stm32'][str(a.cap)]
    if a.action in ('hand','hand-plan'):
        hand_sector.sdk() # file/API only; sets19200 ROM config before first SDK import.
        if a.action=='hand-plan':print('OFFLINE Hand sector/ROM115200→19200 API PASS');return 0
        d.need((p/'deployment.once').exists() and not (p/'ABORT.json').exists(),'Paired STM32/Bridge stage required before Hand')
        pin=d.load(p/'pins.json');d.need(pin['manifest_sha256']==MANIFEST_SHA and pin['cap']==a.cap and pin['helper_sha256']==d.sha(__file__),'Parent stage pins changed')
        receipt(p,'stm32',image);receipt(p,'bridge',m['bridge'])
        stage=p/'hand_stage';d.need(not stage.exists(),'Hand stage consumed; no retry');stage.mkdir()
        hand_connection.Hardware.session=stage
        def hand_expired(*_):raise TimeoutError('Retained Hand2400s bootloader budget; no retry')
        saved_signal=signal.signal(signal.SIGALRM,hand_expired);signal.alarm(2400)
        hand_code=1
        try:
            with (stage/'deployment.log').open('x') as log,contextlib.redirect_stdout(paired.Tee(sys.stdout,log)),contextlib.redirect_stderr(paired.Tee(sys.stderr,log)):
                try:
                    hand_sector.deploy(stage,m['hand'],hand_connection.Hardware(d.PORT['hand']),prompt);hand_code=0
                except BaseException as e:
                    d.latch(stage,'HAND_MODE_RELEASE',type(e).__name__+': '+str(e));traceback.print_exc();raise
        finally:
            signal.alarm(0);signal.signal(signal.SIGALRM,saved_signal);d.save(stage/'exit.json',dict(actual_exit=hand_code))
        return 0
    if a.action=='idle':
        import tempfile
        from observe_hand_final_powered import Reader,off
        acceptance=accepted(p,m,allow_mock=mock);v=d.load(R/m['builds']['stm32'][str(acceptance['cap'])])
        d.need(prompt('VM RÚT, bánh đứng yên; Enter cho phép một snapshot HOTPLUG (không reset/START): ')== '', 'No idle authorization')
        out=Path(tempfile.mkdtemp(prefix='idle_',dir=p))
        d.save(out/'usb.json',paired.stm.Hardware(p).preflight('stm32'))
        status,hand=Reader(out,v['snapshot'],v['hand_diagnostics']).sample()
        d.save(out/'snapshot.json',status);d.save(out/'hand.json',hand)
        d.need(status['version']==v['snapshot']['version'] and status['profile']==2 and status['initialized']==1 and off(status),'Current output-off/fault gate failed')
        d.need(status['starts']==status['icr_starts']==0 and status['feedback_valid']==1 and status['stationary_ms']>=200 and
               status['speed_right_millirpm']==status['speed_left_millirpm']==0,'Stationary/zero START gate failed')
        baseline=p/'idle_baseline.json'
        if baseline.exists():d.need(0<((status['tick']-d.load(baseline)['tick'])&0xffffffff)<0x80000000,'Central clock/boot changed')
        else:d.save(baseline,status)
        d.save(out/'result.json',dict(status='OUTPUT_OFF_STATIONARY_ZERO_START_PASS',mock_only=mock))
        print('PASS — output-off +stationary +zero START. Evidence:',out);return 0
    if a.action=='plan':
        f.api_checks({'hand':[m['hand']],'bridge':[m['bridge']]})
        q=subprocess.run([sys.executable,'-B',__file__,'hand-plan'],cwd=R)
        d.need(q.returncode==0,'Hand SDK plan failed');print('OFFLINE PASS — matched3boards, defaultcap30, exact artifacts/API; no hardware');return 0
    d.need(not p.exists(),'Fresh deployment session only; no retries')
    if a.boards=='stm32':
        d.need(a.prior_session is not None,'STM-only cap change requires prior new paired acceptance')
        accepted(a.prior_session.resolve(),m,allow_mock=mock)
    f.api_checks({'hand':[m['hand']],'bridge':[m['bridge']]})
    print('VM RÚT/cutoff OFF; Hand có nguồn/thả; đóng Android/PC/console/debugger.\n'
          'STM32 cap%d%% → Bridge manual BOOT/EN → Hand automatic ROM/read-first sectors; không erase NVS.\n'
          'Chưa thử powered; không thêm nguồn ST-Link.'%a.cap,flush=True)
    d.need(prompt('Enter cho phép đúng scope '+a.boards+': ')== '', 'No deployment authorization')
    p.mkdir();roles=('stm32','bridge') if a.boards=='paired' else ('stm32',)
    for role in roles:(p/role).mkdir()
    d.save(p/'pins.json',dict(manifest_sha256=MANIFEST_SHA,helper_sha256=d.sha(__file__),cap=a.cap,boards=a.boards,mock_only=mock))
    code=1
    def expired(*_):raise TimeoutError('Deployment budget expired; no retry')
    old=signal.signal(signal.SIGALRM,expired)
    try:
        with (p/'deployment.log').open('x') as log,contextlib.redirect_stdout(paired.Tee(sys.stdout,log)),contextlib.redirect_stderr(paired.Tee(sys.stderr,log)):
            hw=paired.Hardware(p,'manual',prompt,38400) if hw_factory is None else hw_factory(p)
            f.run(p,{'stm32':[image],'bridge':[m['bridge']]},hw,roles=roles)
            if a.boards=='paired':
                signal.alarm(0) # Child owns the retained2400s bootloader budget.
                if hand_runner is None:q=subprocess.run([sys.executable,'-B',__file__,'hand','--cap',str(a.cap),'--session',str(p)],cwd=R,timeout=2410).returncode
                else:q=hand_runner(p,m['hand'],prompt)
                d.need(q==0,'Hand stage failed; no retry/rollback')
                receipt(p,'bridge',m['bridge']);receipt(p,'stm32',image)
                h=d.load(p/'hand_stage/hand/result.json');q=R/h['readback']['path']
                d.need(h['MAC']==d.MAC['hand'] and h['preserved_neighbors'] and q.resolve().is_relative_to(p.resolve()) and d.sha(q)==m['hand']['sha256'],'Hand full readback missing')
                d.save(p/'acceptance.json',dict(status='MATCHED3_APPLICATION_IDENTITIES_PASS',manifest_sha256=MANIFEST_SHA,cap=a.cap,mock_only=mock,physical_function='NOT TESTED'))
            code=0
    except BaseException as e:
        d.latch(p,'MODE_RELEASE',type(e).__name__+': '+str(e));traceback.print_exc();raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,old);d.save(p/'exit.json',dict(actual_exit=code));print('Evidence:',p,flush=True)
    print('PASS — application identities only; VM vẫn RỜI. Kiểm mode bằng app, không START.',flush=True)
    return 0
if __name__=='__main__':raise SystemExit(main())
