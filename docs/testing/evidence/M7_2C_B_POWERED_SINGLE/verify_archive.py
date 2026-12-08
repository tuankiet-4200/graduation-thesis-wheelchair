#!/usr/bin/env python3
"""Offline powered PI evidence audit. Archived device commands are DATA, never run.

--artifacts uses local nm/objcopy only. No builds, probe access or implementation
changes. --write-report creates this archive's derived audit, not original data.
"""
import argparse
from collections import Counter,defaultdict
import hashlib
import json
import math
from pathlib import Path
import re
import statistics
import struct
import subprocess
import sys
import tempfile
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT/'tools'))
import m72_pi as codec
SHA='12a1b882f21ec2ad1dcd97ece66fda44ebeadce9382770685685bc2d8c9a6638'
SYMBOLS={'g_m72_input':0x2000a448,'g_m72_snapshot':0x2000a018,'g_m72_snapshot_request':0x2000a010,'g_m72_status':0x2000a230,'g_m72_trace':0x20000030}
ARTIFACTS={
 'M72_PI_Logic_Bench':('aedaa60a477ad53b802436915426f31a9916559357a0bb858b3e852e10383df9','a47cfe75d0abce5f3741b9b2002606d94779f45757fbd68f4f9e39cb581e2503'),
 'M72_PI_Powered_Bench':(SHA,'708045088042119b048e63d4d9a8e565cbc18a883c4ef2d27b2aba44d954834e')}
# command,motion dir suffix,trace suffix,final suffix,duration,start,termination,
# active initial/termination/final positions,max CCR,max age
TRIALS=[
 ('RIGHT_FORWARD','7wn502yw','ktkki8bp','4kxqp9ur',100,212497,212597,0,-1,0,113,7),
 ('RIGHT_FORWARD','ixrglf4n','jz8lrj6h','hlt7thfs',500,351588,352088,0,-131,-149,153,8),
 ('RIGHT_FORWARD','sv0ycmf4','job1zwpt','vibnsgyh',4000,524732,528732,-149,-2598,-2628,159,2),
 ('RIGHT_BACKWARD','xa0inn08','vaz2zdqi','_hv5uqp8',4000,719563,723563,-2628,-159,-132,124,3),
 ('LEFT_FORWARD','nevelmaz','2je84aib','c2qxaryf',4000,903905,907905,0,2482,2520,119,5),
 ('LEFT_BACKWARD','2_fawi6v','8nv1tk54','qp0iqruz',4000,1027223,1031223,2520,42,7,122,3),
 ('RIGHT_FORWARD','ozh2i2mk','nklqh1i6','e_vjqlfo',3000,1143737,1144560,-132,-461,-482,140,7)]
def digest(b):return hashlib.sha256(b).hexdigest()
def f32(x):return struct.unpack('<f',struct.pack('<f',x))[0]
def rpm(delta,dt=100):
 rps=f32(f32(f32(f32(delta)/f32(dt))*1000.)/1400.)
 return f32(rps*60.)
def enums(path):
 out={}
 for g in re.findall(r'enum\s*\{([^}]+)\}',path.read_text(),re.S):
  n=0
  for token in g.split(','):
   s=token.strip().split('=')
   if not s[0]:continue
   if len(s)==2:n=int(s[1],0)
   out[s[0].strip()]=n;n+=1
 return out

def pi_step(previous,target,measured,dt):
 sign=1 if target>0 else -1;err=f32(abs(target)-f32(sign*measured));proportional=f32(4.*err)
 increment=f32(f32(10.*f32(dt*f32(.001)))*err);unbounded=f32(previous+increment);candidate=min(200.,max(0.,unbounded))
 proposed=f32(proportional+candidate);blocked=(proposed>200 and candidate>previous) or (proposed<0 and candidate<previous)
 integral=previous if blocked else candidate;raw=f32(proportional+integral)
 duty=sign*int(min(200.,max(0.,raw)));sat=1 if raw<=0 else 2 if raw>=200 else 0
 flags=1|(int(blocked)<<1)|(int(candidate!=unbounded)<<2)|(sat<<8)
 return {'error':err,'proportional':proportional,'integral':integral,'unsaturated':raw,'logical_duty':duty,'pi_flags':flags},blocked

