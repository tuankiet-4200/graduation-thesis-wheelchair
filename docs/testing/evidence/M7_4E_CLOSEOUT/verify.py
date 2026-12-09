#!/usr/bin/env python3
"""M7.4 closeout: decode original bytes, verify decisions and reproduce thesis CSVs.
Default is offline/read-only. --local additionally checks all1554 durable originals,
original decoded JSON/CSV and coherent SWD publication reads. --write-derived writes
only this package's summary/CSV; no device/build/flash/movement or Git operations.
"""
from pathlib import Path
import argparse,csv,hashlib,io,json,math,struct,sys
D=Path(__file__).resolve().parent;R=D.parents[3];sys.path.insert(0,str(R/'tools'))
import m74_motion as decoder
KEYS=('right_a','left_b')
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(ok,label):
    if not ok:raise ValueError(label)
def off(r,authority=False):
    return not r['permit_flags']&(15 if authority else 13) and all(
        not r[k]['flags']&16 and all(r[k][f]==0 for f in ('target_rpm','integral_permille','logical_duty','compare')) for k in KEYS)
def csv_text(rows):
    out=io.StringIO(newline='');w=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows);return out.getvalue()
def original_csv(trace):
    h=trace['header'];rows=[]
    for r in trace['records']:
        rows.append({'elapsed_ms':(r['tick_ms']-h['start_ms'])&0xffffffff,'tick_ms':r['tick_ms'],'motion_state':r['state'],'faults':r['faults'],
                     'permit_flags':r['permit_flags'],'CCR1':r['right_a']['compare'],'CCR2':r['left_b']['compare'],
                     'A_rpm':r['right_a']['measured_rpm'],'B_rpm':r['left_b']['measured_rpm'],**{'monitor_'+k:v for k,v in r['monitor'].items()}})
    out=io.StringIO(newline='');w=csv.DictWriter(out,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows);return out.getvalue().encode()
