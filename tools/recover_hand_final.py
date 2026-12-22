"""Operator-only one Hand app recovery, then separate Bridge/STM32 continuation.
plan/plan-continue are file/API only. No build, erase-all, automatic retry/rollback.
"""
import argparse
import contextlib
import hashlib
import io
import os
from pathlib import Path
import shutil
import signal
import sys
import traceback
from types import SimpleNamespace
import deploy_m10_hand_final as f

d=f.d;R=f.R
PREP=R/'docs/testing/evidence/M10_HAND_FINAL/hand_recovery_preparation_20261221_01'
OLD=f.SESSION
RECOVERY=OLD.parent/'hand_final_recover_20261221_01'
FAILED_CONTINUE=OLD.parent/'hand_final_continue_20261221_01'
CONTINUE=OLD.parent/'hand_final_continue_20261221_02'
SECTOR_HAND=OLD.parent/'hand_final_sector_recover_20261221_01'
BOOT_PREP=R/'docs/testing/evidence/M10_HAND_FINAL/bridge_connect_preparation_20261221_02'
BOOT_INVENTORY=BOOT_PREP/'failed_continuation_inventory.json'
BOOT_INVENTORY_SHA='4e938413c80e4c908e235326a9854a4a2dedb4feaf37e3280a4e4d7676e3b419'
INVENTORY=PREP/'failed_attempt_inventory.json'
INVENTORY_SHA='4e1ce430de403f01ca87fd9a8d57c598cf06e59b01120d681e271abd0e0470c9'
PARENT_SHA='338e9b89b4e2f3b65244d76d8380cea3f3f1fc7fd4baada418ad358269f15d43'
CFG=R/'tools/hand_final_recovery.cfg'
CFG_SHA='258f2993598f0570db2faeb99a78a85ea3e98e4ea56ccef51ee671dbc23a1c69'


def preserved():
    d.need(d.sha(INVENTORY)==INVENTORY_SHA,'History inventory changed')
    inventory=d.load(INVENTORY)
    actual={str(p.relative_to(R)) for p in OLD.rglob('*') if p.is_file()}
    d.need(actual==set(inventory),'Original failed file set changed')
    for name,item in inventory.items():
        p=R/name;d.need(p.stat().st_size==item['bytes'] and d.sha(p)==item['sha256'],'Original failure changed: '+name)
    d.need(d.sha(f.__file__)==PARENT_SHA,'Reviewed application deployment helper changed')
    d.need(d.sha(CFG)==CFG_SHA,'Recovery tool config changed')
    d.need(d.load(OLD/'hand/result.json')['stage']=='APP_WRITE_ONCE' and
           d.load(OLD/'hand/result.json')['readbacks']=={} and
           d.load(OLD/'exit.json')['actual_exit']==1,'Unexpected original outcome')
    for role in ('bridge','stm32'):
        d.need(not (OLD/role/'write.once').exists(),'Original '+role+' write detected')


def sdk(recover):
    # Must happen before the first esptool import in this operator process.
    os.environ['ESPTOOL_CFGFILE']=str(CFG if recover else f.CFG)
    d.verify_api_arguments();f.fresh.read_api_contract()
    _,cmds,loader,rom=d.modules()
    expected=25 if recover else 10
    d.need(loader.DEFAULT_TIMEOUT==cmds.DEFAULT_TIMEOUT==expected and
           loader.DEFAULT_SERIAL_WRITE_TIMEOUT==expected,'Wrong bootloader transfer config')
    d.need(loader.WRITE_BLOCK_ATTEMPTS==loader.DEFAULT_CONNECT_ATTEMPTS==loader.DEFAULT_OPEN_PORT_ATTEMPTS==1,'Retry policy changed')
    _,images=f.checks()
    for role in ('hand','bridge'):
        a=images[role][0];raw=(R/a['path']).read_bytes()
        with contextlib.redirect_stdout(io.StringIO()):
            result=cmds._update_image_flash_params(rom,int(a['offset'],16),SimpleNamespace(chip='esp32',flash_mode='dio',flash_freq='40m',flash_size='2MB'),raw)
        d.need(result==raw,'Loader would alter reviewed bytes')


