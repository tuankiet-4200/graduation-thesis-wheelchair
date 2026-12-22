"""Independent ESP32 ROM SPI_FLASH_MD5; explicit revised-method approval before STM32.
No Bridge erase/write/bulk read/stub; no Hand hardware access. Existing failures kept.
"""
import argparse
import contextlib
import hashlib
from pathlib import Path
import re
import shutil
import signal
import sys
import time
import traceback
import continue_bridge_readback as retained

d=retained.d;f=retained.f;x=retained.x;R=retained.R
READ_SOURCE=x.OLD.parent/'hand_final_readback_resume_20261221_05'
SESSION=x.OLD.parent/'hand_final_md5_continue_20261221_06'
PREP=R/'docs/testing/evidence/M10_HAND_FINAL/bridge_md5_preparation_20261221_06'
INVENTORY=PREP/'source05_inventory.json'
INVENTORY_SHA='80408e51f699534e133bd1f1f99e11b28be1568a7b0facf4545dcfbe2fa66e8e'
APPROVAL='ACCEPT MD5 METHOD AND DEPLOY STM32'


def inputs(allow_mock=False):
    images=retained.inputs();image=images['bridge'][0]
    d.need(d.sha(INVENTORY)==INVENTORY_SHA,'Source05 inventory changed')
    inventory=d.load(INVENTORY)
    d.need({str(q.relative_to(R)) for q in READ_SOURCE.rglob('*') if q.is_file()}==set(inventory),'Source05 file set changed')
    for name,item in inventory.items():
        p=R/name;d.need(p.stat().st_size==item['bytes'] and d.sha(p)==item['sha256'],'Source05 evidence changed')
    exact=retained.load_resume(READ_SOURCE,image,allow_mock=allow_mock)
    d.need(exact['verified_bytes']==393216 and len(exact['records'])==9,'Reviewed partial-readback scope changed')
    data=(R/image['path']).read_bytes()
    d.need(len(data)==816880 and hashlib.sha256(data).hexdigest()==image['sha256'],'Pinned candidate identity mismatch')
    return images,exact,hashlib.md5(data).hexdigest()


class ROMMD5(retained.ReadOnlyBridge):
    def read_region(self,*args):raise RuntimeError('No bulk readback in MD5 verification')
    def prepare_ROM_SPI(self,chip):
        d.need(chip.CHIP_NAME=='ESP32' and not chip.IS_STUB,'Require actual ESP32 ROM; no stub fallback')
        # Same ESP32 --no-stub SPI attachment as installed CLI. No flash/eFuse writes.
        clk,q,data,hd,cs=chip.get_chip_spi_pads()
        chip.flash_spi_attach((hd<<24)|(cs<<18)|(data<<12)|(q<<6)|clk)
        chip.flash_set_parameters(2*1024*1024)
    def calculate(self,chip,address,size):
        d.need(address==0x10000 and size==816880,'Exact approved MD5 range required')
        return chip.flash_md5sum(address,size)


