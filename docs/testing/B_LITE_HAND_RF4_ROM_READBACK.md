# RF4 Bridge — một ROM/stub readback-only recovery

Operator chạy đúng một lần trong Ubuntu thật; Codex không thực thi block này.
Home Wi-Fi, VM ngắt vật lý, Hand nhả/Neutral; đóng mọi console/capture serial.
Không flash/erase/build/reset Hand hoặc STM32. Không bắt đầu baseline.

Offline đã xác minh MAC/write exit0/all3 digests, boot25984 và9app32768 chunks
đúng bytes/header model. Thiếu partition0x8000+3072 và app0x58000+516432:
519504 bytes/128 requests≤4096; request cuối336 bytes. Failed bridge_12 bị loại
hoàn toàn. Không chấp nhận/truncate32800 bytes từ request32768 lỗi.

Timeout600s được tính:519504*10/38400=135.2875s payload8N1;
SLIP×2 +128*2s overhead +60s setup=586.575s, làm tròn600s. Không dùng180s cũ.
Chỉ128 reads đã lập kế hoạch; lỗi/timeout dừng, không retry hoặc fallback.
Giữ helper gốc nguyên byte; chỉ adapter `parts` trong RAM của block này dùng
manifest RF4. Toàn bộ inspect/provenance/cache/byte-verification logic được tái dùng.

## Terminal C — VM ngắt vật lý, chạy đúng một lần

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B - <<'PY'
from pathlib import Path
from types import SimpleNamespace
import contextlib,io,json,math,signal,sys,tempfile,time,traceback
sys.path.insert(0,'tools')
import bridge_readback_resume as rb
import b2_policy_retest as policy

manifest=Path('docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01/final_manifest.json')
source=Path('docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/two_stage_20261215_01/deploy_bridge/flash_bridge_6ukaxa1o')
session=Path('docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/two_stage_20261215_01/readback_rf4_rom_once_20261215_01')
APP_SHA='d17b297147e03b3f443e7e9ecb009b12225634109a205a5d295e113c61f4e1a3'
assert rb.sha(manifest)=='6316f535774e1f1ecbc0b3f8bf7bb224aed077706714f4eba744867434254025'
assert rb.sha(Path(rb.__file__))=='4b0e1e20e5dd7872fd9cb17876929c3125b87c0650be4434038074f7e8330f35'

def rf4_parts(path):
    v=policy.load(path);policy.retained_peers(v)  # File-only artifact/provenance checks.
    files={Path(a['path']).name:a for a in v['esp_builds']['bridge']['artifacts']}
    args=json.loads((rb.R/files['flasher_args.json']['path']).read_text())
    assert args['write_flash_args']==['--flash_mode','dio','--flash_size','2MB','--flash_freq','40m']
    assert {int(x,0) for x in args['flash_files']}=={0x1000,0x8000,0x10000}
    rom,transform=rb.esp_modules();parts=[]  # Pinned installed esptool4.13.0.
    for offset,name in sorted(args['flash_files'].items(),key=lambda x:int(x[0],0)):
        a=files[name.replace('/','__')];raw=(rb.R/a['path']).read_bytes()
        with contextlib.redirect_stdout(io.StringIO()):
            data=transform(rom,int(offset,0),SimpleNamespace(chip='esp32',flash_mode='dio',flash_freq='40m',flash_size='2MB'),raw)
        assert len(data)==len(raw)
        parts.append({'address':int(offset,0),'artifact':a,'expected_sha256':rb.digest(data),
                      'header_changed_offsets':[i for i,(x,y) in enumerate(zip(raw,data)) if x!=y],'data':data})
    assert [(p['address'],len(p['data'])) for p in parts]==[(0x1000,25984),(0x8000,3072),(0x10000,811344)]
    assert parts[-1]['artifact']['sha256']==APP_SHA and parts[-1]['expected_sha256']==APP_SHA
    return parts,args

rb.parts=rf4_parts;rb.APP_SHA=APP_SHA  # In-memory RF4 adapter; helper file unchanged.
plan,parts=rb.inspect(manifest,source)  # No serial/device access.
assert len(plan['reused_chunks'])==10 and sum(c['bytes'] for c in plan['reused_chunks'])==320896
assert plan['missing']==[{'address':0x8000,'bytes':3072,'region':0x8000},
                         {'address':0x58000,'bytes':516432,'region':0x10000}]
assert len(plan['requests'])==128 and sum(r['bytes'] for r in plan['requests'])==519504
assert all(0<r['bytes']<=4096 for r in plan['requests'])
wire_s=519504*10/38400
timeout_s=math.ceil((2*wire_s+2*len(plan['requests'])+60)/60)*60
assert timeout_s==600
original={str(p.relative_to(source)):rb.sha(p) for p in source.rglob('*') if p.is_file()}