def failed_bridge_connection_preserved():
    d.need(d.sha(BOOT_INVENTORY)==BOOT_INVENTORY_SHA,'Failed continuation inventory changed')
    inventory=d.load(BOOT_INVENTORY)
    d.need({str(q.relative_to(R)) for q in FAILED_CONTINUE.rglob('*') if q.is_file()}==set(inventory),'Failed continuation file set changed')
    for name,item in inventory.items():
        q=R/name;d.need(q.stat().st_size==item['bytes'] and d.sha(q)==item['sha256'],'Failed continuation evidence changed')
    receipt=d.load(FAILED_CONTINUE/'bridge/result.json')
    d.need(receipt['stage']=='ROM_CONNECT_ONCE' and receipt['write_may_have_occurred'] is False and
           receipt['readbacks']=={} and not (FAILED_CONTINUE/'stm32/write.once').exists() and
           (FAILED_CONTINUE/'ABORT.json').exists(),'Unexpected original failure scope')


class BridgeBootHardware(f.Hardware):
    """One Bridge-only classic reset or operator BOOT/EN, then sync without another reset."""
    def __init__(self,session,method='classic',prompt=input,baud=38400):
        d.need(method in ('classic','manual'),'Unknown Bridge boot method')
        d.need(baud in (19200,38400),'Unsupported reviewed Bridge baud')
        self.session=session;self.method=method;self.prompt=prompt;self.baud=baud

    def settings(self,chip):
        p=chip._port
        d.need(p.baudrate==self.baud and p.bytesize==8 and p.parity=='N' and p.stopbits==1 and
               not p.xonxoff and not p.rtscts and not p.dsrdtr,'Wrong Bridge baud/8N1 settings')
        return p.get_settings()

    def connect(self,role):
        d.need(role=='bridge','Boot adapter is Bridge-only; no Hand IO')
        import serial
        from esptool.reset import ClassicReset
        _,_,_,rom=d.modules()
        port=serial.Serial(port=None,baudrate=self.baud,timeout=3,exclusive=True)
        port.dtr=False;port.rts=False;port.port=d.PORT['bridge'];port.open()
        record=dict(utc=d.UTC(),method=self.method,by_path=d.PORT['bridge'],baud=self.baud,
                    reset_sequences=0,connect_attempts=1,automatic_fallback=False)
        file=self.session/'bridge/connection.json'
        try:
            d.save(file,record)
            if self.method=='manual':
                print('ACTION — chỉ Bridge: giữ BOOT, nhấn/thả EN, chờ1giây rồi thả BOOT. Không chạm Hand/STM32.',flush=True)
                d.need(self.prompt('Enter khi đã xong và nút đã thả; input khác dừng: ')== '', 'Manual boot authorization missing')
                record['manual_boot_attested']=True
            else:
                print('WAIT — Bridge ClassicReset một lần; không bấm BOOT/EN.',flush=True)
                ClassicReset(port).reset()  # Direct supported sequence; no retrying ResetStrategy wrapper.
                record['reset_sequences']=1
            device=rom(port,self.baud)
            device.connect(mode='no_reset',attempts=1)
            d.need(not device.sync_stub_detected,'Fresh Bridge ROM required; stop, no stale-stub reuse')
            record.update(sync='FRESH_ROM_PASS',settings=self.settings(device))
            d.save(file,record);return device
        except BaseException as exc:
            record['error']=type(exc).__name__+': '+str(exc);d.save(file,record)
            port.close();raise


class Hardware(f.Hardware):
    baud=19200
    deployment_budget_s=1200

    def connect(self,role):
        import serial
        _,_,_,rom=d.modules()
        port=serial.Serial(port=None,baudrate=self.baud,timeout=3,exclusive=True)
        port.dtr=False;port.rts=False;port.port=d.PORT[role];port.open()
        try:
            chip=rom(port,self.baud);chip.connect(mode='default_reset',attempts=1)
            d.need(not chip.sync_stub_detected,'Fresh ROM not established; no stale stub reuse')
            self.settings(chip);return chip
        except BaseException:
            port.close();raise

    def settings(self,chip):
        p=chip._port
        d.need(p.baudrate==self.baud and p.bytesize==8 and p.parity=='N' and p.stopbits==1 and
               not p.xonxoff and not p.rtscts and not p.dsrdtr,'Wrong19200/8N1 recovery settings')
        return p.get_settings()


