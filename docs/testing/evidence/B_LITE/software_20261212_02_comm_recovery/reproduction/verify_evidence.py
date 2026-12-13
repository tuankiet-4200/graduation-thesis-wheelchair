"""Offline verification of saved flash/readback/CLI/frozen snapshot evidence."""
from pathlib import Path
import hashlib,json,sys
R=Path(__file__).resolve().parents[6];S=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(R/'tools'));import b2_hardware as hw
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
old=R/'docs/testing/evidence/B_LITE/software_20261212_01/final_manifest.json';v=json.loads(old.read_text());layout=v['profiles']['vmoff']['snapshot'];root=R/'docs/testing/evidence/B_LITE/hardware'
def verify_capture(p):
 m=json.loads((p/'manifest.json').read_text());assert m['started_manifest_sha256']==sha(old)
 for n,rec in m['files'].items():
  f=p/n;assert f.stat().st_size==rec['bytes'] and sha(f)==rec['sha256'],f
 for c in m['commands']:assert sha(p/c['log'])==c['sha256']
 image=next(x for x in v['profiles']['vmoff']['artifacts'] if x['path'].endswith('.bin'))
 assert sha(p/'stm32_readback.bin')==image['sha256']
 rows=[json.loads(x) for x in (p/'snapshots.jsonl').read_text().splitlines()];raw={}
 for c in m['commands']:
  a=c['argv']
  if '-r32' not in a:continue
  i=a.index('-r32');address=int(a[i+1],16)
  if address!=layout['addresses']['g_b2_snapshot']:continue
  words=hw.decode((p/c['log']).read_text(),address,88)
  s={name:(x if kind=='uint32_t' or x<0x80000000 else x-0x100000000) for (kind,name),x in zip(layout['fields'],words)};raw[s['ack']]=s
 for row in rows:
  s=row['snapshot'];assert raw[s['ack']]==s;assert hw.safe_snapshot(s,'vmoff',0xB2000003) is None
 assert m['samples']==len(rows)
 fields=['tick','icr_state','icr_fault','faults','recoveries','session_lo','session_hi','sequence','rx_bytes','uart_errors','parse_errors','overflows','comm_soft','comm_resyncs','comm_hard','parse_reason','parse_ms','comm_hold','comm_rx_ms','comm_beacon_ms','starts','generation','first_valid']
 changes=[]
 for i in range(1,len(rows)):
  a,b=rows[i-1]['snapshot'],rows[i]['snapshot'];delta={k:[a[k],b[k]] for k in ['icr_state','icr_fault','recoveries','session_lo','parse_errors','uart_errors','comm_soft','comm_resyncs','comm_hard'] if a[k]!=b[k]}
  if delta:changes.append(dict(index=i,tick=b['tick'],changes=delta))
 a,b=rows[0]['snapshot'],rows[-1]['snapshot'];span=longest=0
 for previous,current in zip(rows,rows[1:]):
  x,y=previous['snapshot'],current['snapshot']
  if x['icr_state']==y['icr_state']==1 and not x['icr_fault'] and not y['icr_fault'] and (x['session_hi'],x['session_lo'])==(y['session_hi'],y['session_lo']):span+=y['tick']-x['tick'];longest=max(longest,span)
  else:span=0
 return dict(path=str(p.relative_to(R)),samples=len(rows),target_span_ms=b['tick']-a['tick'],first={k:a[k] for k in fields},last={k:b[k] for k in fields},delta={k:b[k]-a[k] for k in ['rx_bytes','uart_errors','parse_errors','overflows','recoveries','comm_soft','comm_resyncs','comm_hard','starts','generation']},longest_READY_ms=longest,transitions=changes,status=m['status']),rows
flash=root/'flash_xd5hjzyn';f=json.loads((flash/'result.json').read_text());assert f['status']=='FLASH AND FULL READBACK PASS' and f['manifest_sha256']==sha(old)
sm=json.loads((flash/'flash_4ndc3r77/manifest.json').read_text());assert sm['status']=='FLASH/VERIFY/READBACK PASS'
for n,rec in sm['files'].items():assert sha(flash/'flash_4ndc3r77'/n)==rec['sha256']
for board in ['hand','bridge']:
 parts={Path(x['path']).name:x for x in v['esp_builds'][board]['artifacts']};args=json.loads((R/parts['flasher_args.json']['path']).read_text());logs=json.loads((flash/(board+'_flash.json')).read_text())
 for log in logs:assert not log['exit_code'] and sha(flash/log['log'])==log['sha256']
 expected='38:18:2b:2e:e9:d4' if board=='hand' else '38:3e:51:cb:11:dc';assert expected in (flash/logs[0]['log']).read_text().lower()
 for offset,name in args['flash_files'].items():assert sha(flash/(board+'_'+offset+'_readback.bin'))==parts[name.replace('/','__')]['sha256']
results=[];allrows=[]
for name in ['baseline_t2dyqbgo','forward_ds28mi7p','baseline_l3qxp6mw']:
 result,rows=verify_capture(next((root/name).glob('capture_*')));results.append(result);allrows.append(rows)
a,b=allrows[-1][-2]['snapshot'],allrows[-1][-1]['snapshot']
assert a['icr_fault']==0 and b['icr_fault']==1 and a['comm_hold']==1
assert a['comm_rx_ms']==b['comm_rx_ms']==989515 and a['comm_beacon_ms']==b['comm_beacon_ms']==989436
assert a['tick']<989596<=b['tick']<989715
out=dict(status='PASS offline raw verification; hardware scope limited to recorded cases',flash='All3 full readbacks/MAC/log hashes verified',captures=results,parse_enum={'1':'COBS','2':'LENGTH','3':'CRC','4':'PARTIAL','5':'CAPACITY','6':'SCHEMA','7':'INTERNAL'},last_transition={'fault':'LINK_TIMEOUT1, not TRANSPORT2','saved_beacon_deadline':989596,'saved_receive_deadline':989715,'sample_interval':[a['tick'],b['tick']],'conclusion':'Inherited beacon proof expires after K0 before resync; exact trip tick unsampled. No new parser/UART/overflow counter increment. Original earlier TRANSPORT2 origin is not uniquely recorded.'},hardware_access=False)
p=S/'hardware_verification.json';assert not p.exists();p.write_text(json.dumps(out,indent=2)+'\n')
print([(x['samples'],x['target_span_ms'],x['delta'],x['longest_READY_ms']) for x in results])
