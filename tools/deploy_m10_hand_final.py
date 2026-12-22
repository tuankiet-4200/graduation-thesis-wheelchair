"""Operator-only final HAND deployment; plan is strictly file/API only.
Reuse RF5 USB/ROM/ST-Link code and supported esptool full-image reads. No builds,
whole erase, automatic rollback/retry, mode/ARM/START/K0/UDP or microphone.
"""
import argparse
import contextlib
import io
import os
from pathlib import Path
import signal
import tempfile
import sys
import time
import traceback
from types import SimpleNamespace

import m10_rf5_deploy as d
import m10_rf5_fresh_identity as fresh

R=d.R
MANIFEST=R/'docs/testing/evidence/M10_HAND_FINAL/build_20261221_01/candidate_manifest.json'
MANIFEST_SHA='a3e5a4d1a2bd7f9086a2c28fa6c8ae46675e67c2e12a198acc47df67b3d69bdc'
CFG=R/'tools/voice_diag_bridge_recovery.cfg'
CFG_SHA='d8bdd5350918bc1f2e7a80e65b92579aa14e2027647a992fe98ab5ad1dae4343'
SESSION=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_final_deploy_20261221_01'
PINS={'hand':(780592,'56f487f3eaeb4a6e5269da16d2c342df7d044b6436c6b5736c6bf59751ba7666'),
      'bridge':(816880,'9885f88142926d362188123d69a996db16786d651da1ef976a00ef0eb688efb7'),
      'stm32':(39316,'985030277f65557a6214b7fc8eaf59e1b1e40e58b08bb2e7e928085aa35531c1')}
STM_UID=(0x0053004F,0x30395119,0x35353239)  # retained verified MCU, not just the probe
DEPS={'tools/m10_rf5_deploy.py':'14ad60f82efb95bc809bc68a5c60c813bae881650f8105cdee39fa482bb27095',
      'tools/m10_rf5_fresh_identity.py':'858393b95fa3b78ec0413d7801f4ab2ef0f6c74fdbd21e3bc5c8c89b99ab63c8'}