def retained_hand(source,allow_mock=False):
    """No hardware IO: require the complete new Hand recovery, never old partial bytes."""
    pin=d.load(source/'pins.json');result=d.load(source/'result.json')
    d.need(pin.get('mock_only') is False or allow_mock,'Mock recovery cannot authorize device access')
    d.need(not (source/'ABORT.json').exists() and d.load(source/'exit.json')['actual_exit']==0,'Hand recovery incomplete/ABORT')
    if result['status']=='HAND_SECTOR_APPLICATION_IDENTITY_PASS':
        return retained_sector_hand(source,pin,result)
    d.need(pin['manifest_sha256']==f.MANIFEST_SHA and pin['helper_sha256']==PARENT_SHA and
           pin['recovery_helper_sha256']==d.sha(__file__) and pin['tool_config_sha256']==CFG_SHA,'Hand recovery provenance changed')
    d.need(result['status']=='SELECTED_APPLICATION_IDENTITIES_PASS' and result['roles']==['hand'] and result.get('rollback') is False,'Expected candidate Hand-only recovery')
    receipt=d.load(source/'hand/result.json')
    d.need(receipt['status']=='FULL_APPLICATION_IDENTITY_PASS' and receipt['MAC']==d.MAC['hand'] and
           receipt.get('write_verification_returned') is True and receipt.get('application_reset_requested') is True,'Hand identity/write incomplete')
    for key in ('settings_ROM','settings_stub','settings_after_write','settings_after_readback'):
        d.need(receipt[key]['baudrate']==19200,'Recovery baud receipt mismatch')
    a=f.checks()[1]['hand'][0];path=Path(receipt['readbacks'][a['offset']]['path'])
    d.need(path.resolve().is_relative_to((source/'hand').resolve()) and path.stat().st_size==a['bytes'] and
           d.sha(path)==a['sha256'] and path.read_bytes()==(R/a['path']).read_bytes(),'Retained full Hand identity mismatch')
    return receipt,path


