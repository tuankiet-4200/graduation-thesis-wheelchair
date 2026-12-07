#!/usr/bin/env python3
"""Offline integrity, numeric snapshot and CPR arithmetic audit; NEVER hardware PASS.

No transport/probe, subprocess or firmware imports. Angles, chassis layout,
physical movement and stationarity remain separately supplied human observations.
"""
import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import struct

HERE = Path(__file__).resolve().parent
SHA = {'off':'4885306f13098297d79699985fc413bb0d34a78124a2c759a7f0488ccaa097c6',
       'powered':'cde963a9d78edfc757f72179d27fa43a39380f3bc97c5fded7ca83aa17439892'}
FMT = '<9I2i3I' + 'Iiq6I'*2 + '4I2Ii11I'
FIELDS = ('version profile_id allow_vm state reason acknowledged last_sequence enabled running '
          'requested_a requested_b compare_a compare_b tick_ms').split()
FIELDS += [f'{c}_{f}' for c in ('a','b') for f in 'raw delta position samples tick_ms gap_ms valid error faults'.split()]
FIELDS += ('faults motor_faults snapshot_id publish_seq active_motor requested_motor requested_direction '
           'requested_duty duration_ms run_start_ms run_end_ms run_deadline_ms enable_deadline_ms '
           'run_started run_ended run_sequence termination_reason command_result').split()
MOTIONS = {'A_FORWARD':(4,1,1),'A_REVERSE':(5,1,-1),'B_FORWARD':(6,2,1),'B_REVERSE':(7,2,-1)}
SYMBOLS = {'g_m71_input':0x200001d8,'g_m71_status':0x20000108,
           'g_m71_snapshot':0x20000038,'g_m71_snapshot_request':0x20000030}


