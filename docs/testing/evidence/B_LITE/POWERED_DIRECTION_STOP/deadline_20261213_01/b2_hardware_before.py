#!/usr/bin/env python3
"""Operator-run bounded B2 hardware helper. NEVER called by software verification.
Only --verify-local is device-free. Other modes require explicit operator phase.
Capture writes ONLY the diagnostic snapshot-request word; no motion authorization.
"""
from pathlib import Path
import argparse,datetime,hashlib,json,re,struct,subprocess,tempfile,time
ROOT=Path(__file__).resolve().parents[1]
DEFAULT=ROOT/'docs/testing/evidence/B2_ICR/software_20261211_01/final_manifest.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def decode(text,address,count):
    words=[]
    clean=re.sub(r'\x1b\[[0-9;]*[A-Za-z]','',text)
    for line in clean.splitlines():
        m=re.match(r'0x([\da-fA-F]+)\s*:\s*((?:[\da-fA-F]{8}\s*)+)$',line.strip())
        if not m:continue
        if int(m[1],16)!=address+len(words)*4:raise ValueError('Unexpected dump address')
        words.extend(int(x,16) for x in m[2].split())
    if len(words)!=count:raise ValueError(f'Expected{count} words, got{len(words)}')
    return words

def safe_snapshot(s,phase,expected_version=0xB2000002):
    if s['version']!=expected_version or s['profile']!=(1 if phase=='vmoff' else 2):return 'Wrong image/profile'
    if s['ccr1']>160 or s['ccr2']>160:return 'PWM cap violation'
    if phase=='vmoff' and (s['stby'] or s['ccr1'] or s['ccr2'] or not s['output_inhibited']):return 'VM-OFF output invariant violation'
    if not s['authorized'] and (s['stby'] or s['ccr1'] or s['ccr2'] or s['pi_enabled_mask']):return 'Unauthorized output/PI enable'
    if s['stby'] and (not s['drive_permit'] or s['faults'] or s['icr_fault'] or s['pi_enabled_mask']!=3):return 'Restrictive gate violation'
    return None

