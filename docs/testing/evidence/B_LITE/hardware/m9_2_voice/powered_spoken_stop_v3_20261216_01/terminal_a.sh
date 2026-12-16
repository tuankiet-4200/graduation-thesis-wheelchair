#!/usr/bin/env bash
set -e
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B -u - <<'PY'
from pathlib import Path
import datetime,hashlib,json,subprocess,sys,time
sys.path.insert(0,'tools')
import b2_hardware as hw
R=Path.cwd();p=R/'docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_spoken_stop_v3_20261216_01'
sys.path.insert(0,str(p))
from session_support import check_console,check_sample,latch,StopSession
r=json.loads((p/'compatibility.json').read_text());check_console(p)
out=p/'capture';out.mkdir(exist_ok=False)
layout=r['schema_snapshot'];diag=r['schema_diagnostics'];addr=layout['addresses']
cli=hw.programmer_cli();events=[];samples=[];status='IN PROGRESS';started=time.monotonic();base_starts=None;last_tick=None
def run(args):
    argv=[str(cli),'-c','port=SWD','sn=37FF71064E57343643E71443','mode=HOTPLUG','freq=4000',*map(str,args)]
    at=datetime.datetime.now(datetime.timezone.utc).isoformat();begin=time.monotonic();log=out/f'cli_{len(events):04d}.txt'
    try:
        proc=subprocess.run(argv,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=5);data=proc.stdout;code=proc.returncode
    except subprocess.TimeoutExpired as exc:data=exc.output or b'';code=124
    log.write_bytes(data);events.append({'argv':argv,'at_utc':at,'elapsed_s':time.monotonic()-begin,'exit_code':code,'log':log.name,'sha256':hw.sha(log)})
    assert code==0,hw.cli_failure(data,code)
    return data.decode(errors='replace')
try:
    current=hw.decode(run(['-r32',hex(addr['g_b2_snapshot_request']),4]),addr['g_b2_snapshot_request'],1)[0]
    while time.monotonic()-started<298 and len(samples)<1000:
        check_console(p)
        current=(current+1)&0xffffffff or 1;run(['-w32',hex(addr['g_b2_snapshot_request']),hex(current)])
        for attempt in range(4):
            values=hw.decode(run(['-r32',hex(addr['g_b2_snapshot']),layout['words']*4]),addr['g_b2_snapshot'],layout['words'])
            s={name:v if kind=='uint32_t' or v<0x80000000 else v-0x100000000 for (kind,name),v in zip(layout['fields'],values)}
            if s['ack']==current:break
            time.sleep(.02)
        assert s['ack']==current,'Snapshot handshake failed'
        values=hw.decode(run(['-r32',hex(diag['address']),diag['words']*4]),diag['address'],diag['words']);d=dict(zip((name for _,name in diag['fields']),values))
        assert d['version']==diag['version'] and d['ack']==current,'Companion/schema mismatch'
        row={'host_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'host_elapsed_s':time.monotonic()-started,'snapshot':s,'diagnostics':d};samples.append(row)
        with (out/'snapshots.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
        check_sample(row,allow_forward=(p/'pc/forward/started.json').exists())
        if base_starts is None:base_starts=s['starts']
        delta=(s['starts']-base_starts)&0xffffffff
        assert delta <= int((p/'pc/forward/started.json').exists()),'Unexpected/repeated START'
        if last_tick is not None:assert 0<((s['tick']-last_tick)&0xffffffff)<0x80000000,'Central tick reset/stall'
        last_tick=s['tick']
        print({k:s[k] for k in ('tick','starts','authorized','command','motion_state','output_inhibited','icr_fault')},flush=True)
        time.sleep(.20)
    assert samples,'No telemetry'
    raise StopSession('Fixed300s capture budget ended; no extension/retry')
except BaseException as exc:
    status='FAIL/INTERRUPTED: '+type(exc).__name__+': '+str(exc)
    if not (isinstance(exc,KeyboardInterrupt) and (p/'operator_finished.json').exists()):latch(p,'A',status)
    raise
finally:
    files={f.name:{'bytes':f.stat().st_size,'sha256':hw.sha(f)} for f in out.iterdir() if f.is_file()}
    (out/'manifest.json').write_text(json.dumps({'status':status,'samples':len(samples),'commands':events,'files':files,'identity_scope':'Prior deployment identity reused; no new live readback','identity_references':r['reused_deployment_identity'],'firmware_manifest_sha256':r['manifest_sha256'],'PC_commit':r['PC_checkpoint_commit'],'PC_source_hashes':r['PC_source_hashes'],'VM':'Initially OFF; powered interval per operator evidence; final disconnected','capture_kind':'snapshot-only/no reset; writes only diagnostic request RAM'},indent=2)+'\n')
    print('Evidence:',out,status,flush=True)
PY
