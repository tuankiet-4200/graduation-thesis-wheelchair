#!/usr/bin/env python3
"""Offline E-A verification and reproducible metrics/CSV. No device or build calls.
Default:read/check stored derived outputs. --write-derived:write only owned JSON/CSV.
--local:also hash all original local acquisitions,artifacts and duplicate traces.
"""
from pathlib import Path
import argparse,csv,hashlib,io,json,math,sys
D=Path(__file__).resolve().parent;R=D.parents[3]
sys.path.insert(0,str(R/'tools'))
import m73_motion as decoder
WHEELS=('right_a','left_b')
GLOBAL=['tick_ms','state','reason','pending_result','permit_flags','request_word','run_generation','control_dt_ms','sample_gap_ms','step_gap_ms','step_cycles','motion_cycles','pi_cycles','faults','center_signed_m','heading_rad','relative_heading_rad','crossing_heading_rad','final_heading_rad','overshoot_rad','turn_crossed','stationary_ms']
WHEEL_FIELDS={'target_rpm':'target_rpm','measured_rpm':'measured_rpm','p_permille':'p_permille','integral_permille':'i_permille','logical_duty':'logical_duty_permille','electrical_duty':'electrical_duty_permille','compare':'compare_counts','raw_count':'raw_timer_count','raw_position':'raw_position_counts','normalized_position':'normalized_position_counts','sample_count':'sample_count','age_ms':'feedback_age_ms','flags':'flags','error':'error','contribution_m':'contribution_m'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())
def require(value,message):
    if not value:raise ValueError(message)
def check_identity(d):require((d['version'],d['profile_id'],d['allow_vm'])==(0x70301,1,0),'Wrong ABI/profile/VM')
def off(r):
    require(not r['permit_flags']&13,'Off state retains permit/driver/STBY')
    for key in WHEELS:
        w=r[key];require(all(w[f]==0 for f in ('target_rpm','p_permille','integral_permille','logical_duty','electrical_duty','compare'))and not w['flags']&16,'PI/output not cleared')
def stationary(r):
    require(r['faults']==0 and r['center_signed_m']==r['heading_rad']==0,'Fault/nonzero odometry')
    for key in WHEELS:
        w=r[key];require(all(w[f]==0 for f in ('measured_rpm','raw_count','raw_position','normalized_position','error','contribution_m')),'Nonstationary feedback/error')
        require(w['flags']&15==15 and w['age_ms']<=20,'Invalid/stale feedback')
