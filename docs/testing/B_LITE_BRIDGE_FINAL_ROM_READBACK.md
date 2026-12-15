# Một lần Bridge readback qua ROM — không ghi flash

Operator chạy trong Ubuntu thật. Codex không chạy block hardware này.
**VM ngắt vật lý; Hand nhả/Neutral; không STM32/Hand reset hoặc powered.**
Đóng console B và mọi chương trình serial. Không chạy lại no-reset recovery.
Block dùng đúng esptool4.13.0 đã cài, reset **chỉ Bridge** vào ROM một lần,
kiểm MAC trước upload RAM stub, giữ một kết nối38400 và dùng lại toàn bộ logic
kiểm byte của `bridge_readback_resume.py`. Không thay helper hoặc firmware.

Đọc23 requests≤4KiB: partition3072 + app tail87936 bytes; tái dùng bootloader+
22app chunks đã kiểm. Giới hạn180s, không retry/fallback và không reset sau đọc.
esptool `attempts=1` là một lần kết nối/reset với chuỗi sync chuẩn có giới hạn.
SPI size2MB chỉ cấu hình driver RAM của stub như CLI chuẩn, không ghi header/flash.

## Terminal C — chạy block này đúng một lần

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B - <<'PY'
from pathlib import Path
import contextlib,json,signal,sys,tempfile,time,traceback
sys.path.insert(0,'tools')
import bridge_readback_resume as rb

manifest=Path('docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/bridge_trace_stackfix_20261215_01/final_manifest.json')
source=Path('docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/bridge_trace_stackfix_20261215_01/deploy_bridge/flash_bridge_853i38fg')
session=Path('docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/bridge_trace_stackfix_20261215_01/readback_final_rom_20261215_01')
plan,parts=rb.inspect(manifest,source)  # Offline; validates prior write/MAC/chunks/header model.
assert len(plan['requests'])==23 and sum(x['bytes'] for x in plan['requests'])==91008
assert not any(session.glob('readback_bridge_*')),'Final controlled attempt already exists; stop'
session.mkdir(parents=True,exist_ok=True)
out=Path(tempfile.mkdtemp(prefix='readback_bridge_',dir=session))
plan.update(before='default_reset: Bridge ROM entry explicitly authorized',
            after='close only; leave RAM stub running',VM='PHYSICALLY DISCONNECTED: operator confirmation')
rb.save(out/'plan.json',plan)
actions={'bridge_rom_reset_requested':False,'rom_connected':False,
         'rom_mac_verified':False,'ram_stub_requested':False,'ram_stub_running':False}

def connect_rom(p):
    rom,_=rb.esp_modules()
    import serial
    port=serial.Serial(port=None,baudrate=38400,timeout=3,exclusive=True)
    port.dtr=False;port.rts=False;port.port=p['port'];port.open()
    try:
        esp=rom(port,38400)
        actions['bridge_rom_reset_requested']=True
        esp.connect(mode='default_reset',attempts=1)
        actions['rom_connected']=True
        mac=':'.join(f'{b:02x}' for b in esp.read_mac())
        print('ROM MAC:',mac,flush=True)
        assert mac==rb.MAC,'Wrong Bridge MAC; no RAM upload or flash reads'
        actions['rom_mac_verified']=True
        actions['ram_stub_requested']=True
        esp=esp.run_stub()  # Standard esptool RAM upload, not flash write.
        actions['ram_stub_running']=True
        esp.flash_set_parameters(2*1024*1024)  # RAM driver parameters only.
        return esp
    except BaseException:
        port.close()
        raise

def deadline(signum,frame):
    raise TimeoutError('Final recovery180s deadline; stop, no retry')

status='INCOMPLETE';error=None;state={};started=time.monotonic()
print('VM OFF. One Bridge ROM/stub/read-only attempt. Evidence:',out,flush=True)
signal.signal(signal.SIGALRM,deadline)
with (out/'readback.log').open('w') as log:
    with contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
        signal.alarm(180)
        try:
            state=rb.execute(plan,parts,out,connector=connect_rom)
            assert state['live_mac_verified'] and set(state['full_readbacks'])=={'0x1000','0x8000','0x10000'}
            assert state['full_readbacks']['0x10000']['bytes']==808832
            assert state['full_readbacks']['0x10000']['sha256']==rb.APP_SHA
            status='FULL IDENTITY PASS (verified prior chunks + live missing reads)'
        except BaseException as exc:
            error=f'{type(exc).__name__}: {exc}'
            traceback.print_exc()
        finally:
            signal.alarm(0)
            p=out/'readback_state.json'
            if p.exists():
                state=json.loads(p.read_text())
                state.pop('reset_performed',None)  # Old no-reset helper label does not apply.
                state['authorized_connection_actions']=actions
                rb.save(p,state)
result={'status':status,'error':error,'manifest_sha256':rb.sha(manifest),
        'VM':'OFF','source_directory':str(source.resolve()),
        'source_metadata_sha256':plan['source_metadata_sha256'],
        'source_result_sha256':plan['source_result_sha256'],
        'prior_write':plan['write_status'],'write_performed':False,'erase_performed':False,
        'actions':actions,'full_readbacks':state.get('full_readbacks',{}),
        'live_mac_verified':state.get('live_mac_verified',False),
        'elapsed_s':time.monotonic()-started,'timeout_s':180,
        'scope':plan['scope'],'post_read':'Port closed only; no application reset/start'}
rb.save(out/'result.json',result)
rb.save(out/'operator_manifest.json',{'manifest_sha256':rb.sha(manifest),
    'files':{p.name:{'bytes':p.stat().st_size,'sha256':rb.sha(p)}
             for p in out.iterdir() if p.is_file() and p.name!='operator_manifest.json'}})
print(status,'Evidence:',out,flush=True)
if error:print(error,flush=True)
print('Keep VM OFF. No retry, reflash or powered operation. Stub left for separate startup authorization.',flush=True)
raise SystemExit(0 if status.startswith('FULL IDENTITY PASS') else 1)
PY
```

Kỳ vọng: đúng MAC38:3e:51:cb:11:dc; cả3 `full_readbacks` khớp; app808832 bytes/
`ce99b123914aad4f6b8e1d2db81851a69dfd384523ad4add61c40f01fc69dce2`.
Không PASS nếu thiếu dù một vùng hoặc một read lỗi. Nếu lỗi, dừng với evidence
mới, không chạy block lần2. Hai no-reset attempts và mọi deployment FAIL cũ giữ nguyên.

Sau identity PASS, gửi `readback_bridge_*` mới. Kết nối được đóng nhưng không
reset để chạy app; startup/first-incident là bước được duyệt riêng tiếp theo.
Không chạy console/motion khi Bridge còn trong stub, không bật VM.
