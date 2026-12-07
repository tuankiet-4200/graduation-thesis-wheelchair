#!/usr/bin/env python3
"""Offline M7.1 evidence integrity/sequence/arithmetic audit. NEVER accesses a probe.

Decoders are used as pure local functions. Physical observations and independent
accuracy remain separate from encoder-derived calculations. No firmware writes.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import statistics
import struct
import sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT/'tools'))
import m71c_powered_speed as codec
SHA='d79ff01a1e3fa42655106d773aa715728c76e987e72de4cdfb0a0d260858159b'
SYMBOLS={'g_m71c_input':0x200001d8,'g_m71c_status':0x20008608,'g_m71c_snapshot':0x200084b8,
         'g_m71c_snapshot_request':0x200084b0,'g_m71c_trace':0x200001f0}
# Session labels are provenance groups, not inferred reset causes.
TRIALS=[
 ('S1','A_FORWARD',100,'rxrdl1f8','5d0xbjpx','3ke53h_5',93),
 ('S1','A_REVERSE',100,'6q1da696','xbzvmyc6','2dumews9',-85),
 ('S1','B_FORWARD',100,'6mskwnx6','t2b_7hqo','93zan7ei',124),
 ('S1','B_REVERSE',100,'h931nyy5','womxrhyw','a7dlc24k',-128),
 ('S1','A_FORWARD',500,'0ipyquqz','i0mk5nxh','c3m6puz5',486),
 ('S1','B_FORWARD',500,'6unhj471','tt9az2ss','lqvvb0rt',536),
 ('S3','A_FORWARD',4000,'wmbvp7uh','0drkoa7l','52ypok1m',3817),
 ('S3','A_REVERSE',4000,'og40vbsi','k15pfpax','u1b24z6h',-3733),
 ('S3','B_FORWARD',4000,'hqbxisnv','15o29n36','ol76nn77',4058),
 ('S3','B_REVERSE',4000,'qkgjkbvn','px0666tk','s8q3a_46',-4034),
 ('S3','A_FORWARD',3000,'5vae5amo','kxc98f72','33qn755n',784),
 ('S3','B_FORWARD',3000,'p3l7azr9','gnp8i9m9','q8pp667o',849),
]
def payload(item):
 return bytes.fromhex(item['data']) if item['encoding']=='hex' else item['data'].encode('utf-8')
def audit(originals=False):
 raw=(HERE/'archive.json').read_bytes();a=json.loads(raw);m=json.loads((HERE/'manifest.json').read_bytes())
 assert hashlib.sha256(raw).hexdigest()==m['archive_sha256']
 prior=HERE.parent/'M7_1C_A_STATIONARY';prior_report=json.loads((prior/'audit.json').read_bytes())
 for entry in prior_report['manifest']:
  data=(prior/entry['archive']).read_bytes();assert len(data)==entry['bytes'] and hashlib.sha256(data).hexdigest()==entry['sha256']
 for index in (1,2):
  d=codec.speed.decode((prior/f'originals/snapshot_{index}.bin').read_bytes(),index)
  assert d==prior_report['decoded_snapshots'][index-1] and d['publish_seq']==2*index
 entries={};runs={};snapshots={};traces={};operations={};snapshot_total=0
 for index,run in enumerate(a['source_directories']):
  runs[Path(run['source_directory']).name]=run
  for name,item in run['files'].items():entries[f'source_directories/{index}/files/{name}']=(str(Path(run['source_directory'])/name),item)
 for i,item in enumerate(a['flash_logs']):entries[f'flash_logs/{i}']=(item['source_path'],item)
 assert len(entries)==len(m['original_files'])==1474 and len(runs)==46
 for e in m['original_files']:
  path,item=entries[e['archive_location']];data=payload(item)
  assert path==e['source_path'] and len(data)==e['size_bytes']==item['size_bytes']
  assert hashlib.sha256(data).hexdigest()==e['sha256']==item['sha256']
  if originals:assert Path(path).read_bytes()==data,path
 for item in a['flash_logs']:
  text=payload(item).decode('utf-8');assert 'Download verified successfully' in text and 'MCU Reset' in text
 cli_reads=cli_writes=0;independent_window_checks=0
 for name,run in runs.items():
  f=run['files'];info=json.loads(payload(f['elf_info.json']))
  assert info['elf_sha256']==SHA and info['profile_id']==3 and info['profile_vm']==1
  assert info['symbols']==SYMBOLS
  ops=[];capture_id=None
  for key in sorted(k for k in f if k.startswith('cli_') and k.endswith('.log')):
   text=payload(f[key]).decode('utf-8');cmd=json.loads(text.splitlines()[0]);assert 'mode=HOTPLUG' in cmd and not any(x in cmd for x in ['-w','-rst','-halt'])
   if '-u' in cmd:
    p=cmd.index('-u');address,length=int(cmd[p+1],0),int(cmd[p+2],0);data=payload(f[Path(cmd[p+3]).name])
    assert len(data)==length and 'Data read successfully' in text
    ops.append(('read',address,data,capture_id));cli_reads+=1
   else:
    p=cmd.index('-w32');address,value=int(cmd[p+1],0),int(cmd[p+2],0)
    assert address in (*range(SYMBOLS['g_m71c_input'],SYMBOLS['g_m71c_input']+20,4),SYMBOLS['g_m71c_snapshot_request'])
    assert '32-bit data download complete' in text
    if address==SYMBOLS['g_m71c_snapshot_request']:capture_id=value
    ops.append(('write',address,value,capture_id));cli_writes+=1
  operations[name]=ops
  timings=[json.loads(line) for line in payload(f['transaction_latency.jsonl']).decode().splitlines()]
  assert len(timings)==len(ops) and [x['call'] for x in timings]==list(range(1,len(ops)+1))
  for x in timings:assert math.isfinite(x['elapsed_seconds']) and x['elapsed_seconds']>=0
  for key,item in f.items():
   if not key.endswith('.json') or key=='elf_info.json':continue
   report=json.loads(payload(item))
   if 'status' not in report:continue
   data=payload(f[Path(key).with_suffix('.bin').name]);d=codec.decode(data)
   assert d==report['status'] and report['elf_sha256']==SHA and report['phase']==codec.phase(d)
   assert d['publish_seq']!=0 and not d['publish_seq']&1 and d['snapshot_id']!=0
   matches=[i for i,o in enumerate(ops) if o[0]=='read' and o[1]==SYMBOLS['g_m71c_snapshot'] and o[2]==data]
   assert matches,key
   assert any(i>0 and i+1<len(ops) and ops[i-1][:2]==('read',SYMBOLS['g_m71c_snapshot']+148) and
    ops[i+1][:2]==('read',SYMBOLS['g_m71c_snapshot']+148) and
    struct.unpack('<I',ops[i-1][2])[0]==struct.unpack('<I',ops[i+1][2])[0]==d['publish_seq'] and
    ops[i][3]==d['snapshot_id'] for i in matches),key
   assert all(d[k]==0 for k in ['faults','motor_faults','a_error','b_error','a_faults','b_faults'])
   for c,w,width,sign in [('a','right_a',32,-1),('b','left_b',16,1)]:
    assert d[c+'_valid']==1 and d[c+'_raw']==d[c+'_position']%2**width
    s=d[w];assert s['valid']==s['fresh']==1 and s['status']==2 and s['interval_ms']==100
    assert s['timestamp_ms']==d[c+'_tick_ms'] and s['sample_count']==d[c+'_samples']
    assert s['age_ms']==d['tick_ms']-s['timestamp_ms'] and 0<=s['age_ms']<10
    assert math.isclose(s['rpm'],60*s['delta_counts']*1000/(1400*s['interval_ms']),abs_tol=0.00002)
    assert math.isclose(s['linear_mps'],math.pi*.043*s['delta_counts']*1000/(1400*s['interval_ms']),abs_tol=0.000001)
   snapshots[(name,key)]=d;snapshot_total+=1
  if 'trace.bin' in f:
   data=payload(f['trace.bin']);t=codec.decode_trace(data);report=json.loads(payload(f['trace.json']))
   assert all(t[k]==report[k] for k in ['header','records','verification']) and report['elf_sha256']==SHA
   matches=[i for i,o in enumerate(ops) if o[0]=='read' and o[1]==SYMBOLS['g_m71c_trace'] and o[2]==data]
   assert any(i>0 and i+1<len(ops) and ops[i-1][2]==ops[i+1][2]==data[:64] for i in matches)
   traces[name]=t
 def get(name,label):return snapshots[(name,label+'.json')]
 def single_capture(name):
  found=[d for (n,_),d in snapshots.items() if n==name];assert len(found)==1;return found[0]
 rows=[]
 for session,command,duration,motion,trace,final,net in TRIALS:
  name='m71c_'+command+'_'+motion;tn='m71c_trace_'+trace;fn='m71c_capture_'+final
  before=get(name,'before');armed=get(name,'armed');after=single_capture(fn);t=traces[tn];h=t['header'];rs=t['records']
  c=command[0].lower();inactive='b' if c=='a' else 'a';wheel='right_a' if c=='a' else 'left_b'
  code,_,_=codec.execution.MOTIONS[command];direction=1 if command.endswith('FORWARD') else -1;normal=-direction if c=='a' else direction
  seq=before['last_sequence']+2;request=(seq<<8)|code
  assert armed['acknowledged']==((seq-1)<<8)|1 and armed['state']==armed['enabled']==1 and armed['running']==0
  assert armed['enable_deadline_ms']-armed['tick_ms']<=5000
  assert h['run_sequence']==after['run_sequence']==after['last_sequence']==seq
  assert after['acknowledged']==request and after['requested_direction']==direction
  assert after['requested_motor']==(1 if c=='a' else 2) and after['duration_ms']==duration and after['requested_duty']==200
  assert after['run_start_ms']==h['start_ms'] and after['run_end_ms']==h['termination_ms']
  assert after['run_deadline_ms']==h['start_ms']+duration and h['termination_ms']<=after['enable_deadline_ms']
  assert h['generation']==before['trace_generation']+1==after['trace_generation']
  assert after['trace_count']==h['count'] and after['trace_complete']==1 and after['trace_dropped']==0
  expected_writes=[(SYMBOLS['g_m71c_input']+16,0),(SYMBOLS['g_m71c_input']+8,duration),(SYMBOLS['g_m71c_input']+12,200),
    (SYMBOLS['g_m71c_input']+16,request),(SYMBOLS['g_m71c_input'],0),(SYMBOLS['g_m71c_input']+4,((seq-1)<<8)|1),(SYMBOLS['g_m71c_input']+4,request)]
  if duration==3000:expected_writes.append((SYMBOLS['g_m71c_input'],1))
  actual_writes=[(o[1],o[2]) for o in operations[name] if o[0]=='write' and SYMBOLS['g_m71c_input']<=o[1]<SYMBOLS['g_m71c_input']+20]
  assert actual_writes==expected_writes
  assert h['complete']==1 and h['capacity']==232 and h['dropped']==0 and h['period_ms']==20
  assert h['count']==len(rs) and h['end_ms']==rs[-1]['tick_ms'] and rs[0]['tick_ms']==h['start_ms']
  assert all(rs[i]['tick_ms']>rs[i-1]['tick_ms'] for i in range(1,len(rs)))
  assert rs[0]['position_'+c]==before[c+'_position'] and rs[-1]['position_'+c]==after[c+'_position']
  assert after[c+'_position']-before[c+'_position']==net
  assert all(r['position_'+inactive]==before[inactive+'_position']==after[inactive+'_position'] for r in rs)
  pos=[r['position_'+c] for r in rs]
  assert all(direction*(pos[i]-pos[i-1])>=0 for i in range(1,len(pos)) if rs[i]['tick_ms']<h['termination_ms'])
  reverse_steps=[{'after_termination_ms':rs[i]['tick_ms']-h['termination_ms'],'from':pos[i-1],'to':pos[i]} for i in range(1,len(pos)) if direction*(pos[i]-pos[i-1])<0]
  post=[r for r in rs if r['tick_ms']>=h['termination_ms']];pre=[r for r in rs if r['tick_ms']<h['termination_ms']]
  assert post and pre and post[0]['tick_ms']==h['termination_ms']
  for r in rs:
   assert r['faults']==0
   if r['tick_ms']<h['termination_ms']:
    assert r['state']==2 and r['active_motor']==(1 if c=='a' else 2)
    assert r['compare_'+c]==160 and r['compare_'+inactive]==0
   else:assert r['state']==r['active_motor']==r['compare_a']==r['compare_b']==0
   for wc,sgn in [('right_a',-1),('left_b',1)]:
    s=r[wc];assert s['valid']==s['fresh']==1 and s['interval_ms']==100
    assert s['age_ms']==r['tick_ms']-s['timestamp_ms'] and 0<=s['age_ms']<10
    assert math.isclose(s['rpm'],60*s['delta_counts']*1000/(1400*s['interval_ms']),abs_tol=.00002)
    assert math.isclose(s['linear_mps'],math.pi*.043*s['delta_counts']*1000/(1400*s['interval_ms']),abs_tol=.000001)
    if wc!=wheel:assert s['rpm']==0
    elif r['state']==2:assert normal*s['rpm']>=0
   # Use matching recorded endpoint timestamps where available (not physical RPM reference).
   for wc,pc,sgn in [('right_a','a',-1),('left_b','b',1)]:
    s=r[wc];old=next((o for o in rs if o[wc]['timestamp_ms']==s['timestamp_ms']-s['interval_ms']),None)
    if old is not None:
     assert s['delta_counts']==sgn*(r['position_'+pc]-old['position_'+pc]);independent_window_checks+=1
  assert all(after[k]==0 for k in ['state','enabled','running','active_motor','compare_a','compare_b'])
  assert all(after[w]['valid']==after[w]['fresh']==1 and after[w]['rpm']==0 for w in ['right_a','left_b'])
  zero=next(r['tick_ms']-h['termination_ms'] for i,r in enumerate(post) if all(o[wheel]['valid'] and o[wheel]['fresh'] and o[wheel]['rpm']==0 for o in post[i:]))
  actual=h['termination_ms']-h['start_ms'];stop=duration==3000
  assert h['termination_reason']==after['termination_reason']==(2 if stop else 3)
  assert actual==({'a':830,'b':819}[c] if stop else duration)
  row={'session':session,'command':command,'kind':'active_stop' if stop else 'long' if duration==4000 else 'medium' if duration==500 else 'short',
   'source_motion':name,'source_trace':tn,'source_final':fn,'generation':h['generation'],'run_sequence':seq,
   'duty_permille':200,'requested_ms':duration,'actual_ms':actual,'termination_reason':h['termination_reason'],
   'trace_records':len(rs),'complete':h['complete'],'dropped':h['dropped'],'position_before':before[c+'_position'],
   'position_final':after[c+'_position'],'net_counts':net,'inactive_position':before[inactive+'_position'],
   'termination_position':post[0]['position_'+c],'post_termination_counts':after[c+'_position']-post[0]['position_'+c],
   'sustained_valid_zero_ms':zero,'last_running_rpm':pre[-1][wheel]['rpm'],
   'opposite_post_termination_position_steps':reverse_steps,
   'opposite_post_termination_speed_records':[{'after_termination_ms':r['tick_ms']-h['termination_ms'],'rpm':r[wheel]['rpm']} for r in post if normal*r[wheel]['rpm']<0]}
  if duration in (500,4000):
   lo,hi=(200,480) if duration==500 else (500,3500)
   vals=[r[wheel]['rpm'] for r in rs if r['state']==2 and r[wheel]['valid'] and r[wheel]['fresh'] and lo<=r['tick_ms']-h['start_ms']<=hi]
   row.update(analysis_window_ms=[lo,hi],statistics_n=len(vals),signed_mean_rpm=statistics.mean(vals),population_std_rpm=statistics.pstdev(vals),cv_percent=100*statistics.pstdev(vals)/abs(statistics.mean(vals)))
   assert len(vals)==(15 if duration==500 else 151)
  if duration==4000:
   expected={'A_FORWARD':(-40.842004,.278117,.680959),'A_REVERSE':(39.982025,.343810,.859912),'B_FORWARD':(43.146641,.206625,.478890),'B_REVERSE':(-42.899716,.169106,.394190)}[command]
   assert all(abs(row[k]-v)<.000001 for k,v in zip(['signed_mean_rpm','population_std_rpm','cv_percent'],expected))
   assert zero==240 and h['count']==226
  if duration==500:assert abs(abs(row['signed_mean_rpm'])-({'a':40.742856,'b':42.942857}[c]))<.000001
  if duration==100 and command=='B_REVERSE':assert after['b_raw']==65532 and after['b_position']==-4
  if stop:
   assert (h['generation'],seq,h['count'],zero,post[0]['position_'+c],row['post_termination_counts'])==({'a':(5,10,68,280,808,60),'b':(6,12,67,260,798,75)}[c])
   observed=get(name,'observe_01');assert observed['state']==2 and observed['running']==1 and observed['tick_ms']<h['termination_ms']
   stopped=get(name,'active_stop_after');assert stopped['state']==stopped['running']==stopped['enabled']==stopped['compare_a']==stopped['compare_b']==0
   row['before_deadline_ms']=duration-actual
  rows.append(row)
 # Final STOP uses stop mailbox bit, not a new opcode/request acknowledgement.
 stop=single_capture('m71c_stop_skhqq7ap');final1=single_capture('m71c_capture_ghs84v8s');final2=single_capture('m71c_capture_x44mo266')
 assert [d['tick_ms'] for d in [stop,final1,final2]]==[1301369,1306515,1309411]
 mutations=[o for o in operations['m71c_stop_skhqq7ap'] if o[0]=='write'];assert mutations[0][:3]==('write',SYMBOLS['g_m71c_input'],1)
 for d in [stop,final1,final2]:
  assert all(d[k]==0 for k in ['state','enabled','running','compare_a','compare_b','faults','motor_faults','a_error','b_error','a_faults','b_faults'])
  assert (d['a_position'],d['b_position'],d['acknowledged'],d['last_sequence'])==(868,873,3078,12)
  assert all(d[w]['valid']==d[w]['fresh']==1 and d[w]['rpm']==d[w]['linear_mps']==0 for w in ['right_a','left_b'])
 assert final2['tick_ms']-final1['tick_ms']==2896
 assert final2['a_samples']-final1['a_samples']==final2['b_samples']-final1['b_samples']==290
 assert final2['a_tick_ms']-final1['a_tick_ms']==final2['b_tick_ms']-final1['b_tick_ms']==2900
 # Explicit ambiguous/excluded evidence, not accepted statistics.
 first=get('m71c_A_FORWARD__0_6ij9x','observe_03');second=get('m71c_A_FORWARD_tq0o3z4e','observe_03')
 assert first['a_position']==0 and second['a_position']==94
 assert traces['m71c_trace_4jxsbs4s']['records'][-1]['position_a']==94
 empty=payload(runs['m71c_trace_jrhfhp31']['files']['read_002.bin']);empty_header=dict(zip(codec.TRACE_FIELDS,struct.unpack('<16I',empty)))
 assert empty_header['count']==empty_header['generation']==empty_header['complete']==0
 assert 'trace.bin' not in runs['m71c_trace_jrhfhp31']['files']
 assert get('m71c_A_FORWARD_qlram7fb','before')['last_sequence']==get('m71c_A_FORWARD_wmbvp7uh','before')['last_sequence']==0
 return {'classification':'M7.1 Conditional Hardware PASS','scope':'Individual unloaded dual-wheel encoder/calibration/speed bench functionality; independent RPM accuracy not established',
  'prior_stationary_originals_verified':len(prior_report['manifest']),'original_files':len(entries),'source_directories':len(runs),'flash_logs':len(a['flash_logs']),'snapshot_count':snapshot_total,'complete_traces':len(traces),
  'CLI_uploads_verified':cli_reads,'CLI_writes_audited_offline':cli_writes,'matching_trace_window_endpoint_checks':independent_window_checks,
  'accepted_trials':rows,'final_stop_stationary':{'result':'PASS','stop_tick_ms':stop['tick_ms'],'final_ticks_ms':[final1['tick_ms'],final2['tick_ms']],
  'delta_capture_tick_ms':2896,'delta_raw_sample_tick_ms':2900,'delta_samples':290,'position_a':868,'position_b':873,'acknowledged':3078,
  'ack_semantics':'Independent STOP bit asserted; last B_FORWARD request/sequence12 retained, not new STOP opcode acknowledgement'},
  'ambiguity':{'first_accidental_final_a':0,'second_accidental_final_a':94,'accepted_short_A_before':94,
  'conclusion':'Prior generation2 trace accounts numerically for94 counts. Physical cause and reported VM-off condition remain unresolved; not stationary VM-OFF PASS.'},
  'incomplete_trace':{'source':'m71c_trace_jrhfhp31','header':empty_header,'result':'EMPTY/INCOMPLETE; no trace payload, not PASS'},
  'sessions':{'S1':'Initial powered boot, two ambiguous attempts, accepted short/medium trials; generations1..8',
  'S2':'Excluded tape-interference A_FORWARD4000, tick58321/seq0 before, start59915/gen1; terminal trace unavailable',
  'S3':'Accepted long/STOP/final series, tick81849/seq0 before, start83527/gen1; generations1..6'},
  'session_note':'Two initialization boundaries are visible from tick/sequence/generation/position restarts across these provenance groups. Underlying causes not established.'}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--originals',action='store_true');p.add_argument('--write-report',action='store_true');args=p.parse_args()
 result=audit(args.originals)
 if args.write_report:(HERE/'results.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
 else:
  assert result==json.loads((HERE/'results.json').read_text())
  manifest=json.loads((HERE/'manifest.json').read_text())
  for name in ('results','observations','verification'):
   assert hashlib.sha256((HERE/(name+'.json')).read_bytes()).hexdigest()==manifest[name+'_sha256']
 print('PASS offline M7.1 audit:',result['original_files'],'originals,',result['snapshot_count'],'snapshots,',len(result['accepted_trials']),'accepted trials; Final STOP/Stationary PASS')
if __name__=='__main__':main()