def derive(sources):
    for r in sources['source_code']:require(sha(R/r['path'])==r['sha256'],'Changed decoder/formula source')
    frames={}
    for r in sources['canonical_snapshots']:
        raw=(D/r['raw']).read_bytes();require(hashlib.sha256(raw).hexdigest()==r['sha256'],'Snapshot bytes changed')
        s=decoder.decode(raw);check_identity(s);require(s['snapshot_id']==r['snapshot_id'],'Wrong snapshot ID')
        require(s['publish_seq']==2*s['snapshot_id']and s['init_state']==1,'Unpublished/torn/uninitialized snapshot')
        require(s['geometry']['track_m']==.172 and s['geometry']['kind']==1 and s['geometry']['revision']==1,'Wrong logic geometry')
        require(s['geometry_valid']==1 and s['powered_geometry_allowed']==0,'Geometry permission mismatch')
        stationary(s['record']);require(not s['record']['permit_flags']&8 and all(s['record'][k]['compare']==0 for k in WHEELS),'VM-OFF violation')
        frames[r['label']]=s
    require(len(frames)==29,'Essential snapshot set changed')
    for name in ('boot','stationary_1','stationary_2'):
        s=frames[name];require(s['record']['state']==0 and s['pi_enable_count_a']==s['pi_enable_count_b']==0,'Unsafe initial state');off(s['record'])
    rows=[];trial_metrics=[];canonical_hashes=set();trace_hash_by_gen={}
    for trial in sources['trials']:
        gen=trial['generation'];command=trial['command'];raw=(D/trial['raw']).read_bytes();data=decoder.decode_trace(raw);h=data['header'];records=data['records'];original=load(D/trial['decoded'])
        require(original['header']==h and original['records']==records,'Decoded JSON differs from canonical raw')
        require(original['elf_sha256']==sources['firmware']['ELF_sha256'],'Trace ELF identity mismatch');check_identity(h)
        require(h['generation']==h['run_generation']==gen and h['count']==trial['expected_records']==len(records),'Wrong trace identity/count')
        require(h['duration_ms']==trial['requested_ms']and h['termination_ms']-h['start_ms']==trial['expected_active_ms'],'Duration mismatch')
        require(h['complete']==1 and h['dropped']==h['faults']==0 and h['reason']==3 and h['stop_state']==6 and h['final_state']==0,'Trace termination/recording failure')
        require(h['geometry']['track_m']==.172 and h['geometry']['kind']==1 and h['geometry_valid']==1 and h['powered_geometry_allowed']==0,'Trace geometry mismatch')
        digest=hashlib.sha256(raw).hexdigest();canonical_hashes.add(digest);trace_hash_by_gen[gen]=digest
        active=[];updates=[];post=[];last_tick=None
        for index,r in enumerate(records):
            require(r['trace_generation']==r['run_generation']==gen and r['request_word']==h['request_word'],'Mixed run/generation')
            require(last_tick is None or r['tick_ms']>=last_tick,'Nonchronological trace');last_tick=r['tick_ms']
            stationary(r);require(not r['permit_flags']&8,'STBY commanded high in VM0')
            require(r['turn_crossed']==0 and r['reason']!=4 and r['pending_result']in(0,3),'False turn completion')
            require(all(r[f]==0 for f in ('relative_heading_rad','crossing_heading_rad','final_heading_rad')),'Unexpected heading')
            for k in WHEELS:
                w=r[k];require(w['compare']==0 and abs(w['logical_duty'])<=200,'PWM compare/cap violation')
            require(r['right_a']['electrical_duty']==-r['right_a']['logical_duty']and r['left_b']['electrical_duty']==r['left_b']['logical_duty'],'Electrical mapping changed')
            if r['permit_flags']&1:
                active.append(r);require(r['state']==gen+1 and [r[k]['target_rpm']for k in WHEELS]==trial['expected_targets_rpm'],'Wrong active target/state')
                require(all(r[k]['flags']&16 for k in WHEELS),'Active PI disabled')
                if r['control_dt_ms']:
                    updates.append(r);require(r['control_dt_ms']==20 and all(r[k]['p_permille']==120 for k in WHEELS),'PI cadence/P mismatch')
                    require(all(r[k]['logical_duty']*target>0 for k,target in zip(WHEELS,trial['expected_targets_rpm'])),'Wrong duty sign')
            if r['tick_ms']>=h['termination_ms']:off(r);post.append(r)
            row={'generation':gen,'command':command,'record_index':index,'elapsed_ms':r['tick_ms']-h['start_ms'],**{f:r[f]for f in GLOBAL}}
            row.update({f+'_us':r[f+'_cycles']/16 for f in ('step','motion','pi')})
            for key,prefix in zip(WHEELS,('right_a','left_b')):
                row.update({prefix+'_'+column:r[key][field]for field,column in WHEEL_FIELDS.items()})
            rows.append(row)
        require(active and updates and post,'Missing active/update/termination records')
        require(records[-1]['state']==0 and records[-1]['reason']==3,'Final trace not disabled/STOPPED')
        peak_logical=[max((r[k]['logical_duty']for r in active),key=abs)for k in WHEELS]
        peak_electrical=[max((r[k]['electrical_duty']for r in active),key=abs)for k in WHEELS]
        require(peak_logical==trial['expected_peak_logical_permille']and peak_electrical==trial['expected_peak_electrical_permille'],'Peak mapping mismatch')
        peak_i=[max(r[k]['integral_permille']for r in active)for k in WHEELS];require(all(math.isclose(v,78,abs_tol=1e-4)for v in peak_i),'PI integral differs')
        for k in WHEELS:require(all(b[k]['integral_permille']>=a[k]['integral_permille']for a,b in zip(active,active[1:])),'Active integrator decreased')
        selected={role:frames[label]for role,label in trial['snapshots'].items()}
        for role,s in selected.items():
            enable=gen-1 if role in ('before','armed')else gen
            require(s['pi_enable_count_a']==s['pi_enable_count_b']==enable,'PI lifecycle not once per run')
            if role not in ('active',):off(s['record'])
        require(selected['armed']['record']['state']==1 and selected['active']['record']['state']==gen+1,'ARM/active not observed')
        require(selected['active_stop']['record']['state']==selected['final']['record']['state']==0,'STOP/final not disabled')
        for role in ('active','active_stop','final','ack'):require(selected[role]['trace_generation']==gen,'Wrong snapshot generation')
        ack=selected['ack'];require(ack['trace_complete']==1 and ack['trace_dropped']==0 and ack['trace_acknowledged']==gen and ack['trace_ready']==1,'ACK workflow invalid')
        require(selected['before']['trace_acknowledged']==gen-1,'Previous trace not ACKed before run')
        if command.startswith('TURN'):
            require(sorted({r['overshoot_rad']for r in records})==[-math.pi/2,0],'Interrupted-turn shortfall mismatch')
        trial_metrics.append({'generation':gen,'command':command,'requested_ms':h['duration_ms'],'recorded_active_ms':h['termination_ms']-h['start_ms'],'record_count':len(records),'active_records':len(active),'PI_update_records':len(updates),'post_termination_ms':h['end_ms']-h['termination_ms'],'terminal_reason':h['reason'],'final_state':h['final_state'],'peak_logical_permille':peak_logical,'peak_electrical_permille':peak_electrical,'peak_integral_permille':peak_i,'recorded_control_dt_ms':sorted({r['control_dt_ms']for r in updates}),'overshoot_rad_range':[min(r['overshoot_rad']for r in records),max(r['overshoot_rad']for r in records)],'checks':'PASS stationary-feedback logic/output inhibition/STOP/trace/PI lifecycle'})
    require(len(rows)==333 and len(canonical_hashes)==4,'Unique trace/record total differs')
    for copy in sources['trace_copies']:require(copy['sha256']==trace_hash_by_gen[copy['generation']],'A duplicate trace differs')
    a,b=frames['final_33'],frames['final_34']
    for s,tick,seq,samples,age,dwell in [(a,966210,66,96621,0,109260),(b,969153,68,96915,3,112200)]:
        r=s['record'];off(r);require(r['tick_ms']==tick and s['publish_seq']==seq and r['state']==0 and r['stationary_ms']==dwell,'Final snapshot mismatch')
        require(s['trace_generation']==s['trace_acknowledged']==4 and s['trace_ready']==1 and s['pi_enable_count_a']==s['pi_enable_count_b']==4,'Final ACK/lifecycle mismatch')
        require(all(r[k]['sample_count']==samples and r[k]['age_ms']==age for k in WHEELS),'Final sample timing mismatch')
    timing={}
    for key,expected in [('step_cycles_max',27531),('motion_cycles_max',5454),('pi_cycles_max',766),('publish_cycles_max',16096)]:
        value=max(s[key]for s in frames.values());require(value==expected,'Observed cumulative max differs');timing[key]={'cycles':value,'converted_us_at_configured_16MHz':value/16}
    idle=[frames[n]['step_cycles_max']for n in ('boot','stationary_1','stationary_2')];require(idle==[10965,10966,10966],'Initial idle maxima differ')
    stages=[frames[t['snapshots']['final']]['step_cycles_max']for t in sources['trials']];require(stages==[19706,19706,27531,27531],'Cumulative stage maxima differ')
    metrics={'classification':sources['classification'],'unique_trials':4,'unique_trace_records':333,'essential_snapshots':29,'trials':trial_metrics,'initial_idle_step_max_cycles':idle,'cumulative_step_max_at_trial_final':stages,'cumulative_observed_timing':timing,'timing_scope':'Cumulative observed per-scope maxima since boot;step excludes publication,motion/PI are nested;do not sum or claim WCET/utilization/peak stack. Converted time assumes configured16MHz.','final_stationary':{'snapshot_ids':[33,34],'tick_ms':[a['record']['tick_ms'],b['record']['tick_ms']],'publish_sequences':[66,68],'sample_count_per_wheel':[96621,96915],'feedback_age_ms':[0,3],'stationary_ms':[109260,112200],'tick_difference_ms':b['record']['tick_ms']-a['record']['tick_ms'],'sample_increment_each':b['record']['right_a']['sample_count']-a['record']['right_a']['sample_count'],'stationary_increment_ms':b['record']['stationary_ms']-a['record']['stationary_ms'],'final_PI_enable_A_B':[4,4],'trace_generation_and_ACK':4},'turn_interpretation':'overshoot_rad=turn_sign*relative_heading_rad-pi/2 at settling completion. Zero progress after STOP gives -pi/2,target shortfall;not measured physical overshoot or rotation. No turn crossed/completed.','electrical_scope':'Zero compare/STBY command in all333 records;no independent PWM/STBY electrical measurements.','discrepancies':['No material mismatch. Boot-only idle maximum10965;subsequent initial stationary snapshots10966.'],'limitations':['stationary feedback only','no actual motor motion or90-degree turn completion','no independent PWM/STBY electrical measurements','cumulative timing is not WCET,CPU utilization or peak stack','Gen9 startup limitation remains','full no-motion/mismatch monitoring absent','Gen12 late count discrepancy/source/loaded tracking remain unresolved','no powered ground motion','production integration pending','M7.3E-B and M7.4 not started']}
    output=io.StringIO(newline='');writer=csv.DictWriter(output,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
    return metrics,output.getvalue()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--write-derived',action='store_true');p.add_argument('--local',action='store_true');args=p.parse_args();sources=load(D/'sources.json')
    metrics,table=derive(sources)
    if args.local:
        A=R/sources['archive'];mf=R/sources['local_closure_manifest'];require(sha(mf)==sources['local_closure_manifest_sha256'],'Local acquisition manifest changed')
        for r in load(mf)['files']:require(sha(A/'acquisitions'/r['path'])==r['sha256'],'Original acquisition changed')
        for kind in ('ELF','BIN'):require(sha(R/sources['firmware'][kind])==sources['firmware'][kind+'_sha256'],'Artifact hash changed')
        for trial in sources['trials']:require((D/trial['raw']).read_bytes()==(A/trial['source_trace']).read_bytes()==(A/trial['source_ack_trace']).read_bytes(),'Original/canonical/ACK trace differs')
        for r in sources['canonical_snapshots']:require((D/r['raw']).read_bytes()==(A/r['source']).read_bytes(),'Original/canonical snapshot differs')
        flash=load(D/'flash_verification.json');require(sha(A/flash['source'])==flash['original_sha256'],'Flash log changed')
    if args.write_derived:
        (D/'verification.json').write_text(json.dumps(metrics,indent=2,ensure_ascii=False,allow_nan=False)+'\n');(D/'timeseries.csv').write_text(table)
    else:
        require(load(D/'verification.json')==metrics,'Derived summary differs');require((D/'timeseries.csv').read_text()==table,'CSV does not reproduce')
        manifest=D/'manifest.json'
        if manifest.is_file():
            for r in load(manifest)['files']:require(sha(D/r['path'])==r['sha256'],'Candidate manifest mismatch')
    require(len(list(csv.DictReader(io.StringIO(table))))==333,'CSV row count mismatch')
    print('PASS offline M7.3E-A:4 unique trials,333 records,29 coherent snapshots,PI lifecycle/mapping/VM0 inhibition/STOP/ACK,final stationary and cumulative timing. No hardware access/build/regression/Git mutation.')
if __name__=='__main__':main()
