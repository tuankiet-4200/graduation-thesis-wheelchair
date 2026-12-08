#!/usr/bin/env python3
"""Offline original-byte, transport, ABI and full PI trace audit. No probe access.

Archived CLI commands are parsed as data, NEVER executed. --artifacts invokes only
local nm/objcopy to inspect existing files. --originals also reads original /tmp
files. --write-report writes only this new archive's derived audit.json.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT/'tools'))
import m72_pi as codec
SHA='aedaa60a477ad53b802436915426f31a9916559357a0bb858b3e852e10383df9'
SYMBOLS={'g_m72_input':0x2000a448,'g_m72_snapshot':0x2000a018,
         'g_m72_snapshot_request':0x2000a010,'g_m72_status':0x2000a230,'g_m72_trace':0x20000030}
ARTIFACTS={
 'M72_PI_Logic_Bench':(SHA,'a47cfe75d0abce5f3741b9b2002606d94779f45757fbd68f4f9e39cb581e2503'),
 'M72_PI_Powered_Bench':('12a1b882f21ec2ad1dcd97ece66fda44ebeadce9382770685685bc2d8c9a6638','708045088042119b048e63d4d9a8e565cbc18a883c4ef2d27b2aba44d954834e')}
# Source names are provenance, not inferred reset sessions or additional trials.
TRIALS=[
 ('RIGHT_FORWARD','xy45x5vs','c0bnkr19','d90jc_w6',1,2,30,0,6),
 ('RIGHT_BACKWARD','ikgiftyn','hsurxjt_','7us6dmg1',2,4,-30,0,1),
 ('LEFT_FORWARD','_l1eyaul','x4gcp8py','b4xtnygr',3,6,0,30,8),
 ('LEFT_BACKWARD','25816k2w','wbiicy7p','qkl3v2uk',4,8,0,-30,2),
 ('BOTH_FORWARD','hjhjrqgs','bmtkqtvk','jd4qdyii',5,10,30,30,1),
 ('BOTH_BACKWARD','nmgh96tt','06nk8xnd','_ere404h',6,12,-30,-30,9),
 ('BOTH_FORWARD','03zpc3v6','a26huhkh','rjvhn0sg',7,14,30,30,5)]
def digest(data):return hashlib.sha256(data).hexdigest()
def f32(x):return struct.unpack('<f',struct.pack('<f',x))[0]
def enum_values(path):
    values={}
    for group in re.findall(r'enum\s*\{([^}]+)\}',path.read_text(),re.S):
        number=0
        for item in group.split(','):
            parts=item.strip().split('=')
            if not parts[0]:continue
            if len(parts)==2:number=int(parts[1],0)
            values[parts[0].strip()]=number;number+=1
    return values

def audit(originals=False,artifacts=False):
    manifest=json.loads((HERE/'manifest.json').read_text());entries=manifest['original_files']
    assert len(entries)==manifest['original_file_count']==722
    assert {str(p.relative_to(HERE)) for p in (HERE/'originals').rglob('*') if p.is_file()}=={item['archive_path'] for item in entries},'Unexpected or missing archived original'
    assert len(manifest['source_directories'])==27 and len(manifest['standalone_files'])==1
    files={};groups=defaultdict(dict)
    for item in entries:
        data=(HERE/item['archive_path']).read_bytes()
        assert len(data)==item['bytes'] and digest(data)==item['sha256'],item['archive_path']
        if originals:assert Path(item['source_path']).read_bytes()==data,item['source_path']
        files[item['source_path']]=data
        if item['source_directory']:groups[Path(item['source_directory']).name][Path(item['source_path']).name]=data
    assert set(files)=={str(Path(p)/name) for p in manifest['source_directories'] for name in groups[Path(p).name]}|set(manifest['standalone_files'])
    assert sum(x['bytes'] for x in entries)==manifest['original_bytes']==2311179
    # Enum values are checked against accepted source, never inferred from labels.
    e=enum_values(ROOT/'firmware/stm32_controller/M7PIBench/Inc/pi_bench.h')
    p=enum_values(ROOT/'firmware/stm32_controller/SpeedControl/Inc/pi_speed.h')
    assert {k:e[k] for k in ('MR_STOP','MR_DEADLINE','MC_STOP','MC_DISABLE','MC_BOTH_FORWARD')}=={'MR_STOP':3,'MR_DEADLINE':4,'MC_STOP':2,'MC_DISABLE':3,'MC_BOTH_FORWARD':14}
    assert [p[k] for k in ('PI_OK','PI_ENABLED','PI_STOPPED','PI_RESET','PI_SAT_NONE')]==[0,4,5,6,0]
    assert (codec.VERSION,codec.SIZE,codec.CAPACITY,codec.RECORD_SIZE,codec.TRACE_SIZE)==(459266,536,232,176,40928)
    flash=files['/tmp/m72-logic-flash.mDlsr6.log'].decode()
    clean=re.sub(r'\x1b\[[0-9;]*m','',flash)
    for text in ('STM32CubeProgrammer v2.23.0','37FF71064E57343643E71443','3.30V','0x413','512 KBytes','STM32_GPIO_Register_M72_PI_Logic_Bench.elf','File download complete','Download verified successfully','Software reset is performed'):assert text in clean,text
    snapshots={};traces={};ops_by_dir={};reads=writes=0;latencies=[];trace_copies=defaultdict(list);probe_voltages=Counter()
    for directory,f in groups.items():
        info=json.loads(f['elf_info.json'])
        assert info['elf_sha256']==SHA and info['profile_id']==1 and info['profile_vm']==0 and info['symbols']==SYMBOLS
        assert info['profile']=='M72_PI_Logic_Bench'
        ops=[];capture_id=None
        for name in sorted(k for k in f if re.fullmatch(r'cli_\d+\.log',k)):
            text=f[name].decode();cmd=json.loads(text.splitlines()[0])
            assert cmd[1:5]==['-c','port=SWD','sn=37FF71064E57343643E71443','mode=HOTPLUG']
            assert cmd[5] in ('-u','-w32') and '0x413' in text
            voltage=re.search(r'Voltage\s*:\s*([0-9.]+V)',re.sub(r'\x1b\[[0-9;]*m','',text))
            assert voltage;probe_voltages[voltage[1]]+=1
            if cmd[5]=='-u':
                assert len(cmd)==9
                address,length=int(cmd[6],0),int(cmd[7],0);data=f[Path(cmd[8]).name]
                assert len(data)==length and 'Data read successfully' in text
                assert 0x20000000<=address and address+length<=0x20020000
                ops.append(('read',address,data,capture_id));reads+=1
            else:
                assert len(cmd)==8;address,value=int(cmd[6],0),int(cmd[7],0)
                assert address in (*range(SYMBOLS['g_m72_input'],SYMBOLS['g_m72_input']+20,4),SYMBOLS['g_m72_snapshot_request'])
                assert '32-bit data download complete' in text
                if address==SYMBOLS['g_m72_snapshot_request']:capture_id=value
                ops.append(('write',address,value,capture_id));writes+=1
        timings=[json.loads(x) for x in f['transaction_latency.jsonl'].decode().splitlines()]
        assert len(timings)==len(ops) and [x['call'] for x in timings]==list(range(1,len(ops)+1))
        for x in timings:assert math.isfinite(x['elapsed_seconds']) and x['elapsed_seconds']>=0;latencies.append(x['elapsed_seconds'])
        # Identity guards and all uploaded bytes are kept, not only derived JSON.
        for op in ops:
            if op[0]=='read' and op[1]==SYMBOLS['g_m72_status']:
                assert struct.unpack('<3I',op[2])==(459266,1,0)
        ops_by_dir[directory]=ops
        for name,data in f.items():
            if not name.endswith('.json') or name=='elf_info.json':continue
            j=json.loads(data)
            if 'status' in j:
                raw=f[Path(name).with_suffix('.bin').name];s=codec.decode(raw)
                assert s==j['status'] and j['elf_sha256']==SHA and j['symbols']==SYMBOLS
                assert s['publish_seq']==2*s['snapshot_id'] and s['snapshot_id']>0
                assert s['version']==459266 and s['profile_id']==1 and s['allow_vm']==0
                assert s['init_state']==1 and s['faults']==s['trace_dropped']==s['stby_commanded']==0
                matches=[i for i,o in enumerate(ops) if o[:2]==('read',SYMBOLS['g_m72_snapshot']) and o[2]==raw]
                assert any(i>0 and i+1<len(ops) and ops[i-1][:2]==ops[i+1][:2]==('read',SYMBOLS['g_m72_snapshot']+12) and
                           struct.unpack('<I',ops[i-1][2])[0]==struct.unpack('<I',ops[i+1][2])[0]==s['publish_seq'] and ops[i][3]==s['snapshot_id'] for i in matches),(directory,name)
                for wheel in ('right_a','left_b'):
                    w=s[wheel];r=w['raw'];v=w['speed'];pi=w['pi']
                    assert r['raw']==r['delta']==r['position']==r['error']==r['faults']==0 and r['valid']==1 and r['gap_ms']==10
                    assert r['tick_ms']==10*r['samples']
                    assert v['rpm']==v['delta_counts']==v['linear_mps']==0 and v['valid']==v['fresh']==1 and v['status']==2
                    assert v['sample_count']==r['samples'] and v['timestamp_ms']==r['tick_ms'] and v['interval_ms']==100
                    assert v['age_ms']==s['tick_ms']-v['timestamp_ms'] and 0<=v['age_ms']<10
                    assert w['compare']==w['applied_permille']==w['pi_failure']==pi['fault']==0
                    assert w['electrical_duty']==(-1 if wheel=='right_a' else 1)*w['logical_duty']
                    assert w['config']=={'kp':4.,'ki':10.,'max_duty_permille':200,'max_dt_ms':100}
                    if pi['enabled']==0:
                        assert all(pi[k]==0 for k in ('target_rpm','measured_rpm','error_rpm','p_permille','integral_permille','unsaturated_permille','signed_duty_permille','permitted_direction','target_valid','feedback_usable','elapsed_ms','integration_blocked','integral_limited','saturation'))
                    if s['state']!=2:
                        assert pi['enabled']==pi['integral_permille']==pi['signed_duty_permille']==w['logical_duty']==0
                        assert s['active_mask']==s['driver_enabled']==0
                    else:
                        assert s['driver_enabled']==1 and pi['enabled']==int(w['target']!=0)
                        assert pi['signed_duty_permille']==w['logical_duty']
                snapshots[(directory,Path(name).stem)]=s
            elif 'records' in j:
                raw=f[Path(name).with_suffix('.bin').name];t=codec.decode_trace(raw)
                assert all(t[k]==j[k] for k in ('header','records','verification')) and j['elf_sha256']==SHA
                assert t['header']['allow_vm']==0 and t['header']['profile_id']==1 and t['header']['dropped']==0
                matches=[i for i,o in enumerate(ops) if o[:2]==('read',SYMBOLS['g_m72_trace']) and o[2]==raw]
                assert any(i>0 and i+1<len(ops) and ops[i-1][:2]==ops[i+1][:2]==('read',SYMBOLS['g_m72_trace']) and ops[i-1][2]==ops[i+1][2]==raw[:96] for i in matches),(directory,name)
                traces[(directory,Path(name).stem)]=t;trace_copies[digest(raw)].append(f'{directory}/{Path(name).stem}')
    assert len(snapshots)==36 and len(traces)==13 and len(trace_copies)==7
    ordered=sorted(snapshots.values(),key=lambda s:s['snapshot_id'])
    assert [s['snapshot_id'] for s in ordered]==list(range(1,37))
    assert all(a['tick_ms']<b['tick_ms'] for a,b in zip(ordered,ordered[1:]))
    def one(directory):
        found=[s for (d,_),s in snapshots.items() if d==directory];assert len(found)==1;return found[0]
    def snapshot(directory,label):return snapshots[(directory,label)]
    def off(s):
        codec.idle(s,True);assert s['state']==0 and s['stationary_ms']>=200
        for key in ('right_a','left_b'):
            w=s[key];pi=w['pi']
            assert all(pi[k]==0 for k in ('target_rpm','measured_rpm','error_rpm','p_permille','integral_permille','unsaturated_permille','signed_duty_permille','permitted_direction','enabled','target_valid','feedback_usable','elapsed_ms','integration_blocked','integral_limited','saturation','fault'))
            assert pi['reason']==5 and w['logical_duty']==w['electrical_duty']==w['applied_permille']==w['compare']==0
    boot=[one(d) for d in ('m72_logic_boot_dut6wfv1','m72_logic_capture_3cdo0dgc','m72_logic_capture_pcec0j7w')]
    assert [s['tick_ms'] for s in boot]==[7867,9816,12684]
    assert [s['right_a']['raw']['samples'] for s in boot]==[786,981,1268]
    for s in boot:off(s);assert s['run_sequence']==s['acknowledged']==s['last_sequence']==0
    bootops=ops_by_dir['m72_logic_boot_dut6wfv1']
    assert any(o[:2]==('read',SYMBOLS['g_m72_input']) and struct.unpack('<5I',o[2])==(1,0,100,30,0) for o in bootops)
    rows=[];all_records=control_cycles=active_updates=accepted_steps=blocked_steps=0
    for command,motion,trace,final,generation,seq,tr,tl,max_age in TRIALS:
        directory=f'm72_logic_{command}_{motion}';td=f'm72_logic_trace_{trace}';fd=f'm72_logic_capture_{final}'
        before=snapshot(directory,'before');armed=snapshot(directory,'armed');after=one(fd)
        t=traces[(td,'trace')];h=t['header'];rs=t['records'];targets=(tr,tl);duration=3000 if generation==7 else 1000;code=codec.MOTIONS[command][0];request=(seq<<8)|code
        assert h['generation']==generation and h['run_sequence']==seq and h['count']==len(rs)==(66 if generation==7 else 76)
        assert h['duration_ms']==duration and h['run_deadline_ms']==h['start_ms']+duration and h['lease_deadline_ms']>=h['run_deadline_ms']
        assert (h['target_right'],h['target_left'])==targets and [h[k] for k in ('kp_right','ki_right','kp_left','ki_left')]==[4.,10.,4.,10.]
        reason=3 if generation==7 else 4;actual=785 if generation==7 else 1000
        assert h['termination_ms']-h['start_ms']==actual and h['end_ms']-h['termination_ms']==500
        assert h['reason']==reason and h['complete']==1 and h['dropped']==0
        assert armed['state']==1 and armed['acknowledged']==((seq-1)<<8)|1 and armed['last_sequence']==seq-1
        assert armed['lease_deadline_ms']==h['lease_deadline_ms'] and armed['driver_enabled']==0
        assert 0<h['start_ms']-armed['tick_ms']<5000 and h['lease_deadline_ms']-h['start_ms']>=duration
        assert before['last_sequence']==seq-2 and before['trace_generation']==generation-1
        off(before);off(after)
        assert after['acknowledged']==request and after['last_sequence']==after['run_sequence']==seq
        assert after['command']==code and after['target_magnitude']==30 and after['duration_ms']==duration
        assert [after[k] for k in ('run_start_ms','run_end_ms','run_deadline_ms','run_reason')]==[h['start_ms'],h['termination_ms'],h['run_deadline_ms'],reason]
        assert after['trace_generation']==generation and after['trace_count']==len(rs) and after['trace_complete']==1
        writes_list=[(o[1],o[2]) for o in ops_by_dir[directory] if o[0]=='write' and o[1]!=SYMBOLS['g_m72_snapshot_request']]
        base=SYMBOLS['g_m72_input'];expected=[(base+16,0),(base+8,duration),(base+12,30),(base+16,request),(base,0),(base+4,((seq-1)<<8)|1),(base+4,request)]
        if generation==7:expected.append((base,1))
        assert writes_list==expected,(directory,writes_list)
        if generation>1:
            prev=traces[(directory,'previous_trace')]
            assert prev['header']['generation']==generation-1
            # Exactly the same complete bytes, not a second unique trial.
            prior=TRIALS[generation-2][2];assert groups[directory]['previous_trace.bin']==groups[f'm72_logic_trace_{prior}']['trace.bin']
            operations=ops_by_dir[directory]
            download=next(i for i,o in enumerate(operations) if o[:2]==('read',SYMBOLS['g_m72_trace']) and len(o[2])>96)
            enable=next(i for i,o in enumerate(operations) if o[:2]==('write',base+4))
            assert download<enable
        previous_integrals=[0.,0.];update_samples=[None,None];accepted=blocked=cycles=0
        terminated=False
        for index,r in enumerate(rs):
            all_records+=1
            assert r['generation']==generation and r['run_sequence']==seq and r['faults']==0
            now=r['tick_ms'];running=now<h['termination_ms']
            assert r['state']==(2 if running else 0) and r['reason']==(2 if running else reason)
            assert r['authorization']==(3 if running else 0) # Logical enable, STBY bit absent.
            assert r['control_dt_ms']==(20 if running and index>0 else 0)
            if index:
                gap=now-rs[index-1]['tick_ms'];assert gap==(5 if generation==7 and now==h['termination_ms'] else 20)
            else:assert now==h['start_ms']
            if running and index>0:cycles+=1;control_cycles+=1
            if not running:
                if not terminated:assert now==h['termination_ms'];terminated=True
            for wi,wheel in enumerate(('right_a','left_b')):
                q=r[wheel];target=targets[wi];active=running and target!=0;first=index==0
                assert q['position']==q['measured']==q['compare']==q['applied_permille']==0
                assert q['target']==target and q['feedback_flags']==7 and 0<=q['age_ms']<10
                assert q['sample_count']*10==now-q['age_ms']
                if index:assert q['sample_count']>=rs[index-1][wheel]['sample_count']
                assert abs(q['requested_duty'])<=200 and q['requested_duty']==q['logical_duty']
                assert q['electrical_duty']==(-1 if wi==0 else 1)*q['logical_duty']
                if active and not first:
                    assert update_samples[wi] is None or q['sample_count']>update_samples[wi]
                    update_samples[wi]=q['sample_count'];active_updates+=1
                    # Binary32 model follows accepted C operation boundaries exactly.
                    err=f32(abs(target)-0.);proportional=f32(4.*err)
                    increment=f32(f32(10.*f32(20*f32(.001)))*err)
                    previous=previous_integrals[wi];unbounded=f32(previous+increment);candidate=min(200.,max(0.,unbounded))
                    candidate_output=f32(proportional+candidate)
                    is_blocked=(candidate_output>200. and candidate>previous) or (candidate_output<0. and candidate<previous)
                    integral=previous if is_blocked else candidate;raw=f32(proportional+integral)
                    duty=(1 if target>0 else -1)*int(min(200.,max(0.,raw)))
                    assert [q[k] for k in ('error','proportional','integral','unsaturated')]==[err,proportional,integral,raw],(generation,index,wheel)
                    assert q['requested_duty']==duty and q['pi_reason']==0
                    flags=1|(int(is_blocked)<<1)|(int(candidate!=unbounded)<<2)|((1 if raw<=0 else 2 if raw>=200 else 0)<<8)
                    assert q['pi_flags']==flags
                    previous_integrals[wi]=integral
                    if is_blocked:blocked+=1;blocked_steps+=1
                    else:accepted+=1;accepted_steps+=1
                else:
                    assert all(q[k]==0 for k in ('error','proportional','integral','unsaturated','requested_duty','logical_duty','electrical_duty'))
                    assert q['pi_flags']==int(active) and q['pi_reason']==(4 if active else 6 if running else 5)
        assert rs[-1]['tick_ms']==h['end_ms'] and sum(r['state']==0 for r in rs)==26
        assert max(r[w]['age_ms'] for r in rs for w in ('right_a','left_b'))==max_age
        for wi,target in enumerate(targets):
            wheel=('right_a','left_b')[wi];plateau=next(r[wheel] for r in reversed(rs) if r['state']==2)
            assert plateau['logical_duty']==(198 if target>0 else -198 if target<0 else 0)
            assert plateau['integral']==(78.00000762939453 if target else 0.)
        # All running frozen observations independently checked against the model's
        # corresponding cycle, not merely compared to their original decoded JSON.
        for (d,label),s in snapshots.items():
            if d!=directory or label in ('before','armed'):continue
            assert s['duration_ms']==duration and s['target_magnitude']==30 and s['command']==code
            assert s['run_start_ms']==h['start_ms'] and s['run_deadline_ms']==h['run_deadline_ms']
            if s['state']!=2:
                off(s);assert s['run_end_ms']==h['termination_ms'] and s['run_reason']==reason
                continue
            assert s['acknowledged']==request and s['run_sequence']==seq and s['active_mask']==(int(tr!=0)|int(tl!=0)<<1)
            step=(s['tick_ms']-h['start_ms'])//20
            assert step>=13
            for wi,wheel in enumerate(('right_a','left_b')):
                q=s[wheel];pi=q['pi'];target=targets[wi]
                assert q['target']==target and q['logical_duty']==(198 if target>0 else -198 if target<0 else 0)
                if target:
                    assert pi['enabled']==1 and pi['permitted_direction']==(1 if target>0 else -1) and pi['target_rpm']==target and pi['measured_rpm']==0
                    assert pi['error_rpm']==30 and pi['p_permille']==120 and pi['integral_permille']==78.00000762939453 and pi['unsaturated_permille']==198.
                    assert pi['elapsed_ms']==20 and pi['integration_blocked']==1 and pi['integral_limited']==0 and pi['saturation']==0 and pi['reason']==0
                    assert pi['target_valid']==pi['feedback_usable']==1
                else:assert pi['enabled']==pi['integral_permille']==pi['signed_duty_permille']==0
        rows.append({'command':command,'generation':generation,'run_sequence':seq,'targets':[tr,tl],
                     'start_ms':h['start_ms'],'termination_ms':h['termination_ms'],'end_ms':h['end_ms'],
                     'requested_ms':duration,'actual_ms':actual,'before_deadline_ms':duration-actual,'termination_reason':reason,
                     'records':len(rs),'tail_ms':500,'max_recorded_age_ms':max_age,'PI_control_cycles':cycles,
                     'accepted_integral_steps':accepted,'blocked_integral_steps':blocked,'dropped':0,'faults':0,'trace_sha256':digest(groups[td]['trace.bin'])})
    assert (all_records,control_cycles,active_updates,accepted_steps,blocked_steps)==(522,333,470,130,340)
    active_dir='m72_logic_BOTH_FORWARD_03zpc3v6'
    active=[snapshot(active_dir,k) for k in ('observe_01','active_stop_after','observe_02')]
    assert [s['tick_ms'] for s in active]==[862537,863353,864125]
    assert [s['state'] for s in active]==[2,0,0]
    assert [s['acknowledged'] for s in active]==[3598]*3
    assert rows[-1]['start_ms']==862230 and rows[-1]['termination_ms']==863015 and rows[-1]['end_ms']==863515
    assert one('m72_logic_capture_rjvhn0sg')['tick_ms']==877161
    final=[one(d) for d in ('m72_logic_stop_a8gfoujd','m72_logic_capture_045hbvdm','m72_logic_capture_ncb6urt_')]
    assert [s['tick_ms'] for s in final]==[1068041,1068899,1071818]
    for s in final:
        off(s);assert s['run_sequence']==s['last_sequence']==14 and s['acknowledged']==3598 and s['run_reason']==s['reason']==3
    a,b=final[1:]
    assert b['tick_ms']-a['tick_ms']==2919
    for wheel in ('right_a','left_b'):
        ra,rb=a[wheel]['raw'],b[wheel]['raw']
        assert rb['samples']-ra['samples']==292 and rb['tick_ms']-ra['tick_ms']==2920
    stop_writes=[(o[1],o[2]) for o in ops_by_dir['m72_logic_stop_a8gfoujd'] if o[0]=='write' and o[1]!=SYMBOLS['g_m72_snapshot_request']]
    assert stop_writes==[(SYMBOLS['g_m72_input'],1)] # Level STOP leaves prior request ACK unchanged.
    if artifacts:
        for name,(elf_sha,bin_sha) in ARTIFACTS.items():
            prefix=ROOT/'firmware/stm32_controller'/name/('STM32_GPIO_Register_'+name)
            elf=prefix.with_suffix('.elf');binary=prefix.with_suffix('.bin')
            assert digest(elf.read_bytes())==elf_sha and digest(binary.read_bytes())==bin_sha
            inspected=codec.inspect('logic' if name.endswith('Logic_Bench') else 'powered',elf)
            assert inspected['symbols']==SYMBOLS
            with tempfile.TemporaryDirectory(prefix='m72ca_offline_') as temp:
                out=Path(temp)/'loadable.bin'
                subprocess.run([codec.transport.transport.find_tool('arm-none-eabi-objcopy'),'-O','binary',str(elf),str(out)],check=True)
                assert out.read_bytes()==binary.read_bytes()
    return {'classification':'M7.2C-A — VM-OFF Hardware PASS','scope':'User-operated physical STM32 execution and zero-feedback logical PI, VM disconnected; not powered PI or full M7.2 Hardware PASS',
            'source_directories':27,'standalone_flash_logs':1,'original_files':722,'original_bytes':2311179,
            'frozen_snapshots':36,'coherent_snapshot_IDs':list(range(1,37)),
            'trace_acquisitions':13,'unique_trials':7,'duplicate_previous_trace_acquisitions':6,
            'unique_records':all_records,'all_trace_acquisition_records_including_duplicates':978,
            'PI_control_cycles':control_cycles,'active_wheel_PI_updates':active_updates,'accepted_integral_steps':accepted_steps,'blocked_integral_steps':blocked_steps,
            'CLI_RAM_reads':reads,'CLI_RAM_writes':writes,'CLI_probe_voltage_reports':dict(probe_voltages),'host_CLI_seconds_range':[min(latencies),max(latencies)],
            'trace_duplicate_groups':[{'sha256':k,'acquisitions':v} for k,v in sorted(trace_copies.items())],
            'trials':rows,'snapshot_summary':[{'id':s['snapshot_id'],'seq':s['publish_seq'],'tick_ms':s['tick_ms'],'state':s['state'],'ack':s['acknowledged'],'run_sequence':s['run_sequence'],'raw_samples':s['right_a']['raw']['samples']} for s in ordered],
            'STOP_reason_enum':e['MR_STOP'],'deadline_reason_enum':e['MR_DEADLINE'],'STOP_command_enum':e['MC_STOP'],'DISABLE_command_enum':e['MC_DISABLE'],
            'active_STOP_ack':3598,'active_STOP_request_sequence':14,'active_STOP_mechanism':'mailbox.stop=1, no new request or sequence; prior BOTH_FORWARD ACK retained',
            'final_capture_delta_ms':2919,'final_raw_sample_delta':292,'final_raw_timestamp_delta_ms':2920,
            'artifact_sha256':{k:{'elf':v[0],'bin':v[1]} for k,v in ARTIFACTS.items()},
            'missing_files':[],'inconsistent_values':[],
            'limitations':['Operator reports VM physically disconnected and static GPIO acceptable; exact static readings/waveforms absent',
                           'All feedback/counts stationary zero; not moving encoder dynamics or unequal physical load tracking',
                           'Recorded compare/applied and STBY commanded state are not waveform/current/physical feedback',
                           'Active logical STOP confirmed; no mechanical STOP behavior or measured processing latency',
                           'No physical fault injection,independent RPM accuracy,ground motion,tuned gains or powered PI test',
                           'HOTPLUG execution between accesses does not prove zero transient interruption',
                           'Complete source/LM2596 dynamic current,sag,thermal and simultaneous capability remain unverified'],
            'next_stage':'M7.2C-B Powered Single Motor PI Testing, separate physical source/safety review,30RPM/100ms initial single wheel,Kp4/Ki10,cap200; simultaneous trials not authorized'}

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--originals',action='store_true');ap.add_argument('--artifacts',action='store_true');ap.add_argument('--write-report',action='store_true');ap.add_argument('--preservation',action='store_true',help='Verify task-entry source/tests/metadata/historical evidence and build files unchanged');args=ap.parse_args()
    result=audit(args.originals,args.artifacts)
    target=HERE/'audit.json'
    if args.write_report:target.write_text(json.dumps(result,indent=2)+'\n')
    else:assert json.loads(target.read_text())==result,'Derived audit report differs; inspect discrepancy, do not silently replace'
    if args.preservation:
        saved=json.loads((HERE/'preservation.json').read_text())
        assert len(saved['preserved_entry_files'])==saved['preserved_file_count']
        for item in saved['preserved_entry_files']:
            assert digest((ROOT/item['path']).read_bytes())==item['sha256'],item['path']
        print('PASS task-entry preservation:',saved['preserved_file_count'],'files, including',saved['preserved_firmware_build_artifact_count'],'firmware build files; no rebuild')
    print('PASS offline M7.2C-A:722 originals/27 directories+flash log;36 coherent frames;13 trace acquisitions/7 unique trials/522 records;470 PI updates(130 accepted/340 blocked);Final STOP/Stationary PASS')
    print('No probe/hardware calls. VM-OFF Hardware PASS scope only; no powered PI/latency/waveform claim.')
if __name__=='__main__':main()
