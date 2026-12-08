#!/usr/bin/env python3
"""Offline C-C original/ABI/publication/binary32 audit. NEVER accesses a probe.
Historical C-B arithmetic/codec helpers are imported as pure functions only.
Archived CLI commands are DATA; --artifacts uses local nm/objcopy, no firmware build.
"""
import argparse
from collections import Counter,defaultdict
import hashlib,importlib.util,json,math,re,statistics,struct,subprocess,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('historical_cb',HERE.parent/'M7_2C_B_POWERED_SINGLE/verify_archive.py')
cb=importlib.util.module_from_spec(spec);spec.loader.exec_module(cb)
codec=cb.codec;SHA=cb.SHA;SYMBOLS=cb.SYMBOLS;ARTIFACTS=cb.ARTIFACTS
f32=cb.f32;rpm=cb.rpm;digest=cb.digest;pi_step=cb.pi_step
# gen,command,motion,trace directory,trace label,final directory,duration,start,
# running A/B deltas,post-tail A/B deltas,tail final positions,max duty,max CCR,blocks
TRIALS=[
 (8,'BOTH_FORWARD','nvrt7k4c','m72_powered_trace_6pzi9ugr','trace','m72_powered_capture_rtwx5cy6',100,3435801,(-21,26),(-10,14),(-513,47),(128,126),(102,100),(0,0)),
 (9,'BOTH_FORWARD','de78povd','m72_powered_trace_z4lr_0t2','trace','m72_powered_capture_1bddxrw7',500,3595630,(-2,185),(2,18),(-513,250),(197,130),(157,104),(11,0)),
 (10,'RIGHT_FORWARD','rpoodize','m72_powered_trace_g7i4qwnr','trace','m72_powered_capture_rt5_5nsp',500,3755813,(-98,0),(-14,0),(-625,250),(197,0),(157,0),(3,0)),
 (11,'BOTH_FORWARD','afv8sgq1','m72_powered_BOTH_FORWARD_zxzoc861','previous_trace',None,500,4058421,(-113,193),(-9,19),(-747,462),(199,128),(159,102),(1,0)),
 (12,'BOTH_FORWARD','zxzoc861','m72_powered_trace_5kuqwzzx','trace','m72_powered_capture_mq964h3v',500,4077564,(-149,192),(-19,18),(-915,672),(175,130),(140,104),(0,0)),
 (13,'BOTH_FORWARD','yp1a0qqb','m72_powered_trace_ejx191hv','trace','m72_powered_capture_sj2__ynv',4000,4281363,(-2464,2482),(-28,38),(-3407,3190),(165,150),(132,120),(0,0)),
 (14,'BOTH_BACKWARD','krru83ub','m72_powered_trace_vz46m35e','trace','m72_powered_capture_fyb0be0v',4000,4532348,(2467,-2480),(38,-37),(-902,673),(196,152),(156,121),(0,0)),
 (15,'BOTH_FORWARD','9n8n62pm','m72_powered_trace_8mbjee18','trace','m72_powered_capture_l_2x6apd',3000,4701632,(-338,356),(-20,24),(-1260,1053),(135,128),(108,102),(0,0))]
