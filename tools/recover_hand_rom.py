"""One operator Hand app recovery: ESP32 ROM/no-compress, standard1KiB blocks.
No stub during write. Only after ROM MD5 PASS, RAM stub for full application read.
plan is file/API only. Never touches Bridge/STM32, boot/partition/NVS or firmware source.
"""
import argparse
import contextlib
import hashlib
import io
import os
from pathlib import Path
import signal
import subprocess
import sys
import traceback
from types import SimpleNamespace
import recover_hand_final as old

f=old.f;d=old.d;R=old.R
PREP=R/'docs/testing/evidence/M10_HAND_FINAL/hand_rom_preparation_20261221_01'
INVENTORY=PREP/'failed_attempts_inventory.json'
INVENTORY_SHA='c17b99523618cb3f16c0f774612beb13fd1041ca56b36fe83c73f3bcf6459973'
SESSION=old.OLD.parent/'hand_final_rom_recover_20261221_01'


def inputs():
    old.preserved()
    d.need(d.sha(INVENTORY)==INVENTORY_SHA,'Failed-attempts inventory changed')
    saved=d.load(INVENTORY)
    actual={str(q.relative_to(R)) for root in (old.OLD,old.RECOVERY) for q in root.rglob('*') if q.is_file()}
    d.need(actual==set(saved),'Failed attempts file set changed')
    for name,item in saved.items():
        q=R/name;d.need(q.stat().st_size==item['bytes'] and d.sha(q)==item['sha256'],'Historical evidence changed: '+name)
    d.need(d.load(old.RECOVERY/'hand/result.json')['readbacks']=={} and
           d.load(old.RECOVERY/'exit.json')['actual_exit']==1 and (old.RECOVERY/'ABORT.json').exists(),'Second failure identity changed')
    return f.checks()[1]['hand'][0]


def write_args(image,handle):
    args=d.args_for([image],[handle])
    args.compress=False;args.no_compress=True;args.no_stub=True
    return args


def sdk():
    old.sdk(True)  # supported4.13 APIs,19200 config25s, no tool retries
    _,cmds,_,rom=d.modules()
    d.need(rom.CHIP_NAME=='ESP32' and rom.FLASH_WRITE_SIZE==1024 and not rom.IS_STUB,'Require ESP32 ROM 1KiB writer')
    image=inputs()
    with (R/image['path']).open('rb') as stream:
        parsed=cmds.LoadFirmwareImage('esp32',stream)
    d.need(parsed.chip_id==rom.IMAGE_CHIP_ID==0,'Candidate is not ESP32')
    return dict(esptool='4.13.0',method='ROM --no-stub write_flash --no-compress',baud=19200,
                block_bytes=rom.FLASH_WRITE_SIZE,readback='RAM stub / supported read_flash after ROM MD5 PASS')