def metrics(records,start,wheel,target):
 sign=1 if target>0 else -1
 active=[r for r in records if r['state']==2 and r['control_dt_ms']>0]
 window=[r for r in active if 2000<=r['tick_ms']-start<=3980];assert len(window)==100
 values=[sign*r[wheel]['measured'] for r in window]
 settling=next((r['tick_ms']-start for i,r in enumerate(active) if len(active)-i>=25 and all(27<=sign*x[wheel]['measured']<=33 for x in active[i:])),None)
 return {'window_ms':[2000,3980],'samples':100,'target_rpm':target,'signed_mean_rpm':sign*statistics.mean(values),
 'relative_mean_error_percent':abs(statistics.mean(values)-30)/30*100,'population_std_rpm':statistics.pstdev(values),
 'rmse_rpm':math.sqrt(statistics.mean((v-30)**2 for v in values)),
 'overshoot_percent':max(0.,(max(sign*r[wheel]['measured'] for r in active)-30)/30*100),
 'observed_settling_ms':settling,'mean_duty_percent':statistics.mean(abs(r[wheel]['logical_duty']) for r in window)/10,
 'within_27_33_percent':100*sum(27<=v<=33 for v in values)/len(values)}

def audit(originals=False,artifacts=False):
 m=json.loads((HERE/'manifest.json').read_text());entries=m['original_files']
 assert len(entries)==m['original_file_count']==827 and m['original_bytes']==4175066
 assert len(m['source_directories'])==27 and len(m['standalone_files'])==2 and not m['missing_source_paths']
 assert {str(p.relative_to(HERE)) for p in (HERE/'originals').rglob('*') if p.is_file()}=={i['archive_path'] for i in entries}
 groups=defaultdict(dict);files={}
 for i in entries:
  data=(HERE/i['archive_path']).read_bytes();assert len(data)==i['bytes'] and digest(data)==i['sha256'],i['archive_path']
  if originals:assert Path(i['source_path']).read_bytes()==data,i['source_path']
  files[i['source_path']]=data
  if i['source_directory']:groups[Path(i['source_directory']).name][Path(i['source_path']).name]=data
 assert sum(i['bytes'] for i in entries)==4175066
 e=enums(ROOT/'firmware/stm32_controller/M7PIBench/Inc/pi_bench.h');p=enums(ROOT/'firmware/stm32_controller/SpeedControl/Inc/pi_speed.h')
 assert (e['MR_STOP'],e['MR_DEADLINE'],e['MC_STOP'],e['MC_DISABLE'],p['PI_STOPPED'],p['PI_RESET'])==(3,4,2,3,5,6)
 assert (codec.VERSION,codec.SIZE,codec.RECORD_SIZE,codec.CAPACITY,codec.TRACE_SIZE)==(459266,536,176,232,40928)
 flash=re.sub(r'\x1b\[[0-9;]*m','',files['/tmp/m72-powered-flash.eX1fNZ.log'].decode())
 for s in ('STM32CubeProgrammer v2.23.0','37FF71064E57343643E71443','3.30V','0x413','512 KBytes','STM32_GPIO_Register_M72_PI_Powered_Bench.elf','File download complete','Download verified successfully','Software reset is performed'):assert s in flash,s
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
 assert len(snapshots)==44 and len(traces)==13 and len(copies)==7
 ordered=sorted(snapshots.values(),key=lambda s:s['snapshot_id']);assert [s['snapshot_id'] for s in ordered]==list(range(1,45)) and all(x['tick_ms']<y['tick_ms'] for x,y in zip(ordered,ordered[1:]))
 def one(d):
  rows=[s for (n,_),s in snapshots.items() if n==d];assert len(rows)==1;return rows[0]
 def off(s,stationary=True):
  codec.idle(s,stationary)
  for wheel in ('right_a','left_b'):assert s[wheel]['pi']['integral_permille']==s[wheel]['applied_permille']==s[wheel]['electrical_duty']==0
 boot=[one(d) for d in ('m72_powered_boot_ihydjisv','m72_powered_capture_98ch1wny','m72_powered_capture_7lhhz2tu')]
 assert [s['tick_ms'] for s in boot]==[11523,13568,16451]
 assert [s['right_a']['raw']['samples'] for s in boot]==[1152,1356,1645]
 for s in boot:
  off(s);assert s['last_sequence']==s['acknowledged']==s['run_sequence']==0
  for w in ('right_a','left_b'):assert s[w]['raw']['position']==s[w]['speed']['rpm']==0
 assert any(o[:2]==('read',SYMBOLS['g_m72_input']) and struct.unpack('<5I',o[2])==(1,0,100,30,0) for o in ops_by_dir['m72_powered_boot_ihydjisv'])
 rows=[];total=updates=accepted=blocked=clamped=window_checks=0
 for gen,trial in enumerate(TRIALS,1):
  command,motion,trace,final,duration,start,termination,initial,at_stop,last,max_ccr,max_age=trial
  directory=f'm72_powered_{command}_{motion}';td=f'm72_powered_trace_{trace}';fd=f'm72_powered_capture_{final}';seq=2*gen;code,target_a,target_b=codec.MOTIONS[command];request=(seq<<8)|code
  targets=(30*target_a,30*target_b);wi=0 if target_a else 1;wheel=('right_a','left_b')[wi];inactive=('left_b','right_a')[wi];target=targets[wi];sign=1 if target>0 else -1
  t=traces[(td,'trace')];h=t['header'];rs=t['records'];count={100:31,500:51,4000:226,3000:68}[duration];reason=3 if gen==7 else 4
  assert [h[k] for k in ('generation','run_sequence','duration_ms','start_ms','termination_ms','end_ms','count','reason','complete','dropped')]==[gen,seq,duration,start,termination,termination+500,count,reason,1,0]
  assert h['run_deadline_ms']==start+duration and h['lease_deadline_ms']>=h['run_deadline_ms'] and (h['target_right'],h['target_left'])==targets
  assert [h[k] for k in ('kp_right','ki_right','kp_left','ki_left')]==[4.,10.,4.,10.]
  before=snapshots[(directory,'before')];armed=snapshots[(directory,'armed')];after=one(fd);off(before);off(after)
  assert before['last_sequence']==seq-2 and before['trace_generation']==gen-1
  assert armed['state']==1 and armed['acknowledged']==((seq-1)<<8)|1 and armed['last_sequence']==seq-1 and armed['driver_enabled']==armed['stby_commanded']==0
  assert armed['lease_deadline_ms']==h['lease_deadline_ms'] and 0<start-armed['tick_ms']<5000
  assert after['run_sequence']==after['last_sequence']==seq and after['acknowledged']==request and after['run_reason']==reason
  assert [after[k] for k in ('duration_ms','command','target_magnitude','run_start_ms','run_end_ms','run_deadline_ms','trace_generation','trace_count','trace_complete')]==[duration,code,30,start,termination,start+duration,gen,count,1]
  base=SYMBOLS['g_m72_input'];ws=[(o[1],o[2]) for o in ops_by_dir[directory] if o[0]=='write' and o[1]!=SYMBOLS['g_m72_snapshot_request']]
  expected=[(base+16,0),(base+8,duration),(base+12,30),(base+16,request),(base,0),(base+4,((seq-1)<<8)|1),(base+4,request)]+([(base,1)] if gen==7 else [])
  assert ws==expected,(directory,ws)
  if gen>1:
   prev_td=f'm72_powered_trace_{TRIALS[gen-2][2]}';assert groups[directory]['previous_trace.bin']==groups[prev_td]['trace.bin']
   ops=ops_by_dir[directory];assert next(i for i,o in enumerate(ops) if o[:2]==('read',SYMBOLS['g_m72_trace']) and len(o[2])>96)<next(i for i,o in enumerate(ops) if o[:2]==('write',base+4))
  assert len(rs)==count and rs[0]['tick_ms']==start and rs[-1]['tick_ms']==termination+500
  assert (rs[0][wheel]['position'],next(r[wheel]['position'] for r in rs if r['state']==0),rs[-1][wheel]['position'])==(initial,at_stop,last)
  assert after[wheel]['raw']['position']==last and before[wheel]['raw']['position']==initial
  fixed=before[inactive]['raw']['position'];assert after[inactive]['raw']['position']==fixed
  pi_integral=0.;pi_records={};points={};local_accepted=local_blocked=0;ended=False;last_samples=None
  for index,r in enumerate(rs):
   total+=1;now=r['tick_ms'];running=now<termination
   assert r['generation']==gen and r['run_sequence']==seq and r['state']==(2 if running else 0) and r['reason']==(2 if running else reason) and r['faults']==0
   assert r['control_dt_ms']==(20 if running and index>0 else 0) and r['authorization']==(3 if index==0 else 7 if running else 0)
   if index:assert now-rs[index-1]['tick_ms']==(3 if gen==7 and now==termination else 20)
   if not running and not ended:assert now==termination;ended=True
   for j,name in enumerate(('right_a','left_b')):
    q=r[name];assert q['target']==targets[j] and q['feedback_flags']==7 and 0<=q['age_ms']<10 and q['sample_count']*10==now-q['age_ms']
    assert abs(q['requested_duty'])<=200 and q['requested_duty']==q['logical_duty'] and q['electrical_duty']==(-1 if j==0 else 1)*q['logical_duty']
    assert q['compare']==abs(q['logical_duty'])*800//1000<=160 and q['applied_permille']==(sign*q['compare']*1.25 if running and j==wi else 0.)
    if name==inactive:assert q['position']==fixed and q['measured']==0
    if not running or name==inactive or index==0:
     assert all(q[k]==0 for k in ('error','proportional','integral','unsaturated','requested_duty','logical_duty','electrical_duty','compare','applied_permille'))
     assert q['pi_flags']==int(running and name==wheel) and q['pi_reason']==(4 if running and name==wheel else 6 if running else 5)
   q=r[wheel];sample_time=now-q['age_ms'];points[sample_time]=q['position']
   if sample_time-100 in points:
    delta=(q['position']-points[sample_time-100])*(-1 if wi==0 else 1)
    assert q['measured']==rpm(delta),(gen,index,'encoder RPM');window_checks+=1
   if running and index>0:
    assert last_samples is None or q['sample_count']>last_samples;last_samples=q['sample_count']
    expected_pi,was_blocked=pi_step(pi_integral,target,q['measured'],20)
    assert all(q[k]==v for k,v in expected_pi.items()),(gen,index,'PI arithmetic',q,expected_pi)
    assert q['pi_reason']==0;pi_integral=expected_pi['integral'];updates+=1
    if was_blocked:blocked+=1;local_blocked+=1
    else:accepted+=1;local_accepted+=1
    clamped+=int(bool(q['pi_flags']&4));pi_records[now-start]=r
  assert sum(r['state']==0 for r in rs)==26
  assert max(r[wheel]['compare'] for r in rs)==max_ccr and max(r[w]['age_ms'] for r in rs for w in ('right_a','left_b'))==max_age
  for (d,label),s in snapshots.items():
   if d!=directory or label in ('before','armed'):continue
   assert s['acknowledged']==request and s['run_sequence']==seq and s['duration_ms']==duration and s['command']==code and s['target_magnitude']==30
   if s['state']==2:
    rr=pi_records[((s['tick_ms']-start)//20)*20];q=rr[wheel];pi=s[wheel]['pi']
    assert s['active_mask']==1<<wi and s['driver_enabled']==s['stby_commanded']==1 and pi['enabled']==1 and pi['permitted_direction']==sign and pi['target_rpm']==target
    assert [pi[k] for k in ('measured_rpm','error_rpm','p_permille','integral_permille','unsaturated_permille','signed_duty_permille')]==[q[k] for k in ('measured','error','proportional','integral','unsaturated','logical_duty')]
    assert pi['elapsed_ms']==20 and pi['target_valid']==pi['feedback_usable']==1 and pi['integration_blocked']==(q['pi_flags']>>1)&1 and pi['integral_limited']==(q['pi_flags']>>2)&1 and pi['saturation']==q['pi_flags']>>8 and pi['reason']==0
    assert s[wheel]['compare']==q['compare'] and s[wheel]['applied_permille']==q['applied_permille']
   else:off(s,False);assert s['run_end_ms']==termination and s['run_reason']==reason
  zero_delay=next((r['tick_ms']-termination for k,r in enumerate(rs) if r['tick_ms']>=termination and all(x[wheel]['measured']==0 for x in rs[k:])),None)
  row={'command':command,'generation':gen,'run_sequence':seq,'target_rpm':target,'duration_ms':duration,'start_ms':start,'termination_ms':termination,'end_ms':termination+500,'actual_ms':termination-start,'before_deadline_ms':start+duration-termination,'reason':reason,'records':count,'tail_ms':500,'dropped':0,'faults':0,
       'initial_position':initial,'termination_position':at_stop,'final_position':last,'running_net_counts':at_stop-initial,'post_termination_net_counts':last-at_stop,
       'peak_running_abs_rpm':max(abs(r[wheel]['measured']) for r in rs if r['state']==2),'max_logical_abs_permille':max(abs(r[wheel]['logical_duty']) for r in rs),'max_compare':max_ccr,'max_applied_abs_permille':max(abs(r[wheel]['applied_permille']) for r in rs),'max_feedback_age_ms':max_age,'sustained_zero_estimated_RPM_after_ms':zero_delay,'PI_updates':len(pi_records),'accepted_integral_steps':local_accepted,'blocked_integral_steps':local_blocked,'trace_sha256':digest(groups[td]['trace.bin'])}
  if duration==4000:row['tracking_metrics']=metrics(rs,start,wheel,target)
  if gen==1:
   assert min(r[wheel]['position'] for r in rs)==-1 and max(r[wheel]['position'] for r in rs)==0 and after[wheel]['raw']['position']==0
   row['operator_observation']='No visible rotation;partial PI/PWM/deadline verification only,one-count excursion cause unproven'
  elif gen==2:row['operator_observation']='Actual visible rotation explicitly reported;not independent RPM or instrumented electrical measurement'
  else:row['operator_observation']='Powered hardware trial per user account;encoder-derived motion,not independent visual RPM or instrumented electrical measurement'
  rows.append(row)
 assert total==1054 and updates==865 and accepted+blocked==updates and blocked==1
 expected_metrics=[(29.717143,.942858,.285700,.402036,1120,15.506),(-29.562857,1.457144,.484798,.652781,1380,15.277),(29.515714,1.614287,.418401,.639994,1320,14.646),(-29.451428,1.828573,.383709,.669450,1360,14.756)]
 for row,expected in zip(rows[2:6],expected_metrics):
  v=row['tracking_metrics'];keys=('signed_mean_rpm','relative_mean_error_percent','population_std_rpm','rmse_rpm','observed_settling_ms','mean_duty_percent')
  assert all(math.isclose(v[k],x,abs_tol=0.000001,rel_tol=0) for k,x in zip(keys,expected)) and v['within_27_33_percent']==100 and math.isclose(v['overshoot_percent'],1.428566,abs_tol=0.000001)
 active_dir='m72_powered_RIGHT_FORWARD_ozh2i2mk';active=[snapshots[(active_dir,label)] for label in ('observe_01','active_stop_after','observe_02')]
 assert [s['tick_ms'] for s in active]==[1144091,1144908,1145726] and [s['state'] for s in active]==[2,0,0] and [s['acknowledged'] for s in active]==[3594]*3
 assert active[0]['right_a']['logical_duty']==102 and active[0]['right_a']['compare']==81 and one('m72_powered_capture_e_vjqlfo')['tick_ms']==1158649
 assert rows[-1]['sustained_zero_estimated_RPM_after_ms']==180
 final=[one(d) for d in ('m72_powered_stop_2ax_6q4o','m72_powered_capture_lwl49dzz','m72_powered_capture_vu508rn7')]
 assert [s['tick_ms'] for s in final]==[1228037,1228923,1231783]
 for s in final:
  off(s);assert s['run_sequence']==s['last_sequence']==14 and s['acknowledged']==3594 and s['reason']==s['run_reason']==3
  assert [s[w]['raw']['position'] for w in ('right_a','left_b')]==[-482,7] and all(s[w]['speed']['rpm']==0 for w in ('right_a','left_b'))
 delta_samples=final[2]['right_a']['raw']['samples']-final[1]['right_a']['raw']['samples'];delta_raw=final[2]['right_a']['raw']['tick_ms']-final[1]['right_a']['raw']['tick_ms']
 assert final[2]['tick_ms']-final[1]['tick_ms']==2860 and delta_raw==2860 and delta_samples==286
 assert [(o[1],o[2]) for o in ops_by_dir['m72_powered_stop_2ax_6q4o'] if o[0]=='write' and o[1]!=SYMBOLS['g_m72_snapshot_request']]==[(SYMBOLS['g_m72_input'],1)]
 if artifacts:
  for name,(es,bs) in ARTIFACTS.items():
   prefix=ROOT/'firmware/stm32_controller'/name/('STM32_GPIO_Register_'+name);elf=prefix.with_suffix('.elf');binary=prefix.with_suffix('.bin')
   assert digest(elf.read_bytes())==es and digest(binary.read_bytes())==bs
   assert codec.inspect('logic' if name.endswith('Logic_Bench') else 'powered',elf)['symbols']==SYMBOLS
   with tempfile.TemporaryDirectory(prefix='m72cb_offline_') as temp:
    out=Path(temp)/'image.bin';subprocess.run([codec.transport.transport.find_tool('arm-none-eabi-objcopy'),'-O','binary',str(elf),str(out)],check=True);assert out.read_bytes()==binary.read_bytes()
 return {'classification':'M7.2C-B — Conditional Hardware PASS (Single Motor Closed-Loop PI, Unloaded Bench)',
 'original_file_count':827,'original_bytes':4175066,'hardware_evidence_files_excluding_auxiliary':826,'hardware_evidence_bytes_excluding_auxiliary':4167230,'auxiliary_analysis_files':1,'auxiliary_analysis_bytes':7836,
 'source_directory_count':27,'standalone_files':2,'snapshot_count':44,'snapshot_IDs':list(range(1,45)),'trace_acquisitions':13,'unique_trials':7,'previous_trace_duplicate_acquisitions':6,'unique_records':total,
 'all_acquisition_records_including_duplicates':total+sum(len(traces[(f'm72_powered_{t[0]}_{t[1]}','previous_trace')]['records']) for t in TRIALS[1:]),
 'active_PI_updates':updates,'accepted_integral_steps':accepted,'blocked_integral_steps':blocked,'integral_clamp_events':clamped,'encoder_100ms_window_reconstructions':window_checks,
 'RAM_upload_transactions':reads,'RAM_write_transactions':writes,'probe_voltage_reports':dict(voltages),'host_CLI_seconds_range':[min(latencies),max(latencies)],
 'trials':rows,'trace_copy_groups':[{'sha256':h,'acquisitions':v} for h,v in sorted(copies.items())],
 'STOP_reason_enum':e['MR_STOP'],'deadline_reason_enum':e['MR_DEADLINE'],'STOP_command_enum':e['MC_STOP'],'active_STOP_ACK':3594,'active_STOP_semantics':'mailbox.stop=1;prior RIGHT_FORWARD request (14<<8)|10 and sequence14 retained;not STOP latency',
 'final_stationary_capture_delta_ms':2860,'final_stationary_raw_timestamp_delta_ms':delta_raw,'final_stationary_sample_delta':delta_samples,
 'artifact_sha256':{k:{'elf':v[0],'bin':v[1]} for k,v in ARTIFACTS.items()},'missing_files':[],'inconsistent_evidence':[],
 'limitations':['100ms trial had no observed rotation;one-count excursion cause not established','Encoder-derived RPM uses nominal1400CPR;no independent speed calibration','Register/commanded outputs are not measured electrical waveforms','Observed settling and zero-estimated-RPM times are not independently measured mechanical response','No simultaneous dual-motor,loaded,ground-motion or physical fault-injection verification','Source/LM2596 simultaneous startup,current,sag,thermal and protection adequacy remain unverified','Static GPIO/supply acceptable per operator,no exact numerical readings supplied','Gains provisionally accepted only for single-motor unloaded bench'],
 'next_stage':'M7.2C-C Powered Dual Motor PI Testing requires separate source capability/protection review;not authorized or implemented here'}

def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for flag in ('originals','artifacts','preservation','write-report'):ap.add_argument('--'+flag,action='store_true')
 args=ap.parse_args();result=audit(args.originals,args.artifacts);target=HERE/'audit.json'
 if args.write_report:target.write_text(json.dumps(result,indent=2)+'\n')
 else:assert json.loads(target.read_text())==result,'Audit differs;inspect discrepancy rather than silently rewriting'
 if args.preservation:
  saved=json.loads((HERE/'preservation.json').read_text())
  for item in saved['preserved_entry_files']:assert digest((ROOT/item['path']).read_bytes())==item['sha256'],item['path']
  print('PASS unchanged task-entry files:',len(saved['preserved_entry_files']))
 print('PASS offline M7.2C-B:827 originals incl auxiliary;44 frozen snapshots;7 unique traces/1054 records;865 binary32 PI updates;4x100 tracking samples;STOP/final stationary PASS')
 print('No hardware operations;conditional single-motor unloaded scope only.')
if __name__=='__main__':main()