def checks(rollback=False):
    d.need(d.sha(MANIFEST)==MANIFEST_SHA,'Candidate manifest changed')
    d.need(d.sha(CFG)==CFG_SHA,'Reviewed38400 tool configuration changed')
    d.need(os.access(d.programmer(),os.X_OK),'CubeProgrammer missing/non-executable; no programming')
    for name,h in DEPS.items():d.need(d.sha(R/name)==h,'Existing dependency changed: '+name)
    m=d.load(MANIFEST)
    for info in m['builds'].values():
        d.need(d.sha(R/info['verification_path'])==info['verification_SHA256'],'Build/layout metadata changed')
    images={role:[m['images']['powered' if role=='stm32' else role]] for role in PINS}
    for role,(size,digest) in PINS.items():
        a=images[role][0];d.need((a['bytes'],a['sha256'])==(size,digest),'Wrong candidate: '+role)
    old={}
    for a in m['rollback_applications']:
        role='hand' if a['sha256'].startswith('f463b1d8') else 'bridge' if a['sha256'].startswith('2a6da194') else 'stm32'
        d.need(role not in old,'Duplicate rollback role');old[role]=[a]
    d.need(set(old)==set(PINS),'Missing rollback image')
    for bank in (images,old):
        for role,items in bank.items():
            d.need(len(items)==1,'App-only deployment required')
            a=items[0];f=R/a['path'];offset=int(a.get('offset','0x08000000' if role=='stm32' else '0x10000'),16)
            a['offset']='0x08000000' if role=='stm32' else hex(offset)
            d.need(offset==(0x08000000 if role=='stm32' else 0x10000),'Wrong app offset')
            d.need(f.is_file() and f.stat().st_size==a['bytes'] and d.sha(f)==a['sha256'],'App identity mismatch: '+role)
            limit=0x08080000 if role=='stm32' else 0x110000
            d.need((offset+a['bytes']+4095)//4096*4096<=limit,'App erase/write footprint out of range')
    for items in m['retained_boot_and_partitions'].values():
        for a in items:d.need(d.sha(R/a['path'])==a['sha256'],'Retained boot/partition changed')
    d.need(m['configuration']['powered']['actual_compiled_definitions'].count('STM32_OBSTACLE=0')==1,'Obstacle config mismatch')
    return m,old if rollback else images


def api_checks(images):
    # Must precede esptool import, exactly as the successful38400 recovery.
    os.environ['ESPTOOL_CFGFILE']=str(CFG)
    d.verify_api_arguments();fresh.read_api_contract()
    _,cmds,loader,rom=d.modules()
    d.need(loader.DEFAULT_TIMEOUT==10 and cmds.DEFAULT_TIMEOUT==10 and loader.DEFAULT_SERIAL_WRITE_TIMEOUT==10,'Tool timeout config not active')
    d.need(loader.WRITE_BLOCK_ATTEMPTS==loader.DEFAULT_CONNECT_ATTEMPTS==loader.DEFAULT_OPEN_PORT_ATTEMPTS==1,'Tool retry policy changed')
    for role in ('hand','bridge'):
        a=images[role][0];raw=(R/a['path']).read_bytes()
        with contextlib.redirect_stdout(io.StringIO()):
            result=cmds._update_image_flash_params(rom,int(a['offset'],16),SimpleNamespace(chip='esp32',flash_mode='dio',flash_freq='40m',flash_size='2MB'),raw)
        d.need(result==raw,'Loader would alter reviewed bytes')


class Hardware(d.Hardware):
    mock_only=False
    read_image=fresh.Hardware.read_image

    def connect(self,role):
        chip=super().connect(role)
        try:
            d.need(not chip.sync_stub_detected,'Fresh ROM not established; no stale-stub reuse')
            self.settings(chip);return chip
        except BaseException:
            chip._port.close();raise

    def settings(self,chip):
        p=chip._port
        d.need(p.baudrate==38400 and p.bytesize==8 and p.parity=='N' and p.stopbits==1 and not p.xonxoff and not p.rtscts and not p.dsrdtr,'Wrong38400/8N1 settings')
        return p.get_settings()


def esp(p,role,image,hw,state):
    out=p/role;chip=None
    def event(name,**kw):
        state['stage']=name;d.save(out/'result.json',state)
        d.append(out/'operations.jsonl',dict(utc=d.UTC(),event=name,**kw))
    try:
        event('ROM_CONNECT_ONCE',baud=getattr(hw,'baud',38400));chip=hw.connect(role)
        state['settings_ROM']=hw.settings(chip)
        mac=':'.join(f'{x:02x}' for x in chip.read_mac());state['MAC']=mac
        event('MAC',actual=mac,expected=d.MAC[role]);d.need(mac==d.MAC[role],'Wrong '+role+' MAC; no stub/write')
        chip=chip.run_stub();state['settings_stub']=hw.settings(chip);d.need(chip.IS_STUB,'RAM stub missing');chip.WRITE_FLASH_ATTEMPTS=1;chip.flash_set_parameters(2*1024*1024)
        state['settings']=hw.settings(chip)
        event('APP_WRITE_ONCE',offset=image['offset'],bytes=image['bytes'],sha256=image['sha256'],erase_all=False)
        state['write_may_have_occurred']=True;d.save(out/'result.json',state)
        hw.flash(chip,[image]);state['write_verification_returned']=True
        state['settings_after_write']=hw.settings(chip)
        dest=out/'application_readback.bin';event('SUPPORTED_FULL_READBACK_ONCE',settings=hw.settings(chip))
        hw.read_image(chip,image,dest)
        state['settings_after_readback']=hw.settings(chip)
        d.need(dest.stat().st_size==image['bytes'] and d.sha(dest)==image['sha256'] and dest.read_bytes()==(R/image['path']).read_bytes(),'Application readback mismatch')
        state['readbacks'][image['offset']]=dict(path=str(dest),bytes=dest.stat().st_size,sha256=d.sha(dest))
        event('FULL_APPLICATION_BYTE_SHA256_PASS');chip.hard_reset();state['application_reset_requested']=True
        state['status']='FULL_APPLICATION_IDENTITY_PASS';d.save(out/'result.json',state)
    finally:
        if chip is not None:chip._port.close()


def run(p,images,hw,rollback=False,roles=None):
    d.need(not (p/'ABORT.json').exists() and not (p/'deployment.once').exists(),'Attempt consumed/ABORT; no IO or retry')
    roles=tuple(roles or ('hand','bridge','stm32'))
    for role in roles:d.save(p/role/'usb_preflight.json',hw.preflight(role))
    d.once(p/'deployment.once',dict(utc=d.UTC(),rollback=rollback))
    states={}
    try:
        for role in roles:
            state=states[role]=dict(role=role,status='INCOMPLETE',readbacks={},write_may_have_occurred=False)
            d.once(p/role/'write.once',dict(utc=d.UTC()))
            print('WAIT — '+role.upper()+': identity → app-only write → full readback; không chạm nút/VM.',flush=True)
            # Existing600s per-board deployment budget; not a control deadline.
            signal.alarm(getattr(hw,'deployment_budget_s',600))
            if role=='stm32':
                class Target:
                    def cli(self,args,out,index,timeout):
                        text=hw.cli(args,out,index,timeout)
                        if args[:2]==['-r32','0x1FFF7A10']:
                            from b2_hardware import decode
                            d.stm_identity(text)
                            d.need(tuple(decode(text,0x1FFF7A10,3))==STM_UID,'Wrong STM32 silicon UID; no programming')
                        return text
                d.run_stm(p,p/role,Target(),dict(images=images),state)
                dest=Path(state['readbacks']['0x08000000']['path'])
                d.need(dest.read_bytes()==(R/images[role][0]['path']).read_bytes(),'STM32 byte mismatch')
                state['status']='FULL_APPLICATION_IDENTITY_PASS'
            else:esp(p,role,images[role][0],hw,state)
            signal.alarm(0);d.save(p/role/'result.json',state)
            print('VERIFIED — '+role.upper()+' full application identity PASS.',flush=True)
        d.save(p/'result.json',dict(status='THREE_APPLICATION_IDENTITIES_PASS' if len(roles)==3 else 'SELECTED_APPLICATION_IDENTITIES_PASS',roles=list(roles),mock_only=getattr(hw,'mock_only',False),rollback=rollback,VM='PHYSICALLY DISCONNECTED',functional_hardware_verdict='NOT TESTED'))
    except BaseException as exc:
        d.latch(p,'deployment',type(exc).__name__+': '+str(exc));raise
    finally:
        signal.alarm(0)
        for role,state in states.items():d.save(p/role/'result.json',state)


def deployed(p,allow_mock=False):
    if (p/'deployment_acceptance.json').exists():
        from hand_final_acceptance import validate_session
        return validate_session(p,__file__,allow_mock=allow_mock)
    pin=d.load(p/'pins.json')
    d.need(pin.get('manifest_sha256')==MANIFEST_SHA and pin.get('helper_sha256')==d.sha(__file__),'Deployment helper/manifest pin changed; review before reuse')
    d.need(pin.get('mock_only') is False or allow_mock,'Mock/missing provenance cannot authorize hardware IO')
    d.need(not (p/'ABORT.json').exists(),'Deployment ABORT; stop for review')
    d.need(d.load(p/'result.json')['status']=='THREE_APPLICATION_IDENTITIES_PASS' and d.load(p/'exit.json')['actual_exit']==0,'All3 identity PASS required')
    m,images=checks()
    for role,items in images.items():
        result=d.load(p/role/'result.json');d.need(result['status']=='FULL_APPLICATION_IDENTITY_PASS','Incomplete '+role)
        a=items[0];f=Path(result['readbacks'][a['offset']]['path'])
        d.need(f.resolve().is_relative_to((p/role).resolve()) and d.sha(f)==a['sha256'],'Changed readback/provenance')
    return m


def idle(p,hw):
    """One current frozen RAM snapshot; no flash readback/mode/ARM/START/reset."""
    m=deployed(p,allow_mock=getattr(hw,'mock_only',False));layout=d.load(R/m['builds']['powered']['verification_path'])['snapshot']
    from b2_hardware import decode
    out=Path(tempfile.mkdtemp(prefix='idle_',dir=p));a=layout['addresses'];fields=layout['fields'];n=layout['words']
    def cli(args,i):
        text=hw.cli(args,out,i,5);d.stm_identity(text);return text
    try:
        hw.preflight('stm32')
        current=decode(cli(['-r32',hex(a['g_b2_snapshot_request']),'4'],0),a['g_b2_snapshot_request'],1)[0]
        request=(current+1)&0xffffffff or 1
        cli(['-w32',hex(a['g_b2_snapshot_request']),hex(request)],1)
        snapshot=None
        for i in range(4):
            data=decode(cli(['-r32',hex(a['g_b2_snapshot']),str(n*4)],i+2),a['g_b2_snapshot'],n)
            snapshot={name:(x if kind=='uint32_t' or x<0x80000000 else x-0x100000000) for (kind,name),x in zip(fields,data)}
            if snapshot['ack']==request:break
            time.sleep(.02)
        d.need(snapshot['ack']==request,'Snapshot ACK missing; no reset/retry')
        d.save(out/'snapshot.json',snapshot)
        d.need(snapshot['version']==layout['version'] and snapshot['profile']==2 and snapshot['initialized']==1,'Wrong built snapshot/profile or uninitialized')
        d.need(snapshot['icr_state'] in (0,1) and snapshot['output_inhibited']==1 and snapshot['authorized']==0 and
               all(snapshot[k]==0 for k in ('stby','ccr1','ccr2','pi_enabled_mask','drive_permit','faults','icr_fault')),'Output-off/state/fault gate failed')
        d.need(snapshot['starts']==snapshot['icr_starts']==0,'Unexpected logical START; keep VM disconnected')
        d.need(snapshot['feedback_valid']==1 and snapshot['stationary_ms']>=200 and
               snapshot['speed_right_millirpm']==snapshot['speed_left_millirpm']==0,'Encoder stationary proof not ready; no inference from RF marker')
        base=p/'zero_start_baseline.json'
        if base.exists():d.need(0<((snapshot['tick']-d.load(base)['tick'])&0xffffffff)<0x80000000,'Central boot/clock changed; no cumulative zero-START verdict')
        else:d.save(base,snapshot)
        d.save(out/'result.json',dict(status='CURRENT_OUTPUT_OFF_STATIONARY_ZERO_START_PASS',mock_only=getattr(hw,'mock_only',False),functional_scope='Current snapshot; not continuous tail/motion acceptance'))
        print('VERIFIED — current output-off +encoder stationary≥200ms +zero START. VM vẫn RỜI.',out,flush=True)
    except BaseException as exc:
        d.save(out/'result.json',dict(status='INCOMPLETE',error=type(exc).__name__+': '+str(exc)));raise


def listen(p,allow_mock=False):
    """Plain Hand RX evidence only; no admission campaign, writes or auto reopen."""
    deployed(p,allow_mock=allow_mock)
    if (p/'deployment_acceptance.json').exists():
        d.need((p/'zero_start_baseline.json').exists(),'Run idle/output-off gate before listen')
    from m10_rf5_console_init import open_console
    from m10_rf5_serial_rx import clean
    print('VM RỜI; chỉ nghe Hand, không mở Bridge/đổi Wi-Fi. Ctrl+C để đóng trước power-cycle.',flush=True)
    d.need(input('Enter xác nhận VM rời và cho phép mở Hand RX: ')== '', 'No RX authorization')
    out=Path(tempfile.mkdtemp(prefix='hand_rx_',dir=p));port=None;code=0;kind='RX_BUDGET_COMPLETE_ONLY';buffer=b'';start=time.monotonic();last_status=start
    try:
        d.save(out/'usb.json',d.Hardware().preflight('hand'))
        port=open_console('hand');d.save(out/'settings.json',dict(settings=port.get_settings(),connection_setup=port.m10_connection_setup))
        while time.monotonic()-start<300:
            raw=port.read(4096)
            if raw:
                with (out/'hand.bin').open('ab') as f:f.write(raw)
                d.append(out/'rx.jsonl',dict(utc=d.UTC(),monotonic_s=time.monotonic(),hex=raw.hex()))
                buffer+=raw
                while b'\n' in buffer:
                    line,buffer=buffer.split(b'\n',1);text=clean(line)
                    if any(x in text for x in ('manual_cal','hand_mode','Guru Meditation','Brownout','panic','Rebooting')):
                        print(text,flush=True)
                    elif 'CONTROL_INPUT' in text and time.monotonic()-last_status>=5:
                        print('STATUS — '+text,flush=True);last_status=time.monotonic()
                if len(buffer)>65536:buffer=b'' # raw already saved; partial/garbled startup is not a functional verdict
            time.sleep(.02)
    except KeyboardInterrupt:code=130;kind='INTENTIONAL_OPERATOR_CLOSURE'
    except BaseException as exc:code=1;kind=type(exc).__name__+': '+str(exc);raise
    finally:
        if port is not None:port.close()
        d.save(out/'result.json',dict(status=kind,actual_exit=code,mock_only=allow_mock,application_host_TX=0,auto_reopen=False,scope='RX ONLY; not automatic calibration/ACK acceptance',ended_utc=d.UTC()))
        print('RX closed; hostTX=0; evidence:',out,flush=True)
    return code


def main(argv=None,hw_factory=Hardware,prompt=input):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('action',choices=('plan','deploy','rollback','idle','listen'));ap.add_argument('--session',type=Path);ap.add_argument('--board',choices=tuple(PINS),help='Separately approved rollback of one affected board only');a=ap.parse_args(argv)
    d.need(a.board is None or a.action=='rollback','--board is rollback-only; deploy requires all3')
    m,images=checks(a.action=='rollback');api_checks(images)
    if a.action in ('idle','listen'):
        from hand_final_acceptance import SESSION as VM_OFF_SESSION,validate,prepare_session
        p=(a.session or VM_OFF_SESSION).resolve()
        validate() # File-only, before permission/one-time evidence creation or device access.
        if a.action=='listen':
            d.need(p.is_dir() and (p/'zero_start_baseline.json').exists(),'Run idle/output-off gate before listen')
            deployed(p,allow_mock=hw_factory is not Hardware)
            try:return listen(p,allow_mock=hw_factory is not Hardware)
            except Exception as exc:
                d.latch(p,'listen',type(exc).__name__+': '+str(exc));raise
        print('VM RỜI; một frozen RAM snapshot, không reset/mode/ARM/START.',flush=True)
        d.need(prompt('Enter xác nhận VM rời/bánh đứng yên: ')== '', 'No snapshot authorization')
        prepare_session(p,__file__,mock_only=hw_factory is not Hardware)
        try:idle(p,hw_factory())
        except BaseException as exc:
            d.latch(p,'idle',type(exc).__name__+': '+str(exc));raise
        return 0
    if a.action=='plan':
        _,old=checks(True);api_checks(old)
        print('OFFLINE PASS —3candidate+rollback hashes/layout/API; app-only38400, no erase-all. NOT DEPLOYED.');return 0
    p=(a.session or SESSION).resolve();d.need(R in p.parents,'Evidence must stay in project')
    d.need(not p.exists(),'Session exists; no retry/overwrite')
    print('CHỈ SAU PHÊ DUYỆT RIÊNG. VM RỜI; bánh đứng yên; Hand thả/cố định; đóng Voice/serial/debugger.\n'
          'Trace USB: Hand0:4 MAC38:18:2b:2e:e9:d4; Bridge0:2 MAC38:3e:51:cb:11:dc; ST-Link37FF71064E57343643E71443.\n'
          'ST-Link không cấp thêm nguồn target. Giữ nguồn logic hiện có. Không thao tác gesture khi đang nạp.',flush=True)
    required=('ROLLBACK '+(a.board.upper() if a.board else '3 BOARD')+' VM OFF') if a.action=='rollback' else 'NAP 3 BOARD VM OFF'
    d.need(prompt('Gõ '+required+' để cho phép đúng một lượt: ')==required,'No physical/deployment authorization; no IO')
    p.mkdir(parents=True,exist_ok=False)
    for role in PINS:(p/role).mkdir()
    d.save(p/'pins.json',dict(STM32_UID=[hex(x) for x in STM_UID],mock_only=hw_factory is not Hardware,manifest_sha256=MANIFEST_SHA,helper_sha256=d.sha(__file__),dependencies=DEPS,tool_config_sha256=CFG_SHA,images=images,utc=d.UTC()))
    d.save(p/'operator_authorization.json',dict(utc=d.UTC(),typed=required,VM='PHYSICALLY DISCONNECTED',physical_boards_traced=True))
    old=signal.signal(signal.SIGALRM,lambda *_:(_ for _ in ()).throw(TimeoutError('Board deployment600s; no retry')))
    code=0
    class Tee:
        def __init__(self,f):self.f=f
        def write(self,s):self.f.write(s);self.f.flush();sys.__stdout__.write(s);sys.__stdout__.flush();return len(s)
        def flush(self):self.f.flush();sys.__stdout__.flush()
    try:
        with (p/'deployment.log').open('x') as log,contextlib.redirect_stdout(Tee(log)),contextlib.redirect_stderr(Tee(log)):
            try:run(p,images,hw_factory(),a.action=='rollback',(a.board,) if a.board else None)
            except BaseException as exc:
                code=130 if isinstance(exc,KeyboardInterrupt) else 1
                d.latch(p,'deployment',type(exc).__name__+': '+str(exc));traceback.print_exc()
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,old);d.save(p/'exit.json',dict(actual_exit=code,utc=d.UTC()))
    print(('PASS —identity của các board đã chọn; giữ VM RỜI. Chưa functional PASS.' if not code else 'ABORT — VM RỜI; không retry/rollback tự động.'),'Evidence:',p,flush=True)
    return code


if __name__=='__main__':raise SystemExit(main())