def retained_sector_hand(source,pin,result):
    """Accept the reviewed sector recovery using local receipts/bytes only; no Hand IO."""
    expected={
        'tools/recover_hand_sectors.py':'3837d39434f24dff9e828fdea63df05b76d734e616ebb397042c8ec386a0f3ec',
        'tools/recover_hand_rom.py':'8cd79149cf4fcc24c425f003793d6390ed45e1a40ff58dc3deec502c1fce0889'}
    for name,digest in expected.items():d.need(d.sha(R/name)==digest,'Sector producer changed: '+name)
    d.need(pin['helper_sha256']==expected['tools/recover_hand_sectors.py'] and
           pin['ROM_helper_sha256']==expected['tools/recover_hand_rom.py'] and
           pin['manifest_sha256']==f.MANIFEST_SHA,'Sector receipt provenance mismatch')
    history=R/'docs/testing/evidence/M10_HAND_FINAL/hand_sector_preparation_20261221_01/failed_attempts_inventory.json'
    d.need(d.sha(history)==pin['history_inventory_sha256']=='f5aa4c136e9c76c4c206288481d014ea3e98b1fe2766d549998e787b6d6c3ee5','Sector historical inventory mismatch')
    for name,item in d.load(history).items():
        q=R/name;d.need(q.stat().st_size==item['bytes'] and d.sha(q)==item['sha256'],'Previous ABORT evidence changed')
    a=f.checks()[1]['hand'][0]
    d.need(pin['image']==a and result['roles']==['hand'] and result.get('bridge_stm32_deployed') is False,'Wrong sector candidate/scope')
    receipt=d.load(source/'hand/result.json')
    d.need(receipt['status']=='FULL_APPLICATION_IDENTITY_PASS' and receipt['MAC']==d.MAC['hand'] and
           receipt.get('preserved_neighbors_verified') is True and receipt.get('application_reset_requested') is True,
           'Sector identity/preservation incomplete')
    before=(source/'hand/before_span.bin').read_bytes();after=(source/'hand/after_span.bin').read_bytes()
    for name,data in (('before_span',before),('after_span',after)):
        meta=d.load(source/f'hand/{name}.json')
        d.need(len(data)==meta['bytes']==0xD0000 and meta['offset']==0 and
               meta['sha256']==hashlib.sha256(data).hexdigest(),'Sector span identity changed')
    wanted=bytearray(before);wanted[0x10000:0xCE930]=(R/a['path']).read_bytes()
    d.need(after==wanted,'Sector final application/neighbors mismatch')
    plan=d.load(source/'hand/sector_plan.json')
    expected_records=[dict(address=address,bytes=4096,matches=before[address:address+4096]==after[address:address+4096],
        differing_bytes=sum(x!=y for x,y in zip(before[address:address+4096],after[address:address+4096])))
        for address in range(0x10000,0xCF000,4096)]
    dirty=[q['address'] for q in expected_records if not q['matches']]
    d.need(plan['sectors']==expected_records and plan['mismatch_count']==receipt['mismatched_sectors']==len(dirty) and
           plan['match_count']==191-len(dirty),'Sector comparison counts changed')
    d.need([int(q['offset'],16) for q in receipt['written_sectors']]==dirty,'Sector write receipt mismatch')
    for q in receipt['written_sectors']:
        address=int(q['offset'],16)
        d.need(q['ROM_MD5']==dict(address=address,bytes=4096,md5=hashlib.md5(after[address:address+4096]).hexdigest()),'Sector write MD5 mismatch')
    path=Path(receipt['readbacks']['0x10000']['path'])
    d.need(path.resolve().is_relative_to((source/'hand').resolve()) and path.stat().st_size==a['bytes'] and
           d.sha(path)==a['sha256'] and path.read_bytes()==after[0x10000:0xCE930],'Retained sector full Hand identity mismatch')
    receipt['retained_sector_source']=str(source)
    return receipt,path