# LIVE ATTEMPT STARTS BELOW. Exclusive directory is the one-attempt guard.
session.mkdir(parents=True,exist_ok=False)
out=Path(tempfile.mkdtemp(prefix='readback_bridge_',dir=session))
plan.update(before='one default_reset ROM connection explicitly authorized',
            after='close only; leave RAM stub running',timeout_s=timeout_s,
            wire_payload_s=wire_s,VM='PHYSICALLY DISCONNECTED: operator confirmation')
rb.save(out/'plan.json',plan)
actions={'Bridge_ROM_entry_requested':False,'ROM_connected':False,'ROM_MAC_verified':False,
         'RAM_stub_requested':False,'RAM_stub_running':False}

def connect_rom(p):
    rom,_=rb.esp_modules()
    import serial
    port=serial.Serial(port=None,baudrate=38400,timeout=3,exclusive=True)
    port.dtr=False;port.rts=False;port.port=p['port'];port.open()
    try:
        esp=rom(port,38400);actions['Bridge_ROM_entry_requested']=True
        esp.connect(mode='default_reset',attempts=1)  # One bounded standard connection.
        assert not esp.sync_stub_detected,'ROM entry not confirmed; stop, no fallback'
        actions['ROM_connected']=True
        mac=':'.join(f'{x:02x}' for x in esp.read_mac());print('ROM MAC:',mac,flush=True)
        assert mac==rb.MAC=='38:3e:51:cb:11:dc','Wrong MAC; no upload/reads'
        actions['ROM_MAC_verified']=True;actions['RAM_stub_requested']=True
        esp=esp.run_stub();assert esp.IS_STUB
        actions['RAM_stub_running']=True
        esp.flash_set_parameters(2*1024*1024)  # RAM driver configuration, no flash write.
        return esp
    except BaseException:
        port.close();raise

def deadline(signum,frame):
    raise TimeoutError('RF4 readback600s deadline; STOP, no retry')

status='INCOMPLETE';error=None;state={};started=time.monotonic()
print('VM OFF. One Bridge ROM/stub/read-only attempt; timeout600s. Evidence:',out,flush=True)
signal.signal(signal.SIGALRM,deadline)
with (out/'readback.log').open('w') as log:
    with contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
        signal.alarm(timeout_s)
        try:
            state=rb.execute(plan,parts,out,connector=connect_rom)
            assert state['live_mac_verified'] and set(state['full_readbacks'])=={'0x1000','0x8000','0x10000'}
            for part in parts:
                full=state['full_readbacks'][hex(part['address'])]
                assert full['bytes']==len(part['data']) and full['sha256']==part['expected_sha256']
            assert state['full_readbacks']['0x10000']['bytes']==811344
            assert state['full_readbacks']['0x10000']['sha256']==APP_SHA
            assert rb.sha(manifest)==plan['manifest_sha256']
            assert original=={str(p.relative_to(source)):rb.sha(p) for p in source.rglob('*') if p.is_file()}
            status='FULL IDENTITY PASS (verified prior chunks + live missing reads)'
        except BaseException as exc:
            error=f'{type(exc).__name__}: {exc}';traceback.print_exc()
        finally:
            signal.alarm(0)
            p=out/'readback_state.json'
            if p.exists():
                state=json.loads(p.read_text());state.pop('reset_performed',None)
                state['authorized_connection_actions']=actions;rb.save(p,state)
result={'status':status,'error':error,'manifest_sha256':rb.sha(manifest),'VM':'OFF',
        'source_directory':str(source.resolve()),'source_metadata_sha256':plan['source_metadata_sha256'],
        'source_result_sha256':plan['source_result_sha256'],'prior_write':plan['write_status'],
        'write_performed':False,'erase_performed':False,'actions':actions,
        'live_mac_verified':state.get('live_mac_verified',False),'full_readbacks':state.get('full_readbacks',{}),
        'elapsed_s':time.monotonic()-started,'timeout_s':timeout_s,'limits':plan['scope'],
        'post_read':'Port closed only; no application reset or baseline started'}
rb.save(out/'result.json',result)
rb.save(out/'operator_manifest.json',{'manifest_sha256':rb.sha(manifest),
    'files':{p.name:{'bytes':p.stat().st_size,'sha256':rb.sha(p)}
             for p in out.iterdir() if p.is_file() and p.name!='operator_manifest.json'}})
print(status,'Evidence:',out,flush=True)
if error:print(error,flush=True)
print('Keep VM disconnected. No retry/reflash. Stub remains running; send evidence for identity review.',flush=True)
raise SystemExit(0 if status.startswith('FULL IDENTITY PASS') else 1)
PY
```

PASS chỉ khi MAC đúng và cả3 vùng ghép lại đúng byte/SHA: boot25984,
partition3072, app811344/d17b2971…61f4e1a3. Đây là verified cache + missing live
reads, không phải toàn bộ all-live readback hoặc runtime acceptance. Lỗi bất kỳ:
giữ folder/chunks/logs và dừng; không chạy block lần hai. Sau PASS gửi result/folder;
block để Bridge trong stub, không tự chạy app/baseline và không powered.