def main(on_snapshot=None):
    ap=argparse.ArgumentParser(description=__doc__);m=ap.add_mutually_exclusive_group(required=True)
    for x in ['verify-local','identity','flash','capture']:m.add_argument('--'+x,action='store_true')
    ap.add_argument('--phase',choices=['vmoff','powered'],default='vmoff');ap.add_argument('--manifest',type=Path,default=DEFAULT)
    ap.add_argument('--session',type=Path);ap.add_argument('--stlink');ap.add_argument('--seconds',type=float,default=60)
    ap.add_argument('--interval',type=float,default=.15);ap.add_argument('--allow-fault',type=int,nargs='*',default=[])
    ap.add_argument('--quiet',action='store_true',help='Suppress per-snapshot output; evidence is still saved')
    a=ap.parse_args();v=json.loads(a.manifest.read_text());record=v['profiles'][a.phase]
    for board in v['profiles'].values():
        for p in board['artifacts']:
            f=ROOT/p['path'];assert f.stat().st_size==p['bytes'] and sha(f)==p['sha256'],f
    for p in v.get('associated_esp',v.get('retained_esp',{})).values():assert sha(ROOT/p['path'])==p['sha256'],p['path']
    for board in v.get('esp_builds',{}).values():
        for p in board['artifacts']:assert sha(ROOT/p['path'])==p['sha256'],p['path']
    if a.verify_local:
        print('PASS local full hashes; no device accessed. '+v['status']);return
    if not a.session or not a.stlink:ap.error('Hardware modes require --session and exact --stlink serial')
    if not 0<a.seconds<=300 or not .05<=a.interval<=5:ap.error('Bounded capture:0<seconds<=300,0.05<=interval<=5')
    a.session.mkdir(parents=True,exist_ok=True);mode='flash' if a.flash else 'identity' if a.identity else 'capture'
    out=Path(tempfile.mkdtemp(prefix=mode+'_',dir=a.session));events=[];samples=[];status='IN PROGRESS';started=time.monotonic()
    cli=next(Path('/opt/st/stm32cubeide_2.2.0/plugins').glob('com.st.stm32cube.ide.mcu.externaltools.cubeprogrammer.*/tools/bin/STM32_Programmer_CLI'))
    def run(args,normal=False):
        argv=[str(cli),'-c','port=SWD','sn='+a.stlink,'mode='+('NORMAL' if normal else 'HOTPLUG'),'freq=4000',*map(str,args)]
        at=datetime.datetime.now(datetime.timezone.utc).isoformat();begin=time.monotonic();log=out/f'cli_{len(events):04d}.txt'
        try:
            p=subprocess.run(argv,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=30 if normal else 5)
        except subprocess.TimeoutExpired as ex:
            log.write_bytes(ex.output or b'')
            events.append({'argv':argv,'at_utc':at,'elapsed_s':time.monotonic()-begin,'exit_code':124,'log':log.name,'sha256':sha(log),'timeout':True})
            raise RuntimeError('CLI deadline exceeded; release Hand/remove VM; no reset retry') from ex
        log.write_bytes(p.stdout);events.append({'argv':argv,'at_utc':at,'elapsed_s':time.monotonic()-begin,'exit_code':p.returncode,'log':log.name,'sha256':sha(log)})
        if p.returncode:raise RuntimeError('Programmer CLI failed; release Hand and remove VM')
        return p.stdout.decode(errors='replace')
    def identity():
        image=next(p for p in record['artifacts'] if p['path'].endswith('.bin'));dest=out/'stm32_readback.bin'
        run(['-u','0x08000000',image['bytes'],dest]);assert dest.is_file() and sha(dest)==image['sha256'],'Firmware readback mismatch'
        return {'bytes':image['bytes'],'sha256':sha(dest)}
    try:
        if a.flash:
            elf=next(p for p in record['artifacts'] if p['path'].endswith('.elf'))
            run(['-d',ROOT/elf['path'],'-v','-rst'],normal=True)
            proof=identity();status='FLASH/VERIFY/READBACK PASS'
        elif a.identity:
            proof=identity();status='READBACK IDENTITY PASS'
        else:
            proof=identity();layout=record['snapshot'];words=layout['words'];addresses=layout['addresses'];fields=layout['fields']
            current=decode(run(['-r32',hex(addresses['g_b2_snapshot_request']),4]),addresses['g_b2_snapshot_request'],1)[0]
            next_id=current
            while time.monotonic()-started<a.seconds and len(samples)<2000:
                next_id=(next_id+1)&0xffffffff
                if next_id==0:next_id=1
                requested_at=time.monotonic()
                run(['-w32',hex(addresses['g_b2_snapshot_request']),hex(next_id)])
                s=None
                for attempt in range(4):
                    data=decode(run(['-r32',hex(addresses['g_b2_snapshot']),words*4]),addresses['g_b2_snapshot'],words)
                    s={name:(x if kind=='uint32_t' or x<0x80000000 else x-0x100000000) for (kind,name),x in zip(fields,data)}
                    if s['ack']==next_id:break
                    time.sleep(.02)
                if not s or s['ack']!=next_id:raise RuntimeError('Frozen snapshot handshake failed; no halt/reset retry')
                event={'host_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'host_elapsed_s':time.monotonic()-started,'sample_delay_bound_s':time.monotonic()-requested_at,'snapshot':s}
                samples.append(event)
                with (out/'snapshots.jsonl').open('a') as f:f.write(json.dumps(event)+'\n')
                # Historical manifests have v1/58-word layout; new builds record
                # their own version. Never decode one image using another layout.
                reason=safe_snapshot(s,a.phase,layout.get('version',0xB2000001))
                if reason:raise RuntimeError(reason+'; release Hand and disconnect VM immediately')
                if s['icr_fault'] and s['icr_fault']not in a.allow_fault:raise RuntimeError('Unexpected fault; release Hand, keep VM OFF, preserve evidence')
                show=['tick','command','authorized','output_inhibited','motion_state','generation','starts','refreshes','icr_fault','monitor_reason']
                if 'first_valid'in s:show+=['first_valid','first_origin','first_stage','first_motion_reason','first_odom_reason','first_monitor_reason','first_tick']
                # A handler may finish its bounded operator sequence early. None
                # retains the historical capture behavior; False is normal completion.
                if on_snapshot and on_snapshot(event,out,run) is False:break
                if not a.quiet:print(json.dumps({k:s[k] for k in show}),flush=True)
                time.sleep(a.interval)
            if not samples:raise RuntimeError('No samples')
            status='CAPTURE COMPLETE; functional acceptance requires operator report'
    except BaseException as ex:
        status='FAIL/INTERRUPTED: '+str(ex);raise
    finally:
        files={p.name:{'bytes':p.stat().st_size,'sha256':sha(p)} for p in out.iterdir() if p.is_file()}
        (out/'manifest.json').write_text(json.dumps({'status':status,'mode':mode,'phase':a.phase,'started_manifest_sha256':sha(a.manifest),'stlink':a.stlink,'samples':len(samples),'elapsed_s':time.monotonic()-started,'commands':events,'files':files,'firmware_identity':locals().get('proof'),'limitations':'SWD polling is not a tight STOP latency measurement. Capture termination does not physically stop motors; operator must release Hand/remove VM.'},indent=2)+'\n')
        print('Evidence:',out,'status:',status,flush=True)
if __name__=='__main__':main()