def derive(source,local=False):
    need(sha(R/source['helper']['path'])==source['helper']['sha256'],'Hardware decoder/helper changed')
    artifact={}
    for a in source['firmware']:
        need(sha(D/a['raw'])==a['sha256'],'Archived firmware bytes changed')
        artifact[Path(a['raw']).name]=a
        if local:need(sha(R/a['path'])==a['sha256'],'Working tested artifact changed')
    need(artifact['STM32_GPIO_Register_M74_Motion_Powered_Bench.elf']['sha256']=='746de8415f876dcea615eb6b295e1c00d7fed79ba27538ad01bb3a9a36253150','Powered identity differs')
    allrows=[];metrics=[];traces={};snapshot={};expected_counts=[48,81,92,32,142,94,48,48]
    fault_spec={'A-G1':(1,1,2,440),'A-G2':(2,1,3,1100),'A-G3':(3,3,3,1321),'A-G4':(4,1,2,120),'B-G2':(1,1,2,440),'B-G3':(1,1,2,440)}
    for t,count in zip(source['trials'],expected_counts):
        raw=(D/t['raw']).read_bytes();need(hashlib.sha256(raw).hexdigest()==t['raw_sha256'],'Trace bytes changed')
        decoded=decoder.decode_trace(raw);saved=load(D/t['decoded']);h=decoded['header'];rs=decoded['records'];uid=t['id'];traces[uid]=decoded
        need(h==saved['header'] and rs==saved['records'],'Raw/original JSON disagree:'+uid)
        elf_name='STM32_GPIO_Register_M74_Motion_'+('Logic' if h['profile_id']==1 else 'Powered')+'_Bench.elf'
        need(saved['elf_sha256']==artifact[elf_name]['sha256'],'Trace ELF provenance differs:'+uid)
        need((D/t['csv']).read_bytes()==original_csv(decoded),'Original helper CSV differs:'+uid)
        need(h['complete']==1 and h['dropped']==0 and len(rs)==count==t['records'],'Incomplete/drop/count:'+uid)
        need(h['geometry']['diameter_right_m']==h['geometry']['diameter_left_m']==0.043 and h['geometry']['cpr_right']==h['geometry']['cpr_left']==1400,'Nominal geometry changed')
        start=rs[0];active=[r for r in rs if r['permit_flags']&1];terminated=next(r for r in rs if not r['permit_flags']&1);last=rs[-1]
        need(all(off(r)for r in rs if not r['permit_flags']&1),'Residual output:'+uid)
        need(all(r['monitor']['injection']==(0 if uid[0]=='B' else int(uid[-1])+1 if uid!='A-G5' else 1)for r in rs),'Injection provenance:'+uid)
        trip=next((r for r in rs if r['monitor']['state']==3),None)
        if uid in fault_spec:
            reason,mask,confirmed,at=fault_spec[uid];need(trip is not None,'Missing fault:'+uid);m=trip['monitor']
            need((m['reason'],m['wheel_mask'],m['confirmed_mask'],m['status'])==(reason,mask,confirmed,0),'Fault classification:'+uid)
            need(m['trip_ms']-h['start_ms']==at and m['trip_ms']==m['off_ms']==h['termination_ms']==trip['tick_ms'],'Trip/off timing:'+uid)
            tail=rs[rs.index(trip):]
            need(all(off(r,True)and r['monitor']['pi_enabled_mask']==0 and r['state']==7 and
                     (r['monitor']['state'],r['monitor']['reason'],r['monitor']['wheel_mask'],r['monitor']['trip_ms'])==(3,reason,mask,m['trip_ms'])for r in tail),'Fault latch/global off:'+uid)
        else:
            need(trip is None and h['faults']==0 and last['state']==0,'Unexpected fault:'+uid)
            need(any(r['monitor']['state']==2 and r['monitor']['confirmed_mask']==3 for r in active),'No confirmed RUNNING:'+uid)
        if uid=='A-G5':need(last['reason']==4 and last['turn_crossed']==1 and math.isclose(math.degrees(last['relative_heading_rad']),90.45,abs_tol=1e-9),'Synthetic left completion')
        if uid=='B-G1':need(h['termination_ms']-h['start_ms']==936 and h['duration_ms']==2000 and last['reason']==3 and [last[k]['normalized_position']for k in KEYS]==[411,448] and all(last[k]['measured_rpm']==0 for k in KEYS),'Forward/active STOP')
        delta=[terminated[k]['normalized_position']-start[k]['normalized_position']for k in KEYS]
        maxima=[max(abs(r[k]['logical_duty'])for r in active)for k in KEYS]
        m={'trial_id':uid,'stage':'VM-OFF SYNTHETIC'if uid[0]=='A'else'POWERED REAL ENCODER',
           'generation':h['generation'],'request_code':h['request_word']&255,'records':len(rs),'start_ms':h['start_ms'],
           'termination_ms':h['termination_ms'],'active_duration_ms':h['termination_ms']-h['start_ms'],
           'monitor_reason':trip['monitor']['reason']if trip else 0,'wheel_mask':trip['monitor']['wheel_mask']if trip else 0,
           'confirmed_mask_at_trip':trip['monitor']['confirmed_mask']if trip else 3,
           'software_off_ms':trip['monitor']['off_ms']if trip else '',
           'A_counts_at_termination_from_START':delta[0],'B_counts_at_termination_from_START':delta[1],
           'A_peak_logical_duty_permille':maxima[0],'B_peak_logical_duty_permille':maxima[1],
           'A_first_5rpm_ms':next((r['tick_ms']-h['start_ms']for r in active if math.copysign(1,start['right_a']['target_rpm'])*r['right_a']['measured_rpm']>=5),None),
           'B_first_5rpm_ms':next((r['tick_ms']-h['start_ms']for r in active if math.copysign(1,start['left_b']['target_rpm'])*r['left_b']['measured_rpm']>=5),None),
           'A_startup_confirmed_ms':next((r['tick_ms']-h['start_ms']for r in active if r['monitor']['confirmed_mask']&1),None),
           'B_startup_confirmed_ms':next((r['tick_ms']-h['start_ms']for r in active if r['monitor']['confirmed_mask']&2),None),
           'A_final_position':last['right_a']['normalized_position'],'B_final_position':last['left_b']['normalized_position'],
           'final_state':last['state'],'final_reason':last['reason'],'final_heading_deg':math.degrees(last['relative_heading_rad']),
           'complete':h['complete'],'dropped':h['dropped']};metrics.append(m)
        for index,r in enumerate(rs):
            row={'trial_id':uid,'stage':m['stage'],'record_index':index,'tick_ms':r['tick_ms'],'elapsed_ms':r['tick_ms']-h['start_ms'],
                 'state':r['state'],'reason':r['reason'],'faults':r['faults'],'permit_flags':r['permit_flags'],'relative_heading_deg':math.degrees(r['relative_heading_rad'])}
            for k,tag in zip(KEYS,('A','B')):
                for f in ('target_rpm','measured_rpm','normalized_position','logical_duty','electrical_duty','compare','integral_permille','flags','age_ms'):
                    row[tag+'_'+f]=r[k][f]
                row[tag+'_delta_counts_from_START']=r[k]['normalized_position']-start[k]['normalized_position']
            row.update({'monitor_'+k:v for k,v in r['monitor'].items()});allrows.append(row)
    need(len(traces)==8 and len({t['raw_sha256']for t in source['trials']})==8 and len(allrows)==585,'Independent totals')
    need([m['A_peak_logical_duty_permille']for m in metrics if m['trial_id']in('B-G2','B-G3')]==[198,197],'Powered failure duty trajectory differs')
    need(all([m['A_counts_at_termination_from_START'],m['B_counts_at_termination_from_START']]==[1,-158]for m in metrics if m['trial_id']in('B-G2','B-G3')),'Powered trip count deltas')
    timeline=[]
    for f in source['snapshots']:
        p=D/f['raw'];need(sha(p)==f['raw_sha256'],'Snapshot changed');s=decoder.decode(p.read_bytes());snapshot[f['source']]=s;r=s['record'];mm=r['monitor']
        elf_name='STM32_GPIO_Register_M74_Motion_'+('Logic'if s['profile_id']==1 else'Powered')+'_Bench.elf'
        need(f['elf_sha256']==artifact[elf_name]['sha256'],'Snapshot ELF provenance')
        row={'snapshot_id':f['id'],'profile':s['profile_id'],'tick_ms':r['tick_ms'],'run_generation':r['run_generation'],'state':r['state'],'reason':r['reason'],
             'faults':r['faults'],'permit_flags':r['permit_flags'],'authorization_generation':s['authorization_generation'],'authorization_deadline_ms':s['authorization_deadline_ms'],
             'trace_ack':s['trace_acknowledged'],'trace_complete':s['trace_complete'],'A_position':r['right_a']['normalized_position'],'B_position':r['left_b']['normalized_position'],
             'CCR1':r['right_a']['compare'],'CCR2':r['left_b']['compare'],**{'monitor_'+k:v for k,v in mm.items()}}
        timeline.append(row)
    clears=[];denied=[]
    for path,before in snapshot.items():
        if not path.endswith('/before.json') or '_clear_'not in path and '_try-clear_'not in path:continue
        after=snapshot[str(Path(path).with_name('clear_after.json'))];a,b=before['record'],after['record']
        if '_try-clear_'in path:
            need(a['monitor']['state']==b['monitor']['state']==3 and a['monitor']['clear_count']==b['monitor']['clear_count'] and off(b,True),'STOP-blocked clear mismatch')
            denied.append({'generation':a['run_generation'],'selector':a['monitor']['injection'],'source':path,'firmware_clear_rejected_counter':b['monitor']['clear_rejected']})
        else:
            need(a['monitor']['state']==3 and b['state']==0 and b['faults']==0 and off(b,True) and b['monitor']['state']==0,'Clear state/no restart')
            need(b['monitor']['clear_count']==a['monitor']['clear_count']+1 and after['trace_acknowledged']==a['run_generation'] and
                 after['authorization_generation']==after['authorization_deadline_ms']==0,'Clear watermarks/ACK')
            clears.append({'profile':before['profile_id'],'generation':a['run_generation'],'before_tick':a['tick_ms'],'after_tick':b['tick_ms'],'clear_count':b['monitor']['clear_count'],'source':path})
    need(len(clears)==5 and sum(c['profile']==1 for c in clears)==4,'Expected4 logic+1 powered clear')
    need(sorted(x['selector']for x in denied)==[2,3,5],'Denied CLEAR coverage;no separate selector4 test')
    for uid,t in traces.items():
        pid=t['header']['profile_id'];gen=t['header']['generation']
        need(any(s['profile_id']==pid and s['trace_acknowledged']==gen and s['trace_complete']==1 for s in snapshot.values()),'Missing completed ACK:'+uid)
    boot=snapshot['m74_powered_boot_53_n83ui/boot.json'];idle=snapshot['m74_powered_capture_mz_k24wj/capture.json']
    need(boot['init_state']==idle['init_state']==1 and all(s['profile_id']==2 and s['allow_vm']==1 and s['record']['state']==0 and s['record']['faults']==0 and off(s['record'],True)and s['record']['monitor']['injection']==0 for s in (boot,idle)),'Powered boot/idle')
    need(all(boot['record'][k]['normalized_position']==idle['record'][k]['normalized_position']for k in KEYS),'Boot/idle position changed')
    final=snapshot['m74_powered_ack-trace_8f2l0mja/trace_ack_after.json']['record'];need(final['state']==7 and final['monitor']['state']==3 and final['monitor']['clear_count']==1 and off(final,True),'Final powered latch')
    logic_final=snapshot['m74_logic_stop_pipvdwps/stop_after.json']['record'];need(logic_final['state']==0 and logic_final['faults']==0 and off(logic_final,True),'Final logic STOP')
    for x in source['flash_logs']:
        need(sha(D/x['raw'])==x['sha256'],'Flash log changed');text=(D/x['raw']).read_text();need('Download verified successfully'in text and 'Software reset is performed'in text,'Missing flash verification')
    for item in source['trials']+source['snapshots']:
        c=item['coherence'];raw=(D/item['raw']).read_bytes();part=raw[12:16]if'snapshots/'in item['raw']else raw[:208]
        digest=hashlib.sha256(part).hexdigest()
        need(c['before']['payload_sha256']==c['after']['payload_sha256']==digest,'Coherence proof hash mismatch')
        if c['request'] is not None:
            args=c['request']['command'];i=args.index('-w32');need(int(args[i+1],0)==0x20018ac0 and int(args[i+2],0)==int.from_bytes(raw[16:20],'little'),'Snapshot cookie mismatch')
    if local:
        archive=R/source['archive'];mf=R/source['local_manifest'];need(sha(mf)==source['local_manifest_sha256'],'Local archive manifest changed')
        for f in load(mf)['files']:need(sha(archive/f['path'])==f['sha256'],'Original byte change:'+f['path'])
        for t in source['trials']:
            need((D/t['raw']).read_bytes()==(archive/t['source_raw']).read_bytes(),'Canonical trace/original mismatch')
            need(sha(archive/t['source'])==t['source_sha256']and sha(archive/t['source_csv'])==t['source_csv_sha256'],'Original decoded/CSV changed')
        for f in source['snapshots']:
            need((D/f['raw']).read_bytes()==(archive/f['source_raw']).read_bytes(),'Canonical frame/original mismatch')
            need(sha(archive/f['source'])==f['source_sha256']and load(archive/f['source'])['status']==decoder.decode((D/f['raw']).read_bytes()),'Original snapshot JSON differs')
        for t in source['trials']+source['snapshots']:
            c=t['coherence'];raw=(D/t['raw']).read_bytes();part=raw[12:16]if'snapshots/'in t['raw']else raw[:208]
            need((archive/c['before']['file']).read_bytes()==(archive/c['after']['file']).read_bytes()==part,'Unstable SWD acquisition')
    for f in source['acquisition_logs']:need(sha(D/f['raw'])==f['sha256'],'Curated acquisition log changed')
    summary={'classification':'M7.4 — Conditional Hardware PASS: Motion Monitoring & Fault Handling; Motor Startup Reliability Blocker Open.',
             'trace_count':len(traces),'record_count':len(allrows),'Stage_A':{'traces':5,'records':395,'synthetic_feedback':True,'successful_clears':4,'STOP_blocked_clear_selectors':[2,3,5],'selector4_denied_clear':'NOT separately verified','final_idle_STOP':True},
             'Stage_B':{'traces':3,'records':190,'real_encoder_feedback':True,'successful_FORWARD_active_STOP':True,'START_to_STOP_initiation_ms':936,'powered_turn_completions':0,'startup_failures_detected':2,'trip_ms_from_START':[440,440],'A_peak_duty_permille':[198,197],'trip_count_deltas_AB':[1,-158],'successful_clears':1,'final_FAULT_LATCHED':True},
             'snapshots_verified':len(snapshot),'clears':clears,'denied_clear_tests':denied,'trial_metrics':metrics,'original_files':source['original_files'],'original_bytes':source['original_bytes'],'unique_trace_copies_in_archive':source['original_trace_copies'],
             'operator_reported_only':['STBY-GND0V before powered flash with VM disconnected','Fuse installed before Stage B;not installed M6-M73/Stage A','Both motors rotated FORWARD;right started slightly later','Left rotates/right fails to start in both powered TURN_LEFT trials','Unloaded wheels;no further CLEAR/movement after B-G3'],
             'verification_limits':['No independent physical angle or stop latency measurement','Safe-off/CCR/STBY/PI/auth are software commands,not independent electrical shutdown measurement','Only startup failure physically exercised;other fault classes synthetic/host','Startup root cause/load/source dynamics unverified;no boost/tuning','Gen12 late count issue remains open;no production/ground acceptance','No automatic-stop operator confirmation for powered pivot:both failed','Flash attribution uses exact local ELFs,acquisition ELF hashes and flash logs;no new device readback','DWT values are observed maxima,not WCET'],
             'discrepancies':['No material conflict with supplied expected counts/timings. B-G3 peak duty is197permille,not copied from B-G2\'s198.','Denied CLEAR trials assert STOP;firmware clear_rejected counter remains0. No selector4 denied CLEAR claim.']}
    return summary,csv_text(allrows),csv_text(metrics),csv_text(sorted(timeline,key=lambda r:(r['profile'],r['tick_ms'])))
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--local',action='store_true');p.add_argument('--write-derived',action='store_true');a=p.parse_args()
    summary,series,metrics,timeline=derive(load(D/'sources.json'),a.local)
    if a.write_derived:
        (D/'verification.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False,allow_nan=False)+'\n')
        for name,text in [('timeseries.csv',series),('trial_metrics.csv',metrics),('snapshot_timeline.csv',timeline)]:(D/name).write_text(text)
    else:
        need(summary==load(D/'verification.json'),'Saved summary differs')
        for name,text in [('timeseries.csv',series),('trial_metrics.csv',metrics),('snapshot_timeline.csv',timeline)]:need((D/name).read_text()==text,'Saved CSV differs:'+name)
        if(D/'manifest.json').exists():
            for f in load(D/'manifest.json')['files']:need(sha(D/f['path'])==f['sha256'],'Package identity changed:'+f['path'])
    print('PASS M7.4 offline:8 unique traces/585 records (A395+B190),69 coherent snapshots,4A+1B CLEAR,3A STOP-blocked clear tests;2 powered startup faults440ms;no powered turn completion;no device/build/Git mutation.')
if __name__=='__main__':main()