class Hardware(old.Hardware):
    def __init__(self,port):self.port=port

    def preflight(self):
        p=Path(self.port)
        d.need(p.parent==Path('/dev/serial/by-path') and p.is_symlink() and p.exists(),'Require present USB by-path; do not use ttyUSB numbering')
        d.need(str(p)!=d.PORT['bridge'],'Bridge by-path forbidden; physically identify Hand')
        target=p.resolve();d.need(os.access(target,os.R_OK|os.W_OK),'Hand serial permissions missing')
        result=subprocess.run(['fuser','-s',str(target)],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        d.need(result.returncode==1,'Busy/unverifiable serial port; no connect/write')
        return dict(actual_by_path=str(p),resolved=str(target),fuser_exit=result.returncode)

    def connect(self):
        # Reuse single-descriptor19200 setup, with an explicitly traced optional new by-path.
        import serial
        _,_,_,rom=d.modules()
        port=serial.Serial(port=None,baudrate=19200,timeout=3,exclusive=True)
        port.dtr=False;port.rts=False;port.port=self.port;port.open()
        try:
            chip=rom(port,19200);chip.connect(mode='default_reset',attempts=1)
            d.need(not chip.sync_stub_detected,'Fresh ROM required; stop instead of reusing/reconnecting stub')
            self.settings(chip);return chip
        except BaseException:
            port.close();raise

    def chip_identity(self,chip,image):
        _,cmds,_,rom=d.modules()
        magic=chip.read_reg(chip.CHIP_DETECT_MAGIC_REG_ADDR)
        d.need(magic==rom.MAGIC_VALUE and chip.CHIP_NAME=='ESP32' and not chip.IS_STUB and
               chip.FLASH_WRITE_SIZE==1024,'Wrong/non-ROM target; no erase/write')
        with (R/image['path']).open('rb') as stream:parsed=cmds.LoadFirmwareImage('esp32',stream)
        error=cmds._get_image_incompatibility(chip,parsed,str(image['path']))
        d.need(error is None,'Image/actual chip revision mismatch: '+str(error))
        return dict(chip=chip.CHIP_NAME,magic=hex(magic),rom_write_block=chip.FLASH_WRITE_SIZE)

    def attach(self,chip):
        # Same ESP32-specific --no-stub SPI-pad handling as installed CLI; no eFuse writes.
        clk,q,data,hd,cs=chip.get_chip_spi_pads()
        chip.flash_spi_attach((hd<<24)|(cs<<18)|(data<<12)|(q<<6)|clk)
        chip.flash_set_parameters(2*1024*1024)

    def write(self,chip,image):
        _,cmds,_,_=d.modules()
        chip.WRITE_FLASH_ATTEMPTS=1
        seen={}
        class VerifyReceipt:
            def __getattr__(self,name):return getattr(chip,name)
            def flash_md5sum(self,address,size):
                digest=chip.flash_md5sum(address,size)
                seen.update(address=address,bytes=size,md5=digest)
                return digest
        with (R/image['path']).open('rb') as stream:
            args=write_args(image,stream)
            # Installed routine handles sector erase,1KiB padding, transport checks and ROM MD5.
            cmds.write_flash(VerifyReceipt(),args)
        # SDK skips NotImplementedInROMError; that must never count as verification PASS.
        d.need(seen==dict(address=int(image['offset'],16),bytes=image['bytes'],
            md5=hashlib.md5((R/image['path']).read_bytes()).hexdigest()),'ROM MD5 verification not proven')
        # Do not call flash_finish/run/reset: ESP32 ROM must stay in downloader for RAM stub.
        return seen


def perform(p,image,hw):
    out=p/'hand';chip=None
    state=dict(role='hand',status='INCOMPLETE',readbacks={},write_may_have_occurred=False)
    def event(name,**kw):
        state['stage']=name;d.save(out/'result.json',state)
        d.append(out/'operations.jsonl',dict(utc=d.UTC(),event=name,**kw))
    try:
        d.save(out/'usb_preflight.json',hw.preflight())
        d.once(p/'deployment.once',dict(utc=d.UTC(),method='ROM/no-compress/1KiB'))
        event('ROM_CONNECT_ONCE',baud=19200);chip=hw.connect()
        state['settings_ROM']=hw.settings(chip)
        state['MAC']=':'.join(f'{v:02x}' for v in chip.read_mac())
        d.need(state['MAC']==d.MAC['hand'],'Wrong Hand MAC; no flash/stub access')
        state['actual_chip']=hw.chip_identity(chip,image)
        event('ROM_IDENTITY_PASS',MAC=state['MAC'],**state['actual_chip'])
        hw.attach(chip)
        d.once(out/'write.once',dict(utc=d.UTC(),offset=image['offset'],compress=False,no_stub=True))
        state['write_may_have_occurred']=True
        event('ROM_UNCOMPRESSED_WRITE_ONCE',offset=image['offset'],bytes=image['bytes'],block_bytes=1024,erase_all=False,settings=hw.settings(chip))
        state['ROM_MD5_verification']=hw.write(chip,image);state['write_verification_returned']=True
        state['settings_after_write']=hw.settings(chip)
        event('ROM_WRITE_MD5_PASS')
        # The previously successful RAM upload is retained for read performance only.
        chip=chip.run_stub();d.need(chip.IS_STUB,'Read-only stub not running; no reconnect/retry')
        state['settings_stub_readback']=hw.settings(chip);chip.flash_set_parameters(2*1024*1024)
        dest=out/'application_readback.bin'
        event('FULL_APPLICATION_READBACK_ONCE',bytes=image['bytes'],settings=hw.settings(chip))
        hw.read_image(chip,image,dest);state['settings_after_readback']=hw.settings(chip)
        d.need(dest.stat().st_size==image['bytes'] and d.sha(dest)==image['sha256'] and
               dest.read_bytes()==(R/image['path']).read_bytes(),'Full application readback mismatch')
        state['readbacks'][image['offset']]=dict(path=str(dest),bytes=dest.stat().st_size,sha256=d.sha(dest))
        event('FULL_APPLICATION_BYTE_SHA256_PASS')
        chip.hard_reset();state['application_reset_requested']=True
        state['status']='FULL_APPLICATION_IDENTITY_PASS';d.save(out/'result.json',state)
    finally:
        if chip is not None:chip._port.close()
        d.save(out/'result.json',state)


def main(argv=None,hw_factory=None,prompt=input):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=('plan','recover'));ap.add_argument('--session',type=Path,default=SESSION)
    ap.add_argument('--port',default=d.PORT['hand'],help='Physically traced Hand USB by-path if moved to another direct laptop port')
    a=ap.parse_args(argv);image=inputs();contract=sdk()
    if a.action=='plan':print('OFFLINE PASS',contract,'No hardware accessed.');return 0
    p=a.session.resolve();d.need(R in p.parents and not p.exists(),'Fresh project session required; no retry/overwrite')
    print('CHỜ PHÊ DUYỆT. VM RỜI/cutoff OFF. Chỉ Hand, không Bridge/STM32.\n'
          'Giữ cáp hiện có cố định; đóng Voice/serial/debugger. Hand thả/yên.\n'
          'Truy cáp tới Hand MAC38:18:2b:2e:e9:d4, by-path: '+a.port+'\n'
          '19200 baud, ghi ROM không nén1KiB; dự kiến15–22phút, budget25phút.',flush=True)
    d.need(prompt('Gõ ROM HAND VM OFF để cho phép đúng một lượt: ')=='ROM HAND VM OFF','No operator authorization; no IO')
    p.mkdir(parents=True,exist_ok=False);(p/'hand').mkdir()
    d.save(p/'pins.json',dict(helper_sha256=d.sha(__file__),parent_sha256=d.sha(f.__file__),
        previous_recovery_helper_sha256=d.sha(old.__file__),manifest_sha256=f.MANIFEST_SHA,
        failed_attempts_inventory_sha256=INVENTORY_SHA,tool_config_sha256=old.CFG_SHA,
        mock_only=hw_factory is not None,image=image,contract=contract,port=a.port))
    d.save(p/'operator_authorization.json',dict(utc=d.UTC(),typed='ROM HAND VM OFF',VM='PHYSICALLY DISCONNECTED'))
    previous=signal.signal(signal.SIGALRM,lambda *_:(_ for _ in ()).throw(TimeoutError('ROM recovery1500s bootloader budget; no retry')))
    code=0
    class Tee:
        def __init__(self,stream):self.stream=stream
        def write(self,text):self.stream.write(text);self.stream.flush();sys.__stdout__.write(text);sys.__stdout__.flush();return len(text)
        def flush(self):self.stream.flush();sys.__stdout__.flush()
    try:
        with (p/'deployment.log').open('x') as log,contextlib.redirect_stdout(Tee(log)),contextlib.redirect_stderr(Tee(log)):
            try:
                signal.alarm(1500)
                perform(p,image,hw_factory() if hw_factory else Hardware(a.port))
                d.save(p/'result.json',dict(status='HAND_ROM_APPLICATION_IDENTITY_PASS',roles=['hand'],
                    mock_only=hw_factory is not None,bridge_stm32_deployed=False,functional_verdict='NOT TESTED'))
            except BaseException as exc:
                code=130 if isinstance(exc,KeyboardInterrupt) else 1
                d.latch(p,'hand_ROM_recovery',type(exc).__name__+': '+str(exc));traceback.print_exc()
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,previous)
        d.save(p/'exit.json',dict(actual_exit=code,utc=d.UTC()))
    print('PASS — HAND ROM APPLICATION IDENTITY PASS; giữ VM rời, chưa Bridge/STM32.' if not code else
          'ABORT — giữ VM rời; không retry/rollback.', 'Evidence:',p,flush=True)
    return code


if __name__=='__main__':raise SystemExit(main())
