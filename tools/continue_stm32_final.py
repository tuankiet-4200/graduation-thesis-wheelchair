"""STM32-only final deployment; retain accepted Hand and approved Bridge MD5 receipts.
Preflight CubeProgrammer ST-Link enumeration before UID read; no ESP hardware APIs.
"""
import argparse
import contextlib
import json
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import time
import traceback
import continue_bridge_md5 as accepted

d=accepted.d;f=accepted.f;x=accepted.x;R=accepted.R
SOURCE=accepted.SESSION
SESSION=SOURCE.parent/'hand_final_stm32_continue_20261221_07'
PREP=R/'docs/testing/evidence/M10_HAND_FINAL/stm32_continue_preparation_20261221_07'
INVENTORY=PREP/'accepted_ESP_failed_STM_inventory.json'
INVENTORY_SHA='efb4d20dab104520e0b1bc01362189c9aca2886ab045c1fad0472256404476d2'


def inputs(allow_mock=False):
    d.need(d.sha(INVENTORY)==INVENTORY_SHA,'Accepted/source06 inventory changed')
    saved=d.load(INVENTORY)
    d.need({str(q.relative_to(R)) for q in SOURCE.rglob('*') if q.is_file()}==set(saved),'Source06 file set changed')
    for name,item in saved.items():
        q=R/name;d.need(q.stat().st_size==item['bytes'] and d.sha(q)==item['sha256'],'Source06 evidence changed')
    pin=d.load(SOURCE/'pins.json')
    d.need(pin.get('mock_only') is False and pin['md5_helper_sha256']==d.sha(accepted.__file__) and
           pin['manifest_sha256']==f.MANIFEST_SHA,'Accepted method producer changed')
    images,exact,md5=accepted.inputs(allow_mock)
    approval=d.load(SOURCE/'method_approval.json');bridge=d.load(SOURCE/'bridge/result.json')
    d.need(approval['approved'] is True and approval['typed']==accepted.APPROVAL and
           approval['STM32_deployment_authorized'] is True and approval['device_MD5']==md5 and
           approval['application_offset']==0x10000 and approval['application_bytes']==816880,
           'Explicit revised method approval missing')
    d.need(bridge['status']=='DEPLOYMENT_ACCEPTED_DEVICE_MD5_PLUS_PARTIAL_READBACK' and
           bridge['MAC']==d.MAC['bridge'] and bridge['device_MD5']==md5 and
           bridge['candidate_local_SHA256']==images['bridge'][0]['sha256'] and
           bridge['partial_exact_readback_bytes']==393216 and bridge['revised_method_approved'] is True and
           bridge['full_byte_readback_PASS'] is False and bridge['device_SHA256_readback_PASS'] is False,
           'Retained Bridge acceptance mismatch')
    state=d.load(SOURCE/'stm32/result.json')
    commands=[json.loads(line) for line in (SOURCE/'stm32/commands.jsonl').read_text().splitlines()]
    d.need(state['stage']=='READ_ONLY_TARGET_PREFLIGHT' and state['write_may_have_occurred'] is False and
           state['readbacks']=={} and len(commands)==1 and
           commands[0]['argv'][-3:]==['-r32','0x1FFF7A10','12'] and commands[0]['actual_exit']==1,
           'Prior STM32 pre-write scope changed')
    d.need('Serial number not found. Wrong parameter:' in (SOURCE/'stm32/cli_00.txt').read_text(),
           'Unexpected original failure')
    hand,path=x.retained_hand(x.SECTOR_HAND,allow_mock)
    return images,hand,path,bridge


def listed_expected_probe(text):
    text=re.sub(r'\x1b\[[0-9;]*[A-Za-z]','',text)
    # CubeProgrammer can exit0 while USB probe communication failed and SN='-'.
    # That is unavailable identity, never an alternative serial representation.
    error=re.search(r'(?im)^[ \t]*ST[- ]?LINK[ \t]+error[ \t]*(?:\(([^)\r\n]+)\))?',text)
    d.need(error is None,'ST-Link USB/probe communication failed ('+
           ((error.group(1) or 'unspecified') if error else '')+'); no target access')
    values=re.findall(r'(?im)^[ \t]*(?:ST[- ]?LINK[ \t]+SN|Serial[ \t]+number)[ \t]*:[ \t]*([^\r\n]*)',text)
    serials=[]
    for value in values:
        d.need(value.strip() not in ('','-'),'ST-Link serial unavailable in CLI listing; no target access')
        try:serials.append(d.normalize_stlink_serial(value.strip().encode('utf-8')))
        except (ValueError,UnicodeError):raise RuntimeError('Malformed CLI probe identity; no target access')
    d.need(serials.count(d.SN)==1,'CubeProgrammer does not uniquely enumerate expected ST-Link; stop before UID/write')
    return serials


class Hardware(f.Hardware):
    def __init__(self,session):self.session=session
    def connect(self,*a):raise RuntimeError('STM32-only: ESP serial access forbidden')
    def flash(self,*a):raise RuntimeError('STM32-only: ESP flash access forbidden')
    def list_probe(self):
        out=self.session/'stm32';argv=[str(d.programmer()),'-l','st-link-only'];start=time.monotonic()
        try:
            result=subprocess.run(argv,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10)
            raw=result.stdout;code=result.returncode
        except subprocess.TimeoutExpired as exc:raw=exc.output or b'';code=124
        log=out/'probe_list.txt';log.write_bytes(raw)
        d.save(out/'probe_list_command.json',dict(argv=argv,utc=d.UTC(),actual_exit=code,
            elapsed_s=time.monotonic()-start,timeout_s=10,sha256=d.sha(log)))
        d.need(code==0,'CubeProgrammer ST-Link list failed; no UID/write')
        return raw.decode('utf-8',errors='replace')
    def preflight(self,role):
        d.need(role=='stm32','STM32-only; no ESP preflight/access')
        result=super().preflight(role)
        d.save(self.session/'stm32/usb_preflight_initial.json',result)
        serials=listed_expected_probe(self.list_probe())
        d.save(self.session/'stm32/probe_list_validation.json',dict(expected_SN=d.SN,listed_SNs=serials,unique_match=True))
        print('VERIFIED — CubeProgrammer liệt kê đúng ST-Link SN; tiếp UID, chưa ghi flash.',flush=True)
        return result