def payload(item):
    return bytes.fromhex(item['data']) if item['encoding'] == 'hex' else item['data'].encode('utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--originals',action='store_true',help='Require byte-for-byte match to all available originals')
    args = parser.parse_args()
    raw = (HERE/'archive.json').read_bytes()
    archive = json.loads(raw); manifest = json.loads((HERE/'manifest.json').read_bytes())
    assert hashlib.sha256(raw).hexdigest() == manifest['archive_sha256']
    assert archive['tested_elf_sha256'] == SHA and archive['missing_requested_evidence'] == []
    for name in ('observations','verification'):
        assert hashlib.sha256((HERE/(name+'.json')).read_bytes()).hexdigest() == manifest[name+'_sha256']
    observations = json.loads((HERE/'observations.json').read_bytes())
    verification = json.loads((HERE/'verification.json').read_bytes())
    assert len(verification['host_suites']) == 26 and len(verification['build_results']) == 15
    assert all(r['exit_code'] == 0 for suite in verification['host_suites'].values() for r in suite.values())
    assert all(r['matches_correct_clean_baseline'] for r in verification['build_results'].values())
    assert verification['build_exit_code'] == verification['compiler_errors'] == verification['compiler_warnings'] == 0
    entries = {}
    for index,run in enumerate(archive['runs']):
        for name,item in run['files'].items():
            entries[f'runs/{index}/files/{name}'] = (str(Path(run['source_directory'])/name),item)
    for index,item in enumerate(archive['flash_logs']):
        entries[f'flash_logs/{index}'] = (item['source_path'],item)
    assert len(archive['runs']) == 34 and len(archive['flash_logs']) == 4
    assert len(entries) == len(manifest['original_files']) == 862
    assert len({e['archive_location'] for e in manifest['original_files']}) == 862
    for entry in manifest['original_files']:
        source,item = entries[entry['archive_location']];data = payload(item)
        assert source == entry['source_path'] and len(data) == entry['size_bytes']
        assert hashlib.sha256(data).hexdigest() == item['sha256'] == entry['sha256']
        if args.originals:
            assert Path(source).read_bytes() == data,source

    captures,records_by_run,stationary_flags = {},{},{}
    uploads = writes = 0;latencies=[]
    for run in archive['runs']:
        files = run['files'];name = Path(run['source_directory']).name
        vm = 0 if run['profile'] == 'off' else 1
        info = json.loads(payload(files['elf_info.json']))
        assert info['elf_sha256'] == SHA[run['profile']]
        assert (info['profile_id'],info['profile_vm']) == (vm+1,vm)
        assert info['symbols'] == SYMBOLS
        records=[];logs=[n for n in sorted(files) if n.startswith('cli_')]
        for filename in logs:
            log=payload(files[filename]).decode('utf-8');cmd=json.loads(log.splitlines()[0])
            assert 'mode=HOTPLUG' in cmd and 'Error:' not in log
            if '-u' in cmd:
                at=cmd.index('-u');address,length=int(cmd[at+1],0),int(cmd[at+2],0)
                data=payload(files[Path(cmd[at+3]).name])
                assert len(data)==length and 'Data read successfully' in log
                records.append(('read',address,data));uploads+=1
            else:
                at=cmd.index('-w32');address,value=int(cmd[at+1],0),int(cmd[at+2],0)
                assert address in (*range(SYMBOLS['g_m71_input'],SYMBOLS['g_m71_input']+20,4),SYMBOLS['g_m71_snapshot_request'])
                assert '32-bit data download complete' in log
                records.append(('write',address,value));writes+=1
        timing=[json.loads(line) for line in payload(files['transaction_latency.jsonl']).decode('utf-8').splitlines()]
        assert [t['call'] for t in timing]==list(range(1,len(logs)+1))
        for t in timing:
            assert math.isfinite(t['elapsed_seconds']) and t['elapsed_seconds']>=0
            latencies.append(t['elapsed_seconds'])
        records_by_run[name]=records
        reports={}
        for filename in sorted(files):
            if not filename.endswith('.json') or filename=='elf_info.json':continue
            report=json.loads(payload(files[filename]));data=payload(files[filename[:-5]+'.bin'])
            s=dict(zip(FIELDS,struct.unpack(FMT,data)))
            assert report['status']==s and report['elf_sha256']==info['elf_sha256']
            assert (s['version'],s['profile_id'],s['allow_vm'])==(0x70101,vm+1,vm)
            assert isinstance(report['human_stationary_confirmed'],bool)
            assert all(s[k]==0 for k in ('faults','motor_faults','a_error','b_error','a_faults','b_faults'))
            assert s['a_valid']==s['b_valid']==1
            for c,width in (('a',32),('b',16)):
                assert s[f'{c}_gap_ms']==10 and s[f'{c}_raw']==s[f'{c}_position']%(1<<width)
            assert s['requested_duty']==200 and 1<=s['duration_ms']<=4000
            assert s['snapshot_id']>0 and s['publish_seq']%2==0
            matches=[i for i,r in enumerate(records) if r==('read',SYMBOLS['g_m71_snapshot'],data)]
            coherent=[]
            for i in matches:
                cap_writes=[r for r in records[:i] if r[:2]==('write',SYMBOLS['g_m71_snapshot_request'])]
                if cap_writes and cap_writes[-1][2]==s['snapshot_id'] and i+1<len(records) and records[i+1]==('read',SYMBOLS['g_m71_snapshot']+148,struct.pack('<I',s['publish_seq'])):
                    coherent.append(i)
            assert coherent,(name,filename)
            if s['state']==0:
                assert all(s[k]==0 for k in ('enabled','running','active_motor','compare_a','compare_b'))
            elif s['state']==1:
                assert s['enabled']==1 and all(s[k]==0 for k in ('running','active_motor','compare_a','compare_b'))
            else:
                assert s['state']==2 and s['enabled']==s['running']==s['run_started']==1 and s['run_ended']==0
                assert s['active_motor']==s['requested_motor'] and s['active_motor'] in (1,2)
                assert (s['compare_a'],s['compare_b'])==((160,0) if s['active_motor']==1 else (0,160))
                assert (s['tick_ms']-s['run_start_ms'])&0xffffffff < s['duration_ms']
            if report['human_stationary_confirmed']:
                assert s['state']==0  # A human attestation, not independent physical feedback.
            if s['run_started']:
                assert s['run_deadline_ms']==(s['run_start_ms']+s['duration_ms'])&0xffffffff
                assert s['duration_ms'] <= (s['enable_deadline_ms']-s['run_start_ms'])&0xffffffff <= 5000 or s['state']==1
                if s['run_ended']:
                    elapsed=(s['run_end_ms']-s['run_start_ms'])&0xffffffff
                    assert 0<elapsed<=s['duration_ms'] and s['termination_reason'] in (2,3)
            reports[report['label']]=s;captures[name,report['label']]=s
            stationary_flags[name,report['label']]=report['human_stationary_confirmed']
        if 'before' in reports:
            before,armed,after=reports['before'],reports['armed'],reports['after_submit']
            command=next(k for k in MOTIONS if '_'+k+'_' in name);code,motor,direction=MOTIONS[command]
            seq=after['last_sequence'];assert seq==before['last_sequence']+2==armed['last_sequence']+1
            assert armed['acknowledged']==((seq-1)<<8)|1
            assert (after['acknowledged'],after['run_sequence'],after['requested_motor'],after['requested_direction'])==(seq<<8|code,seq,motor,direction)
            base=SYMBOLS['g_m71_input'];word=seq<<8|code
            for r in [('write',base+16,0),('write',base+8,after['duration_ms']),('write',base+12,200),
                      ('write',base+16,word),('write',base+4,((seq-1)<<8)|1),('write',base+4,word)]:assert r in records
        if 'boot' in reports:
            assert ('read',SYMBOLS['g_m71_input'],struct.pack('<5I',1,0,100,200,0)) in records
    assert len(captures)==60 and uploads==258 and writes==154 and len(latencies)==412
    for vm,mode,last_id in ((0,'off',11),(1,'powered',49)):
        group=sorted((s for (n,_),s in captures.items() if n.startswith('m71_'+mode+'_')),key=lambda s:s['snapshot_id'])
        assert [s['snapshot_id'] for s in group]==list(range(1,last_id+1))
        assert [s['publish_seq'] for s in group]==list(range(2,last_id*2+1,2))
        for before,after in zip(group,group[1:]):
            assert after['last_sequence']>=before['last_sequence']
            for c in ('a','b'):
                assert after[c+'_tick_ms']-before[c+'_tick_ms']==10*(after[c+'_samples']-before[c+'_samples'])
        if vm==0:assert all(s['a_position']==s['b_position']==0 for s in group)

    def cap(name,label='capture'):return captures[name,label]
    # Expiry and actual active STOP are distinct; elapsed is total run time, not STOP latency.
    for name,requested,elapsed,termination in [('m71_off_capture_9agmcwjk',1000,1000,3),
        ('m71_off_stop_2hxywc3d',3000,520,2),('m71_powered_stop_h3ikgu7e',1000,478,2)]:
        s=cap(name,'stop_after' if '_stop_' in name else 'capture')
        assert s['duration_ms']==requested and s['run_end_ms']-s['run_start_ms']==elapsed
        assert s['run_ended']==1 and s['termination_reason']==termination
    for name in ['m71_off_A_FORWARD_ufmq8itn','m71_powered_A_FORWARD_s1wve4zp']:
        s=cap(name,'after_submit');assert s['state']==2 and s['run_ended']==0
    assert cap('m71_powered_A_FORWARD_s1wve4zp','before')['a_position']==88
    assert cap('m71_powered_capture_cftnohh2')['a_position']==550
    assert cap('m71_powered_stop_h3ikgu7e','stop_after')['b_position']==121
    assert cap('m71_powered_capture_sfajibh3')['a_position']==87
    assert cap('m71_powered_A_FORWARD_2lo4wubr','after_submit')['a_position']==88
    assert cap('m71_powered_B_FORWARD_g4v3m5vb','before')['a_position']==88
    assert cap('m71_powered_capture_b_edtmwc')['b_position']==121
    for name,label,ident,samples,tick in [('m71_powered_stop_i5zra202','stop_after',48,324569,3245690),
                                        ('m71_powered_capture_h9iscbm7','capture',49,324812,3248120)]:
        s=cap(name,label)
        assert s['snapshot_id']==ident and s['state']==0 and s['reason']==2 and s['termination_reason']==3
        assert (s['a_position'],s['b_position'],s['a_delta'],s['b_delta'])==(3623,3210,0,0)
        assert s['a_samples']==s['b_samples']==samples and s['a_tick_ms']==s['b_tick_ms']==tick
    run_index={Path(r['source_directory']).name:r for r in archive['runs']}
    final_report=json.loads(payload(run_index['m71_powered_capture_h9iscbm7']['files']['capture.json']))
    assert final_report['human_stationary_confirmed'] is True
    assert len(observations['trials'])==8
    primary=[]
    for t in observations['trials']:
        before,after=cap(t['run_directory'],'before'),cap(t['final_directory'])
        assert stationary_flags[t['run_directory'],'before'] and stationary_flags[t['final_directory'],'capture']
        c='a' if t['trial_id'].startswith('A_') else 'b';delta=after[c+'_position']-before[c+'_position']
        assert (before[c+'_position'],after[c+'_position'])==(t['user_reported_position_before'],t['user_reported_position_after'])
        assert after['duration_ms']==t['duration_ms'] and after['run_end_ms']-after['run_start_ms']==t['duration_ms']
        assert after['termination_reason']==3 and after['run_ended']==1
        lo,hi=t['observed_angle_min_deg'],t['observed_angle_max_deg'];assert 0<lo<=hi
        mid=Fraction(abs(delta)*360,1)/Fraction(lo+hi,2)
        assert Fraction(t['calculated_cpr_fraction'])==mid
        assert list(map(Fraction,t['calculated_cpr_interval_fractions']))==[Fraction(abs(delta)*360,hi),Fraction(abs(delta)*360,lo)]
        if t['parameter_selection_status']=='primary_4000ms_nominal_corroboration':primary.append(t['trial_id'])
    assert set(primary)=={'A_FORWARD_4000','A_REVERSE_4000','B_FORWARD_4000','B_REVERSE_4000'}
    correction=observations['correction_history'][0]
    assert (correction['initial_angle_deg'],correction['corrected_angle_deg'])==(1035,990)
    assert Fraction(correction['initial_calculated_cpr_fraction'])==Fraction(3906*360,1035)
    assert observations['nominal_parameters']['motor_a_cpr']==observations['nominal_parameters']['motor_b_cpr']==1400
    m=observations['chassis_mapping'];assert (m['motor_a_side'],m['motor_b_side'])==('RIGHT','LEFT')
    assert (m['motor_a_command_sign'],m['motor_b_command_sign'],m['encoder_a_measurement_sign'],m['encoder_b_measurement_sign'])==(-1,1,-1,1)
    assert m['ground_vehicle_motion_validated'] is False
    successes=failures=0
    for flash in archive['flash_logs']:
        log=payload(flash).decode('utf-8')
        assert 'M7_Encoder_Calibration_' in log
        if 'Download verified successfully' in log:
            assert 'Software reset is performed' in log;successes+=1
        else:
            assert 'Error: failed to erase memory' in log;failures+=1
    assert successes==failures==2
    print('OFFLINE VERIFIED: 34 directories +4 flash logs,862 original files;60 coherent frozen snapshots;258 uploads/154 RAM writes.')
    print('ACK/parameters,1000ms expiry,520/478ms active-run STOP totals, final stable counts and8 CPR calculations agree; flash2 verified/2 failed erase retained.')
    print(f'Host CLI elapsed {min(latencies)*1000:.2f}..{max(latencies)*1000:.2f}ms is NOT STOP processing latency.')
    print('NOT automatic hardware PASS or precision calibration: physical observations, angles and chassis mapping remain human-supplied;1400 remains provisional nominal.')


if __name__=='__main__':main()
