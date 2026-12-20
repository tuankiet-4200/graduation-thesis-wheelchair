"""One approved Bridge application deployment + one operator Voice Forward/STOP.
--prepare/--check are file/API only. Never deploy STM32/Hand or auto retry.
"""
import argparse
import contextlib
import os
from pathlib import Path
import shutil
import signal
import sys

import recover_voice_diag_bridge as recovery
import run_voice_active_first_stop as active

base=active.base
R=base.R
MANIFEST=R/'docs/testing/evidence/M10_VOICE_TERMINAL_FIX/build_20261221_01/candidate_manifest.json'
MANIFEST_SHA='7dc138e6f6b62c54c3ddc4f7b456fb31968a50c734f55304d611265aee027d8c'
APP_SHA='2a6da1947010bd55e36ee4881136d89b676aec4f466d0e64e8e42b7592dec22c'
ARCHIVE=MANIFEST.parent/'candidate_and_deployed_rollback.tar.gz'
ARCHIVE_SHA='59e5d5e10572d4b749f6e71b3835d15f4a68723cb69106f5a29f13c149a61b73'
SESSION=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_operational_once_20261221_01'


def inputs():
    base.need(base.sha(MANIFEST)==MANIFEST_SHA,'Reviewed manifest changed')
    m=base.json.loads(MANIFEST.read_text());image=m['images']['bridge'][0]
    base.need(set(m['images'])=={'bridge'} and len(m['images']['bridge'])==1 and image['offset']=='0x10000' and image['bytes']==816864 and image['sha256']==APP_SHA,'Only reviewed Bridge application may be written')
    base.need(((0x10000+image['bytes']+4095)//4096)*4096<=0x110000,'Application exceeds factory partition')
    for image in m['images']['bridge']+m['rollback_images']['bridge']+m['retained_STM']+m['retained_bridge_boot_and_partition']:
        f=R/image['path'];base.need(f.stat().st_size==image['bytes'] and base.sha(f)==image['sha256'],'Artifact changed: '+str(f))
    for name,h in m['source_sha256'].items():base.need(base.sha(R/name)==h,'Reviewed build source changed: '+name)
    base.need(base.sha(ARCHIVE)==ARCHIVE_SHA,'Verified rollback archive changed')
    base.need(base.sha(recovery.CFG)==recovery.CFG_SHA,'38400 transfer configuration changed')
    return m


def retained_inputs():
    old,_=active.ram.check()
    active.ram.retained_bridge(old);active.ram.retained_stm32(old)
    for name in ('ip','nmcli','iw','fuser'):
        base.need(shutil.which(name) is not None,'Missing operator tool: '+name)
    for tool in (Path('/usr/bin/sudo'),Path('/usr/bin/timeout'),Path('/usr/bin/tcpdump'),Path('/bin/kill'),recovery.d.dep.programmer()):
        base.need(os.access(tool,os.X_OK),'Missing/non-executable operator tool: '+str(tool))


def identity(p,m):
    result=base.json.loads((p/'deployment/result.json').read_text())
    base.need(result['status']=='BRIDGE_DIAGNOSTIC_APPLICATION_IDENTITY_PASS' and result['MAC']==recovery.d.dep.MAC['bridge'] and result['baud']==38400 and result['write_verification_returned'] and result['application_reset_requested'],'Bridge deployment not fully verified')
    rb=result['readbacks']['0x10000'];f=Path(rb['path']);expected=p/'deployment/bridge_0x10000_readback.bin'
    base.need(f.resolve()==expected.resolve() and rb['bytes']==816864 and rb['sha256']==APP_SHA and f.stat().st_size==816864 and base.sha(f)==APP_SHA and f.read_bytes()==(R/m['images']['bridge'][0]['path']).read_bytes(),'New deployment readback identity/provenance mismatch')
    return result


class Hardware(active.Hardware):
    def __init__(self,p):super().__init__(p);self.reuse_initial_attestation=True
    def verified_firmware(self,p):
        m=inputs();verified=identity(p,m)
        # This historical manifest describes the unchanged STM32 RAM layout,
        # not the newly deployed Bridge application.
        self.manifest,self.build=active.ram.check()
        base.save(p/'setup/current_bridge.json',verified)
        base.save(p/'setup/retained_stm32.json',active.ram.retained_stm32(self.manifest))
    def ask(self,text):
        if self.reuse_initial_attestation:
            self.reuse_initial_attestation=False
            base.need((self.p/'deployment_VM_OFF_attestation.json').exists(),'Initial VM attestation missing')
            print('WAIT — nạp/readback PASS; VM vẫn RỜI. Đang kiểm proof mới, arm trace, VOICE ACK và capture.',flush=True)
            return
        return super().ask(text)


def prepare(p):
    m=inputs();recovery.api(m) # Configuration loaded BEFORE first esptool import.
    retained_inputs()
    p.mkdir(parents=True,exist_ok=False)
    for name in ('deployment','pc','network','setup','console','stm'):(p/name).mkdir()
    files=[Path(__file__),Path(active.__file__),Path(base.__file__),Path(active.ram.__file__),Path(recovery.__file__),Path(recovery.d.__file__),Path(recovery.d.dep.__file__),Path(recovery.d.fresh.__file__),recovery.CFG,MANIFEST,ARCHIVE,base.PCAP_SOURCE,R/'tools/voice/demo.env',R/'tools/voice/scripts/run_device_mic.sh']
    files += [R/'tools'/n for n in ('bridge_first_incident.py','m10_rf5_console_init.py','m10_rf5_serial_rx.py','m10_rf5_nm_powersave.py')]
    files += list((R/'tools/voice/voice_control').glob('*.py'))+list((R/'tools/voice_campaign').glob('*.py'))
    files += [R/n for n in m['source_sha256']]
    ext=[Path('/home/kietnt/Projects/voice-whisper-deps/whisper.cpp/build/bin/whisper-cli'),Path('/home/kietnt/Projects/voice-whisper-deps/whisper.cpp/models/ggml-tiny.en.bin')]
    base.save(p/'pins.json',dict(budget_s=base.BUDGET,planned_STARTs=1,files={str(f.relative_to(R)):base.sha(f) for f in files},external_files={str(f):base.sha(f) for f in ext},candidate_manifest_sha256=MANIFEST_SHA,scope='ONE Bridge app38400/full readback + ONE manually confirmed Forward/spoken STOP',trace_schema=active.schema()))


def execute(p,flash_hw=None,voice_hw=None):
    # These checks precede any device access, including a repeated invocation.
    base.check(p);m=inputs()
    base.need(not any((p/n).exists() for n in ('operator.once','run.once','ABORT.json','result.json','exit.json','deployment/recovery.once')),'Attempt consumed; no IO/retry')
    recovery.api(m)
    retained_inputs()
    hw=voice_hw or Hardware(p)
    code=2;stage='initial_attestation';deploy_code=None
    try:
        # Deliberately use the genuine prompt, not Hardware's later reuse hook.
        base.Hardware.ask(hw,'[1/4] VM RỜI, cutoff OFF; bánh nâng/cố định, không người. Bridge USB0:2, ST-Link có sẵn; Hand Neutral/deadman thả, đang HAND. Đóng mọi console/Voice khác. Enter cho phép nạp DUY NHẤT Bridge; ABORT để dừng.')
        base.save(p/'deployment_VM_OFF_attestation.json',dict(utc=base.utc(),VM_disconnected=True,operator_authorized_bridge_application_only=True))
        with (p/'operator.once').open('x') as f:f.write(base.utc()+'\n')
        stage='bridge_deployment'
        def deadline(*_):raise TimeoutError('Bridge deployment600s budget; no retry')
        old=signal.signal(signal.SIGALRM,deadline);signal.alarm(600)
        class Tee:
            def __init__(self,log,screen):self.log=log;self.screen=screen
            def write(self,s):self.log.write(s);self.log.flush();self.screen.write(s);self.screen.flush();return len(s)
            def flush(self):self.log.flush();self.screen.flush()
        try:
            with (p/'deployment/transfer.log').open('x') as log:
                with contextlib.redirect_stdout(Tee(log,sys.stdout)),contextlib.redirect_stderr(Tee(log,sys.stderr)):
                    recovery.run(p/'deployment',m,flash_hw or recovery.Hardware())
            identity(p,m);deploy_code=0
        except BaseException as exc:
            deploy_code=130 if isinstance(exc,KeyboardInterrupt) else 1
            raise
        finally:
            signal.alarm(0);signal.signal(signal.SIGALRM,old)
            base.save(p/'deployment/exit.json',dict(utc=base.utc(),actual_exit=deploy_code))
        print('VERIFIED — Bridge MAC +write verify +816864-byte full readback SHA256. Không nạp STM32/Hand. VM vẫn RỜI.',flush=True)
        stage='one_forward_spoken_stop';code=base.run(p,hw)
        if hw.trace_failure:
            recovery.d.dep.latch(p,'trace',hw.trace_failure);code=2
        if code:recovery.d.dep.latch(p,'operational test','Supervisor failed; preserve original result/trace/transport')
        base.save(p/'active_trace_result.json',dict(actual_exit=code,trace_complete=hw.collector.done,trace_failure=hw.trace_failure,offline_causal_review='REQUIRED; distinguish speech/cleanup, central revocation, RF, UART and UDP',no_automatic_retry=True))
    except BaseException as exc:
        recovery.d.dep.latch(p,stage,type(exc).__name__+': '+str(exc))
        base.append(p/'setup/launcher_errors.jsonl',dict(utc=base.utc(),stage=stage,error=type(exc).__name__+': '+str(exc)))
        print('ABORT — cutoff OFF, RÚT VM. Không chạy lại; giữ evidence. '+str(exc),flush=True)
        code=130 if isinstance(exc,KeyboardInterrupt) else 2
    finally:
        base.save(p/'exit.json',dict(utc=base.utc(),actual_exit=code,stage=stage,Bridge_deployment_actual_exit=deploy_code))
        base.save(p/'inventory.json',{str(f.relative_to(p)):base.sha(f) for f in p.rglob('*') if f.is_file() and f.name!='inventory.json'})
    print('Evidence: '+str(p),flush=True)
    return code


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--session',type=Path,default=SESSION)
    parser.add_argument('--prepare',action='store_true');parser.add_argument('--check',action='store_true')
    a=parser.parse_args();p=a.session.resolve()
    if a.prepare:prepare(p)
    if a.prepare or a.check:
        base.check(p);m=inputs();recovery.api(m);retained_inputs()
        print('FILE/API ONLY PASS — no device access. '+str(p));return
    raise SystemExit(execute(p))


if __name__=='__main__':
    sys.path.insert(0,str(R/'tools/voice'));main()