def main(argv=None,hw_factory=None,prompt=input):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--session',type=Path,default=SESSION)
    ap.add_argument('--plan',action='store_true');a=ap.parse_args(argv)
    mock=hw_factory is not None;images,hand,path,bridge=inputs(mock)
    d.need(b'st-link-only' in d.programmer().read_bytes(),'Installed CLI list filter unsupported')
    if a.plan:
        print('OFFLINE PASS — retained Hand/Bridge accepted; STM39316 artifact/hash; no device action.');return 0
    p=a.session.resolve();d.need(R in p.parents and not p.exists(),'Fresh project session required; no retry/overwrite')
    print('VM RỜI/cutoff OFF. Đóng CubeIDE debugger/CubeProgrammer GUI/OpenOCD.\n'
          'Cắm lại riêng USB ST-Link trước lệnh; giữ Bridge/Hand và nguồn logic STM32 đang chạy.\n'
          'Không thêm nguồn target. Chỉ ST-Link/STM32, không ESP USB/reset/MD5/readback.\n'
          'CLI phải liệt kê đúng SN, UID đúng rồi mới nạp và full39316-byte readback.',flush=True)
    d.need(prompt('Gõ STM32 ONLY VM OFF để cho phép một lượt: ')=='STM32 ONLY VM OFF','No STM32 authorization; no hardware')
    p.mkdir(parents=True,exist_ok=False)
    for role in ('hand','bridge','stm32'):(p/role).mkdir()
    d.save(p/'pins.json',dict(mock_only=mock,helper_sha256=d.sha(f.__file__),stm_only_helper_sha256=d.sha(__file__),
        manifest_sha256=f.MANIFEST_SHA,source06_inventory_sha256=INVENTORY_SHA,images=images))
    d.save(p/'operator_authorization.json',dict(utc=d.UTC(),typed='STM32 ONLY VM OFF',VM='PHYSICALLY DISCONNECTED',
        no_extra_target_power=True,scope='STM32 only; retain accepted ESPs'))
    copied=p/'hand/application_readback.bin';shutil.copyfile(path,copied)
    d.need(d.sha(copied)==images['hand'][0]['sha256'],'Retained Hand data changed')
    hand['readbacks']['0x10000']['path']=str(copied);hand.update(retained_from=str(x.SECTOR_HAND),retained_receipt_only=True)
    bridge.update(retained_from=str(SOURCE),retained_receipt_only=True)
    d.save(p/'hand/result.json',hand);d.save(p/'bridge/result.json',bridge)
    d.save(p/'method_approval.json',d.load(SOURCE/'method_approval.json'))
    d.save(p/'retained_ESP_acceptance.json',dict(Hand_source=str(x.SECTOR_HAND),Bridge_source=str(SOURCE),
        new_ESP_IO=False,Bridge_full_byte_readback_PASS=False,Bridge_SHA256_readback_PASS=False,
        source_receipt_hashes={str(q):d.sha(q) for q in
            (SOURCE/'bridge/result.json',SOURCE/'method_approval.json',x.SECTOR_HAND/'hand/result.json')}))
    code=0
    prior=signal.signal(signal.SIGALRM,lambda *_:(_ for _ in ()).throw(TimeoutError('STM32 deployment600s budget; no retry')))
    class Tee:
        def __init__(self,file):self.file=file
        def write(self,text):self.file.write(text);self.file.flush();sys.__stdout__.write(text);sys.__stdout__.flush();return len(text)
        def flush(self):self.file.flush();sys.__stdout__.flush()
    try:
        with (p/'deployment.log').open('x') as log,contextlib.redirect_stdout(Tee(log)),contextlib.redirect_stderr(Tee(log)):
            try:
                f.run(p,images,hw_factory(p) if mock else Hardware(p),roles=('stm32',))
                inputs(mock)
                d.save(p/'result.json',dict(status='STM32_FULL_READBACK_PASS_RETAINED_ACCEPTED_HAND_BRIDGE',
                    mock_only=mock,programmed_this_session=['stm32'],new_ESP_IO=False,
                    Bridge_method='APPROVED_DEVICE_MD5_PLUS_PARTIAL_EXACT_READBACK',
                    Bridge_full_byte_readback_PASS=False,Bridge_SHA256_readback_PASS=False))
            except BaseException as exc:
                code=130 if isinstance(exc,KeyboardInterrupt) else 1
                d.latch(p,'STM32_only_continuation',type(exc).__name__+': '+str(exc));traceback.print_exc()
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,prior);d.save(p/'exit.json',dict(actual_exit=code,utc=d.UTC()))
    print('PASS — STM32 UID/write/full readback; Hand/Bridge accepted receipts retained.' if not code else
          'ABORT — VM rời; không retry, không thêm nguồn hoặc đụng ESP.', 'Evidence:',p,flush=True)
    return code


if __name__=='__main__':raise SystemExit(main())