def main(argv=None,hw_factory=None,prompt=input):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=('plan','plan-continue','recover-hand','continue'))
    ap.add_argument('--session',type=Path);ap.add_argument('--hand-session',type=Path,default=SECTOR_HAND)
    ap.add_argument('--bridge-boot',choices=('classic','manual'),default='classic',help='Choose before the attempt; no automatic fallback/retry')
    a=ap.parse_args(argv);recover=a.action in ('plan','recover-hand')
    preserved();_,images=f.checks();sdk(recover)
    if not recover:failed_bridge_connection_preserved()
    if a.action in ('plan','plan-continue'):
        print('OFFLINE FILE/API PASS; baud='+str(19200 if recover else 38400)+'; no hardware accessed.');return 0
    mock=hw_factory is not None
    hand=None
    if not recover:
        hand=retained_hand(a.hand_session.resolve(),allow_mock=mock)
        print('VERIFIED — retained Hand full identity PASS; không Hand USB/reset/readback/write.',flush=True)
    p=(a.session or (RECOVERY if recover else CONTINUE)).resolve()
    d.need(R in p.parents and not p.exists(),'Fresh project session required; no retry/overwrite')
    required='RECOVER HAND VM OFF' if recover else 'CONTINUE BRIDGE STM32 VM OFF'
    print('CHỈ SAU PHÊ DUYỆT. VM RỜI/cutoff OFF. Đóng Voice/serial/debugger; Hand thả/yên.\n'+
          ('Hand0:4/MAC38:18:2b:2e:e9:d4.\n' if recover else 'Hand được giữ nguyên; chỉ truy cập hai board sau.\n')+
          'Bridge0:2/MAC38:3e:51:cb:11:dc; ST-Link37FF71064E57343643E71443.\n'
          'Không thêm nguồn logic/target; không chạm nút khi nạp.',flush=True)
    d.need(prompt('Gõ '+required+': ')==required,'No deployment authorization; no IO')
    roles=('hand',) if recover else ('bridge','stm32')
    p.mkdir(parents=True,exist_ok=False)
    for role in (roles if recover else tuple(f.PINS)):(p/role).mkdir()
    d.save(p/'pins.json',dict(manifest_sha256=f.MANIFEST_SHA,helper_sha256=PARENT_SHA,
        recovery_helper_sha256=d.sha(__file__),tool_config_sha256=CFG_SHA if recover else f.CFG_SHA,
        mock_only=mock,roles=list(roles),baud=19200 if recover else 38400,images=images,
        failed_attempt_inventory_sha256=INVENTORY_SHA,bridge_boot=None if recover else a.bridge_boot,
        failed_continuation_inventory_sha256=None if recover else BOOT_INVENTORY_SHA,utc=d.UTC()))
    d.save(p/'operator_authorization.json',dict(typed=required,utc=d.UTC(),VM='PHYSICALLY DISCONNECTED'))
    code=0
    previous=signal.signal(signal.SIGALRM,lambda *_:(_ for _ in ()).throw(TimeoutError('Bootloader board budget exceeded; no retry')))
    class Tee:
        def __init__(self,file):self.file=file
        def write(self,text):self.file.write(text);self.file.flush();sys.__stdout__.write(text);sys.__stdout__.flush();return len(text)
        def flush(self):self.file.flush();sys.__stdout__.flush()
    try:
        with (p/'deployment.log').open('x') as log,contextlib.redirect_stdout(Tee(log)),contextlib.redirect_stderr(Tee(log)):
            try:
                if hand:
                    receipt,path=hand
                    copied=p/'hand/application_readback.bin';shutil.copyfile(path,copied)
                    d.need(d.sha(copied)==f.PINS['hand'][1],'Copy of retained readback changed')
                    receipt['readbacks']['0x10000']['path']=str(copied)
                    receipt['retained_from']=str(a.hand_session.resolve())
                    receipt['retained_receipt_only']=True
                    d.save(p/'hand/result.json',receipt)
                    refs=[a.hand_session/'pins.json',a.hand_session/'exit.json',a.hand_session/'result.json',a.hand_session/'hand/result.json',path]
                    if receipt.get('retained_sector_source'):
                        refs += [a.hand_session/'hand'/name for name in ('before_span.bin','before_span.json',
                            'after_span.bin','after_span.json','sector_plan.json','write_plan.json','sector_write_authorization.json')]
                    d.save(p/'retained_hand_identity.json',dict(source=str(a.hand_session.resolve()),new_hand_IO=False,
                        files={str(q.resolve()):d.sha(q) for q in refs}))
                hw=hw_factory(p) if mock else (Hardware() if recover else BridgeBootHardware(p,a.bridge_boot,prompt))
                f.run(p,images,hw,roles=roles)
                if hand:
                    retained_hand(a.hand_session.resolve(),allow_mock=mock)
                    result=d.load(p/'result.json');result.update(status='THREE_APPLICATION_IDENTITIES_PASS',
                        roles=list(f.PINS),programmed_this_session=list(roles),retained_hand=str(a.hand_session.resolve()))
                    d.save(p/'result.json',result)
            except BaseException as exc:
                code=130 if isinstance(exc,KeyboardInterrupt) else 1
                d.latch(p,'recovery' if recover else 'continuation',type(exc).__name__+': '+str(exc));traceback.print_exc()
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,previous)
        d.save(p/'exit.json',dict(actual_exit=code,utc=d.UTC()))
    print(('PASS — HAND recovered/full identity; chưa nạp Bridge/STM32.' if recover else
           'PASS — THREE_APPLICATION_IDENTITIES_PASS; Hand được giữ, không nạp lại.') if not code else
          'ABORT — giữ VM RỜI; không retry/rollback tự động.', 'Evidence:',p,flush=True)
    return code


if __name__=='__main__':raise SystemExit(main())