def verify_and_approve(p,image,exact,expected,hw,prompt):
    out=p/'bridge';chip=None
    state=dict(role='bridge',status='INCOMPLETE',verification_method='INDEPENDENT_ROM_DEVICE_MD5_PLUS_RETAINED_PARTIAL_READBACK',
        candidate_local_SHA256=image['sha256'],expected_MD5=expected,application_offset=0x10000,application_bytes=816880,
        partial_exact_readback_bytes=exact['verified_bytes'],partial_source=str(READ_SOURCE),
        write_verification_source=str(retained.SOURCE),write_performed=False,erase_performed=False,
        full_byte_readback_PASS=False,device_SHA256_readback_PASS=False,application_reset_requested=False,
        revised_method_approved=False,readbacks={})
    def event(name,**kw):
        state['stage']=name;retained.durable_save(out/'result.json',state)
        d.append(out/'operations.jsonl',dict(utc=d.UTC(),event=name,**kw))
    try:
        d.save(out/'usb_preflight.json',hw.preflight('bridge'))
        d.once(out/'md5.once',dict(utc=d.UTC(),offset=0x10000,bytes=816880))
        event('MANUAL_ROM_CONNECT_ONCE');chip=hw.connect('bridge')
        state['MAC']=':'.join(f'{n:02x}' for n in chip.read_mac())
        d.need(state['MAC']==d.MAC['bridge'],'Wrong Bridge ROM MAC; no SPI/MD5')
        state['serial_settings']=hw.settings(chip);hw.prepare_ROM_SPI(chip)
        event('SPI_FLASH_MD5_ONCE',opcode='0x13',offset='0x10000',bytes=816880,stub=False)
        started=time.monotonic();digest=hw.calculate(chip,0x10000,816880)
        state['elapsed_MD5_s']=time.monotonic()-started
        d.need(isinstance(digest,str) and re.fullmatch(r'[0-9a-fA-F]{32}',digest),'Invalid device MD5 response; stop')
        state['device_MD5']=digest.lower();event('DEVICE_MD5_RESPONSE',digest=digest)
        d.need(state['device_MD5']==expected,'Device full-region MD5 mismatch; no acceptance/write/STM32')
        state['status']='DEVICE_MD5_MATCH_PENDING_METHOD_APPROVAL';event('INDEPENDENT_DEVICE_MD5_MATCH')
        print('VERIFIED — full-region ROM MD5 MATCH:',state['device_MD5'],flush=True)
        print('REVIEW — write hash PASS +independent full-region MD5 +393216 byte exact retained readback.\n'
              'KHÔNG full byte readback; KHÔNG SHA256 readback. SHA256 chỉ kiểm file candidate cục bộ.\n'
              'STM32 chưa bắt đầu. Chỉ gõ câu sau nếu bạn phê duyệt phương thức mới và cho phép nạp STM32.',flush=True)
        try:answer=prompt('Gõ '+APPROVAL+'; Enter/input khác dừng chờ review: ')
        except EOFError:answer=None
        if answer!=APPROVAL:
            retained.durable_save(p/'method_approval.json',dict(approved=False,utc=d.UTC(),scope='Revised deployment method pending; STM32 NOT authorized'))
            return False
        retained.durable_save(p/'method_approval.json',dict(approved=True,typed=APPROVAL,utc=d.UTC(),
            method=state['verification_method'],Bridge_MAC=state['MAC'],device_MD5=state['device_MD5'],
            application_offset=0x10000,application_bytes=816880,partial_exact_readback_bytes=393216,
            full_byte_readback_PASS=False,device_SHA256_readback_PASS=False,STM32_deployment_authorized=True))
        state['revised_method_approved']=True;state['status']='DEPLOYMENT_ACCEPTED_DEVICE_MD5_PLUS_PARTIAL_READBACK'
        event('REVISED_METHOD_EXPLICITLY_APPROVED')
        # Application reset after approved acceptance; never claim full-readback success.
        chip.hard_reset();state['application_reset_requested']=True
        return True
    finally:
        if chip is not None:chip._port.close()
        retained.durable_save(out/'result.json',state)


