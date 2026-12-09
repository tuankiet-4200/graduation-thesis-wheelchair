#!/usr/bin/env python3
"""Read-only M7.3F evidence/metrics verifier. --write-derived only writes owned
JSON and CSV outputs. --local hashes original acquisitions/artifacts as well.
No device commands,firmware builds,regression execution or Git mutation.
"""
from pathlib import Path
import argparse,csv,hashlib,importlib.util,io,json,math,sys
D=Path(__file__).resolve().parent;R=D.parents[3]
sys.path.insert(0,str(R/'tools'))
import m73_motion as decoder
KEYS=('right_a','left_b');TARGETS={'FORWARD':(30,30),'BACKWARD':(-30,-30),'TURN_LEFT':(30,-30),'TURN_RIGHT':(-30,30)}
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(ok,label):
    if not ok:raise ValueError(label)
def near(a,b):return math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-11)
def off(r):
    return not r['permit_flags']&13 and all(not r[k]['flags']&16 and all(r[k][f]==0 for f in ('target_rpm','p_permille','integral_permille','logical_duty','electrical_duty','compare'))for k in KEYS)
def zeros(r,fields):return all(r[k][f]==0 for k in KEYS for f in fields)
def allframes(frames,pred):return all(pred(s)for s in frames)
def checks_pass(checks,count,name):
    need(len(checks)==count,name+' check count');need(all(checks.values()),name+':'+','.join(k for k,v in checks.items()if not v))