def audit(originals=False,artifacts=False):
 m=json.loads((HERE/'manifest.json').read_text());entries=m['original_files']
 assert len(entries)==m['original_file_count']==812 and m['original_bytes']==3303404
 assert len(m['source_directories'])==26 and len(m['standalone_files'])==1 and not m['missing_source_paths']
 assert {str(p.relative_to(HERE)) for p in (HERE/'originals').rglob('*') if p.is_file()}=={i['archive_path'] for i in entries}
 groups=defaultdict(dict);files={}
 for i in entries:
  data=(HERE/i['archive_path']).read_bytes();assert len(data)==i['bytes'] and digest(data)==i['sha256'],i['archive_path']
  if originals:assert Path(i['source_path']).read_bytes()==data,i['source_path']
  files[i['source_path']]=data
  if i['source_directory']:groups[Path(i['source_directory']).name][Path(i['source_path']).name]=data
 assert sum(i['bytes'] for i in entries)==3303404
 e=cb.enums(ROOT/'firmware/stm32_controller/M7PIBench/Inc/pi_bench.h');p=cb.enums(ROOT/'firmware/stm32_controller/SpeedControl/Inc/pi_speed.h')
 assert (e['MR_STOP'],e['MR_DEADLINE'],e['MC_STOP'],e['MC_DISABLE'],p['PI_STOPPED'],p['PI_RESET'])==(3,4,2,3,5,6)
 assert (codec.VERSION,codec.SIZE,codec.RECORD_SIZE,codec.CAPACITY,codec.TRACE_SIZE)==(459266,536,176,232,40928)
 snapshots={};traces={};ops_by_dir={};copies=defaultdict(list);reads=writes=0;voltages=Counter();latencies=[]
 for directory,f in groups.items():
  info=json.loads(f['elf_info.json']);assert info['elf_sha256']==SHA and info['profile_id']==2 and info['profile_vm']==1 and info['symbols']==SYMBOLS
  assert info['profile']=='M72_PI_Powered_Bench';ops=[];cap_id=None
  for name in sorted(n for n in f if re.fullmatch(r'cli_\d+\.log',n)):
   text=f[name].decode();cmd=json.loads(text.splitlines()[0]);assert cmd[1:5]==['-c','port=SWD','sn=37FF71064E57343643E71443','mode=HOTPLUG'] and cmd[5] in ('-u','-w32') and '0x413' in text
   v=re.search(r'Voltage\s*:\s*([0-9.]+V)',re.sub(r'\x1b\[[0-9;]*m','',text));assert v;voltages[v[1]]+=1
   address=int(cmd[6],0)
   if cmd[5]=='-u':
    assert len(cmd)==9;data=f[Path(cmd[8]).name];assert len(data)==int(cmd[7],0) and 'Data read successfully' in text and 0x20000000<=address and address+len(data)<=0x20020000
    ops.append(('read',address,data,cap_id));reads+=1
   else:
    assert len(cmd)==8;value=int(cmd[7],0);assert address in (*range(SYMBOLS['g_m72_input'],SYMBOLS['g_m72_input']+20,4),SYMBOLS['g_m72_snapshot_request']) and '32-bit data download complete' in text
    if address==SYMBOLS['g_m72_snapshot_request']:cap_id=value
    ops.append(('write',address,value,cap_id));writes+=1
  times=[json.loads(x) for x in f['transaction_latency.jsonl'].decode().splitlines()]
  assert len(times)==len(ops) and [x['call'] for x in times]==list(range(1,len(ops)+1))
  for t in times:assert math.isfinite(t['elapsed_seconds']) and t['elapsed_seconds']>=0;latencies.append(t['elapsed_seconds'])
  for o in ops:
   if o[:2]==('read',SYMBOLS['g_m72_status']):assert struct.unpack('<3I',o[2])==(459266,2,1)
  ops_by_dir[directory]=ops
  for name,data in f.items():
   if not name.endswith('.json') or name=='elf_info.json':continue
   j=json.loads(data)
   if 'status' in j:
    raw=f[Path(name).with_suffix('.bin').name];s=codec.decode(raw);assert s==j['status'] and j['elf_sha256']==SHA and j['symbols']==SYMBOLS
    assert s['publish_seq']==2*s['snapshot_id'] and s['snapshot_id']>0 and (s['version'],s['profile_id'],s['allow_vm'])==(459266,2,1)
    matches=[i for i,o in enumerate(ops) if o[:2]==('read',SYMBOLS['g_m72_snapshot']) and o[2]==raw]
    assert any(i>0 and i+1<len(ops) and ops[i-1][:2]==ops[i+1][:2]==('read',SYMBOLS['g_m72_snapshot']+12) and struct.unpack('<I',ops[i-1][2])[0]==struct.unpack('<I',ops[i+1][2])[0]==s['publish_seq'] and ops[i][3]==s['snapshot_id'] for i in matches),(directory,name)
    assert s['init_state']==1 and s['faults']==s['trace_dropped']==0
    for wi,wheel in enumerate(('right_a','left_b')):
     w=s[wheel];r=w['raw'];v=w['speed'];pi=w['pi'];sign=-1 if wi==0 else 1
     assert r['raw']==r['position']%(2**(32 if wi==0 else 16)) and r['valid']==1 and r['error']==r['faults']==0 and r['gap_ms']==10 and r['tick_ms']==10*r['samples']
     assert v['valid']==v['fresh']==1 and v['status']==2 and v['interval_ms']==100 and v['sample_count']==r['samples'] and v['timestamp_ms']==r['tick_ms'] and v['age_ms']==s['tick_ms']-r['tick_ms'] and 0<=v['age_ms']<10
     assert v['rpm']==rpm(v['delta_counts'])
     rps=f32(f32(f32(f32(v['delta_counts'])/100.)*1000.)/1400.)
     assert v['linear_mps']==f32(rps*f32(f32(math.pi)*f32(.043)))
     assert w['electrical_duty']==sign*w['logical_duty'] and abs(w['logical_duty'])<=200 and w['compare']<=160 and pi['fault']==w['pi_failure']==0
     assert w['config']=={'kp':4.,'ki':10.,'max_duty_permille':200,'max_dt_ms':100}
     assert w['compare']==abs(w['logical_duty'])*800//1000 and w['applied_permille']==(0. if not s['stby_commanded'] else (1 if w['target']>0 else -1 if w['target']<0 else 0)*w['compare']*1.25)
     if not pi['enabled']:
      assert all(pi[k]==0 for k in ('target_rpm','measured_rpm','error_rpm','p_permille','integral_permille','unsaturated_permille','signed_duty_permille','permitted_direction','target_valid','feedback_usable','elapsed_ms','integration_blocked','integral_limited','saturation'))
     assert pi['signed_duty_permille']==w['logical_duty']
    if s['state']!=2:assert s['active_mask']==s['driver_enabled']==s['stby_commanded']==0
    snapshots[(directory,Path(name).stem)]=s
   elif 'records' in j:
    raw=f[Path(name).with_suffix('.bin').name];t=codec.decode_trace(raw);assert all(t[k]==j[k] for k in ('header','records','verification')) and j['elf_sha256']==SHA
    h=t['header'];assert h['profile_id']==2 and h['allow_vm']==1 and h['dropped']==0
    matches=[i for i,o in enumerate(ops) if o[:2]==('read',SYMBOLS['g_m72_trace']) and o[2]==raw]
    assert any(i>0 and i+1<len(ops) and ops[i-1][:2]==ops[i+1][:2]==('read',SYMBOLS['g_m72_trace']) and ops[i-1][2]==ops[i+1][2]==raw[:96] for i in matches),(directory,name)
    traces[(directory,Path(name).stem)]=t;copies[digest(raw)].append(f'{directory}/{Path(name).stem}')
 assert len(snapshots)==41 and len(traces)==15 and len(copies)==9
 ordered=sorted(snapshots.values(),key=lambda s:s['snapshot_id'])
 assert [s['snapshot_id'] for s in ordered]==list(range(45,86)) and all(x['tick_ms']<y['tick_ms'] for x,y in zip(ordered,ordered[1:]))
 def one(d):
  found=[s for (name,_),s in snapshots.items() if name==d];assert len(found)==1;return found[0]
 def off(s,stationary=True):
  codec.idle(s,stationary)
  for w in ('right_a','left_b'):assert s[w]['pi']['integral_permille']==s[w]['electrical_duty']==s[w]['applied_permille']==0
 ready=one('m72_powered_capture_ac5q9e6q');off(ready)
 assert ready['tick_ms']==3276280 and ready['run_sequence']==ready['last_sequence']==14 and ready['acknowledged']==3594
 assert [ready[w]['raw']['position'] for w in ('right_a','left_b')]==[-482,7]
 # First copied trace is the historical C-B active-STOP generation7,not a C-C trial.
 cross=groups['m72_powered_BOTH_FORWARD_nvrt7k4c']['previous_trace.bin']
 prior=HERE.parent/'M7_2C_B_POWERED_SINGLE/originals/m72_powered_trace_nklqh1i6/trace.bin'
 assert cross==prior.read_bytes() and traces[('m72_powered_BOTH_FORWARD_nvrt7k4c','previous_trace')]['header']['generation']==7
 rows=[];total=updates=accepted=blocked=clamped=window_checks=0;discrepancies=[];metric_rows={};trace_by_gen={}
 for trial in TRIALS:
  gen,command,motion,td,label,fd,duration,start,net,post,last,max_duty,max_ccr,block_expected=trial
  directory=f'm72_powered_{command}_{motion}';seq=gen*2;code,da,db=codec.MOTIONS[command];targets=(30*da,30*db);request=(seq<<8)|code
  t=traces[(td,label)];h=t['header'];rs=t['records'];trace_by_gen[gen]=groups[td][label+'.bin'];reason=3 if gen==15 else 4
  term=start+(809 if gen==15 else duration);count={100:31,500:51,4000:226,3000:67}[duration]
  assert [h[k] for k in ('generation','run_sequence','duration_ms','start_ms','termination_ms','end_ms','count','reason','complete','dropped')]==[gen,seq,duration,start,term,term+500,count,reason,1,0]
  assert h['run_deadline_ms']==start+duration and h['lease_deadline_ms']>=h['run_deadline_ms'] and (h['target_right'],h['target_left'])==targets
  assert [h[k] for k in ('kp_right','ki_right','kp_left','ki_left')]==[4.,10.,4.,10.]
  before=snapshots[(directory,'before')];armed=snapshots[(directory,'armed')]
  after=one(fd) if fd else snapshots[('m72_powered_BOTH_FORWARD_zxzoc861','before')]
  off(before);off(after)
  assert before['last_sequence']==seq-2 and before['trace_generation']==gen-1
  assert armed['state']==1 and armed['acknowledged']==((seq-1)<<8)|1 and armed['last_sequence']==seq-1 and armed['driver_enabled']==armed['stby_commanded']==0
  assert armed['lease_deadline_ms']==h['lease_deadline_ms'] and 0<start-armed['tick_ms']<5000
  assert after['run_sequence']==after['last_sequence']==seq and after['acknowledged']==request and after['run_reason']==reason
  assert [after[k] for k in ('duration_ms','command','target_magnitude','run_start_ms','run_end_ms','run_deadline_ms','trace_generation','trace_count','trace_complete')]==[duration,code,30,start,term,start+duration,gen,count,1]
  base=SYMBOLS['g_m72_input'];ops=ops_by_dir[directory];ws=[(o[1],o[2]) for o in ops if o[0]=='write' and o[1]!=SYMBOLS['g_m72_snapshot_request']]
  assert ws==[(base+16,0),(base+8,duration),(base+12,30),(base+16,request),(base,0),(base+4,((seq-1)<<8)|1),(base+4,request)]+([(base,1)] if gen==15 else [])
  previous=groups[directory]['previous_trace.bin']
  assert previous==(cross if gen==8 else trace_by_gen[gen-1])
  assert next(i for i,o in enumerate(ops) if o[:2]==('read',SYMBOLS['g_m72_trace']) and len(o[2])>96)<next(i for i,o in enumerate(ops) if o[:2]==('write',base+4))
  assert len(rs)==count and rs[0]['tick_ms']==start and rs[-1]['tick_ms']==term+500
  at_term=next(r for r in rs if r['state']==0);initial=[rs[0][w]['position'] for w in ('right_a','left_b')]
  for wi,w in enumerate(('right_a','left_b')):
   assert initial[wi]==before[w]['raw']['position'] and at_term[w]['position']-initial[wi]==net[wi] and rs[-1][w]['position']-at_term[w]['position']==post[wi]
   assert rs[-1][w]['position']==last[wi]
  final_positions=[after[w]['raw']['position'] for w in ('right_a','left_b')]
  if gen==12:
   assert last==(-915,672) and final_positions==[-915,670] and after['tick_ms']==4165110
   discrepancies.append({'generation':12,'kind':'Late count change outside recorded500ms tail;not binary/JSON corruption','wheel':'B','trace_end_ms':term+500,'trace_end_position':672,'later_capture_ms':after['tick_ms'],'later_position':670,'delta_counts':-2,'gap_ms':after['tick_ms']-(term+500),'cause':'UNRESOLVED;no physical mechanism inferred'})
  else:assert final_positions==list(last)
  integrals=[0.,0.];pi_records={};points=[{},{}];local_updates=[0,0];local_blocks=[0,0];last_samples=[None,None]
  for index,r in enumerate(rs):
   total+=1;now=r['tick_ms'];running=now<term
   assert r['generation']==gen and r['run_sequence']==seq and r['state']==(2 if running else 0) and r['reason']==(2 if running else reason) and r['faults']==0
   assert r['control_dt_ms']==(20 if running and index>0 else 0) and r['authorization']==(3 if index==0 else 7 if running else 0)
   if index:assert now-rs[index-1]['tick_ms']==(9 if gen==15 and now==term else 20)
   for wi,w in enumerate(('right_a','left_b')):
    q=r[w];target=targets[wi];sign=1 if target>0 else -1 if target<0 else 0;active=running and target!=0
    assert q['target']==target and q['feedback_flags']==7 and 0<=q['age_ms']<10 and q['sample_count']*10==now-q['age_ms']
    assert abs(q['requested_duty'])<=200 and q['requested_duty']==q['logical_duty'] and q['electrical_duty']==(-1 if wi==0 else 1)*q['logical_duty']
    assert q['compare']==abs(q['logical_duty'])*800//1000<=160 and q['applied_permille']==(sign*q['compare']*1.25 if active else 0.)
    if not target:assert q['position']==initial[wi] and q['measured']==0
    if not active or index==0:
     assert all(q[k]==0 for k in ('error','proportional','integral','unsaturated','requested_duty','logical_duty','electrical_duty','compare','applied_permille'))
     assert q['pi_flags']==int(active) and q['pi_reason']==(4 if active else 6 if running else 5)
    sample_time=now-q['age_ms'];points[wi][sample_time]=q['position']
    if sample_time-100 in points[wi]:
     delta=(q['position']-points[wi][sample_time-100])*(-1 if wi==0 else 1);assert q['measured']==rpm(delta),(gen,index,w,'RPM');window_checks+=1
    if active and index>0:
     assert last_samples[wi] is None or q['sample_count']>last_samples[wi];last_samples[wi]=q['sample_count']
     expected,was_blocked=pi_step(integrals[wi],target,q['measured'],20)
     assert all(q[k]==v for k,v in expected.items()),(gen,index,w,'PI arithmetic')
     assert q['pi_reason']==0;integrals[wi]=expected['integral'];updates+=1;local_updates[wi]+=1
     if was_blocked:blocked+=1;local_blocks[wi]+=1
     else:accepted+=1
     clamped+=int(bool(q['pi_flags']&4))
   if running and index>0:pi_records[now-start]=r
  assert sum(r['state']==0 for r in rs)==26 and tuple(local_blocks)==block_expected
  assert tuple(max(abs(r[w]['logical_duty']) for r in rs) for w in ('right_a','left_b'))==max_duty
  assert tuple(max(r[w]['compare'] for r in rs) for w in ('right_a','left_b'))==max_ccr
  for (d,k),s in snapshots.items():
   if d!=directory or k in ('before','armed'):continue
   assert s['acknowledged']==request and s['run_sequence']==seq and s['duration_ms']==duration and s['command']==code and s['target_magnitude']==30
   if s['state']==2:
    rr=pi_records[((s['tick_ms']-start)//20)*20];assert s['active_mask']==int(da!=0)|(int(db!=0)<<1) and s['driver_enabled']==s['stby_commanded']==1
    for wi,w in enumerate(('right_a','left_b')):
     pi=s[w]['pi'];q=rr[w]
     if not targets[wi]:assert pi['enabled']==0;continue
     assert pi['enabled']==1 and pi['permitted_direction']==(1 if targets[wi]>0 else -1) and pi['target_rpm']==targets[wi]
     assert [pi[n] for n in ('measured_rpm','error_rpm','p_permille','integral_permille','unsaturated_permille','signed_duty_permille')]==[q[n] for n in ('measured','error','proportional','integral','unsaturated','logical_duty')]
     assert pi['elapsed_ms']==20 and pi['target_valid']==pi['feedback_usable']==1 and pi['integration_blocked']==(q['pi_flags']>>1)&1 and pi['integral_limited']==(q['pi_flags']>>2)&1 and pi['saturation']==q['pi_flags']>>8 and pi['reason']==0
     assert s[w]['compare']==q['compare'] and s[w]['applied_permille']==q['applied_permille']
   else:off(s,False);assert s['run_end_ms']==term and s['run_reason']==reason
  active_records=[r for r in rs if r['state']==2 and r['control_dt_ms']>0]
  peaks=[max(abs(r[w]['measured']) for r in active_records) for w in ('right_a','left_b')]
  first5=[next((r['tick_ms']-start for r in active_records if (1 if targets[wi]>0 else -1)*r[w]['measured']>=5),None) if targets[wi] else None for wi,w in enumerate(('right_a','left_b'))]
  overlap=any(all((1 if targets[wi]>0 else -1)*r[w]['measured']>=5 for wi,w in enumerate(('right_a','left_b'))) for r in active_records) if all(targets) else None
  zeros=[next((r['tick_ms']-term for k,r in enumerate(rs) if r['tick_ms']>=term and all(x[w]['measured']==0 for x in rs[k:])),None) for w in ('right_a','left_b')]
  row={'generation':gen,'command':command,'run_sequence':seq,'requested_ms':duration,'actual_ms':term-start,'start_ms':start,'termination_ms':term,'end_ms':term+500,'early_ms':start+duration-term,'reason':reason,'records':count,'complete':1,'dropped':0,'faults':0,
       'initial_positions':initial,'termination_positions':[at_term[w]['position'] for w in ('right_a','left_b')],'running_net_counts':list(net),'post_tail_net_counts':list(post),'trace_end_positions':list(last),'late_capture_positions':final_positions,'late_capture_tick_ms':after['tick_ms'],
       'peak_running_abs_RPM':peaks,'max_logical_abs_permille':list(max_duty),'max_CCR':list(max_ccr),'max_feedback_age_ms':[max(r[w]['age_ms'] for r in rs) for w in ('right_a','left_b')],
       'PI_updates':local_updates,'blocked_integral_steps':local_blocks,'first_estimated_5RPM_ms':first5,'both_directional_estimates_at_least5_in_same_running_record':overlap,'sustained_zero_estimated_RPM_after_ms':zeros,
       'startup_movement_result':'FAIL — A no sustained startup' if gen==9 else 'Diagnostic A only,not dual trial' if gen==10 else 'Observed encoder movement both directions as commanded;not reliability acceptance',
       'PI_deadline_STOP_output_result':'PASS','trace_sha256':digest(trace_by_gen[gen]),'trace_provenance':f'{td}/{label}.bin'}
  if gen in (13,14):
   row['tracking_metrics']=[cb.metrics(rs,start,w,targets[wi]) for wi,w in enumerate(('right_a','left_b'))]
   for wi,w in enumerate(('right_a','left_b')):row['tracking_metrics'][wi]['maximum_duty_percent']=max(abs(r[w]['logical_duty']) for r in active_records)/10
   window=[r for r in active_records if 2000<=r['tick_ms']-start<=3980];assert len(window)==100
   sign=1 if gen==13 else -1;diffs=[sign*(r['right_a']['measured']-r['left_b']['measured']) for r in window]
   row['wheel_mismatch']={'directional_mean_A_minus_B_RPM':statistics.mean(diffs),'mean_absolute_RPM':statistics.mean(abs(x) for x in diffs),'maximum_absolute_RPM':max(abs(x) for x in diffs),'RMSE_RPM':math.sqrt(statistics.mean(x*x for x in diffs)),'mean_absolute_percent_target':statistics.mean(abs(x) for x in diffs)/30*100,'first5_difference_ms':first5[0]-first5[1]};metric_rows[gen]=row
  rows.append(row)
 assert (total,updates,accepted,blocked,clamped)==(754,1052,1037,15,0)
 # Metrics independently recomputed above; supplied rounded values are comparisons.
 expected=[(29.618571,1.271430,.432390,.576584,1320,15.515,16.5,200),(29.511428,1.628573,.415604,.641427,1400,14.637,15.,80),(-29.700000,1.000001,.329192,.445385,1140,15.369,19.6,300),(-29.515714,1.614287,.452158,.662556,1360,14.754,15.2,80)]
 for (row,wi),values in zip([(metric_rows[g],wi) for g in (13,14) for wi in (0,1)],expected):
  m=row['tracking_metrics'][wi];keys=('signed_mean_rpm','relative_mean_error_percent','population_std_rpm','rmse_rpm','observed_settling_ms','mean_duty_percent','maximum_duty_percent')
  assert all(math.isclose(m[k],v,abs_tol=.000001,rel_tol=0) for k,v in zip(keys,values))
  assert row['first_estimated_5RPM_ms'][wi]==values[-1] and m['within_27_33_percent']==100 and math.isclose(m['overshoot_percent'],1.428566,abs_tol=.000001)
 expected_mismatch=[(.107143,.287143,.857143,.390447,.957143,120),(.184286,.330000,1.285715,.471429,1.100000,220)]
 for gen,vals in zip((13,14),expected_mismatch):assert all(math.isclose(v,x,abs_tol=.000001,rel_tol=0) for v,x in zip(metric_rows[gen]['wheel_mismatch'].values(),vals))
 for row,first in zip(rows[3:5],([340,80],[240,80])):assert row['first_estimated_5RPM_ms']==first and row['both_directional_estimates_at_least5_in_same_running_record']
 assert not rows[1]['both_directional_estimates_at_least5_in_same_running_record'] and rows[1]['first_estimated_5RPM_ms'][0] is None
 active_dir='m72_powered_BOTH_FORWARD_9n8n62pm';active=[snapshots[(active_dir,k)] for k in ('observe_01','active_stop_after','observe_02')]
 assert [s['tick_ms'] for s in active]==[4701958,4702778,4703578] and [s['state'] for s in active]==[2,0,0] and [s['acknowledged'] for s in active]==[7694]*3
 assert rows[-1]['sustained_zero_estimated_RPM_after_ms']==[200,180]
 assert one('m72_powered_capture_l_2x6apd')['tick_ms']==4711879
 final=[one(d) for d in ('m72_powered_stop_vfnql6pn','m72_powered_capture_w5mi9rb2','m72_powered_capture_b22oofc8')]
 assert [s['tick_ms'] for s in final]==[4785772,4786577,4789456]
 for s in final:
  off(s);assert s['run_sequence']==s['last_sequence']==30 and s['acknowledged']==7694 and s['reason']==s['run_reason']==3
  assert [s[w]['raw']['position'] for w in ('right_a','left_b')]==[-1260,1053] and all(s[w]['speed']['rpm']==0 for w in ('right_a','left_b'))
 for w in ('right_a','left_b'):
  assert final[2][w]['raw']['samples']-final[1][w]['raw']['samples']==288 and final[2][w]['raw']['tick_ms']-final[1][w]['raw']['tick_ms']==2880
 assert [(o[1],o[2]) for o in ops_by_dir['m72_powered_stop_vfnql6pn'] if o[0]=='write' and o[1]!=SYMBOLS['g_m72_snapshot_request']]==[(SYMBOLS['g_m72_input'],1)]
 if artifacts:
  for name,(es,bs) in ARTIFACTS.items():
   prefix=ROOT/'firmware/stm32_controller'/name/('STM32_GPIO_Register_'+name);elf=prefix.with_suffix('.elf');binary=prefix.with_suffix('.bin')
   assert digest(elf.read_bytes())==es and digest(binary.read_bytes())==bs
   assert codec.inspect('logic' if name.endswith('Logic_Bench') else 'powered',elf)['symbols']==SYMBOLS
   with tempfile.TemporaryDirectory(prefix='m72cc_offline_') as temp:
    out=Path(temp)/'image.bin';subprocess.run([codec.transport.transport.find_tool('arm-none-eabi-objcopy'),'-O','binary',str(elf),str(out)],check=True);assert out.read_bytes()==binary.read_bytes()
 return {'classification':'M7.2C-C — Conditional Hardware PASS (Dual Motor Closed-Loop PI, Unloaded Bench, with Known Intermittent Startup Limitation)',
 'original_files':812,'original_bytes':3303404,'hardware_evidence_files':811,'hardware_evidence_bytes':3294544,'auxiliary_files':1,'auxiliary_bytes':8860,'source_directories':26,'snapshot_count':41,'snapshot_IDs':list(range(45,86)),
 'trace_acquisitions':15,'C_C_unique_trials':8,'C_C_unique_records':754,'prior_C_B_gen7_carryover_acquisition':1,'all_archived_unique_generations':[7,8,9,10,11,12,13,14,15],'unique_records_including_prior_CB':822,'duplicate_trace_acquisitions':6,'all_acquisition_records_including_duplicates':sum(len(t['records']) for t in traces.values()),
 'PI_updates':updates,'accepted_integral_steps':accepted,'blocked_integral_steps':blocked,'integral_clamp_events':clamped,'encoder100ms_endpoint_reconstructions':window_checks,'RAM_uploads':reads,'RAM_writes':writes,'probe_voltage_reports':dict(voltages),'host_CLI_seconds_range':[min(latencies),max(latencies)],
 'trials':rows,'trace_copy_groups':[{'sha256':k,'acquisitions':v} for k,v in sorted(copies.items())],
 'STOP_reason_enum':e['MR_STOP'],'STOP_command_enum':e['MC_STOP'],'active_STOP_ACK':7694,'STOP_semantics':'level stop=1,prior BOTH_FORWARD run30 ACK retained,no new request sequence',
 'final_stationary_capture_delta_ms':2879,'final_raw_timestamp_delta_ms':2880,'final_raw_sample_delta':288,
 'artifact_sha256':{k:{'elf':v[0],'bin':v[1]} for k,v in ARTIFACTS.items()},'missing_files':[],
 'scope_discrepancies':discrepancies,'startup_failure_generations':[9],'firmware_fault_flags_during_startup_failure':0,
 'root_cause':'UNPROVEN;startup torque/rotor position/friction,supply transients or intermittent electrical issues remain possibilities,not conclusions',
 'ground_motion_gate':['Resolve or adequately mitigate intermittent startup','Bounded startup/no-motion detection','Persistent wheel speed mismatch detection when appropriate','Global shutdown if one commanded wheel fails to move','Explicit recovery/re-arm semantics','Further source and loaded-motion assessment'],
 'next_stage':'Review before M7.2D;no M7.3/M7.4 implementation or ground-motion authorization'}
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for flag in ('originals','artifacts','preservation','write-report'):ap.add_argument('--'+flag,action='store_true')
 args=ap.parse_args();result=audit(args.originals,args.artifacts);p=HERE/'audit.json'
 if args.write_report:p.write_text(json.dumps(result,indent=2)+'\n')
 else:assert json.loads(p.read_text())==result,'Derived audit differs;inspect discrepancy,not originals'
 if args.preservation:
  saved=json.loads((HERE/'preservation.json').read_text())
  for item in saved['preserved_entry_files']:assert digest((ROOT/item['path']).read_bytes())==item['sha256'],item['path']
  print('PASS task-entry preservation:',len(saved['preserved_entry_files']))
 print('PASS offline C-C:812 originals,41 frozen frames,8 C-C trials/754records,1052 PI updates(15blocked);gen9 startup FAIL preserved;gen12 lateB-2counts recorded')
 print('No hardware calls. Conditional unloaded scope only;known startup limitation and ground gate remain.')
if __name__=='__main__':main()