def main(argv=None,bridge_factory=None,stm_factory=None,prompt=input):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--session',type=Path,default=SESSION)
    ap.add_argument('--plan',action='store_true');a=ap.parse_args(argv)
    d.need((bridge_factory is None)==(stm_factory is None),'Both mock adapters required; no real fallback')
    mock=bridge_factory is not None
    images,exact,expected=inputs(allow_mock=mock);x.sdk(True)
    _,_,loader,rom=d.modules()
    d.need(rom.ESP_SPI_FLASH_MD5==0x13 and rom.CHIP_NAME=='ESP32' and callable(rom.flash_md5sum),'Installed ROM MD5 API missing')
    hand,path=x.retained_hand(x.SECTOR_HAND,allow_mock=mock)
    if a.plan:
        print('OFFLINE PASS — candidate SHA256',images['bridge'][0]['sha256'],'MD5',expected,
              ';393216 retained exact bytes; revised acceptance pending approval; no hardware.');return 0
    p=a.session.resolve();d.need(R in p.parents and not p.exists(),'Fresh project session required; no retry/overwrite')
    print('VM RỜI/cutoff OFF. Đóng Voice/serial/debugger. Hand giữ nguyên.\n'
          'Chỉ Bridge BOOT/EN khi ACTION; ROM19200 tính MD5, không stub/bulkread/erase/write.\n'
          'Phương thức acceptance mới CHƯA được duyệt. MD5 MATCH vẫn phải chờ câu phê duyệt trước STM32.',flush=True)
    d.need(prompt('Bridge chưa bị nạp/xóa xen vào; VM rời. Enter cho phép xác minh MD5: ')== '',
           'No operator authorization; no hardware IO')
    p.mkdir(parents=True,exist_ok=False)
    for role in ('hand','bridge','stm32'):(p/role).mkdir()
    d.save(p/'pins.json',dict(helper_sha256=d.sha(f.__file__),md5_helper_sha256=d.sha(__file__),
        manifest_sha256=f.MANIFEST_SHA,mock_only=mock,images=images,source05_inventory_sha256=INVENTORY_SHA,
        exact_readback_source=str(READ_SOURCE),exact_readback_pins_sha256=exact['pins_sha256'],
        exact_readback_receipt_sha256=exact['receipt_sha256']))
    copied=p/'hand/application_readback.bin';shutil.copyfile(path,copied)
    d.need(d.sha(copied)==images['hand'][0]['sha256'],'Retained Hand copy mismatch')
    hand['readbacks']['0x10000']['path']=str(copied);hand.update(retained_from=str(x.SECTOR_HAND),retained_receipt_only=True)
    d.save(p/'hand/result.json',hand)
    d.save(p/'operator_authorization.json',dict(utc=d.UTC(),VM='PHYSICALLY DISCONNECTED',Bridge_no_intervening_flash_or_erase=True,
        action='Bridge ROM MD5 verification ONLY; STM32 requires later exact approval'))
    prior=signal.signal(signal.SIGALRM,lambda *_:(_ for _ in ()).throw(TimeoutError('MD5/review/deployment bootloader budget; no retry')))
    code=0
    class Tee:
        def __init__(self,file):self.file=file
        def write(self,text):self.file.write(text);self.file.flush();sys.__stdout__.write(text);sys.__stdout__.flush();return len(text)
        def flush(self):self.file.flush();sys.__stdout__.flush()
    try:
        with (p/'deployment.log').open('x') as log,contextlib.redirect_stdout(Tee(log)),contextlib.redirect_stderr(Tee(log)):
            try:
                signal.alarm(600)
                approved=verify_and_approve(p,images['bridge'][0],exact,expected,
                    bridge_factory(p) if mock else ROMMD5(p,prompt),prompt)
                signal.alarm(0)
                if not approved:
                    code=2
                    d.save(p/'result.json',dict(status='MD5_MATCH_METHOD_APPROVAL_PENDING_NO_STM32',mock_only=mock,
                        full_Bridge_byte_readback_PASS=False,Bridge_SHA256_readback_PASS=False))
                else:
                    d.need(d.load(p/'method_approval.json')['approved'] is True,'Approval missing; no STM32')
                    inputs(allow_mock=mock)
                    f.run(p,images,stm_factory(p) if mock else f.Hardware(),roles=('stm32',))
                    inputs(allow_mock=mock);x.retained_hand(x.SECTOR_HAND,allow_mock=mock)
                    d.save(p/'result.json',dict(status='HAND_RETAINED_BRIDGE_MD5_ACCEPTED_STM32_FULL_READBACK_PASS',
                        mock_only=mock,Bridge_method='WRITE_VERIFY_PLUS_INDEPENDENT_ROM_MD5_PLUS_PARTIAL_READBACK',
                        full_Bridge_byte_readback_PASS=False,Bridge_SHA256_readback_PASS=False,partial_exact_Bridge_bytes=393216,
                        revised_method_approved=True,programmed_this_session=['stm32']))
            except BaseException as exc:
                code=130 if isinstance(exc,KeyboardInterrupt) else 1
                d.latch(p,'ROM_MD5_then_approved_STM32',type(exc).__name__+': '+str(exc));traceback.print_exc()
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,prior);d.save(p/'exit.json',dict(actual_exit=code,utc=d.UTC()))
    print('PASS — revised Bridge MD5 acceptance approved; STM32 full readback PASS.' if code==0 else
          'PENDING REVIEW — MD5 MATCH, phương thức chưa duyệt; STM32 không nạp (exit2).' if code==2 else
          'ABORT — giữ VM rời; không retry/rollback/write Bridge.', 'Evidence:',p,flush=True)
    return code


if __name__=='__main__':raise SystemExit(main())
