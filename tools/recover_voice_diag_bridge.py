"""Prepare/operate ONE separately approved Bridge-only application recovery.
--check is file/API-only. No STM32, Hand, observation, whole erase or fallback.
"""
import argparse
import contextlib
import os
from pathlib import Path
import signal
import sys
import traceback

import deploy_voice_path_diag as d

CFG = d.R/'tools/voice_diag_bridge_recovery.cfg'
CFG_SHA = 'd8bdd5350918bc1f2e7a80e65b92579aa14e2027647a992fe98ab5ad1dae4343'
OLD = d.R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_path_diag_once_20261221_01'
INVENTORY = d.R/'docs/testing/evidence/M10_VOICE_PATH_DIAG/bridge_recovery_preparation_20261221_01/failed_attempt_inventory.json'
INV_SHA = '92df191ad62deafb5b71b872220932123fa0e7e0481eea1342506bbca849178c'
SESSION = d.R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_diag_bridge_recover_20261221_01'
BAUD = 38400


def checks():
    m = d.checks()
    d.dep.need(d.dep.sha(CFG)==CFG_SHA and d.dep.sha(INVENTORY)==INV_SHA,'Recovery config/history pin changed')
    inventory=d.dep.load(INVENTORY)
    actual={str(p.relative_to(OLD)) for p in OLD.rglob('*') if p.is_file()}
    d.dep.need(actual==set(inventory),'Failed-session file set changed')
    for name,v in inventory.items():
        p=OLD/name
        d.dep.need(p.stat().st_size==v['bytes'] and d.dep.sha(p)==v['sha256'],'Original failure changed: '+name)
    old=d.dep.load(OLD/'deployment/bridge/result.json')
    d.dep.need(old['status']=='INCOMPLETE' and old['write_may_have_occurred'] and old['readbacks']=={},'Original failure classification differs')
    d.dep.need(not (OLD/'deployment/stm32/result.json').exists() and not (OLD/'observation').exists(),'Unexpected later phase in old attempt')
    image=m['images']['bridge'][0]
    d.dep.need(len(m['images']['bridge'])==1 and image['offset']=='0x10000' and image['bytes']==816624,'Only reviewed Bridge application allowed')
    end=((0x10000+image['bytes']+4095)//4096)*4096
    d.dep.need(end<=0x110000,'Write footprint leaves factory application partition')
    return m


def api(m):
    # Use installed supported configuration loader BEFORE esptool's first import.
    os.environ['ESPTOOL_CFGFILE']=str(CFG)
    d.api_checks(m)
    _,cmds,loader,_=d.dep.modules()
    d.dep.need(loader.DEFAULT_TIMEOUT==10 and cmds.DEFAULT_TIMEOUT==10 and loader.DEFAULT_SERIAL_WRITE_TIMEOUT==10,'Flash tool timeout config not active')
    d.dep.need(loader.WRITE_BLOCK_ATTEMPTS==1 and loader.DEFAULT_CONNECT_ATTEMPTS==1 and loader.DEFAULT_OPEN_PORT_ATTEMPTS==1,'Unexpected tool retry policy')


class Hardware:
    preflight=d.dep.Hardware.preflight
    flash=d.dep.Hardware.flash
    read_image=d.fresh.Hardware.read_image
    def connect_rom(self):
        chip=d.dep.Hardware.connect(self,'bridge')  # Existing38400/8N1 single-ROM connector.
        try:
            d.dep.need(not chip.sync_stub_detected,'Fresh ROM session not established; no stale-stub reuse')
            self.settings(chip)
            return chip
        except BaseException:
            chip._port.close();raise
    def settings(self,chip):
        port=chip._port
        d.dep.need(port.baudrate==BAUD and port.bytesize==8 and port.parity=='N' and port.stopbits==1 and not port.xonxoff and not port.rtscts and not port.dsrdtr,'Wrong recovery serial settings')
        return port.get_settings()


def run(p,m,hw):
    d.dep.need(not (p/'ABORT.json').exists() and not (p/'recovery.once').exists(),'Recovery already attempted/ABORT; no IO/retry')
    d.dep.save(p/'usb_preflight.json',hw.preflight('bridge'))
    d.dep.once(p/'recovery.once',dict(utc=d.dep.UTC(),baud=BAUD))
    image=m['images']['bridge'][0];device=None
    state=dict(status='INCOMPLETE',readbacks={},baud=BAUD,write_may_have_occurred=False,application_reset_requested=False)
    def event(stage,**extra):
        state['stage']=stage;d.dep.save(p/'result.json',state)
        d.dep.append(p/'operations.jsonl',dict(utc=d.dep.UTC(),stage=stage,**extra));print(stage,extra,flush=True)
    try:
        event('ROM_CONNECT_ONCE',baud=BAUD,attempts=1)
        device=hw.connect_rom();state['ROM_serial_settings']=hw.settings(device)
        state['MAC']=':'.join(f'{x:02x}' for x in device.read_mac())
        event('ROM_MAC',actual=state['MAC'],expected=d.dep.MAC['bridge'])
        d.dep.need(state['MAC']==d.dep.MAC['bridge'],'Wrong Bridge MAC; no stub/write')
        device=device.run_stub();d.dep.need(device.IS_STUB,'RAM stub missing')
        device.WRITE_FLASH_ATTEMPTS=1;device.flash_set_parameters(2*1024*1024)
        state['stub_serial_settings']=hw.settings(device)
        state['write_may_have_occurred']=True
        event('APPLICATION_WRITE_ONCE',offset=image['offset'],bytes=image['bytes'],sha256=image['sha256'],compress=True,flash_mode='dio',flash_freq='40m',flash_size='2MB',erase_all=False)
        hw.flash(device,[image]);state['write_verification_returned']=True
        dest=p/'bridge_0x10000_readback.bin'
        d.dep.need(not dest.exists(),'Readback file already exists')
        event('FULL_APPLICATION_READBACK_ONCE',API='esptool.cmds.read_flash')
        hw.read_image(device,image,dest)
        d.dep.need(dest.read_bytes()==(d.R/image['path']).read_bytes() and d.dep.sha(dest)==image['sha256'],'Readback identity mismatch; stop without app reset')
        state['readbacks'][image['offset']]=dict(path=str(dest),bytes=dest.stat().st_size,sha256=d.dep.sha(dest))
        state['identity_status']='FULL_APPLICATION_BYTES_SHA256_PASS'
        event('APPLICATION_IDENTITY_PASS')
        device.hard_reset();state['application_reset_requested']=True
        state['status']='BRIDGE_DIAGNOSTIC_APPLICATION_IDENTITY_PASS'
        event('DONE_NO_STM_OR_OBSERVATION')
    except BaseException as exc:
        state['error']=type(exc).__name__+': '+str(exc)
        d.dep.latch(p,'Bridge recovery',state['error']);raise
    finally:
        if device is not None:device._port.close()
        d.dep.save(p/'result.json',state)


def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--check',action='store_true');args=a.parse_args()
    m=checks();api(m)
    if args.check:
        print('OFFLINE PASS — history/artifacts/API; Bridge app only38400; tool timeout10s; no devices.');return
    d.dep.need(not SESSION.exists(),'Recovery directory exists; stop, no retry')
    print('ACTION — chỉ chạy sau approval recovery riêng. VM RỜI; đóng serial/Voice; Bridge USB đúng0:2. Không đổi dây.',flush=True)
    d.dep.need(input('Gõ RECOVER BRIDGE VM OFF: ')=='RECOVER BRIDGE VM OFF','Physical authorization missing')
    SESSION.mkdir(parents=True,exist_ok=False)
    d.dep.save(SESSION/'pins.json',dict(utc=d.dep.UTC(),manifest_sha256=d.M_SHA,helper_sha256=d.dep.sha(__file__),config_sha256=CFG_SHA,failed_inventory_sha256=INV_SHA))
    class Tee:
        def __init__(self,log):self.log=log
        def write(self,text):self.log.write(text);self.log.flush();sys.__stdout__.write(text);sys.__stdout__.flush();return len(text)
        def flush(self):self.log.flush();sys.__stdout__.flush()
    def deadline(_sig,_frame):raise TimeoutError('Bridge recovery600s budget; no retry')
    signal.signal(signal.SIGALRM,deadline);signal.alarm(600);code=0
    try:
        with (SESSION/'recovery.log').open('x') as log,contextlib.redirect_stdout(Tee(log)),contextlib.redirect_stderr(Tee(log)):
            try:run(SESSION,m,Hardware())
            except BaseException as exc:
                code=130 if isinstance(exc,KeyboardInterrupt) else 1
                d.dep.latch(SESSION,'recovery',type(exc).__name__+': '+str(exc));traceback.print_exc()
    finally:
        signal.alarm(0);d.dep.save(SESSION/'exit.json',dict(actual_exit=code,utc=d.dep.UTC()))
        d.dep.save(SESSION/'inventory.json',{str(f.relative_to(SESSION)):d.dep.sha(f) for f in SESSION.rglob('*') if f.is_file() and f.name!='inventory.json'})
    print('PASS — Bridge identity; STM/observation chưa chạy.' if not code else 'ABORT — giữ VM RỜI; không retry.',SESSION,flush=True)
    raise SystemExit(code)


if __name__=='__main__':main()