def derive(source):
    for f in source['unchanged_firmware_source']:need(sha(R/f['path'])==f['sha256'],'Firmware changed:'+f['path'])
    # Reuse E-A data/verifier,never duplicate or mutate its existing candidate.
    ea=R/source['EA']['directory'];need(sha(ea/'manifest.json')==source['EA']['manifest_sha256']and sha(ea/'verify.py')==source['EA']['verifier_sha256'],'E-A identity changed')
    for f in load(ea/'manifest.json')['files']:need(sha(ea/f['path'])==f['sha256'],'E-A evidence changed')
    spec=importlib.util.spec_from_file_location('m73_ea_offline',ea/'verify.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    ea_metrics,ea_csv=module.derive(load(ea/'sources.json'));need(ea_metrics==load(ea/'verification.json')and ea_csv==(ea/'timeseries.csv').read_text(),'E-A derived output mismatch')
    rows=[{'boot_session':'logic_boot1','trial_id':'L1-G'+r['generation'],'trial_kind':'VM_OFF',**r}for r in csv.DictReader(io.StringIO(ea_csv))]
    snapshots={}
    for item in source['powered_snapshots']:
        raw=(D/item['raw']).read_bytes();need(hashlib.sha256(raw).hexdigest()==item['sha256'],'Snapshot hash mismatch')
        s=decoder.decode(raw);need((s['version'],s['profile_id'],s['allow_vm'])==(0x70301,2,1),'Powered snapshot identity')
        need(s['snapshot_id']==item['snapshot_id']and s['publish_seq']==2*s['snapshot_id'],'Snapshot coherence')
        need(s['geometry']['track_m']==.120 and s['geometry']['kind']==2 and s['geometry']['confirmed']==1 and s['geometry']['measured_mask']==1 and s['geometry']['revision']==2,'Geometry provenance')
        need(s['geometry']['diameter_right_m']==s['geometry']['diameter_left_m']==.043 and s['geometry']['cpr_right']==s['geometry']['cpr_left']==1400,'Nominal scale changed')
        need(s['geometry_valid']==s['powered_geometry_allowed']==1 and s['min_turn_ms']==1896,'Geometry feasibility gate');snapshots[item['label']]=s
    labels=source['selected_labels'];boot=snapshots[labels['recovery_boot']];capture=snapshots[labels['recovery_capture']];pair=[boot,capture]
    recovery={
      'boot_ABI_profile_VM':(boot['version'],boot['profile_id'],boot['allow_vm'])==(0x70301,2,1),
      'capture_ABI_profile_VM':(capture['version'],capture['profile_id'],capture['allow_vm'])==(0x70301,2,1),
      'initialized':allframes(pair,lambda s:s['init_state']==1),
      'physical_geometry_rev2':allframes(pair,lambda s:s['geometry']['track_m']==.120 and s['geometry']['revision']==2),
      'geometry_valid_not_motion':allframes(pair,lambda s:s['geometry_valid']==s['powered_geometry_allowed']==1 and not s['record']['permit_flags']&1),
      'disabled':allframes(pair,lambda s:s['record']['state']==0),
      'faults_zero':allframes(pair,lambda s:s['record']['faults']==0),
      'drive_permit_zero':allframes(pair,lambda s:not s['record']['permit_flags']&1),
      'driver_STBY_commands_zero':allframes(pair,lambda s:not s['record']['permit_flags']&12),
      'CCR_zero':allframes(pair,lambda s:zeros(s['record'],('compare',))),
      'PI_disabled':allframes(pair,lambda s:all(not s['record'][k]['flags']&16 for k in KEYS)),
      'targets_zero':allframes(pair,lambda s:zeros(s['record'],('target_rpm',))),
      'logical_duty_zero':allframes(pair,lambda s:zeros(s['record'],('logical_duty',))),
      'electrical_duty_zero':allframes(pair,lambda s:zeros(s['record'],('electrical_duty',))),
      'P_zero':allframes(pair,lambda s:zeros(s['record'],('p_permille',))),
      'I_zero':allframes(pair,lambda s:zeros(s['record'],('integral_permille',))),
      'RPM_zero':allframes(pair,lambda s:zeros(s['record'],('measured_rpm',))),
      'raw_position_counter_zero':allframes(pair,lambda s:zeros(s['record'],('raw_position','raw_count'))),
      'normalized_position_zero':allframes(pair,lambda s:zeros(s['record'],('normalized_position',))),
      'fresh_valid_sampling_advances':all(capture['record'][k]['sample_count']>boot['record'][k]['sample_count']and capture['record'][k]['flags']==15 and capture['record'][k]['error']==0 and capture['record'][k]['age_ms']<=20 for k in KEYS),
      'recorder_generation_ACK_reset':allframes(pair,lambda s:s['trace_generation']==s['trace_acknowledged']==0),
      'PI_enable_counts_reset':allframes(pair,lambda s:s['pi_enable_count_a']==s['pi_enable_count_b']==0),
      'tick_advances':capture['record']['tick_ms']>boot['record']['tick_ms'],
      'snapshot_ids_sequences':[boot['snapshot_id'],capture['snapshot_id'],boot['publish_seq'],capture['publish_seq']]==[1,2,2,4]}
    checks_pass(recovery,24,'Reset recovery')
    p=source['parameters'];scale=[math.pi*p['diameter_right_m']/p['cpr_right'],math.pi*p['diameter_left_m']/p['cpr_left']];track=p['track_m'];minimum=math.pi*track/8
    trial_metrics=[];hash_to_trial={};all_records=0
    for trial in source['trials']:
        t=decoder.decode_trace((D/trial['raw']).read_bytes());header=t['header'];rs=t['records'];j=load(D/trial['decoded']);e=trial['expected'];uid=trial['id'];gen=trial['generation'];target=TARGETS[trial['command']];sign=[1 if x>0 else-1 for x in target]
        need(j['header']==header and j['records']==rs and j['elf_sha256']==source['firmware']['powered']['ELF_sha256'],uid+' decoded identity')
        need((header['version'],header['profile_id'],header['allow_vm'])==(0x70301,2,1),uid+' ABI')
        need(header['generation']==header['run_generation']==gen and header['count']==len(rs)==e['record_count'],uid+' recorder identity/count')
        need(header['complete']==1 and header['dropped']==0 and header['faults']==e['fault_mask']and header['reason']==e['reason']and header['final_state']==e['final_state'],uid+' terminal outcome')
        need(header['geometry']['track_m']==track and header['geometry']['revision']==2 and header['geometry_valid']==header['powered_geometry_allowed']==1 and header['min_turn_ms']==1896,uid+' trace geometry')
        need(header['duration_ms']==e['requested_ms']and header['termination_ms']-header['start_ms']==e['active_ms'],uid+' deadline interval')
        remaining=header['authorization_deadline_ms']-header['start_ms'];need(1<=header['duration_ms']<=4000 and 0<remaining<=5000 and header['duration_ms']+1000<=remaining,uid+' run/authorization envelope')
        first,last=rs[0],rs[-1];post=[r for r in rs if r['tick_ms']>=header['termination_ms']];term=post[0];active=[r for r in rs if r['permit_flags']&1];updates=[r for r in active if r['control_dt_ms']]
        need(active and updates and post,uid+' missing phases');all_records+=len(rs);hash_to_trial[sha(D/trial['raw'])]=uid
        first_count=[first[k]['normalized_position']for k in KEYS];running=[term[k]['normalized_position']-first_count[i]for i,k in enumerate(KEYS)];coast=[last[k]['normalized_position']-term[k]['normalized_position']for k in KEYS];total=[running[i]+coast[i]for i in range(2)]
        need(running==e['running_normalized_counts'],uid+' running counts')
        last_time=None
        for idx,r in enumerate(rs):
            need(last_time is None or r['tick_ms']>=last_time,uid+' time order');last_time=r['tick_ms']
            need(r['run_generation']==r['trace_generation']==gen and r['request_word']==header['request_word'],uid+' mixed trial')
            need(r['faults']in((0,512)if trial['kind']=='deadline'else(0,)),uid+' unexpected fault')
            need(r['right_a']['normalized_position']==-r['right_a']['raw_position']and r['left_b']['normalized_position']==r['left_b']['raw_position'],uid+' normalize once')
            need(r['right_a']['sample_count']==r['left_b']['sample_count']and r['right_a']['age_ms']==r['left_b']['age_ms'],uid+' unpaired feedback')
            delta=[r[k]['normalized_position']-first_count[i]for i,k in enumerate(KEYS)]
            calc_center=first['center_signed_m']+(delta[0]*scale[0]+delta[1]*scale[1])/2
            calc_heading=first['heading_rad']+(delta[0]*scale[0]-delta[1]*scale[1])/track
            need(near(r['center_signed_m'],calc_center)and near(r['heading_rad'],calc_heading),uid+' independent odometry')
            for i,k in enumerate(KEYS):
                w=r[k];need(w['error']==0 and w['flags']&15==15 and w['age_ms']<=20,uid+' feedback validity/freshness')
                need(abs(w['logical_duty'])<=200 and 0<=w['compare']<=160 and w['compare']==800*abs(w['electrical_duty'])//1000,uid+' duty/CCR bounds')
                need(w['electrical_duty']==(-w['logical_duty']if i==0 else w['logical_duty']),uid+' electrical mapping')
                mask=(1<<(32 if i==0 else 16))-1
                need((w['raw_count']-first[k]['raw_count'])&mask==(w['raw_position']-first[k]['raw_position'])&mask,uid+' hardware counter delta')
                need(near(w['contribution_m'],sign[i]*delta[i]*scale[i]),uid+' directional contribution metadata')
            if r['permit_flags']&1:
                need(r['tick_ms']<header['authorization_deadline_ms'],uid+' active after lease')
                need(tuple(r[k]['target_rpm']for k in KEYS)==target and r['state']=={'FORWARD':2,'BACKWARD':3,'TURN_LEFT':4,'TURN_RIGHT':5}[trial['command']],uid+' target/state')
                need(all(r[k]['flags']&16 and r[k]['logical_duty']*sign[i]>=0 for i,k in enumerate(KEYS)),uid+' PI lifecycle/reverse')
            if r['control_dt_ms']:need(r['control_dt_ms']==20,uid+' recorded control dt')
            if r['tick_ms']>=header['termination_ms']:need(off(r),uid+' post-termination inhibition')
            if trial['command'].startswith('TURN'):need(near(r['relative_heading_rad'],r['heading_rad']-r['turn_start_heading_rad']),uid+' relative vs accumulated heading')
            row={'boot_session':trial['session'],'trial_id':uid,'trial_kind':trial['kind'],'generation':gen,'command':trial['command'],'record_index':idx,'elapsed_ms':r['tick_ms']-header['start_ms'],**{f:r[f]for f in module.GLOBAL}}
            row.update({f+'_us':r[f+'_cycles']/16 for f in ('step','motion','pi')})
            for key in KEYS:row.update({key+'_'+column:r[key][field]for field,column in module.WHEEL_FIELDS.items()})
            rows.append(row)
        need(last['state']==e['final_state']and last['reason']==e['reason']and last['stationary_ms']>=200 and zeros(last,('measured_rpm',)),uid+' stationary final state')
        first5=[]
        for i,k in enumerate(KEYS):
            hits=[r['tick_ms']-header['start_ms']for r in active if sign[i]*r[k]['measured_rpm']>=5];need(hits,uid+' no signed5RPM');first5.append(min(hits))
        need(first5==e['first_signed_5rpm_ms'],uid+' startup threshold mismatch')
        selected={name:snapshots[label]for name,label in trial['snapshots'].items()}
        for role,s in selected.items():
            expected_enable=gen-1 if role in('before','armed')else gen
            need(s['pi_enable_count_a']==s['pi_enable_count_b']==expected_enable,uid+' PI enable once/run')
            if role not in('active','active_2'):need(off(s['record']),uid+' snapshot output state')
        need(selected['before']['trace_acknowledged']==gen-1 and selected['armed']['record']['state']==1,uid+' previous ACK/ARM')
        final=selected['final'];need(final['trace_generation']==gen and final['record']['state']==e['final_state']and final['record']['reason']==e['reason'],uid+' final snapshot')
        need(all(final['record'][k]['normalized_position']==last[k]['normalized_position']for k in KEYS),uid+' final counts drift')
        if 'ack'in selected:need(selected['ack']['trace_acknowledged']==gen and selected['ack']['trace_ready']==1,uid+' ACK')
        extra={}
        if trial['kind']=='deadline':
            fault_record=next(r for r in post if r['state']==7);zero_record=next(r for r in post if zeros(r,('measured_rpm',)))
            need(header['termination_ms']-header['start_ms']==500 and fault_record['tick_ms']-header['start_ms']==893 and zero_record['tick_ms']-header['termination_ms']==203 and fault_record['stationary_ms']==200,uid+' timeout/settle timing')
            need(term['state']==6 and term['reason']==5 and term['faults']==0 and fault_record['faults']==512,uid+' timeout state sequence')
            extra={'verification_outcome':'deadline protection PASS;not active STOP success','fault_transition_from_start_ms':fault_record['tick_ms']-header['start_ms'],'first_recorded_both_zero_RPM_after_termination_ms':zero_record['tick_ms']-header['termination_ms']}
        elif trial['kind']=='automatic_90':
            need(term['turn_crossed']==1 and term['pending_result']==4 and last['turn_crossed']==1 and last['reason']==4,uid+' automatic crossing/completion')
            crossing=term['relative_heading_rad'];final_heading=last['relative_heading_rad'];turnsign=1 if trial['command']=='TURN_LEFT'else-1
            independent_cross=(running[0]*scale[0]-running[1]*scale[1])/track;independent_final=(total[0]*scale[0]-total[1]*scale[1])/track
            need(near(crossing,independent_cross)and near(last['crossing_heading_rad'],crossing)and near(final_heading,independent_final)and near(last['final_heading_rad'],final_heading),uid+' counts-to-angle')
            need(turnsign*crossing>=math.pi/2 and near(last['overshoot_rad'],turnsign*final_heading-math.pi/2),uid+' normalized overshoot')
            crossing_m=[sign[i]*running[i]*scale[i]for i in range(2)];final_m=[sign[i]*total[i]*scale[i]for i in range(2)]
            need(all(v>=minimum for v in crossing_m+final_m),uid+' minimum wheel contribution')
            need(coast==([29,-30]if gen==5 else[-31,32])and total==([997,-1028]if gen==5 else[-998,1026]),uid+' full-turn coast/total')
            expected_rad=(1.580856903268892,1.6282986923293519,.05750236553445531)if gen==5 else(-1.5768364126705483,-1.6274945942096837,.05669826741478712)
            need(all(near(a,b)for a,b in zip((crossing,final_heading,last['overshoot_rad']),expected_rad)),uid+' original radians differ')
            extra={'crossing_relative_rad':crossing,'crossing_relative_deg':math.degrees(crossing),'final_relative_rad':final_heading,'final_relative_deg':math.degrees(final_heading),'overshoot_magnitude_rad':last['overshoot_rad'],'overshoot_magnitude_deg':math.degrees(last['overshoot_rad']),'crossing_contribution_m':crossing_m,'final_contribution_m':final_m,'minimum_each_contribution_m':minimum,'crossing_contribution_fraction_ideal':[v/(2*minimum)for v in crossing_m],'final_contribution_fraction_ideal':[v/(2*minimum)for v in final_m],'independent_count_angle_verification':'PASS;encoder-derived,not independently measured orientation'}
        else:
            need(all(r['turn_crossed']==0 and r['reason']!=4 for r in rs),uid+' false completion')
            if trial['kind']=='short_pivot':need(near(last['overshoot_rad'],abs(last['relative_heading_rad'])-math.pi/2),uid+' interrupted shortfall')
        trial_metrics.append({'trial_id':uid,'boot_session':trial['session'],'generation':gen,'command':trial['command'],'kind':trial['kind'],'requested_ms':header['duration_ms'],'recorded_active_ms':header['termination_ms']-header['start_ms'],'records':len(rs),'reason':header['reason'],'final_state':header['final_state'],'fault_mask':header['faults'],'recorded_PI_update_rows':len(updates),'control_dt_ms':sorted({r['control_dt_ms']for r in updates}),'running_counts':running,'post_termination_counts':coast,'total_counts':total,'first_signed_5rpm_ms':first5,'A_minus_B_threshold_ms':first5[0]-first5[1],'final_accumulated_heading_rad':last['heading_rad'],'final_relative_heading_rad':last['relative_heading_rad'],'final_relative_heading_deg':math.degrees(last['relative_heading_rad']),'peak_logical_abs_permille':[max(abs(r[k]['logical_duty'])for r in active)for k in KEYS],'first_recorded_zero_RPM_after_termination_ms':min(r['tick_ms']-header['termination_ms']for r in post if zeros(r,('measured_rpm',))),'post_termination_observation_ms':header['end_ms']-header['termination_ms'],**extra})
    need(all_records==720 and len(rows)==1053 and len(hash_to_trial)==7,'Unique evidence totals')
    for copy in source['original_powered_trace_copies']:need(copy['sha256']in hash_to_trial,'Unknown duplicate trace')
    a,b=snapshots[labels['final_50']],snapshots[labels['final_51']];pair=[a,b];ra,rb=a['record'],b['record']
    final_checks={
      'snapshot50_identity':(a['version'],a['profile_id'],a['allow_vm'])==(0x70301,2,1),
      'snapshot51_identity':(b['version'],b['profile_id'],b['allow_vm'])==(0x70301,2,1),
      'initialized':allframes(pair,lambda s:s['init_state']==1),
      'geometry_rev2':allframes(pair,lambda s:s['geometry']['track_m']==.120 and s['geometry']['revision']==2),
      'ticks':[ra['tick_ms'],rb['tick_ms']]==[969942,972947],
      'elapsed3005ms':rb['tick_ms']-ra['tick_ms']==3005,
      'A_samples':[ra['right_a']['sample_count'],rb['right_a']['sample_count']]==[96993,97294],
      'B_samples':[ra['left_b']['sample_count'],rb['left_b']['sample_count']]==[96993,97294],
      'A_increment301':rb['right_a']['sample_count']-ra['right_a']['sample_count']==301,
      'B_increment301':rb['left_b']['sample_count']-ra['left_b']['sample_count']==301,
      'feedback_ages8_3':all([ra[k]['age_ms'],rb[k]['age_ms']]==[8,3]for k in KEYS),
      'A_position_minus56':ra['right_a']['normalized_position']==rb['right_a']['normalized_position']==-56,
      'B_position_plus93':ra['left_b']['normalized_position']==rb['left_b']['normalized_position']==93,
      'A_position_delta0':rb['right_a']['normalized_position']-ra['right_a']['normalized_position']==0,
      'B_position_delta0':rb['left_b']['normalized_position']-ra['left_b']['normalized_position']==0,
      'disabled':ra['state']==rb['state']==0,
      'live_STOPPED':ra['reason']==rb['reason']==3,
      'fault0':ra['faults']==rb['faults']==0,
      'permit_flags112':ra['permit_flags']==rb['permit_flags']==112,
      'drive_permit0':not(ra['permit_flags']|rb['permit_flags'])&1,
      'driver_STBY0':not(ra['permit_flags']|rb['permit_flags'])&12,
      'trace_generation6':a['trace_generation']==b['trace_generation']==6,
      'trace_ACK6':a['trace_acknowledged']==b['trace_acknowledged']==6,
      'recorder_ready':a['trace_ready']==b['trace_ready']==1,
      'PI_enable_A6':a['pi_enable_count_a']==b['pi_enable_count_a']==6,
      'PI_enable_B6':a['pi_enable_count_b']==b['pi_enable_count_b']==6,
      'targets0':all(zeros(r,('target_rpm',))for r in(ra,rb)),
      'RPM0':all(zeros(r,('measured_rpm',))for r in(ra,rb)),
      'logical_duty0':all(zeros(r,('logical_duty',))for r in(ra,rb)),
      'electrical_duty0':all(zeros(r,('electrical_duty',))for r in(ra,rb)),
      'CCR0':all(zeros(r,('compare',))for r in(ra,rb)),
      'encoder_flags15':all(r[k]['flags']==15 for r in(ra,rb)for k in KEYS),
      'encoder_errors0':all(zeros(r,('error',))for r in(ra,rb)),
      'heading_unchanged':ra['heading_rad']==rb['heading_rad'],
      'center_unchanged':ra['center_signed_m']==rb['center_signed_m'],
      'raw_position_unchanged':all(ra[k]['raw_position']==rb[k]['raw_position']for k in KEYS),
      'frozen_cookies_sequences':[a['snapshot_id'],b['snapshot_id'],a['publish_seq'],b['publish_seq']]==[50,51,100,102],
      'PI_state_terms0':all(off(r)for r in(ra,rb)),
      'trace_complete_no_drop':a['trace_complete']==b['trace_complete']==1 and a['trace_dropped']==b['trace_dropped']==0}
    checks_pass(final_checks,39,'Final safety')
    need(snapshots[labels['final_stop']]['record']['reason']==3 and trial_metrics[-1]['reason']==4,'Saved COMPLETED versus later STOP classification')
    final_trial=source['trials'][-1];saved=decoder.decode_trace((D/final_trial['raw']).read_bytes())
    need(saved['header']['end_ms']<snapshots[final_trial['snapshots']['final']]['record']['tick_ms']<snapshots[labels['final_stop']]['record']['tick_ms']<snapshots[labels['final_ack']]['record']['tick_ms']<ra['tick_ms']<rb['tick_ms'],'Completion-before-final-STOP ordering')
    need(snapshots[labels['final_ack']]['trace_acknowledged']==6 and snapshots[labels['final_ack']]['trace_ready']==1,'Final saved trace ACK')
    startup=[m['A_minus_B_threshold_ms']for m in trial_metrics];need(sum(x>0 for x in startup)==5,'Startup mismatch frequency')
    summary={'classification':source['classification'],'unique_VM_OFF_traces':4,'VM_OFF_records':333,'unique_powered_traces':7,'powered_records':720,'total_traces':11,'total_records':1053,'powered_boot_sessions':2,'powered_trials':trial_metrics,'recovery_checks':recovery,'recovery_pass_count':sum(recovery.values()),'recovery_method':'Operator MCU software reset with VM disconnected;no bench runtime fault-clear API','final_safety_checks':final_checks,'final_safety_pass_count':sum(final_checks.values()),'final_stationary':{'ticks_ms':[ra['tick_ms'],rb['tick_ms']],'elapsed_ms':rb['tick_ms']-ra['tick_ms'],'sample_increment_each':rb['right_a']['sample_count']-ra['right_a']['sample_count'],'inferred_sample_time_difference_ms':(rb['tick_ms']-rb['right_a']['age_ms'])-(ra['tick_ms']-ra['right_a']['age_ms']),'feedback_ages_ms':[8,3],'normalized_positions':[-56,93],'state':rb['state'],'live_reason':rb['reason'],'faults':rb['faults'],'permit_flags':rb['permit_flags'],'trace_generation_ACK':6,'PI_enables':[6,6],'accumulated_heading_rad':rb['heading_rad'],'center_signed_m':rb['center_signed_m']},'startup_mismatch':{'first_signed5rpm_A_B_ms':[m['first_signed_5rpm_ms']for m in trial_metrics],'A_minus_B_ms':startup,'A_later_trials':5,'powered_trials':7,'interpretation':'First recorded estimator signed5RPM crossing,not physical startup latency;descriptive seven-trial observations,not statistical repeatability or root cause.'},'observed_timing':{'boot1_final_cumulative_cycles':{k:snapshots[source['trials'][0]['snapshots']['final']][k]for k in('step_cycles_max','motion_cycles_max','pi_cycles_max','publish_cycles_max')},'boot2_final_cumulative_cycles':{k:b[k]for k in('step_cycles_max','motion_cycles_max','pi_cycles_max','publish_cycles_max')},'interpretation':'Cumulative observed diagnostic scopes at configured16MHz;not WCET/CPU utilization/peak stack. Encoder-zero timing is not independently measured mechanical stop time.'},'conditions':source['conditions'],'mandatory_ground_gate':'M7.4 bounded startup/no-motion monitoring,appropriate wheel mismatch detection,global shutdown and explicit recovery/rearm,plus source/loaded assessment;not implemented by M7.3F. No ground motion authorized.','limitations':['All powered trials unloaded','Encoder-derived orientation only;no independent physical90-degree accuracy/ground tracking','One automatic full turn per direction;no statistical repeatability','Nominal diameter/CPR;effective rolling geometry uncalibrated on ground','Intermittent startup mismatch;M7.2 one-wheel startup failure remains unresolved','No automatic early startup/no-motion protection','Dynamic voltage/current/loaded source insufficiently characterized','Observed timing is not WCET;encoder-zero is not independent mechanical stop timing','Physical operator confirmation of automatic stopping for full turns NOT explicitly supplied','Production integration/M7.4 pending'],'discrepancies':[]}
    sio=io.StringIO(newline='');writer=csv.DictWriter(sio,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
    flat=[]
    for m in trial_metrics:
        flat.append({k:(json.dumps(v,separators=(',',':'))if isinstance(v,list)else v)for k,v in m.items()if not isinstance(v,dict)})
    columns=list(dict.fromkeys(k for row in flat for k in row));ms=io.StringIO(newline='');mw=csv.DictWriter(ms,fieldnames=columns,lineterminator='\n');mw.writeheader();mw.writerows(flat)
    return summary,sio.getvalue(),ms.getvalue()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--write-derived',action='store_true');p.add_argument('--local',action='store_true');a=p.parse_args();source=load(D/'sources.json');summary,series,trial_csv=derive(source)
    if a.local:
        archive=R/source['archive'];manifest=R/source['local_original_manifest'];need(sha(manifest)==source['local_original_manifest_sha256'],'Local manifest changed')
        for r in load(manifest)['files']:need(sha(archive/'acquisitions'/r['path'])==r['sha256'],'Original acquisition changed')
        for mode in('logic','powered'):
            for kind in('ELF','BIN'):need(sha(R/source['firmware'][mode][kind])==source['firmware'][mode][kind+'_sha256'],'Artifact identity changed')
        for t in source['trials']:need((D/t['raw']).read_bytes()==(archive/t['source']).read_bytes(),'Original/canonical trace differs')
        for s in source['powered_snapshots']:need((D/s['raw']).read_bytes()==(archive/s['source']).read_bytes(),'Original/canonical snapshot differs')
        for item in source['logs']:need(sha(archive/item['source'])==item['sha256'],'Original flash/reset log changed')
    outputs={'verification.json':json.dumps(summary,indent=2,ensure_ascii=False,allow_nan=False)+'\n','timeseries.csv':series,'trial_metrics.csv':trial_csv}
    if a.write_derived:
        for name,text in outputs.items():(D/name).write_text(text)
    else:
        for name,text in outputs.items():need((D/name).read_text()==text,'Derived result differs:'+name)
        if(D/'manifest.json').exists():
            for r in load(D/'manifest.json')['files']:need(sha(D/r['path'])==r['sha256'],'Candidate integrity:'+r['path'])
    print('PASS M7.3F offline:11 unique traces/1053 records (4 EA333+7 powered720),2 powered sessions,recovery24/24,final39/39,counts-to-angle/contributions/deadline/ACK. No hardware/build/Git mutation.')
if __name__=='__main__':main()
